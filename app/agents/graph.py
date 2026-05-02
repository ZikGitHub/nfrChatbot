from langgraph.graph import StateGraph, END
from app.agents.state import AgentState
from app.agents.nodes import (
    router_node, 
    search_node, 
    scrape_node, 
    index_node, 
    retrieve_node, 
    generate_node
)

def build_agent() -> StateGraph:
    graph = StateGraph(AgentState)

    # Add all nodes
    graph.add_node("search", search_node)
    graph.add_node("scrape", scrape_node)
    graph.add_node("index", index_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("generate", generate_node)

    # Entry point with Router
    graph.set_conditional_entry_point(
        router_node,
        {
            "search": "search",
            "retrieve": "retrieve"
        }
    )

    # Define the edges
    graph.add_edge("search", "scrape")
    graph.add_edge("scrape", "index")
    graph.add_edge("index", "retrieve")
    graph.add_edge("retrieve", "generate")
    graph.add_edge("generate", END)

    return graph.compile()

agent_graph = build_agent()
