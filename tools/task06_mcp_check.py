"""Task 6: talk to faces/fleet_mcp.py over the real MCP protocol (stdio), as the desktop app will.

Run with a Python that has the MCP SDK (on Scott's PC: C:\\Python314\\python.exe):
    python tools/task06_mcp_check.py <fleet url> [identify <node>]
Lists the tools with their descriptions, calls fleet_status, node_events, transmitter and pi_health, and identify
only when asked on the command line. Prints everything it gets back.
"""
import asyncio
import sys
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

ROOT = Path(__file__).resolve().parent.parent


async def main(url: str, ident: str | None):
    params = StdioServerParameters(command=sys.executable, args=[str(ROOT / "faces" / "fleet_mcp.py"), "--url", url])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            init = await s.initialize()
            print("server:", init.server_info.name, "| instructions:", (init.instructions or "")[:120], "...")
            tools = (await s.list_tools()).tools
            for t in tools:
                print(f"\n## tool {t.name}{list((getattr(t, "input_schema", None) or getattr(t, "inputSchema", None) or {}).get('properties', {}))}\n{t.description}")
            calls = [("fleet_status", {}), ("node_events", {"node": "LF", "n": 6}), ("transmitter", {}),
                     ("pi_health", {})]
            if ident:
                calls.append(("identify", {"node": ident}))
            for name, args in calls:
                res = await s.call_tool(name, args)
                text = "\n".join(c.text for c in res.content if getattr(c, "type", "") == "text")
                print(f"\n=== {name} {args}\n{text}")


if __name__ == "__main__":
    a = sys.argv[1:]
    asyncio.run(main(a[0], a[2] if len(a) >= 3 and a[1] == "identify" else None))
