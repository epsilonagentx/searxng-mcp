# Error handling

What clients see when a tool call fails, and what the MCP server does and does not do about it.

A failed call returns a normal MCP tool result with `isError: true` and a short reason as text, so the model can read it and react.

The HTTP status of a failed call is still 200, so check `isError` instead. This is the response when SearXNG cannot be reached:

```http
HTTP/1.1 200 OK
content-type: text/event-stream

event: message
data: {"jsonrpc":"2.0","id":2,"result":{"content":[{"text":"SearXNG could not be reached. Check that it is running and that SEARXNG_URL is correct.","type":"text"}],"isError":true}}
```

Only a wrong HTTP request, such as invalid JSON or a wrong path, gets a status like 400 or 404.

## Problems with SearXNG

| The client sees | Usual cause | What to do |
|-----------------|-------------|------------|
| `SearXNG could not be reached. Check that it is running and that SEARXNG_URL is correct.` | SearXNG is stopped, or `SEARXNG_URL` has a wrong address or port. | Run `docker compose ps` and check `SEARXNG_URL`. |
| `SearXNG took too long to answer.` | SearXNG stopped responding for 20 seconds. | Try again. If it keeps happening, check the SearXNG log. |
| `SearXNG returned HTTP 400. Check that the query is not empty.` | The query is empty. | Send a query. |
| `SearXNG returned HTTP 403. Check that JSON output is enabled in settings.yml.` | `json` is missing from `search.formats`. | See [SearXNG settings](../README.md#searxng-settings). |
| `SearXNG returned HTTP 429. Check the limiter settings in limiter.toml.` | The limiter does not exempt the MCP server. | See [Limiter](../README.md#limiter). |
| `SearXNG returned HTTP <status>.` | Any other error or redirect. For example, 308 can mean that `SEARXNG_URL` does not end in `/search`. | Check `SEARXNG_URL` and the SearXNG log. |
| `SearXNG did not return JSON. Check that SEARXNG_URL ends in /search.` | `SEARXNG_URL` points to a web page, such as the start page or a login page. | Correct `SEARXNG_URL`. |

## Problems with the call

These calls are rejected before anything is sent to SearXNG:

| The client sees | Cause |
|-----------------|-------|
| `1 validation error for call[web_search]`, followed by the parameter and the reason | `query` is missing, `max_results` is not a whole number from 1 to 50, or the tool has no such parameter. |
| `Unknown tool: '<name>'` | The server only has `web_search` and `image_search`. |

## Unexpected errors

For anything else, the client only sees `Error calling tool '<name>'`. This is usually a bug in the server. The full error is in the log of the MCP server:

```bash
docker compose logs searxng-mcp
```

## Not errors

These calls succeed, although the result may be a surprise:

- **Nothing found:** the client gets `No results found for: <query>` or `No images found for: <query>`.
- **Search engines failed:** SearXNG still answers normally when the search engines behind it fail. If nothing was found, a second line names them: `These search engines failed: <name> (<reason>), ...`. If there are results, failed engines are not mentioned.
- **A search engine refuses SearXNG:** SearXNG stops using that engine for a while, and the reason then starts with `Suspended:`. By default this takes 3 minutes for "access denied" or "too many requests" and 1 hour for a CAPTCHA, but up to 15 days for some CAPTCHA services. A few engines, such as DuckDuckGo, are not paused after a CAPTCHA and are tried again on the next search. Other engines are still searched. The times are set in `search.suspended_times` in the SearXNG settings.
- **Only a direct answer:** for some queries, such as `avg 2 4 9`, SearXNG answers directly. `web_search` returns that answer even if there are no web results.
- **Fewer results than `max_results`:** the server only reads the first page of SearXNG results.
- **Unknown category:** SearXNG ignores it without saying so, and searches `general` if no known category is left. The description of `categories` lists the common ones and warns about this.

## What the server does

- Checks the parameters before searching.
- Waits up to 20 seconds for SearXNG to respond.
- Tells the client why a search failed, and which search engines failed if nothing was found.
- Keeps the SearXNG address out of error messages.

## What the server does not do

- Retry a failed search. The client decides whether to try again.
- Switch to another SearXNG instance or search engine.
- Open the pages or images it finds, or check that their links work.

## What is logged

The log of the MCP server shows:

| Event | In the log |
|-------|------------|
| Startup | The server name, transport and address. |
| Every request | The IP address the request came from, and the HTTP status. A failed tool call also has status 200, because the error is inside the MCP result. |
| Failed search | `Error calling tool '<name>'`. The reason only goes to the client. |
| Rejected parameters | A warning with the tool name and the kind of mistake, without the values. |
| Unexpected error | The full error, to help find the bug. It can contain details of the call. |

Search queries are not logged, except possibly as part of an unexpected error. SearXNG keeps its own log, which this server does not control.
