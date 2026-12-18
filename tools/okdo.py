r"""ok-script MCP 快捷开发助手（单次 MCP 会话内完成：执行 → 轮询 → 打印日志 → 截图路径）。

用法:
  python tools/okdo.py code "self.click(100, 100)\nself.sleep(1)"   # run_code 探针
  python tools/okdo.py task F:\ok-yrzx\tasks\xxx.py                 # run_task 任务文件
  python tools/okdo.py shot                                         # 仅截图
"""
import asyncio
import json
import sys
import time
from pathlib import Path

import httpx2
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client

ROOT = Path(__file__).resolve().parents[1]
CONN_FILE = ROOT / "logs" / "mcp" / "connection.json"


def _text(res):
    return "\n".join(getattr(i, "text", "") or "" for i in getattr(res, "content", []) or [])


async def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    conn = json.loads(CONN_FILE.read_text(encoding="utf-8"))
    headers = {"Authorization": f"Bearer {conn['token']}"}
    async with httpx2.AsyncClient(headers=headers, timeout=httpx2.Timeout(120.0)) as hc:
        async with streamable_http_client(conn["url"], http_client=hc) as streams:
            read, write = streams[0], streams[1]
            async with ClientSession(read, write) as session:
                await session.initialize()
                cmd = args[0]
                if cmd in ("code", "task"):
                    if cmd == "code":
                        res = await session.call_tool("run_code", {"source": args[1]})
                    else:
                        res = await session.call_tool("run_task", {"file_path": args[1]})
                    info = json.loads(_text(res))
                    run_id = info.get("run_id")
                    deadline = time.time() + 240
                    final = info
                    while time.time() < deadline:
                        res2 = await session.call_tool("get_run_status", {"run_id": run_id})
                        final = json.loads(_text(res2))
                        state = final.get("state")
                        if state in ("succeeded", "failed", "cancelled"):
                            break
                        await asyncio.sleep(1.0)
                    print(json.dumps({k: final.get(k) for k in ("run_id", "state", "error", "result")}, ensure_ascii=False))
                    log_path = final.get("log_path")
                    if log_path and Path(log_path).exists():
                        lines = Path(log_path).read_text(encoding="utf-8", errors="replace").splitlines()
                        tail = [l for l in lines if l.strip()][-8:]
                        for l in tail:
                            print("  |", l[:240])
                res = await session.call_tool("screenshot", {})
                text = _text(res)
                try:
                    data = json.loads(text)
                    print("SHOT", data.get("path"), data.get("width"), data.get("height"), "cached" if data.get("cached") else "fresh")
                except Exception:
                    print("SHOT-ERROR", text[:500])


if __name__ == "__main__":
    asyncio.run(main())
