"""Entry point that starts the SearXNG MCP server."""

from tools import mcp

if __name__ == "__main__":
    # Run on all interfaces at port 8000
    mcp.run(transport="http", host="0.0.0.0", port=8000)
