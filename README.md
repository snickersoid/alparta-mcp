<p align="center"><img src="docs/assets/logo.png" width="96" alt="ALPARTA"></p>

# ALPARTA MCP

[![License](https://img.shields.io/badge/license-Apache%202.0-blue)](LICENSE)
[![MCP](https://img.shields.io/badge/MCP-Streamable%20HTTP-19a7ff)](https://mcp.alparta.com/docs)
[![Python](https://img.shields.io/badge/python-%E2%89%A53.10-3776ab)](pyproject.toml)
[![Glama](https://glama.ai/mcp/servers/snickersoid/alparta-mcp/badges/score.svg)](https://glama.ai/mcp/servers/snickersoid/alparta-mcp)
[![REST API](https://img.shields.io/badge/REST%20API-alparta--api-6ba539)](https://github.com/snickersoid/alparta-api)
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-snickersoid-alparta-mcp-1d49d2e8/badge.svg)](https://www.tensorblock.co/mcp/servers/github-snickersoid-alparta-mcp-1d49d2e8)
[![ALPARTA Auto Parts Data — listed on Serverdex](https://serverdex.io/brand/badge.svg)](https://serverdex.io/server/io-github-snickersoid-alparta-mcp?utm_source=badge)


MCP server for [ALPARTA](https://alparta.com) auto-parts data, for AI agents (Claude, Cursor, VS Code, ChatGPT API and others): search parts by number, OEM and aftermarket crosses, part-to-vehicle fitment, vehicle search, brands, VIN decoding. All data comes from ALPARTA.

![ALPARTA demo](docs/assets/demo.gif)

A real session: Claude Code CLI calling the ALPARTA MCP tools (output trimmed, key masked):

![Claude Code calling search_parts and get_crosses](docs/assets/mcp-session.png)

## Quickstart (one minute)

1. Get a key: https://app.alparta.com/cabinet (MCP is included from the Pro plan).
2. Add the server to your client, for example Claude Code:

```
claude mcp add --transport http alparta https://mcp.alparta.com/mcp --header "Authorization: Bearer ak_live_XXXX"
```

3. Ask: "Find analogs for 04465-02220 and group them by brand."

Cursor, VS Code, Claude Desktop and others: see [Connect](#connect-replace-ak_live_xxxx-with-your-key) and [examples/](examples/).
Fitment included: which vehicles a part fits, vehicle search and parts for a vehicle (4 extra tools, 13 in total).

[alparta.com](https://alparta.com) | [REST API](https://github.com/snickersoid/alparta-api) | [API docs](https://api.alparta.com/docs) | [MCP docs](https://mcp.alparta.com/docs)

- Endpoint: `https://mcp.alparta.com/mcp` (Streamable HTTP), auth `Authorization: Bearer $API_KEY`
- Keys and plans: https://app.alparta.com/cabinet (the key is shared with the REST API `https://api.alparta.com/v1`, quota is shared)
- MCP is available on the Pro plan and above (Free/Start get 403). One tool call = 1 quota unit. `decode_vin` is always paid (charged to the balance).

## Tools
| Tool | What it does |
|---|---|
| search_parts | search by article number or keywords |
| get_part | part details (brand, number) |
| get_crosses | OEM and aftermarket crosses |
| get_applicability | vehicles a part fits, with confidence |
| search_vehicles | find vehicles by make, model, year, engine |
| get_vehicle | one vehicle by ALPARTA id |
| get_vehicle_parts | parts that fit a vehicle |
| list_brands | brands |
| list_vehicles | vehicle catalog |
| decode_vin | VIN decoding, PAID |
| list_models | models of a make |
| get_catalogs | data coverage |
| get_usage | plan, remaining quota, balance |

Resource `alparta://about`, prompts `find_analogs`, `check_part_info`.
Errors: 401 no key, 402 no balance, 403 MCP needs Pro or above, 429 rate limit; all returned as readable text.

## Connect (replace ak_live_XXXX with your key)

### Claude Code
```
claude mcp add --transport http alparta https://mcp.alparta.com/mcp --header "Authorization: Bearer $API_KEY"
```

### Cursor  (~/.cursor/mcp.json or .cursor/mcp.json)
```json
{ "mcpServers": { "alparta": { "url": "https://mcp.alparta.com/mcp", "headers": { "Authorization": "Bearer $API_KEY" } } } }
```

### VS Code  (.vscode/mcp.json)
```json
{ "servers": { "alparta": { "type": "http", "url": "https://mcp.alparta.com/mcp", "headers": { "Authorization": "Bearer $API_KEY" } } } }
```

### Claude Desktop  (claude_desktop_config.json, via a local stdio bridge)
```json
{ "mcpServers": { "alparta": { "command": "uvx",
  "args": ["--from", "https://mcp.alparta.com/dist/alparta_mcp-0.1.0-py3-none-any.whl", "alparta-mcp"],
  "env": { "ALPARTA_API_KEY": "ak_live_XXXX" } } } }
```
The same works in any stdio client (Cursor, Cline, Windsurf, Zed). Without Python: `"command": "npx", "args": ["-y","mcp-remote","https://mcp.alparta.com/mcp","--header","Authorization:${AUTH}"], "env": {"AUTH": "Bearer $API_KEY"}`.

### ChatGPT / OpenAI
Custom connectors in the ChatGPT UI cannot send an arbitrary Bearer header. Use the OpenAI Responses API:
```python
client.responses.create(model="gpt-5", input="find analogs for 04465-02220",
  tools=[{"type":"mcp","server_label":"alparta","server_url":"https://mcp.alparta.com/mcp",
          "authorization":"ak_live_XXXX","require_approval":"never"}])
```
(OAuth for the ChatGPT UI is planned.)

### Local stdio
```
ALPARTA_API_KEY=ak_live_XXXX uvx --from https://mcp.alparta.com/dist/alparta_mcp-0.1.0-py3-none-any.whl alparta-mcp
# or: pip install https://mcp.alparta.com/dist/alparta_mcp-0.1.0-py3-none-any.whl && alparta-mcp --stdio
```
(PyPI/npm packages will be published separately; until then install from the link above.)

## How it works
The MCP server does not touch any database: every tool call is a request to the REST API with your key (shared metering, limits and plans).
Code: `alparta_mcp/` (`core.py` - REST calls and endpoint table, `server.py` - tools and HTTP/stdio).
Self-hosting: run `alparta-mcp` behind a reverse proxy. Smoke test: `python tests/smoke.py <url> <key>`.

## License

Apache License 2.0 - see [LICENSE](LICENSE).
