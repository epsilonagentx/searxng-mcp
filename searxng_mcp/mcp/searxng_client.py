"""Client for the SearXNG JSON API."""

import httpx
from fastmcp.exceptions import ToolError

from results import ImageResult
from results import WebResult


class SearxngError(ToolError):
    """A failed search. The message is shown to the client."""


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
    ) -> tuple[list[str], list[WebResult], list[str]]:
        """Searches the web.

        Args:
            query: The search query.
            categories: SearXNG category, such as 'general' or 'news'.

        Returns:
            The direct answers, which are often empty, the results without
            duplicate pages, and the search engines that failed.

        Raises:
            SearxngError: If SearXNG cannot be reached or returns an error.
        """
        data = await self._request(query, categories)
        results = [
            WebResult.from_json(item) for item in data.get("results") or []
        ]
        return (
            self._parse_answers(data),
            self._remove_duplicates(results),
            self._parse_failed_engines(data),
        )

    async def search_images(
        self, query: str
    ) -> tuple[list[ImageResult], list[str]]:
        """Searches for images.

        Args:
            query: The search query.

        Returns:
            The results that have a usable image address, and the search
            engines that failed.

        Raises:
            SearxngError: If SearXNG cannot be reached or returns an error.
        """
        data = await self._request(query, "images")
        images = [
            ImageResult.from_json(item) for item in data.get("results") or []
        ]
        return (
            [image for image in images if image.has_valid_source],
            self._parse_failed_engines(data),
        )

    async def _request(self, query: str, categories: str) -> dict:
        """Sends one search request and returns the JSON response."""
        params = {"q": query, "format": "json", "categories": categories}
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.get(self._url, params=params)
                response.raise_for_status()
                return response.json()
        # ValueError: the response is not JSON.
        except (httpx.HTTPError, httpx.InvalidURL, ValueError) as error:
            raise SearxngError(self._explain(error)) from error

    @staticmethod
    def _explain(error: Exception) -> str:
        """Returns the reason without the SearXNG address or the query."""
        if isinstance(error, httpx.TimeoutException):
            return "SearXNG took too long to answer."
        if isinstance(error, httpx.HTTPStatusError):
            status = error.response.status_code
            hints = {
                400: " Check that the query is not empty.",
                403: " Check that JSON output is enabled in settings.yml.",
                429: " Check the limiter settings in limiter.toml.",
            }
            return f"SearXNG returned HTTP {status}.{hints.get(status, '')}"
        if isinstance(error, ValueError):
            return (
                "SearXNG did not return JSON. Check that SEARXNG_URL ends in "
                "/search."
            )
        return (
            "SearXNG could not be reached. Check that it is running and that "
            "SEARXNG_URL is correct."
        )

    @staticmethod
    def _parse_answers(data: dict) -> list[str]:
        """Returns the direct answers, such as the average for 'avg 2 4 9'."""
        answers = []
        for item in data.get("answers") or []:
            text = item.get("answer") if isinstance(item, dict) else item
            if text and str(text).strip():
                answers.append(str(text).strip())
        return answers

    @staticmethod
    def _parse_failed_engines(data: dict) -> list[str]:
        """Returns the engines that failed, such as 'name (timeout)'."""
        return [
            f"{name} ({reason})"
            for name, reason in data.get("unresponsive_engines") or []
        ]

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
