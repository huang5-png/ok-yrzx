"""异人之下每日自动化命令行入口（免开 GUI）。

流程：自动提权(UAC) → 若游戏未运行则通过 WeGame 启动并等待窗口就绪
        → 无界面运行「异人之下日常（一键）」
          （进入游戏→邮件→修身/研武自动战斗→活动签到→日常领奖→赛季通行证）
日志：logs\\daily_run.log ；完成后截图 logs\\daily_final.png
"""
import ctypes
import os
import subprocess
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "logs" / "daily_run.log"
_f = None


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    try:
        if _f is not None:
            _f.write(time.strftime("%H:%M:%S ") + s + "\n")
    except Exception:
        pass


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def elevate():
    params = subprocess.list2cmdline([str(Path(__file__).resolve())] + sys.argv[1:])
    rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, str(ROOT), 1)
    if rc <= 32:
        raise SystemExit(f"UAC elevation failed/cancelled (code {rc})")
    sys.exit(0)


def main():
    global _f
    if not is_admin():
        elevate()
        return
    os.chdir(ROOT)
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    LOG.parent.mkdir(parents=True, exist_ok=True)
    _f = open(LOG, "w", encoding="utf-8", buffering=1)
    # 可能由 pythonw.exe / 无控制台启动器运行：stdout/stderr 为 None 时重定向到日志文件
    if sys.stdout is None:
        sys.stdout = _f
    if sys.stderr is None:
        sys.stderr = _f
    log("=== daily run", time.strftime("%Y-%m-%d %H:%M:%S"), "pid", os.getpid(), "===")
    try:
        from tools.wegame_launch import ensure_game_running
        if not ensure_game_running():
            log("ERROR: WeGame 启动游戏失败，终止")
            raise SystemExit(2)
        log("game window ready, waiting for title screen to settle...")
        time.sleep(2.0)
        from config import config
        from ok import run_task
        cfg = dict(config)
        cfg["mcp"] = {**config.get("mcp", {}), "enabled": False}
        log("running ok-script task: 异人之下日常（一键）")
        # exit_after=False：只退出 ok-script 运行时，不关闭游戏（方便你接着玩）
        run_task(cfg, task="异人之下日常（一键）", exit_after=False)
        log("run_task returned")
        try:
            from PIL import ImageGrab
            ImageGrab.grab().save(str(ROOT / "logs" / "daily_final.png"))
        except Exception as e:
            log("final screenshot skipped:", e)
    except SystemExit:
        raise
    except Exception:
        log("EXCEPTION:\n" + traceback.format_exc())
        raise
    finally:
        log("=== daily run finished", time.strftime("%H:%M:%S"), "===")


if __name__ == "__main__":
    main()
