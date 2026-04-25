import httpx
from bs4 import BeautifulSoup
from typing import Optional
import asyncio


class WebScraper:
    def __init__(self, timeout: int = 30):
        self.timeout = timeout

    async def scrape(self, url: str) -> Optional[str]:
        try:
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.get(url, headers={
                    "User-Agent": "Mozilla/5.0 (compatible; RAGBot/1.0)"
                })
                response.raise_for_status()
                return self._extract_content(response.text)
        except Exception as e:
            print(f"Scraping error for {url}: {e}")
            return None

    def _extract_content(self, html: str) -> str:
        soup = BeautifulSoup(html, "lxml")

        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        main_content = (
            soup.find("article") or
            soup.find("main") or
            soup.find("div", class_="content") or
            soup.find("div", id="content")
        )

        if main_content:
            text = main_content.get_text(separator="\n", strip=True)
        else:
            text = soup.get_text(separator="\n", strip=True)

        lines = [line.strip() for line in text.split("\n") if line.strip()]
        return "\n".join(lines)

    def chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
        words = text.split()
        chunks = []
        start = 0

        while start < len(words):
            end = start + chunk_size
            chunk = " ".join(words[start:end])
            chunks.append(chunk)
            start = end - overlap

        return chunks


web_scraper = WebScraper()