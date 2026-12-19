"""ok-yrzx —— 《异人之下》日常自动化（ok-script 项目配置）。"""
import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    # PyInstaller one-dir: EXE sits at the extraction root; bundled code/assets
    # are under _internal (sys._MEIPASS). Keep writable data beside the EXE.
    ROOT = Path(sys.executable).resolve().parent
    RESOURCE_ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
else:
    ROOT = Path(__file__).resolve().parent
    RESOURCE_ROOT = ROOT

# 游戏安装位置（WeGame 安装的 PC 客户端）
GAME_DIR = Path(r"D:\WeGameApps\rail_apps\YiRenZhiXia(2001933)")
GAME_EXE = "YiRenZhiXia.exe"
GAME_PATH = GAME_DIR / GAME_EXE
GAME_CLASS = "UnityWndClass"

config = {
    "version": "0.6.0",
    "gui_title": "ok-yrzx · 异人之下日常助手",
    "game_name": "异人之下",
    "gui_icon": str(RESOURCE_ROOT / "icons" / "icon.png"),
    "gui": {"type": "qt"},
    "debug": False,
    "use_gui": True,
    "mirrorchyan_rid": "ok-yrzx",
    "config_folder": str(ROOT / "configs"),
    "screenshots_folder": str(ROOT / "screenshots"),
    "windows": {
        "exe": [GAME_EXE],
        "title": "异人之下",
        "hwnd_class": GAME_CLASS,
        # 实测 WGC 比 BitBlt_RenderFull 抓帧快约 3.8 倍；WGC 启动失败会自动回退
        "capture_method": ["WGC", "BitBlt_RenderFull", "BitBlt", "DXGI"],
        # 优先前台真实输入，PostMessage 类作为备选
        "interaction": [
            "Pynput",
            "PyDirect",
            "ForegroundPostMessage",
            "PostMessage",
            "Genshin",
        ],
        "start_exe": False,
        "calculate_pc_exe_path": str(GAME_PATH),
    },
    "start_timeout": 120,
    "window_size": {"width": 1200, "height": 800, "min_width": 1200, "min_height": 800},
    # 模板匹配（命名为 feature 的模板由 ok_templates + COCO 标注导出到 assets/templates）
    "template_matching": {
        "template_folder": str(RESOURCE_ROOT / "assets" / "templates"),
        "default_threshold": 0.7,
    },
    # OCR（中文界面识别用）
    "ocr": {
        "default": {
            "lib": "onnxocr",
            "auto_simplify": True,
            "params": {"use_openvino": False, "use_npu": False},
        },
    },
    "onetime_tasks": [
        ["tasks.daily_routine", "DailyRoutineTask"],
        ["tasks.hero_cultivation", "HeroCultivationTask"],
        ["tasks.claim_mail", "ClaimMailTask"],
        ["tasks.event_signin", "EventSigninTask"],
        ["tasks.daily_tasks", "DailyTasksTask"],
        ["tasks.season_pass", "SeasonPassTask"],
        ["tasks.enter_game", "EnterGameTask"],
        ["tasks.observe", "ObserveScreenTask"],
    ],
    "trigger_tasks": [],
    "mcp": {
        "enabled": False,
        "port": 8765,
        "artifact_directory": str(ROOT / "logs" / "mcp"),
    },
}
