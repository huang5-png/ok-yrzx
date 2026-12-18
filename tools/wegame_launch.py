"""WeGame 启动《异人之下》的可复用模块 + 独立脚本。

流程（需管理员权限，因为 WeGame 以管理员身份运行）：
  1. 若游戏窗口已在运行直接返回 True
  2. 若 WeGame 未运行则用 `/StartFor=2001933` 拉起
  3. 最大化 WeGame、置前
  4. 在最大化页面右下角定位橙黄色「启动」按钮并点击
  5. 等待 Unity 游戏窗口出现且可见

可直接运行: python tools\\wegame_launch.py
"""
import ctypes
import os
import subprocess
import sys
import time
from pathlib import Path

import win32gui
import win32con
from pynput.mouse import Controller, Button

try:
    ctypes.windll.user32.SetProcessDPIAware()
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
WEGAME_EXE = r"D:\Program Files (x86)\WeGame\wegame.exe"
GAME_ID = "2001933"
LOG = ROOT / "logs" / "wegame_launch.log"
_logf = None


def _log(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    try:
        if _logf is not None:
            _logf.write(s + "\n")
    except Exception:
        pass


def _open_log():
    global _logf
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        _logf = open(LOG, "w", encoding="utf-8", buffering=1)
    except Exception:
        _logf = None


def find_wegame():
    wins = []

    def cb(h, _):
        if win32gui.IsWindowVisible(h) and win32gui.GetWindowText(h) == "WeGame":
            r = win32gui.GetWindowRect(h)
            if r[2] - r[0] > 500:
                wins.append(h)
        return True

    win32gui.EnumWindows(cb, None)
    return wins


def find_game():
    wins = []

    def cb(h, _):
        t = win32gui.GetWindowText(h)
        c = win32gui.GetClassName(h)
        if c == "UnityWndClass" or t == "异人之下":
            r = win32gui.GetWindowRect(h)
            wins.append((h, t, c, r, bool(win32gui.IsWindowVisible(h)), bool(win32gui.IsIconic(h))))
        return True

    win32gui.EnumWindows(cb, None)
    return wins


def game_ready_window():
    for h, t, c, r, visible, iconic in find_game():
        w, hh = r[2] - r[0], r[3] - r[1]
        if visible and not iconic and w >= 1600 and hh >= 900:
            return True
    return False


def wait_game_window(timeout=120):
    deadline = time.time() + timeout
    while time.time() < deadline:
        g = find_game()
        if g and game_ready_window():
            _log("game ready window:", g)
            return True
        time.sleep(1.0)
    _log("game window not ready within", timeout, "s; last:", find_game())
    return False


def _locate_launch_button():
    """在最大化 WeGame 页面右下角找橙黄色「启动」按钮，返回物理屏幕坐标。"""
    from PIL import ImageGrab

    im = ImageGrab.grab().convert("RGB")
    w, h = im.size
    px = im.load()
    xs, ys = [], []
    for y in range(int(h * 0.90), h):
        for x in range(int(w * 0.78), w):
            r, g, b = px[x, y]
            if r > 215 and g > 160 and b < 120:
                xs.append(x)
                ys.append(y)
    if len(xs) < 500:
        return None
    return (min(xs) + max(xs)) // 2, (min(ys) + max(ys)) // 2


def ensure_game_running(timeout_wait=120, allow_start_wegame=True):
    """确保游戏已启动；成功返回 True。调用方需为管理员。"""
    _open_log()
    _log("=== ensure_game_running", time.strftime("%Y-%m-%d %H:%M:%S"), "admin:", bool(ctypes.windll.shell32.IsUserAnAdmin()), "===")
    if game_ready_window():
        _log("game window already running")
        return True
    # 游戏进程已存在但还在加载窗口？等它
    wins = find_wegame()
    if not wins:
        if not allow_start_wegame:
            _log("WeGame not running")
            return False
        _log("starting WeGame via StartFor", GAME_ID)
        try:
            subprocess.Popen([WEGAME_EXE, f"/StartFor={GAME_ID}"])
        except Exception as e:
            _log("failed to start WeGame:", e)
            return False
        deadline = time.time() + 30
        while time.time() < deadline and not find_wegame():
            time.sleep(1.0)
        wins = find_wegame()
        if not wins:
            _log("WeGame window did not appear")
            return False
    hwnd = wins[0]
    win32gui.ShowWindow(hwnd, win32con.SW_MAXIMIZE)
    time.sleep(1.5)
    user32 = ctypes.windll.user32
    for attempt in range(4):
        try:
            win32gui.BringWindowToTop(hwnd)
            win32gui.SetForegroundWindow(hwnd)
        except Exception as e:
            _log("SetForegroundWindow err:", e)
        if win32gui.GetForegroundWindow() != hwnd:
            # Send an Alt tap to release the foreground lock, then retry
            user32.keybd_event(0x12, 0, 0, 0)
            user32.keybd_event(0x12, 0, 2, 0)
            try:
                win32gui.SetForegroundWindow(hwnd)
            except Exception as e:
                _log("SetForegroundWindow retry err:", e)
        time.sleep(0.8)
        fg = win32gui.GetForegroundWindow()
        _log("foreground attempt", attempt, "fg:", fg, win32gui.GetWindowText(fg))
        if fg == hwnd:
            break
    time.sleep(2.0)
    shot_path = ROOT / "logs" / "wegame_before_launch.png"
    try:
        from PIL import ImageGrab
        ImageGrab.grab().save(str(shot_path))
    except Exception as e:
        _log("pre-launch screenshot failed:", e)
    pos = _locate_launch_button()
    if pos is None:
        _log("WeGame 启动按钮未找到（WeGame 可能不在异人之下游戏页）")
        return False
    _log("launch button at", pos)
    mouse = Controller()
    launched = False
    for click_attempt in range(5):
        # Re-locate each attempt (the hover tooltip may shift colors around the button)
        pos = _locate_launch_button() or pos
        mouse.position = pos
        time.sleep(0.3)
        mouse.click(Button.left)
        _log("clicked WeGame 启动 attempt", click_attempt + 1, "at", pos)
        for _ in range(8):
            time.sleep(0.8)
            if find_game():
                launched = True
                break
        if launched:
            break
    time.sleep(1.0)
    try:
        from PIL import ImageGrab
        ImageGrab.grab().save(str(ROOT / "logs" / "wegame_after_click.png"))
    except Exception:
        pass
    ok = launched and wait_game_window(timeout=timeout_wait)
    if ok:
        _log("WeGame launch succeeded")
    return ok


def main():
    _open_log()
    _log("=== wegame_launch standalone", time.strftime("%H:%M:%S"), "pid", os.getpid(), "===")
    if not ctypes.windll.shell32.IsUserAnAdmin():
        _log("not elevated; please run as administrator")
        return 3
    ok = ensure_game_running()
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
