from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
import asyncio
import time
from app.utils.logger import logger

from app.config import settings
from app.agents import run_agent
from app.services.vectorstore import vectorstore
from app.utils.db import db_manager
from app.services.web_search import web_search_service
from app.services.web_scraper import web_scraper
from app.services.embeddings import embed_texts, embed_query
from app.services.vectorstore import Document
import numpy as np

app = FastAPI(title="RAG Chatbot API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def log_requests(request, call_next):
    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time
    logger.info(
        f"Method: {request.method} Path: {request.url.path} "
        f"Status: {response.status_code} Duration: {duration:.2f}s"
    )
    return response


class ChatRequest(BaseModel):
    query: str
    session_id: str = "default_session"
    search: bool = True


class IngestRequest(BaseModel):
    url: str


class SearchRequest(BaseModel):
    query: str
    top_k: int = 5


@app.get("/health")
async def health_check():
    doc_count = vectorstore.get_document_count()
    return {
        "status": "healthy",
        "documents_indexed": doc_count,
        "llm_model": settings.llm_model,
        "embedding_model": settings.embedding_model,
    }


@app.post("/chat")
async def chat(request: ChatRequest):
    try:
        # 1. Handle Session & Conversation
        await db_manager.create_session(request.session_id)
        conv_id = await db_manager.create_conversation(request.session_id, request.query)
        
        start_time = time.time()
        
        if request.search:
            # Run the agentic flow
            result = await run_agent(request.query, request.session_id, conv_id)
            response_text = result.get("response", "No response generated")
            
            # Update response in DB
            await db_manager.update_conversation_response(conv_id, response_text)
            
            # Track used chunks in DB
            for doc in result.get("documents", []):
                await db_manager.add_response_chunk(conv_id, doc.content, doc.url, 0.0)

            return {
                "response": response_text,
                "sources": [
                    {"url": r.url, "title": r.title}
                    for r in result.get("search_results", [])
                ],
                "context_used": len(result.get("documents", [])) > 0,
                "conversation_id": conv_id
            }
        else:
            # Simple retrieval (Legacy/Fallback)
            from app.chains.retrieval_chain import get_retrieved_docs
            from app.services.llm import llm_service

            docs = get_retrieved_docs(request.query)
            context = "\n\n".join([d.content for d in docs]) if docs else "No relevant context found."

            prompt = f"""You are a helpful AI assistant. Use the following context to answer the user's question.
If you don't know the answer based on the context, say so.

Context:
{context}

Question: {request.query}

Answer:"""

            llm = llm_service.get_llm()
            response = llm.invoke(prompt)
            response_text = response.content if hasattr(response, 'content') else str(response)

            await db_manager.update_conversation_response(conv_id, response_text)

            return {
                "response": response_text,
                "sources": [{"url": d.url, "content": d.content[:100]} for d in docs],
                "context_used": len(docs) > 0,
                "conversation_id": conv_id
            }
    except Exception as e:
        logger.error(f"Error in chat endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ingest")
async def ingest_url(request: IngestRequest):
    try:
        content = await web_scraper.scrape(request.url)
        if not content:
            content = web_search_service.scrape_url(request.url)
            if not content:
                raise HTTPException(status_code=400, detail="Failed to scrape URL")

        chunks = web_scraper.chunk_text(content, settings.chunk_size, settings.chunk_overlap)
        docs = [
            Document(id="", content=chunk, url=request.url, title="", chunk_index=i)
            for i, chunk in enumerate(chunks)
        ]

        embeddings = embed_texts([d.content for d in docs])
        if embeddings:
            vectorstore.add_documents(docs, np.array(embeddings))

        return {"status": "success", "chunks_indexed": len(docs)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/search")
async def search(query: str, top_k: int = 5):
    try:
        query_embedding = embed_query(query)
        results = vectorstore.similarity_search(query_embedding, k=top_k)
        return {
            "results": [
                {
                    "content": doc.content[:200] + "..." if len(doc.content) > 200 else doc.content,
                    "url": doc.url,
                    "title": doc.title,
                    "distance": dist,
                }
                for doc, dist in results
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats")
async def stats():
    return {
        "document_count": vectorstore.get_document_count(),
        "llm_model": settings.llm_model,
        "embedding_model": settings.embedding_model,
        "chunk_size": settings.chunk_size,
        "chunk_overlap": settings.chunk_overlap,
    }

@app.on_event("startup")
async def startup_event():
    await db_manager.initialize()
    logger.info("RAG Chatbot API is starting up...")
    logger.info(f"Using LLM: {settings.llm_model}")
    logger.info(f"Using Embeddings: {settings.embedding_model}")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("RAG Chatbot API is shutting down...")


# Mount static files (Frontend)
# This should be after all API routes
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.app_host, port=settings.app_port)