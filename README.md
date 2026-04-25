# RAG Chatbot with LangChain, LangGraph, and FastAPI

A local RAG (Retrieval-Augmented Generation) agent that uses:
- **Ollama** for local LLM (Llama 3.2 3B) and embeddings (nomic-embed-text)
- **FAISS** for vector storage
- **Tavily** for web search and scraping
- **LangGraph** for agent orchestration
- **FastAPI** for the REST API

## Prerequisites

1. **Ollama** installed and running
   ```bash
   # Install Ollama from https://ollama.com
   ollama run llama3.2:3b
   ollama run nomic-embed-text
   ```

2. **Python 3.10+** with pip

## Installation

```bash
# Clone or navigate to the project
cd nfrChatbot

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your Tavily API key (optional, mock mode available)
```

## Getting Tavily API Key (Optional)

1. Sign up at https://tavily.com
2. Get your API key
3. Add to `.env`: `TAVILY_API_KEY=your_key_here`

Without an API key, the app runs in mock mode for development/testing.

## Running the Application

```bash
# Start the FastAPI server
uvicorn app.main:app --reload

# Or run directly
python app/main.py
```

The API will be available at http://localhost:8000

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check with stats |
| POST | `/chat` | Chat with RAG (searches web) |
| POST | `/ingest` | Manually ingest a URL |
| GET | `/search` | Search indexed documents |
| GET | `/stats` | Get vector store statistics |

## Example Usage

```bash
# Health check
curl http://localhost:8000/health

# Chat with web search
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the latest AI developments?", "search": true}'

# Chat without search (uses existing index only)
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "Tell me about the indexed content", "search": false}'

# Ingest a URL manually
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/article"}'

# Search indexed documents
curl "http://localhost:8000/search?query=AI&top_k=5"
```

## Architecture

```
User Query → FastAPI → LangGraph Agent
                         ↓
                  [Web Search] → Scrape → Chunk → Embed → FAISS
                         ↓
                  [Retriever] → FAISS similarity search
                         ↓
                  [Generator] → Ollama LLM → Response
```

## Project Structure

```
nfrChatbot/
├── app/
│   ├── main.py              # FastAPI app and endpoints
│   ├── config.py            # Settings and configuration
│   ├── agents/
│   │   └── rag_agent.py     # LangGraph agent
│   ├── services/
│   │   ├── llm.py           # Ollama LLM wrapper
│   │   ├── embeddings.py    # Ollama embeddings
│   │   ├── vectorstore.py   # FAISS + SQLite storage
│   │   ├── web_search.py    # Tavily search
│   │   └── web_scraper.py   # HTTP scraping
│   └── chains/
│       └── retrieval_chain.py  # RAG retrieval chain
├── data/                    # Vector store and metadata
├── requirements.txt
└── .env.example
```

## Configuration

Edit `.env` to customize:

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | http://localhost:11434 | Ollama server URL |
| `LLM_MODEL` | llama3.2:3b | LLM model name |
| `EMBEDDING_MODEL` | nomic-embed-text | Embedding model |
| `CHUNK_SIZE` | 500 | Text chunk size (tokens) |
| `CHUNK_OVERLAP` | 50 | Chunk overlap (tokens) |
| `TOP_K_RESULTS` | 5 | Number of docs to retrieve |