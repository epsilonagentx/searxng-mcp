"""The MCP server object and the search tools it offers to clients.

The docstring of each tool is sent to the client as the tool's description.
"""

import os
from typing import Annotated

from fastmcp import FastMCP
from pydantic import Field

from searxng_client import SearxngClient

mcp = FastMCP(
    "searxng-mcp",
    instructions=(
        "Searches the web through SearXNG. Use web_search for facts, news and "
        "current information. Use image_search when the user wants to see "
        "pictures."
    ),
    # Set when the image is built.
    version=os.environ.get("MCP_SERVER_VERSION", "dev"),
    website_url="https://github.com/epsilonagentx/searxng-mcp",
    # Keeps internal details, such as the SearXNG address, away from clients.
    mask_error_details=True,
)

ResultCount = Annotated[int, Field(ge=1, le=50)]

# SearXNG search endpoint, set through the environment.
searxng = SearxngClient(os.environ.get("SEARXNG_URL", ""))


def _nothing_found(kind: str, query: str, failed_engines: list[str]) -> str:
    """Returns the text for an empty search, with any engines that failed."""
    text = f"No {kind} found for: {query}"
    if failed_engines:
        text += f"\nThese search engines failed: {', '.join(failed_engines)}"
    return text


@mcp.tool(annotations={"readOnlyHint": True})
async def web_search(
    query: str, categories: str = "general", max_results: ResultCount = 8
) -> str:
    """Search the web and return a direct answer (when available) plus title, URL, and snippet per source.

    Args:
        query: The search query string.
        categories: One or more SearXNG categories, separated by commas:
            'general', 'news', 'science', 'it', 'videos', 'music', 'files',
            'map' or 'social media'. Unknown categories are ignored. If no
            known one is left, 'general' is searched. Defaults to 'general'.
        max_results: Maximum number of results to return. Defaults to 8.
    """
    answers, results, failed_engines = await searxng.search_web(
        query, categories
    )
    blocks = [result.to_text() for result in results[:max_results]]
    if answers:
        blocks.insert(
            0, "ANSWER (from SearXNG direct answers):\n" + "\n".join(answers)
        )
    if not blocks:
        return _nothing_found("results", query, failed_engines)
    return "\n\n".join(blocks)


@mcp.tool(annotations={"readOnlyHint": True})
async def image_search(query: str, max_results: ResultCount = 5) -> str:
    """Find pictures/photos on the web and return them as embeddable markdown images.

    Use this when the user asks to see, show, or display images, pictures, or photos.
    Returns lines like ![title](https://image-url) — include them directly in the reply
    so they render inline.

    Args:
        query: What the images should show.
        max_results: Maximum number of images to return. Defaults to 5.
    """
    images, failed_engines = await searxng.search_images(query)
    if not images:
        return _nothing_found("images", query, failed_engines)

    return "\n\n".join(image.to_markdown() for image in images[:max_results])
