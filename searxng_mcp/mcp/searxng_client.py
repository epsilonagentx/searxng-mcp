"""Client for the SearXNG JSON API."""

import httpx

from results import ImageResult
from results import WebResult


class SearxngClient:
    """Sends searches to one SearXNG instance and returns parsed results."""

    def __init__(self, url: str, timeout: float = 20):
        """Initializes the client.

        Args:
            url: The SearXNG search endpoint, ending in /search.
            timeout: Seconds to wait for SearXNG.
        """
        self._url = url
        self._timeout = timeout

    async def search_web(
        self, query: str, categories: str
    ) -> tuple[list[str], list[WebResult]]:
        """Searches the web.

        Args:
            query: The search query.
            categories: SearXNG category, such as 'general' or 'news'.

        Returns:
            The direct answers, which are often empty, and the results without
            duplicate pages.

        Raises:
            httpx.HTTPError: If SearXNG cannot be reached or returns an error.
        """
        data = await self._request(query, categories)
        results = [
            WebResult.from_json(item) for item in data.get("results") or []
        ]
        return self._parse_answers(data), self._remove_duplicates(results)

    async def search_images(self, query: str) -> list[ImageResult]:
        """Searches for images.

        Args:
            query: The search query.

        Returns:
            The results that have a usable image address.

        Raises:
            httpx.HTTPError: If SearXNG cannot be reached or returns an error.
        """
        data = await self._request(query, "images")
        images = [
            ImageResult.from_json(item) for item in data.get("results") or []
        ]
        return [image for image in images if image.has_valid_source]

    async def _request(self, query: str, categories: str) -> dict:
        """Sends one search request and returns the JSON response."""
        params = {"q": query, "format": "json", "categories": categories}
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.get(self._url, params=params)
            response.raise_for_status()
            return response.json()

    @staticmethod
    def _parse_answers(data: dict) -> list[str]:
        """Returns the direct answers (calculator, dictionary and similar)."""
        answers = []
        for item in data.get("answers") or []:
            text = item.get("answer") if isinstance(item, dict) else item
            if text and str(text).strip():
                answers.append(str(text).strip())
        return answers

    @staticmethod
    def _remove_duplicates(results: list[WebResult]) -> list[WebResult]:
        """Keeps the first (highest-scored) copy of each page.

        Several engines often return the same page. Results without a URL are
        always kept.
        """
        seen = set()
        unique = []
        for result in results:
            key = result.page_key
            if key and key in seen:
                continue
            seen.add(key)
            unique.append(result)
        return unique
