import time
import asyncio
import numpy as np
from app.config import settings
from app.services.web_search import web_search_service
from app.services.web_scraper import web_scraper
from app.services.embeddings import embed_texts, embed_query
from app.services.vectorstore import vectorstore, Document, get_retrieved_docs
from app.services.llm import llm_service
from app.utils.logger import logger
from app.utils.db import db_manager
from app.agents.state import AgentState

MAX_CONTEXT_LENGTH = 8000

async def router_node(state: AgentState) -> str:
    """Decide whether to search the web or use local knowledge."""
    query = state["query"]
    logger.info(f"Routing query: {query}")
    
    docs = get_retrieved_docs(query)
    if docs and len(docs) > 0:
        logger.info("Local knowledge found. Skipping web search.")
        return "retrieve"
    
    logger.info("Local knowledge insufficient. Moving to web search.")
    return "search"

async def search_node(state: AgentState) -> AgentState:
    start_time = time.time()
    query = state["query"]
    logger.info(f"Agent Step: Searching web for '{query}'")
    results = web_search_service.search(query, max_results=settings.max_search_results)
    
    latency = (time.time() - start_time) * 1000
    await db_manager.add_trace(state["conversation_id"], "search", query, [r.url for r in results], latency)
    
    logger.info(f"Agent Step: Found {len(results)} search results")
    return {"search_results": results, "error": None}

async def scrape_node(state: AgentState) -> AgentState:
    start_time = time.time()
    urls = [r.url for r in state["search_results"][:3]]
    logger.info(f"Agent Step: Scraping {len(urls)} URLs in parallel")
    
    async def scrape_task(url):
        logger.debug(f"Scraping URL: {url}")
        content = await web_scraper.scrape(url)
        if not content and web_search_service.api_key:
            content = web_search_service.scrape_url(url)
        return content[:10000] if content else None

    results = await asyncio.gather(*[scrape_task(url) for url in urls])
    scraped = [r for r in results if r]

    latency = (time.time() - start_time) * 1000
    await db_manager.add_trace(state["conversation_id"], "scrape", urls, f"Scraped {len(scraped)} sources", latency)

    logger.info(f"Agent Step: Successfully scraped {len(scraped)} sources")
    return {"scraped_content": scraped, "found_locally": False}

async def index_node(state: AgentState) -> AgentState:
    start_time = time.time()
    logger.info("Agent Step: Indexing scraped content")
    docs = []

    for content in state["scraped_content"]:
        chunks = web_scraper.chunk_text(content, settings.chunk_size, settings.chunk_overlap)
        for i, chunk in enumerate(chunks[:20]):
            doc = Document(
                id="",
                content=chunk[:1500],
                url="",
                title="",
                chunk_index=i
            )
            docs.append(doc)

    if docs:
        logger.info(f"Agent Step: Embedding and adding {len(docs)} documents to vector store")
        embeddings = embed_texts([d.content for d in docs])
        if embeddings:
            all_embeddings = np.array(embeddings)
            vectorstore.add_documents(docs, all_embeddings)

    latency = (time.time() - start_time) * 1000
    await db_manager.add_trace(state["conversation_id"], "index", f"{len(state['scraped_content'])} sources", f"{len(docs)} chunks", latency)

    return {"documents": docs}

async def retrieve_node(state: AgentState) -> AgentState:
    start_time = time.time()
    logger.info(f"Agent Step: Retrieving top-3 diverse contexts for '{state['query']}'")
    docs = get_retrieved_docs(state["query"])
    docs = docs[:3]
    logger.info(f"Agent Step: Retrieved {len(docs)} relevant documents")
    context = "\n\n".join([f"Source [{i+1}]: {d.content}" for i, d in enumerate(docs)])
    
    latency = (time.time() - start_time) * 1000
    await db_manager.add_trace(state["conversation_id"], "retrieve", state["query"], f"Retrieved {len(docs)} docs", latency)
    
    return {"context": context, "documents": docs, "found_locally": True}

async def generate_node(state: AgentState) -> AgentState:
    start_time = time.time()
    logger.info("Agent Step: Generating final response")
    context = state.get("context", "")

    if len(context) > MAX_CONTEXT_LENGTH:
        context = context[:MAX_CONTEXT_LENGTH] + "\n\n[Context truncated due to length...]"

    prompt = f"""You are a highly technical AI Coding Assistant. Your goal is to provide comprehensive, practical, and example-rich answers.

Guidelines:
1. **Always include Code Snippets** or examples when explaining technical concepts.
2. **Use Markdown** for better structure (headers, bold text, code blocks).
3. **Be Specific**: Use the provided context to give detailed answers.
4. **Max 3 References**: Use only the most relevant 3 sources provided.

Context:
{context}

Question: {state['query']}

Answer:"""

    llm = llm_service.get_llm()
    response = llm.invoke(prompt)
    response_text = response.content if hasattr(response, 'content') else str(response)
    
    latency = (time.time() - start_time) * 1000
    await db_manager.add_trace(state["conversation_id"], "generate", "Context + Query", "Final Answer", latency)
    
    logger.info("Agent Step: Response generated successfully")
    return {"response": response_text}
