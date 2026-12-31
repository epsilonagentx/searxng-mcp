"""The Server Card: a public description that clients can read before connecting.

Specification: https://github.com/modelcontextprotocol/ext-server-card
"""

from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import JSONResponse

_SCHEMA = (
    "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json"
)

# Web pages may read the card, and clients may keep it for an hour.
_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET",
    "Access-Control-Allow-Headers": "Content-Type",
    "Cache-Control": "public, max-age=3600",
}


def add_server_card(mcp: FastMCP) -> None:
    """Serves the Server Card of `mcp` at /mcp/server-card."""
    # The optional "remotes" field is left out on purpose: the card is public,
    # and the address of the server may not be.
    card = {
        "$schema": _SCHEMA,
        "name": f"io.github.epsilonagentx/{mcp.name}",
        "version": mcp.version,
        "title": "SearXNG MCP",
        "description": "Web and image search through SearXNG.",
        "websiteUrl": mcp.website_url,
        "repository": {"url": mcp.website_url, "source": "github"},
    }

    @mcp.custom_route("/mcp/server-card", methods=["GET"])
    async def server_card(request: Request) -> JSONResponse:
        return JSONResponse(
            card,
            headers=_HEADERS,
            media_type="application/mcp-server-card+json",
        )
