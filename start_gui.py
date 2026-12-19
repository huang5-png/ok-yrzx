"""用户入口：启动 ok-script Qt GUI（MCP 关闭）。建议用 pythonw.exe 运行。"""
import os
import sys
import traceback
from pathlib import Path

if getattr(sys, "frozen", False):
    ROOT = Path(sys.executable).resolve().parent
    # Portable build is not wrapped by a PyAppify/MirrorChyan launcher yet.
    # Disable ok-script's built-in updater card instead of showing an error.
    os.environ.setdefault("OK_DISABLE_PYAPPIFY", "1")
else:
    ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main():
    log_path = ROOT / "logs" / "startup_gui.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        # 游戏由 WeGame 以管理员权限启动；GUI 也需要管理员才能置前窗口 + 发送真实键鼠。
        import ctypes
        if not ctypes.windll.shell32.IsUserAnAdmin():
            if getattr(sys, "frozen", False):
                import subprocess
                params = subprocess.list2cmdline(sys.argv[1:])
            else:
                params = f'"{Path(__file__).resolve()}"'
            rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, str(ROOT), 0)
            if rc <= 32:
                with open(log_path, "a", encoding="utf-8") as f:
                    f.write(f"elevation failed/cancelled rc={rc}\n")
            return
        if sys.stdout is None:
            sys.stdout = open(log_path, "a", encoding="utf-8", buffering=1)
        if sys.stderr is None:
            sys.stderr = open(log_path, "a", encoding="utf-8", buffering=1)
        from config import config
        from ok import OK

        cfg = dict(config)
        cfg["gui"] = {"type": "qt"}
        cfg["mcp"] = {**config.get("mcp", {}), "enabled": False}
        OK(cfg).start()
    except Exception:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(traceback.format_exc())


if __name__ == "__main__":
    main()
