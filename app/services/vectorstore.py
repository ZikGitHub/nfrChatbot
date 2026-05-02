import sqlite3
import pickle
from pathlib import Path
from typing import Optional
from dataclasses import dataclass

import faiss
import numpy as np

from app.config import settings
from app.services.embeddings import get_embedder, embed_query
from app.utils.logger import logger


@dataclass
class Document:
    id: str
    content: str
    url: str
    title: str
    chunk_index: int


class VectorStore:
    def __init__(self, index_name: str = "main"):
        self.index_name = index_name
        self.index_path = settings.get_vectorstore_dir() / f"{index_name}.faiss"
        self.pkl_path = settings.get_vectorstore_dir() / f"{index_name}.pkl"
        self.db_path = settings.metadata_db_path

        self._index: Optional[faiss.Index] = None
        self._documents: list[Document] = []
        self._conn: Optional[sqlite3.Connection] = None

        self._init_storage()
        self._load_index()

    def _init_storage(self):
        Path(self.index_path.parent).mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                content TEXT,
                url TEXT,
                title TEXT,
                chunk_index INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self._conn.commit()
        logger.info(f"Metadata database initialized at {self.db_path}")

    def _load_index(self):
        if self.index_path.exists():
            self._index = faiss.read_index(str(self.index_path))
            with open(self.pkl_path, "rb") as f:
                self._documents = pickle.load(f)
        else:
            embedder = get_embedder()
            dimension = len(embedder.embed_query("test"))
            self._index = faiss.IndexFlatL2(dimension)
            self._documents = []

    def _save_index(self):
        faiss.write_index(self._index, str(self.index_path))
        with open(self.pkl_path, "wb") as f:
            pickle.dump(self._documents, f)

    def add_documents(self, docs: list[Document], embeddings: np.ndarray):
        start_id = len(self._documents)
        self._index.add(embeddings.astype(np.float32))

        for i, doc in enumerate(docs):
            doc.id = f"{self.index_name}_{start_id + i}"
            self._documents.append(doc)

            self._conn.execute(
                "INSERT INTO documents (id, content, url, title, chunk_index) VALUES (?, ?, ?, ?, ?)",
                (doc.id, doc.content, doc.url, doc.title, doc.chunk_index)
            )

        self._conn.commit()
        self._save_index()
        logger.info(f"Vector store: Added {len(docs)} documents to '{self.index_name}'")

    def similarity_search(self, query_embedding: list[float], k: int = 5) -> list[tuple[Document, float]]:
        if self._index.ntotal == 0:
            return []

        query_vec = np.array([query_embedding]).astype(np.float32)
        distances, indices = self._index.search(query_vec, k)

        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx >= 0 and idx < len(self._documents):
                results.append((self._documents[idx], float(dist)))
        return results

    def get_document_count(self) -> int:
        return self._index.ntotal if self._index else 0

    def close(self):
        if self._conn:
            self._conn.close()


vectorstore = VectorStore()

def get_retrieved_docs(query: str) -> list[Document]:
    query_embedding = embed_query(query)
    results = vectorstore.similarity_search(query_embedding, k=settings.top_k_results)
    return [doc for doc, _ in results]