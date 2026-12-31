# SearXNG MCP Server

An MCP (Model Context Protocol) server that gives an LLM two search tools backed by a SearXNG instance.

Docker Compose starts three containers:

- `searxng`: the search engine. It has no published ports, so only the MCP server can reach it.
- `valkey`: a small database where SearXNG keeps temporary data. Only SearXNG can reach it.
- `searxng-mcp`: the MCP server your client connects to. This is the only published port.

Already running SearXNG? See [Using your own SearXNG instance](#using-your-own-searxng-instance).

## Tools

- `web_search(query, categories, max_results)`: Search the web and return a direct answer (when SearXNG has one) plus title, URL, and snippet per source. Duplicate URLs are removed. Output is plain text.
- `image_search(query, max_results)`: Search for images and return them as embeddable markdown `![title](url)` lines.

## Prerequisites

- Docker with Docker Compose 2.23.1 or newer.
- Internet access from the Docker host, so SearXNG can query search engines.

## Configuration

Run all commands in this README from the `searxng_mcp/` folder:

```bash
cd searxng_mcp
```

All host-specific settings live in a `.env` file next to `compose.yaml`.

1. Copy the template:

   ```bash
   cp .env.example .env
   ```

2. Edit `.env` and set the values for your network:

   ```dotenv
   # Images to run. Change the version after the colon to update.
   SEARXNG_IMAGE=ghcr.io/searxng/searxng:2026.10.4-d48c4b555
   SEARXNG_MCP_IMAGE=ghcr.io/epsilonagentx/searxng-mcp:0.1.0-rc.1
   VALKEY_IMAGE=valkey/valkey:8-alpine

   # User and group SearXNG and Valkey run as. Show yours with: id -u; id -g
   UID=1000
   GID=1000

   # Host LAN IP address the MCP is published on. Use the specific private IP of the
   # Docker host, not 0.0.0.0, so the server is only reachable on that interface.
   MCP_BIND_IP=192.x.x.x

   # Host port the MCP is published on. MCP clients connect to this port.
   # Must be a free port on the MCP_BIND_IP interface (not used by another service).
   MCP_PORT=<port_number>

   # Secret key for SearXNG. Generate one with: openssl rand -hex 32
   SEARXNG_SECRET=<your_secret>
   ```

   | Variable | Required | What it does |
   |----------|----------|--------------|
   | `SEARXNG_IMAGE` | Yes | The SearXNG image and version to run. |
   | `SEARXNG_MCP_IMAGE` | Yes | The MCP server image and version to run. |
   | `VALKEY_IMAGE` | Yes | The Valkey image and version to run. |
   | `UID`, `GID` | Yes | The user and group SearXNG and Valkey run as, so they do not run as root. They must own the `valkey-data/` folder. |
   | `MCP_BIND_IP` | Yes | The host IP the container's port is published on. Set it to the Docker host's LAN IP. |
   | `MCP_PORT` | Yes | The host port the MCP listens on. Clients use `http://<MCP_BIND_IP>:<MCP_PORT>/mcp`. |
   | `SEARXNG_SECRET` | Yes | The secret key SearXNG uses. Compose stops with an error if it is missing. |
   | `SEARXNG_URL` | No | The search endpoint of another SearXNG instance. Leave it out to use the one in `compose.yaml`. |

3. Create the folder for Valkey's data:

   ```bash
   mkdir -p valkey-data
   ```

   If it is missing, Docker creates it as root and Valkey cannot write to it.

`.env` holds your addresses and secret, so keep it out of version control. Commit `.env.example` instead.

Always set `MCP_BIND_IP`. If it is missing, Docker publishes the MCP on every network interface of the host, and the MCP server has no login.

### SearXNG settings

The SearXNG settings are in the `configs` section at the end of `compose.yaml`. They enable JSON output, which the MCP needs and SearXNG turns off by default. Do not put API keys or secrets there, since the file is under version control. After changing them, run `docker compose up -d --force-recreate searxng`.

### Using your own SearXNG instance

1. Enable JSON output in that instance's `settings.yml`:

   ```yaml
   search:
     formats:
       - html
       - json
   ```

2. Set its search endpoint in `.env`. The URL must end in `/search`:

   ```dotenv
   SEARXNG_URL=http://192.x.x.x:<port_number>/search
   ```

3. Start only the MCP server. Compose still needs a value for `SEARXNG_SECRET`, but does not use it here:

   ```bash
   docker compose up -d --no-deps searxng-mcp
   ```

## Running with Docker Compose

Start all three containers. The first start downloads the images, so nothing is built on your machine:

```bash
docker compose up -d
```

The images support amd64 and arm64, and Docker downloads the right one for your machine.

Check that all three are running and follow the logs:

```bash
docker compose ps
docker compose logs -f
```

The MCP endpoint is:

```
http://<MCP_BIND_IP>:<MCP_PORT>/mcp
```

Point your MCP client at that URL using the **Streamable HTTP** transport.

To apply changes to `.env`, such as a new image version, re-run `docker compose up -d`.

To stop and remove the containers, run `docker compose down`. Valkey's data stays in `valkey-data/`.

## Testing with MCP Inspector

The [MCP Inspector](https://modelcontextprotocol.io/docs/2026-07-28/tools/inspector) is the official tool for testing MCP servers. It needs Node 22.19.0 or newer, and runs through `npx` with no installation.

Make sure the container is running first (see [Running with Docker Compose](#running-with-docker-compose)). Use the `MCP_BIND_IP` and `MCP_PORT` values from your `.env`.

### Web UI

```bash
npx @modelcontextprotocol/inspector
```

The command prints a local URL with a per-launch token and opens it in your browser. In the Inspector:

1. Set **Transport Type** to **Streamable HTTP**.
2. Set **URL** to `http://192.x.x.x:<port_number>/mcp`.
3. Click **Connect**, then open the **Tools** tab. You should see `web_search` and `image_search`.
4. Run each tool with a test query, such as `open source search engines` for `web_search` and `mountain lake` for `image_search`.

Keep the printed URL private, since it carries the Inspector's session token.

### Command line

The CLI runs one command and exits, which is useful for quick checks:

```bash
# List the tools
npx @modelcontextprotocol/inspector --cli http://192.x.x.x:<port_number>/mcp --transport http --method tools/list

# Call web_search
npx @modelcontextprotocol/inspector --cli http://192.x.x.x:<port_number>/mcp --transport http \
  --method tools/call --tool-name web_search --tool-arg query="open source search engines"
```

Replace `192.x.x.x` and `<port_number>` with your `MCP_BIND_IP` and `MCP_PORT` values.

## Files

All paths are inside `searxng_mcp/`.

| File | Purpose |
|------|---------|
| `compose.yaml` | Defines the `searxng`, `valkey` and `searxng-mcp` services and the SearXNG settings. |
| `.env.example` | Template for `.env` (safe to commit). |
| `.env` | Your real values (do not commit). |
| `valkey-data/` | Valkey's data. You create it during setup (do not commit). |
| `mcp/server.py` | Starts the MCP server. |
| `mcp/tools.py` | The two search tools, `web_search` and `image_search`. |
| `mcp/searxng_client.py` | Sends searches to SearXNG and removes duplicate results. |
| `mcp/results.py` | The web and image results and how they are formatted. |
| `mcp/Dockerfile` | Builds the image (Python 3.15 slim, pinned FastMCP). |

## Building the image yourself

You only need this if you change the code in `mcp/`.

1. Build the image. It is built for the architecture of the machine you run this on:

   ```bash
   docker build -t searxng-mcp:local ./mcp
   ```

2. Use it in `.env`:

   ```dotenv
   SEARXNG_MCP_IMAGE=searxng-mcp:local
   ```

3. Start it:

   ```bash
   docker compose up -d
   ```

After another code change, repeat steps 1 and 3.
