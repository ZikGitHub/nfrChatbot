from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, END
import numpy as np

from app.config import settings
from app.services.web_search import web_search_service, SearchResult
from app.services.web_scraper import web_scraper
from app.services.embeddings import embed_texts, embed_query
from app.services.vectorstore import vectorstore, Document
from app.services.llm import llm_service
from app.chains.retrieval_chain import get_retrieved_docs


class AgentState(TypedDict):
    query: str
    search_results: list[SearchResult]
    scraped_content: list[str]
    documents: list[Document]
    context: str
    response: str
    error: str | None


async def search_node(state: AgentState) -> AgentState:
    query = state["query"]
    results = web_search_service.search(query, max_results=settings.max_search_results)
    return {"search_results": results, "error": None}


async def scrape_node(state: AgentState) -> AgentState:
    urls = [r.url for r in state["search_results"][:5]]  # Limit to 5 URLs
    scraped = []

    for url in urls:
        content = await web_scraper.scrape(url)
        if content:
            # Truncate each scraped content to avoid memory issues
            scraped.append(content[:10000])
        elif web_search_service.api_key:
            scraped_content = web_search_service.scrape_url(url)
            if scraped_content:
                scraped.append(scraped_content[:10000])

    return {"scraped_content": scraped}


def index_node(state: AgentState) -> AgentState:
    docs = []

    for content in state["scraped_content"]:
        chunks = web_scraper.chunk_text(content, settings.chunk_size, settings.chunk_overlap)
        for i, chunk in enumerate(chunks[:20]):  # Max 20 chunks per source
            doc = Document(
                id="",
                content=chunk[:1500],  # Truncate chunk to 1500 chars
                url="",
                title="",
                chunk_index=i
            )
            docs.append(doc)

    if docs:
        embeddings = embed_texts([d.content for d in docs])
        if embeddings:
            all_embeddings = np.array(embeddings)
            vectorstore.add_documents(docs, all_embeddings)

    return {"documents": docs}


def retrieve_node(state: AgentState) -> AgentState:
    docs = get_retrieved_docs(state["query"])
    # Limit to top 3 documents to avoid context overflow
    docs = docs[:3]
    context = "\n\n".join([d.content for d in docs])
    return {"context": context}


MAX_CONTEXT_LENGTH = 8000


def generate_node(state: AgentState) -> AgentState:
    context = state.get("context", "")

    # Truncate context if too long (approximate token limit)
    if len(context) > MAX_CONTEXT_LENGTH:
        context = context[:MAX_CONTEXT_LENGTH] + "\n\n[Context truncated due to length...]"

    prompt = f"""You are a helpful AI assistant. Use the following context to answer the user's question.
If you don't know the answer based on the context, say so.

Context:
{context}

Question: {state['query']}

Answer:"""

    llm = llm_service.get_llm()
    response = llm.invoke(prompt)
    return {"response": response.content if hasattr(response, 'content') else str(response)}


def build_agent() -> StateGraph:
    graph = StateGraph(AgentState)

    graph.add_node("search", search_node)
    graph.add_node("scrape", scrape_node)
    graph.add_node("index", index_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("generate", generate_node)

    graph.set_entry_point("search")

    graph.add_edge("search", "scrape")
    graph.add_edge("scrape", "index")
    graph.add_edge("index", "retrieve")
    graph.add_edge("retrieve", "generate")
    graph.add_edge("generate", END)

    return graph.compile()


agent = build_agent()


async def run_agent(query: str) -> dict:
    initial_state = {"query": query}
    result = await agent.ainvoke(initial_state)
    return result