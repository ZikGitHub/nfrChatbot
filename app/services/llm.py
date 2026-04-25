from langchain_ollama import ChatOllama, OllamaEmbeddings
from app.config import settings


class LLMService:
    def __init__(self):
        self.model = settings.llm_model
        self.base_url = settings.ollama_base_url

    def get_llm(self):
        return ChatOllama(
            model=self.model,
            base_url=self.base_url,
            temperature=0.7,
            streaming=True,
        )

    def get_embedder(self):
        return OllamaEmbeddings(
            model=settings.embedding_model,
            base_url=self.base_url,
        )


llm_service = LLMService()