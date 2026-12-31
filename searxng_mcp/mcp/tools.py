"""The MCP server object and the search tools it offers to clients.

The docstring of each tool is sent to the client as the tool's description.
"""

import os

from fastmcp import FastMCP

from searxng_client import SearxngClient

mcp = FastMCP("searxng")

# SearXNG search endpoint, set through the environment.
searxng = SearxngClient(os.environ.get("SEARXNG_URL", ""))


@mcp.tool
async def web_search(
    query: str, categories: str = "general", max_results: int = 8
) -> str:
    """Search the web and return a direct answer (when available) plus title, URL, and snippet per source.

    Args:
        query: The search query string.
        categories: SearXNG category, e.g. 'general', 'news', 'science'. Defaults to 'general'.
        max_results: Maximum number of results to return. Defaults to 8.
    """
    answers, results = await searxng.search_web(query, categories)
    results = results[:max_results]
    if not results:
        return f"No results found for: {query}"

    blocks = [result.to_text() for result in results]
    if answers:
        blocks.insert(
            0, "ANSWER (from SearXNG direct answers):\n" + "\n".join(answers)
        )
    return "\n\n".join(blocks)


@mcp.tool
async def image_search(query: str, max_results: int = 5) -> str:
    """Find pictures/photos on the web and return them as embeddable markdown images.

    Use this when the user asks to see, show, or display images, pictures, or photos.
    Returns lines like ![title](https://image-url) — include them directly in the reply
    so they render inline.
    """
    images = await searxng.search_images(query)
    if not images:
        return f"No images found for: {query}"

    # Return at least one image, even if max_results is 0.
    images = images[: max(max_results, 1)]
    return "\n\n".join(image.to_markdown() for image in images)
