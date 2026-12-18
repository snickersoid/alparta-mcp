# ALPARTA MCP

MCP server for [ALPARTA](https://alparta.ru) auto-parts data, for AI agents (Claude, Cursor, VS Code, ChatGPT API and others). All data comes from ALPARTA.

- Endpoint: `https://mcp.alparta.ru/mcp` (Streamable HTTP), auth `Authorization: Bearer $API_KEY`
- Keys and plans: https://alparta.ru/api/ (the key is shared with the REST API `https://api.alparta.ru/v1`, quota is shared)
- MCP is available on the Pro plan and above (Free/Start get 403). One tool call = 1 quota unit. `decode_vin` is always paid (charged to the balance).

## Tools
| Tool | What it does |
|---|---|
| search_parts | search by article number or keywords |
| get_part | part details (brand, number) |
| get_crosses | OEM and aftermarket crosses |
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
claude mcp add --transport http alparta https://mcp.alparta.ru/mcp --header "Authorization: Bearer $API_KEY"
```

### Cursor  (~/.cursor/mcp.json or .cursor/mcp.json)
```json
{ "mcpServers": { "alparta": { "url": "https://mcp.alparta.ru/mcp", "headers": { "Authorization": "Bearer $API_KEY" } } } }
```

### VS Code  (.vscode/mcp.json)
```json
{ "servers": { "alparta": { "type": "http", "url": "https://mcp.alparta.ru/mcp", "headers": { "Authorization": "Bearer $API_KEY" } } } }
```

### Claude Desktop  (claude_desktop_config.json, via a local stdio bridge)
```json
{ "mcpServers": { "alparta": { "command": "uvx",
  "args": ["--from", "https://mcp.alparta.ru/dist/alparta_mcp-0.1.0-py3-none-any.whl", "alparta-mcp"],
  "env": { "ALPARTA_API_KEY": "ak_live_XXXX" } } } }
```
The same works in any stdio client (Cursor, Cline, Windsurf, Zed). Without Python: `"command": "npx", "args": ["-y","mcp-remote","https://mcp.alparta.ru/mcp","--header","Authorization:${AUTH}"], "env": {"AUTH": "Bearer $API_KEY"}`.

### ChatGPT / OpenAI
Custom connectors in the ChatGPT UI cannot send an arbitrary Bearer header. Use the OpenAI Responses API:
```python
client.responses.create(model="gpt-5", input="find analogs for 04465-02220",
  tools=[{"type":"mcp","server_label":"alparta","server_url":"https://mcp.alparta.ru/mcp",
          "authorization":"ak_live_XXXX","require_approval":"never"}])
```
(OAuth for the ChatGPT UI is planned.)

### Local stdio
```
ALPARTA_API_KEY=ak_live_XXXX uvx --from https://mcp.alparta.ru/dist/alparta_mcp-0.1.0-py3-none-any.whl alparta-mcp
# or: pip install https://mcp.alparta.ru/dist/alparta_mcp-0.1.0-py3-none-any.whl && alparta-mcp --stdio
```
(PyPI/npm packages will be published separately; until then install from the link above.)

## How it works
The MCP server does not touch any database: every tool call is a request to the REST API with your key (shared metering, limits and plans).
Code: `alparta_mcp/` (`core.py` - REST calls and endpoint table, `server.py` - tools and HTTP/stdio).
Self-hosting: run `alparta-mcp` behind a reverse proxy. Smoke test: `python tests/smoke.py <url> <key>`.

## License
All rights reserved, see [LICENSE](LICENSE).
