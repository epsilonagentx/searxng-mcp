import os
import re

import httpx
from fastmcp import FastMCP

# SearXNG search endpoint, set through the environment.
SEARXNG_URL = os.environ.get("SEARXNG_URL", "")

mcp = FastMCP("searxng")


async def _searxng_request(params: dict) -> dict:
    """Makes a GET request to the SearXNG instance and returns the JSON response."""
    async with httpx.AsyncClient(timeout=20) as client:
        # SearXNG uses query parameters for the search request
        resp = await client.get(SEARXNG_URL, params=params)
        resp.raise_for_status()
        return resp.json()


def _normalize_url(url: str) -> str:
    """Key used to spot the same page returned by several engines."""
    url = url.strip().lower().split("#", 1)[0].rstrip("/")
    return re.sub(r"^https?://(www\.)?", "", url)


def _dedupe(results: list[dict]) -> list[dict]:
    """Keep the first (highest-scored) copy of each URL."""
    seen = set()
    unique = []
    for r in results:
        key = _normalize_url(r.get("url") or "")
        if key and key in seen:
            continue
        seen.add(key)
        unique.append(r)
    return unique


@mcp.tool
async def web_search(query: str, categories: str = "general", max_results: int = 8) -> str:
    """Search the web and return a direct answer (when available) plus title, URL, and snippet per source.

    Args:
        query: The search query string.
        categories: SearXNG category, e.g. 'general', 'news', 'science'. Defaults to 'general'.
        max_results: Maximum number of results to return. Defaults to 8.
    """
    data = await _searxng_request({"q": query, "format": "json", "categories": categories})

    # Several engines often return the same page, so dedupe before trimming to max_results.
    results = _dedupe(data.get("results") or [])[:max_results]
    if not results:
        return f"No results found for: {query}"

    # SearXNG's direct answers (calculator, dictionary, instant-answer engines) are only
    # present for some queries, so the ANSWER block is often absent.
    direct = []
    for a in data.get("answers") or []:
        text = a.get("answer") if isinstance(a, dict) else a
        if text and str(text).strip():
            direct.append(str(text).strip())

    blocks = []
    if direct:
        blocks.append("ANSWER (from SearXNG direct answers):\n" + "\n".join(direct))
    for r in results:
        parts = [
            (r.get("title") or "").strip(),
            (r.get("url") or "").strip(),
            (r.get("content") or "").strip(),
        ]
        blocks.append("\n".join(p for p in parts if p))
    return "\n\n".join(blocks)


@mcp.tool
async def image_search(query: str, max_results: int = 5) -> str:
    """Find pictures/photos on the web and return them as embeddable markdown images.

    Use this when the user asks to see, show, or display images, pictures, or photos.
    Returns lines like ![title](https://image-url) — include them directly in the reply
    so they render inline.
    """
    data = await _searxng_request({"q": query, "format": "json", "categories": "images"})

    blocks = []
    for r in data.get("results") or []:
        # For image results, `img_src` is the picture itself; `url` is the page it sits on.
        src = (r.get("img_src") or "").strip()
        title = (r.get("title") or "image").strip()
        if not src.startswith("http"):
            continue
        title = title.replace("[", "").replace("]", "").replace("\n", " ")
        blocks.append(f"![{title}]({src})")
        if len(blocks) >= max_results:
            break

    return "\n\n".join(blocks) if blocks else f"No images found for: {query}"


if __name__ == "__main__":
    # Run on all interfaces at port 8000
    mcp.run(transport="http", host="0.0.0.0", port=8000)
