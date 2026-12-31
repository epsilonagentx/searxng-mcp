"""The Server Card: a public description that clients can read before connecting.

Specification: https://github.com/modelcontextprotocol/ext-server-card
"""

import hashlib
import json

from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import Response

_SCHEMA = (
    "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json"
)

# The specification requires these, so that web pages can read the card.
_CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET",
    "Access-Control-Allow-Headers": "Content-Type, If-None-Match",
    "Access-Control-Expose-Headers": "ETag",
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
    body = json.dumps(card, separators=(",", ":")).encode()
    etag = f'"{hashlib.sha256(body).hexdigest()[:16]}"'
    # Clients may keep the card for an hour, then ask if it has changed.
    headers = {
        **_CORS_HEADERS,
        "Cache-Control": "public, max-age=3600",
        "ETag": etag,
    }

    @mcp.custom_route("/mcp/server-card", methods=["GET", "OPTIONS"])
    async def server_card(request: Request) -> Response:
        if request.method == "OPTIONS":  # A browser asks for permission first.
            return Response(status_code=204, headers=_CORS_HEADERS)
        if _matches(request.headers.get("If-None-Match", ""), etag):
            return Response(status_code=304, headers=headers)
        return Response(
            body, headers=headers, media_type="application/mcp-server-card+json"
        )


def _matches(if_none_match: str, etag: str) -> bool:
    """Returns whether an If-None-Match header contains the ETag."""
    sent = [tag.strip() for tag in if_none_match.split(",")]
    return "*" in sent or etag in [tag.removeprefix("W/") for tag in sent]
