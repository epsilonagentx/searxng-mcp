FROM python:3.15-slim

WORKDIR /app

# Install dependencies (fastmcp pinned to the version tested with this server)
RUN pip install --no-cache-dir "fastmcp==4.1.0" "httpx>=0.27"

# Run as a user without special rights
RUN useradd --system --no-create-home app

# Copy server code
COPY *.py ./

# Read by FastMCP. compose.yaml publishes this port, so change both together.
ENV FASTMCP_TRANSPORT=http \
    FASTMCP_HOST=0.0.0.0 \
    FASTMCP_PORT=8000

# The version clients see. The release build sets it from the git tag.
ARG VERSION=dev
ENV MCP_SERVER_VERSION=${VERSION}

EXPOSE ${FASTMCP_PORT}

USER app

# Run the server
CMD ["python", "server.py"]
