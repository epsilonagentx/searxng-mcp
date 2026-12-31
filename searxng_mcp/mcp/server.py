"""Entry point that starts the SearXNG MCP server.

The transport, host and port come from the FASTMCP_ variables in the Dockerfile.
Without them, FastMCP uses stdio.
"""

from tools import mcp

if __name__ == "__main__":
    mcp.run()
