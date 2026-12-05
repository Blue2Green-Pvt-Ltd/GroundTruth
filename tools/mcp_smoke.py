"""Connect to the GroundTruth MCP server over stdio like Amber would, list tools, call a few."""
import asyncio, json, os, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


async def main():
    params = StdioServerParameters(command=sys.executable, args=["-m", "groundtruth.mcp_server"], cwd=ROOT,
                                   env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            names = [t.name for t in (await s.list_tools()).tools]
            print("tools:", names)
            for name, args in [("room_brief", {"room": "P-301"}), ("missions", {}),
                               ("ask", {"question": "Can we commission the L3 chilled water loop tomorrow? If not, what's blocking it?"})]:
                res = await s.call_tool(name, args)
                data = res.structuredContent or json.loads(res.content[0].text)
                data = data.get("result", data)
                print(f"\n{name}: {data['answer'][:300]}\n  confidence {data['confidence']}, needs_human {data['needs_human']}, "
                      f"receipts {len(data['receipts'])}, first: {data['receipts'][0] if data['receipts'] else None}")

asyncio.run(main())
