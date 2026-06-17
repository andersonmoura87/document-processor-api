from dataclasses import dataclass

import httpx
from bs4 import BeautifulSoup


@dataclass
class ScrapedDocument:
    title: str
    content: str
    source_path: str  # the original URL


class ScraperService:
    """
    Fetches a web page and extracts its title and main text content.
    Uses httpx for async-compatible HTTP and BeautifulSoup4 for parsing.
    """

    TIMEOUT_SECONDS = 15
    USER_AGENT = "DocumentProcessorBot/1.0 (+https://github.com/seu-usuario/document-processor-api)"

    def _extract_title(self, soup: BeautifulSoup, url: str) -> str:
        og_title = soup.find("meta", property="og:title")
        if og_title and og_title.get("content"):
            return og_title["content"].strip()
        if soup.title and soup.title.string:
            return soup.title.string.strip()
        return url  # last resort: use the URL itself

    def _extract_content(self, soup: BeautifulSoup) -> str:
        # Remove noise elements
        for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript"]):
            tag.decompose()

        # Prefer <article> or <main> if available
        main = soup.find("article") or soup.find("main") or soup.find("body")
        if main is None:
            return ""

        lines = [line.strip() for line in main.get_text(separator="\n").splitlines()]
        paragraphs = [line for line in lines if len(line) > 40]  # ignore very short lines/noise
        return "\n\n".join(paragraphs)

    async def scrape(self, url: str) -> ScrapedDocument:
        """
        Fetches the given URL and returns structured document data.
        Raises ValueError on HTTP errors or empty content.
        """
        async with httpx.AsyncClient(
            follow_redirects=True,
            timeout=self.TIMEOUT_SECONDS,
            headers={"User-Agent": self.USER_AGENT},
        ) as client:
            try:
                response = await client.get(url)
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                raise ValueError(
                    f"URL returned HTTP {exc.response.status_code}: {url}"
                ) from exc
            except httpx.RequestError as exc:
                raise ValueError(f"Could not reach URL: {url}. Error: {exc}") from exc

        soup = BeautifulSoup(response.text, "html.parser")
        title = self._extract_title(soup, url)
        content = self._extract_content(soup)

        if not content:
            raise ValueError(f"No meaningful text content could be extracted from: {url}")

        return ScrapedDocument(title=title, content=content, source_path=url)


scraper_service = ScraperService()
