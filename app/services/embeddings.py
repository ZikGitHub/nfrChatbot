from langchain_ollama import OllamaEmbeddings
from app.config import settings


def get_embedder() -> OllamaEmbeddings:
    return OllamaEmbeddings(
        model=settings.embedding_model,
        base_url=settings.ollama_base_url,
    )


def embed_texts(texts: list[str]) -> list[list[float]]:
    embedder = get_embedder()
    return embedder.embed_documents(texts)


def embed_query(query: str) -> list[float]:
    embedder = get_embedder()
    return embedder.embed_query(query)