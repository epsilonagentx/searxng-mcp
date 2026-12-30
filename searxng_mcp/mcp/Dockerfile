FROM python:3.15-slim

WORKDIR /app

# Install dependencies (fastmcp pinned to the version tested with this server)
RUN pip install --no-cache-dir "fastmcp==4.1.0" "httpx>=0.27"

# Copy server code
COPY server.py .

# Expose the port
EXPOSE 8000

# Run the server
CMD ["python", "server.py"]
