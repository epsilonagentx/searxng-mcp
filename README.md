# SearXNG MCP Server

An MCP (Model Context Protocol) server that gives an LLM two search tools backed by a SearXNG instance.

Docker Compose starts three containers:

- `searxng`: the search engine. You can also open it in your browser.
- `valkey`: a small database where SearXNG keeps temporary data. Only SearXNG can reach it.
- `searxng-mcp`: the MCP server your client connects to.

Already running SearXNG? See [Using your own SearXNG instance](#using-your-own-searxng-instance).

## Tools

- `web_search(query, categories, max_results)`: Search the web and return a direct answer (when SearXNG has one) plus title, URL, and snippet per source. Duplicate URLs are removed. Output is plain text.
- `image_search(query, max_results)`: Search for images and return them as embeddable markdown `![title](url)` lines.

`max_results` can be 1 to 50.

The server also publishes a [Server Card](https://modelcontextprotocol.io/seps/2127-mcp-server-cards) at `/mcp/server-card`. It shows the name, version and links to this repository, but not the address of your server.

## Prerequisites

- Docker with Docker Compose v2.
- Internet access from the Docker host, so SearXNG can query search engines.

## Configuration

Run all commands in this README from the `searxng_mcp/` folder:

```bash
cd searxng_mcp
```

Your own settings live in three files that git ignores: `.env`, `searxng/settings.yml` and `searxng/limiter.toml`.

1. Copy each template to the file name that is actually used. You need all three files, with or without a reverse proxy:

   | Copy this template | To this file | What to set in it |
   |--------------------|--------------|-------------------|
   | `.env.example` | `.env` | Addresses, ports, secret and image versions. |
   | `searxng/settings.yml.example` | `searxng/settings.yml` | SearXNG settings. Works as it is; add API keys if you have any. |
   | `searxng/limiter.toml.example` | `searxng/limiter.toml` | Works as it is; only edit it if you have a [reverse proxy](#behind-a-reverse-proxy). |

   ```bash
   cp .env.example .env
   cp searxng/settings.yml.example searxng/settings.yml
   cp searxng/limiter.toml.example searxng/limiter.toml
   ```

   Then create the two data folders. You only do this once:

   ```bash
   mkdir -p searxng-cache valkey-data
   ```

   Do both before the first start. Docker also creates missing folders, but they then belong to root. SearXNG and Valkey run as your `UID` and `GID`, so they cannot write to them, and Valkey stops with `Permission denied`.

   If that happened, give the folders to your user. Replace `1000:1000` with your `UID` and `GID`:

   ```bash
   docker compose down
   sudo chown -R 1000:1000 searxng-cache valkey-data
   docker compose up -d
   ```

   If `searxng/settings.yml` or `searxng/limiter.toml` was missing, Docker created a folder with that name. Stop the containers, delete that folder with `sudo rmdir`, and copy the template again.

2. Edit `.env` and set the values for your network:

   ```dotenv
   # LAN IP and port of the SearXNG web page, for your browser or a reverse proxy.
   # Use 127.0.0.1 to open it only on this machine.
   SEARXNG_BIND=192.x.x.x
   SEARXNG_PORT=<port_number>

   # LAN IP and port of the MCP server
   MCP_BIND_IP=192.x.x.x
   MCP_PORT=<port_number>

   # User and group SearXNG and Valkey run as. Show yours with: id -u; id -g
   UID=1000
   GID=1000

   # Secret key for SearXNG. Generate one with: openssl rand -hex 32
   SEARXNG_SECRET=<your_secret>

   # Images to run. Change the version after the colon to update.
   SEARXNG_IMAGE=ghcr.io/searxng/searxng:2026.10.4-d48c4b555
   SEARXNG_MCP_IMAGE=ghcr.io/epsilonagentx/searxng-mcp:0.1.0
   VALKEY_IMAGE=valkey/valkey:8-alpine
   ```

   | Variable | Required | What it does |
   |----------|----------|--------------|
   | `SEARXNG_BIND` | Yes | The host IP SearXNG is published on. |
   | `SEARXNG_PORT` | Yes | The host port SearXNG is published on. Open `http://<SEARXNG_BIND>:<SEARXNG_PORT>` in a browser. |
   | `MCP_BIND_IP` | Yes | The host IP the MCP server is published on. Use the LAN IP of the Docker host, not `0.0.0.0`, because the MCP server has no login. |
   | `MCP_PORT` | Yes | The host port the MCP server is published on. Clients use `http://<MCP_BIND_IP>:<MCP_PORT>/mcp`. |
   | `UID`, `GID` | Yes | The user and group SearXNG and Valkey run as, so they do not run as root. They must own the `searxng-cache/` and `valkey-data/` folders. |
   | `SEARXNG_SECRET` | Yes | The secret key SearXNG uses. |
   | `SEARXNG_IMAGE` | Yes | The SearXNG image and version to run. |
   | `SEARXNG_MCP_IMAGE` | Yes | The MCP server image and version to run. |
   | `VALKEY_IMAGE` | Yes | The Valkey image and version to run. |
   | `SEARXNG_URL` | No | The search endpoint of another SearXNG instance. Leave it out to use the one in `compose.yaml`. |

   Compose stops with an error if a required value is missing. Both ports must be free on the host.

These files hold your addresses, secret and API keys, so never commit them. Commit only the `.example` templates.

### SearXNG settings

SearXNG reads `searxng/settings.yml`. The template turns on JSON output, which the MCP server needs and SearXNG turns off by default. You can add API keys for search engines there.

After changing `settings.yml` or `limiter.toml`, run:

```bash
docker compose up -d --force-recreate searxng
```

### Limiter

SearXNG's limiter blocks bots. It is on in the template and has two parts:

- `limiter: true` in `searxng/settings.yml` turns it on. If SearXNG is only reachable on your LAN, you can set it to `false`.
- `searxng/limiter.toml` says which addresses to trust.

With the limiter on, each address gets only 4 JSON searches per hour. The MCP server uses JSON, so `pass_ip` in `limiter.toml` exempts it. Its address, `172.30.0.10`, is fixed in `compose.yaml`. If Docker reports that the network `172.30.0.0/24` overlaps with another one, choose a different range in `compose.yaml` and change `ipv4_address` and `pass_ip` to match.

### Behind a reverse proxy

If a reverse proxy makes SearXNG reachable from the internet, keep the limiter on.

1. Add the LAN IP of the proxy to `searxng/limiter.toml`:

   ```toml
   trusted_proxies = [
     '127.0.0.0/8',
     '::1',
     '192.x.x.x',
   ]
   ```

2. Configure the proxy to forward requests to `http://<SEARXNG_BIND>:<SEARXNG_PORT>` and to send these headers:

   | Header | Value |
   |--------|-------|
   | `Host` | The host name the visitor used. |
   | `X-Real-IP` | The visitor's IP address. |
   | `X-Forwarded-For` | The visitor's IP address, added to the end of any existing value. |
   | `X-Forwarded-Proto` | `http` or `https`, as the visitor used. |

3. Apply the change:

   ```bash
   docker compose up -d --force-recreate searxng
   ```

Common pitfalls:

- **Wrong or missing proxy address:** SearXNG counts all visitors as one and limits them together. Once they reach the limit, everyone gets `429 Too Many Requests`.
- **Proxy on the same machine as Docker:** SearXNG may see the address of the Docker network, such as `172.30.0.1`, instead of the LAN IP. Add the address it sees to `trusted_proxies`.
- **Missing headers:** without `X-Forwarded-For` and `X-Real-IP`, SearXNG only sees the proxy, not the visitor.
- **Broken links or styles:** set `base_url` in `searxng/settings.yml` to the public URL.
- **No login:** the limiter only slows bots down. Anyone who can open the page can search and use up the quota of your API keys. If SearXNG is only for you, put a login in front of it.
- **MCP server:** do not publish it through the proxy, because it has no login.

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

3. Start only the MCP server. Compose still needs a value for every required variable, even those it does not use here:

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

## Error handling

If a call fails, the client gets a short reason. See [Error handling](docs/error-handling.md) for all messages, their causes, and what the server does and does not do.

## Files

All paths are inside `searxng_mcp/`.

| File | Purpose |
|------|---------|
| `compose.yaml` | Defines the `searxng`, `valkey` and `searxng-mcp` services. |
| `.env.example` | Template for `.env` (safe to commit). |
| `searxng/settings.yml.example` | Template for `searxng/settings.yml` (safe to commit). |
| `searxng/limiter.toml.example` | Template for `searxng/limiter.toml` (safe to commit). |
| `.env` | Your real values (do not commit). |
| `searxng/settings.yml`, `searxng/limiter.toml` | Your SearXNG settings and limiter files (do not commit). |
| `searxng-cache/`, `valkey-data/` | Data from SearXNG and Valkey (do not commit). |
| `mcp/server.py` | Starts the MCP server. |
| `mcp/server_card.py` | The Server Card, a public description of the server. |
| `mcp/tools.py` | The two search tools, `web_search` and `image_search`. |
| `mcp/searxng_client.py` | Sends searches to SearXNG and removes duplicate results. |
| `mcp/results.py` | The web and image results and how they are formatted. |
| `mcp/Dockerfile` | Builds the image (Python 3.15 slim, pinned FastMCP) and sets the transport, port and user. |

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
