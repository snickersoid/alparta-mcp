"""Smoke test with a real MCP SDK client: python tests/smoke.py <url> <key> [vin]"""
import asyncio, sys
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
async def main(url, key, vin):
    async with streamablehttp_client(url, headers={'Authorization': 'Bearer ' + key}) as (r, w, _):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = (await s.list_tools()).tools
            print('TOOLS', [t.name for t in tools])
            for name, args in [('get_usage', {}), ('search_parts', {'query': '04465-02220'}), ('decode_vin', {'vin': vin})]:
                res = await s.call_tool(name, args)
                print(name, 'isError=%s' % res.isError, (res.content[0].text if res.content else '')[:200])
asyncio.run(main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'JTDKB20U793012345'))
