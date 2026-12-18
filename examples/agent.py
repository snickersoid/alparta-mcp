"""List the ALPARTA MCP tools and call one, using the official MCP Python SDK.

pip install mcp
export ALPARTA_API_KEY=ak_live_XXXX   (a plan with MCP access: Pro and above)
"""
import asyncio
import os

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

URL = "https://mcp.alparta.com/mcp"


async def main():
    headers = {"Authorization": f"Bearer {os.environ['ALPARTA_API_KEY']}"}
    async with streamablehttp_client(URL, headers=headers) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("tools:", [t.name for t in tools.tools])
            result = await session.call_tool("search_parts", {"query": "0986452044"})
            print(result.content[0].text)


asyncio.run(main())
