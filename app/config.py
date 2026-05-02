from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    llm_model: str = "llama3.2:3b"
    embedding_model: str = "nomic-embed-text"

    # Tavily
    tavily_api_key: str = ""

    # Storage
    vectorstore_path: str = "./data/vectorstore"
    metadata_db_path: str = "./data/metadata.db"

    # App
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    debug: bool = False

    # RAG
    chunk_size: int = 500
    chunk_overlap: int = 50
    top_k_results: int = 5
    max_search_results: int = 10

    class Config:
        env_file = ".env"
        extra = "ignore"

    def get_vectorstore_dir(self) -> Path:
        path = Path(self.vectorstore_path)
        path.mkdir(parents=True, exist_ok=True)
        return path


settings = Settings()