from typing import TypedDict, Annotated
from app.services.vectorstore import Document
from app.services.web_search import SearchResult

class AgentState(TypedDict):
    query: str
    search_results: list[SearchResult]
    scraped_content: list[str]
    documents: list[Document]
    context: str
    response: str
    error: str | None
    session_id: str
    conversation_id: int
    found_locally: bool
