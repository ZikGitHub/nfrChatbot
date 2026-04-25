from langchain_core.documents import Document
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough

from app.services.llm import llm_service
from app.services.vectorstore import vectorstore
from app.services.embeddings import embed_query
from app.config import settings


def create_retrieval_chain():
    def retrieve(query: str) -> list[Document]:
        query_embedding = embed_query(query)
        results = vectorstore.similarity_search(query_embedding, k=settings.top_k_results)
        return [doc for doc, _ in results]

    prompt = PromptTemplate.from_template(
        """You are a helpful AI assistant. Use the following context to answer the user's question.
If you don't know the answer based on the context, say so.

Context:
{context}

Question: {question}

Answer:"""
    )

    def generate(context: list[Document], question: str) -> str:
        context_text = "\n\n".join([doc.content for doc in context])
        chain = prompt | llm_service.get_llm()
        response = chain.invoke({
            "context": context_text,
            "question": question
        })
        return response.content

    return RunnablePassthrough.assign(
        retrieve=lambda x: retrieve(x["question"]),
        generate=lambda x: generate(x["retrieve"], x["question"])
    )


def get_retrieved_docs(query: str) -> list[Document]:
    query_embedding = embed_query(query)
    results = vectorstore.similarity_search(query_embedding, k=settings.top_k_results)
    return [doc for doc, _ in results]