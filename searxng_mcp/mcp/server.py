"""Entry point that starts the SearXNG MCP server.

The transport, host and port come from the FASTMCP_ variables in the Dockerfile.
Without them, FastMCP uses stdio.
"""

from server_card import add_server_card
from tools import mcp

add_server_card(mcp)

if __name__ == "__main__":
    mcp.run()
