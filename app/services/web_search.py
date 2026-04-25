from typing import Optional
from dataclasses import dataclass

from app.config import settings


@dataclass
class SearchResult:
    url: str
    title: str
    content: str
    score: float


class WebSearchService:
    def __init__(self):
        self.api_key = settings.tavily_api_key

    def search(self, query: str, max_results: int = 10) -> list[SearchResult]:
        if not self.api_key:
            return self._mock_search(query, max_results)

        try:
            from tavily import TavilyClient
            client = TavilyClient(api_key=self.api_key)
            response = client.search(query, max_results=max_results)

            results = []
            for item in response.get("results", []):
                results.append(SearchResult(
                    url=item.get("url", ""),
                    title=item.get("title", ""),
                    content=item.get("content", ""),
                    score=item.get("score", 0.0)
                ))
            return results
        except Exception as e:
            print(f"Tavily search error: {e}")
            return self._mock_search(query, max_results)

    def _mock_search(self, query: str, max_results: int) -> list[SearchResult]:
        return [
            SearchResult(
                url=f"https://example.com/article_{i}",
                title=f"Mock result for '{query}' - Article {i}",
                content=f"This is mock content about {query}. It contains relevant information.",
                score=1.0 - (i * 0.1)
            )
            for i in range(min(max_results, 3))
        ]

    def scrape_url(self, url: str) -> Optional[str]:
        if not self.api_key:
            return self._mock_scrape(url)

        try:
            from tavily import TavilyClient
            client = TavilyClient(api_key=self.api_key)
            response = client.extract(urls=[url])
            if response and "results" in response and len(response["results"]) > 0:
                return response["results"][0].get("raw_content", "")
            return None
        except Exception as e:
            print(f"Tavily scrape error: {e}")
            return self._mock_scrape(url)

    def _mock_scrape(self, url: str) -> str:
        return f"Mock scraped content from {url}. This would contain the full article text."


web_search_service = WebSearchService()