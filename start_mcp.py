"""AI 开发入口：无界面启动 ok-script 并开放本机 MCP（默认 8765）。

用法: .venv\\Scripts\\python.exe start_mcp.py [--port 8765]
连接信息见 logs/mcp/connection.json（含 URL 与 bearer token，勿外传）。
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main():
    port = None
    argv = sys.argv[1:]
    for i, a in enumerate(argv):
        if a == "--port" and i + 1 < len(argv):
            port = int(argv[i + 1])
    from config import config
    from ok import OK

    cfg = dict(config)
    cfg["gui"] = None  # 无界面
    cfg["mcp"] = {**config.get("mcp", {}), "enabled": True}
    if port is not None:
        cfg["mcp"]["port"] = port
    runtime = OK(cfg)
    try:
        runtime.start_mcp_server()
        runtime.start()
    finally:
        runtime.quit()
        if getattr(runtime, "_mcp_server", None) is not None:
            runtime._mcp_server.join()


if __name__ == "__main__":
    main()