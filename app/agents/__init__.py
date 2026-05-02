from app.agents.graph import agent_graph

async def run_agent(query: str, session_id: str, conversation_id: int) -> dict:
    """
    Interface for the modular agentic RAG flow.
    """
    initial_state = {
        "query": query, 
        "session_id": session_id, 
        "conversation_id": conversation_id,
        "found_locally": False,
        "search_results": [],
        "scraped_content": [],
        "documents": [],
        "context": "",
        "response": "",
        "error": None
    }
    result = await agent_graph.ainvoke(initial_state)
    return result
