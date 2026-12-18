"""极简 MCP 客户端：调用 ok-yrzx 本机 ok-script MCP 服务。

用法:
  python tools/mcp_call.py list
  python tools/mcp_call.py call <tool> [json_args]
  python tools/mcp_call.py wait <run_id> [timeout_s]   # 轮询 get_run_status 直到终态
"""
import asyncio
import json
import sys
from pathlib import Path

import httpx2
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client

ROOT = Path(__file__).resolve().parents[1]
CONN_FILE = ROOT / "logs" / "mcp" / "connection.json"


def load_conn():
    return json.loads(CONN_FILE.read_text(encoding="utf-8"))


def _content_to_text(result):
    parts = []
    for item in getattr(result, "content", []) or []:
        text = getattr(item, "text", None)
        if text is not None:
            parts.append(text)
        else:
            parts.append(repr(item))
    structured = getattr(result, "structuredContent", None)
    if structured is not None:
        parts.append("structuredContent: " + json.dumps(structured, ensure_ascii=False))
    return "\n".join(parts)


async def _run(args):
    conn = load_conn()
    headers = {"Authorization": f"Bearer {conn['token']}"}
    async with httpx2.AsyncClient(headers=headers, timeout=httpx2.Timeout(120.0)) as hc:
        async with streamable_http_client(conn["url"], http_client=hc) as streams:
            read, write = streams[0], streams[1]
            async with ClientSession(read, write) as session:
                await session.initialize()
                cmd = args[0] if args else "list"
                if cmd == "list":
                    tools = await session.list_tools()
                    for t in tools.tools:
                        print(f"- {t.name}: {(t.description or '').splitlines()[0][:150]}")
                elif cmd == "call":
                    name = args[1]
                    arguments = json.loads(args[2]) if len(args) > 2 else {}
                    res = await session.call_tool(name, arguments)
                    print(_content_to_text(res))
                    if getattr(res, "isError", False):
                        sys.exit(2)
                elif cmd == "wait":
                    run_id = args[1]
                    timeout = float(args[2]) if len(args) > 2 else 180.0
                    waited = 0.0
                    while True:
                        res = await session.call_tool("get_run_status", {"run_id": run_id})
                        text = _content_to_text(res)
                        state = None
                        try:
                            data = json.loads(text)
                            state = data.get("state") or data.get("status")
                        except Exception:
                            pass
                        if state in ("succeeded", "failed", "cancelled") or (state is None and run_id in text and waited > 5):
                            print(text)
                            break
                        await asyncio.sleep(2)
                        waited += 2
                        if waited > timeout:
                            print("TIMEOUT waiting for run; last status:")
                            print(text)
                            sys.exit(3)
                else:
                    print(__doc__)
                    sys.exit(1)


if __name__ == "__main__":
    asyncio.run(_run(sys.argv[1:]))