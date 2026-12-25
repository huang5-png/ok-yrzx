"""角色名单与头像模板：内置 6 个头像 + 用户在『角色管理』录入的自定义头像。

思路参照 ok-nte 的角色管理：玩家在游戏里打开副本快速编队的『选择异人』
界面，由『角色管理』页截取当前屏幕的角色头像卡片（多排、每排最多 8 个
槽位，旧界面为单排 6 个），手动为每个头像指定角色名并保存为模板；之后自动战斗在
快捷编队的名单里用这些模板识别角色，主战/援助下拉也同步出现这些角色名。

自定义模板保存在可写的 configs/characters/ 下（不写入只读的 assets/templates）：

    configs/characters/characters.json   {"characters": {"角色名": ["模板文件.png", ...]}}
    configs/characters/templates/*.png   155x175 的标准头像裁剪（2560x1440 设计尺寸）

设置环境变量 OK_YRZX_CHARACTERS_DIR 可覆盖存储目录（回归测试用来隔离
真实用户数据）。
"""
from __future__ import annotations

import json
import os
import re
import uuid
from pathlib import Path

import cv2
import numpy as np
from ok.feature.Box import Box

from tasks.common import DESIGN_H, DESIGN_W

# 内置头像模板（assets/templates 中由 ok_templates 标注导出，文件名带 2560x1440 坐标）
AVATAR_FEATURES = {
    "冯宝宝": "avatar_fengbaobao",
    "如花（双头蛇）": "avatar_ruhua",
    "张楚岚": "avatar_zhangchulan",
    "诸葛青": "avatar_zhugeqing",
    "张楚岚（绛宫雷）": "avatar_zhangchulan_lei",
    "夏禾": "avatar_xiahe",
}
BUILTIN_CHARACTER_NAMES = tuple(AVATAR_FEATURES)
# 兼容旧代码/测试里从 hero_cultivation 导入的常量
CHARACTER_NAMES = BUILTIN_CHARACTER_NAMES
DEFAULT_MAIN = "冯宝宝"
DEFAULT_ASSISTS = ["如花（双头蛇）", "张楚岚"]

# 官方『异人档案』当前已上线可玩异人（2026-12-21 自官网 yirenzhixia.qq.com 异人档案核对，共 19 名）。
# 角色管理页的名字候选下拉使用这份完整名单，即使本账号尚未拥有也能直接选择官方名字。
OFFICIAL_CHARACTER_NAMES = (
    "张楚岚（绛宫雷）", "冯宝宝", "诸葛青", "张灵玉", "希", "云", "柳妍妍",
    "夏禾", "张楚岚", "诸葛观", "苑陶", "凌九", "荣山", "诸葛升", "憨蛋儿",
    "巴伦", "薛幡", "如花（火器）", "如花（双头蛇）",
)
# 官方公告/测试已公布、当前版本尚未实装或风起赛季后续档期角色：
# 王也（入世）2026-12-31、诸葛萌 2027-01-14；陆玲珑/陆瑾为策划确认后续上线。
UPCOMING_CHARACTER_NAMES = ("王也（入世）", "诸葛萌", "陆玲珑", "陆瑾")

AVATAR_TEMPLATE_W = 155
AVATAR_TEMPLATE_H = 175
# 自定义模板匹配阈值：同一游戏 UI 的静态立绘，正常分辨率下相似度 >0.9
CUSTOM_AVATAR_THRESHOLD = 0.88
# 每个角色最多保留几张模板，避免反复识别后模板无限累积
MAX_TEMPLATES_PER_CHARACTER = 6
DEDUPE_THRESHOLD = 0.97

# 『选择异人』/快速编队名单的头像内部裁剪区（2560x1440 设计坐标，
# 与内置模板导出的 rois 对齐；避开左上角元素标、左下等级与选中边框）。
# 实测 2026-12-24 的 8 卡界面（1920x1080 截图换算到设计坐标）第 7、8 槽与前 6 槽
# 保持约 260 设计像素的等距排布；旧版 6 卡界面上后两槽为空，会被 _has_portrait 跳过。
ROSTER_COLUMN_CROPS = (
    (300, 305),
    (560, 305),
    (825, 315),
    (1085, 315),
    (1350, 315),
    (1608, 315),
    (1866, 315),
    (2126, 315),
)
# 卡片约 227x307 设计像素、水平间距约 34 -> 行距按 307+34≈340 推算，预留 3 排。
# _has_portrait 用清晰度过滤模糊背景立绘，空排不会产生误报；若游戏实际行距不同，
# 可用一张两排截图校准此值。
ROSTER_ROW_PITCH = 340
ROSTER_ROWS = 3
ROSTER_SLOT_CROPS = tuple(
    (x, y + row * ROSTER_ROW_PITCH, AVATAR_TEMPLATE_W, AVATAR_TEMPLATE_H)
    for row in range(ROSTER_ROWS)
    for x, y in ROSTER_COLUMN_CROPS
)
# 头像卡片是清晰立绘，背景的大号模糊角色立绘 Laplacian 方差实测 ≤19（卡片 ≥262）。
ROSTER_MIN_SHARPNESS = 80.0
# 猜测已有角色名时在槽位四周留出的搜索边距（设计像素），兼容不同槽位
# 手动标注的几像素偏移与角色列表重排。
GUESS_PAD = 16

_FEATURE_TO_NAME = {feature: name for name, feature in AVATAR_FEATURES.items()}
_CUSTOM_CACHE = {"signature": None, "templates": {}}
_BUILTIN_CACHE = {"signature": None, "templates": {}}

_CHAR_ALIASES = {
    "如花": "如花（双头蛇）",
    "火如花": "如花（火器）",
    "憨蛋": "憨蛋儿",
    "王也": "王也（入世）",
    "张楚岚(绛宫雷)": "张楚岚（绛宫雷）",
}


# ---------------------------------------------------------------- names
def normalize_character_text(text) -> str:
    """Normalize punctuation/whitespace for matching Chinese character names."""
    text = re.sub(r"\s+", "", str(text or ""))
    for ch in ("•", "・", "．", "‧", "∙"):
        text = text.replace(ch, "·")
    text = text.replace("(", "（").replace(")", "）")
    return text


def characters_dir() -> Path:
    override = os.environ.get("OK_YRZX_CHARACTERS_DIR")
    if override:
        return Path(override)
    try:
        from config import config

        base = Path(config.get("config_folder") or (Path(__file__).resolve().parents[1] / "configs"))
    except Exception:
        base = Path(__file__).resolve().parents[1] / "configs"
    return base / "characters"


def templates_dir() -> Path:
    return characters_dir() / "templates"


def index_path() -> Path:
    return characters_dir() / "characters.json"


def _load_index() -> dict[str, list[str]]:
    path = index_path()
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    chars = data.get("characters") if isinstance(data, dict) else data
    result: dict[str, list[str]] = {}
    if not isinstance(chars, dict):
        return result
    for raw_name, files in chars.items():
        name = str(raw_name or "").strip()
        if not name:
            continue
        if isinstance(files, str):
            files = [files]
        if not isinstance(files, (list, tuple)):
            continue
        valid = [
            str(f) for f in files
            if isinstance(f, str) and (templates_dir() / f).is_file()
        ]
        if valid:
            result[name] = valid
    return result


def _save_index(characters: dict[str, list[str]]) -> None:
    directory = characters_dir()
    directory.mkdir(parents=True, exist_ok=True)
    payload = {"characters": {name: list(files) for name, files in characters.items() if files}}
    path = index_path()
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def custom_characters() -> dict[str, list[str]]:
    """Return {custom character name: [template file names]}."""
    return _load_index()


def character_names() -> tuple[str, ...]:
    """Built-in characters followed by user-added custom characters."""
    names = list(BUILTIN_CHARACTER_NAMES)
    for name in custom_characters():
        if name not in names:
            names.append(name)
    return tuple(names)


def candidate_character_names() -> tuple[str, ...]:
    """All names offered when labeling avatars: built-in + official roster + upcoming + saved custom."""
    names = []
    for name in (
        *BUILTIN_CHARACTER_NAMES,
        *OFFICIAL_CHARACTER_NAMES,
        *UPCOMING_CHARACTER_NAMES,
        *custom_characters(),
    ):
        if name not in names:
            names.append(name)
    return tuple(names)


def character_lookup() -> dict[str, str]:
    lookup = {normalize_character_text(name): name for name in candidate_character_names()}
    for alias, target in _CHAR_ALIASES.items():
        lookup.setdefault(normalize_character_text(alias), target)
    return lookup


def canonical_character(name):
    """Resolve a configured/typed character name to its canonical form."""
    return character_lookup().get(normalize_character_text(name))


# ---------------------------------------------------------------- template io
def _read_image(path: Path):
    try:
        data = np.fromfile(str(path), dtype=np.uint8)
        if data.size == 0:
            return None
        return cv2.imdecode(data, cv2.IMREAD_COLOR)
    except Exception:
        return None


def _write_image(path: Path, image) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, encoded = cv2.imencode(".png", image)
    if not ok:
        raise RuntimeError(f"头像模板编码失败: {path.name}")
    encoded.tofile(str(path))


def _to_template_size(image):
    if image is None:
        raise ValueError("头像图片为空")
    if image.ndim == 2:
        image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    elif image.shape[2] == 4:
        image = image[:, :, :3]
    h, w = image.shape[:2]
    if (w, h) == (AVATAR_TEMPLATE_W, AVATAR_TEMPLATE_H):
        return np.ascontiguousarray(image)
    interpolation = cv2.INTER_AREA if w > AVATAR_TEMPLATE_W else cv2.INTER_CUBIC
    return cv2.resize(image, (AVATAR_TEMPLATE_W, AVATAR_TEMPLATE_H), interpolation=interpolation)


def _similarity(a, b) -> float:
    """Normalized similarity between two BGR template images."""
    a = _to_template_size(a)
    b = _to_template_size(b)
    result = cv2.matchTemplate(a, b, cv2.TM_CCOEFF_NORMED)
    return float(result[0][0])


def _template_signature(files) -> tuple:
    signature = []
    for path in files:
        try:
            stat = path.stat()
            signature.append((str(path), stat.st_mtime_ns, stat.st_size))
        except OSError:
            continue
    return tuple(signature)


def load_custom_templates() -> dict[str, list[np.ndarray]]:
    """Return {character name: [BGR template images]} for saved custom characters."""
    index = _load_index()
    all_files = [templates_dir() / f for files in index.values() for f in files]
    signature = _template_signature(all_files)
    if _CUSTOM_CACHE["signature"] == signature and _CUSTOM_CACHE["templates"]:
        return _CUSTOM_CACHE["templates"]
    templates: dict[str, list[np.ndarray]] = {}
    for name, files in index.items():
        mats = []
        for filename in files:
            image = _read_image(templates_dir() / filename)
            if image is not None:
                mats.append(_to_template_size(image))
        if mats:
            templates[name] = mats
    _CUSTOM_CACHE["signature"] = signature
    _CUSTOM_CACHE["templates"] = templates
    return templates


def _builtin_template_dir() -> Path:
    try:
        from config import config

        folder = (config.get("template_matching") or {}).get("template_folder")
        if folder:
            return Path(folder)
    except Exception:
        pass
    return Path(__file__).resolve().parents[1] / "assets" / "templates"


def load_builtin_templates() -> dict[str, list[np.ndarray]]:
    """Built-in avatar templates loaded from assets/templates for name guessing."""
    folder = _builtin_template_dir()
    files = sorted(folder.glob("avatar_*.png")) if folder.is_dir() else []
    signature = _template_signature(files)
    if _BUILTIN_CACHE["signature"] == signature and _BUILTIN_CACHE["templates"]:
        return _BUILTIN_CACHE["templates"]
    templates: dict[str, list[np.ndarray]] = {}
    for path in files:
        match = re.match(r"^(avatar_.+?)_\d+x\d+_\d+_\d+$", path.stem)
        feature = match.group(1) if match else path.stem
        name = _FEATURE_TO_NAME.get(feature)
        if name is None:
            continue
        image = _read_image(path)
        if image is not None:
            templates.setdefault(name, []).append(_to_template_size(image))
    _BUILTIN_CACHE["signature"] = signature
    _BUILTIN_CACHE["templates"] = templates
    return templates


def save_avatar_template(name: str, image, *, dedupe_threshold=DEDUPE_THRESHOLD,
                         max_templates=MAX_TEMPLATES_PER_CHARACTER):
    """Save one avatar crop for ``name``; returns ``(path, added_new)``.

    Identical/near-identical crops for the same character are deduplicated, so
    repeatedly scanning the same roster does not pile up duplicate templates.
    """
    canonical = (canonical_character(name) or str(name or "")).strip()
    if not canonical:
        raise ValueError("角色名不能为空")
    if len(canonical) > 24:
        raise ValueError("角色名过长（最多 24 个字符）")
    if any(ch in canonical for ch in "\r\n\t"):
        raise ValueError("角色名不能包含换行或制表符")
    template = _to_template_size(image)
    index = _load_index()
    existing = list(index.get(canonical, []))
    directory = templates_dir()
    directory.mkdir(parents=True, exist_ok=True)
    for filename in existing:
        old = _read_image(directory / filename)
        if old is not None and _similarity(template, old) >= dedupe_threshold:
            return directory / filename, False
    removed = []
    while len(existing) >= max(1, int(max_templates)):
        removed.append(existing.pop(0))
    slug = re.sub(r"[^0-9A-Za-z]+", "_", canonical).strip("_")[:18] or "char"
    filename = f"{slug}_{uuid.uuid4().hex[:10]}.png"
    path = directory / filename
    _write_image(path, template)
    for old_name in removed:
        try:
            (directory / old_name).unlink()
        except OSError:
            pass
    existing.append(filename)
    index[canonical] = existing
    _save_index(index)
    _CUSTOM_CACHE["signature"] = None
    return path, True


def remove_custom_character(name: str) -> int:
    """Delete all custom templates of ``name``; returns the number of files removed."""
    canonical = canonical_character(name) or str(name or "").strip()
    index = _load_index()
    files = index.pop(canonical, [])
    removed = 0
    for filename in files:
        try:
            (templates_dir() / filename).unlink()
            removed += 1
        except OSError:
            pass
    if files:
        _save_index(index)
    _CUSTOM_CACHE["signature"] = None
    return removed


# ---------------------------------------------------------------- roster screen
def _slot_rects(frame):
    height, width = frame.shape[:2]
    sx, sy = width / DESIGN_W, height / DESIGN_H
    rects = []
    for x, y, w, h in ROSTER_SLOT_CROPS:
        px = int(round(x * sx))
        py = int(round(y * sy))
        pw = max(4, int(round(w * sx)))
        ph = max(4, int(round(h * sy)))
        px = max(0, min(width - 1, px))
        py = max(0, min(height - 1, py))
        pw = min(pw, width - px)
        ph = min(ph, height - py)
        rects.append((px, py, pw, ph))
    return rects


def _has_portrait(crop) -> bool:
    if crop is None or crop.size == 0:
        return False
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    return (
        float((gray > 80).mean()) >= 0.03
        and float(gray.std()) >= 10.0
        and sharpness >= ROSTER_MIN_SHARPNESS
    )


def _all_named_templates() -> dict[str, list[np.ndarray]]:
    templates: dict[str, list[np.ndarray]] = {}
    for source in (load_builtin_templates(), load_custom_templates()):
        for name, mats in source.items():
            templates.setdefault(name, []).extend(mats)
    return templates


def guess_avatar_name(frame, slot_index: int, threshold: float = CUSTOM_AVATAR_THRESHOLD) -> str:
    """Guess which known character sits in ``slot_index`` (empty when unknown)."""
    if frame is None or not (0 <= slot_index < len(ROSTER_SLOT_CROPS)):
        return ""
    height, width = frame.shape[:2]
    sx, sy = width / DESIGN_W, height / DESIGN_H
    x, y, w, h = ROSTER_SLOT_CROPS[slot_index]
    pad = GUESS_PAD
    rx = max(0, int(round((x - pad) * sx)))
    ry = max(0, int(round((y - pad) * sy)))
    rw = min(width - rx, int(round((w + 2 * pad) * sx)))
    rh = min(height - ry, int(round((h + 2 * pad) * sy)))
    if rw <= 0 or rh <= 0:
        return ""
    region = frame[ry:ry + rh, rx:rx + rw, :3]
    tw = max(4, int(round(w * sx)))
    th = max(4, int(round(h * sy)))
    if region.shape[0] < th or region.shape[1] < tw:
        return ""
    best_score, best_name = 0.0, ""
    for name, mats in _all_named_templates().items():
        for mat in mats:
            tpl = mat if mat.shape[:2] == (th, tw) else cv2.resize(mat, (tw, th), interpolation=cv2.INTER_AREA)
            if tpl.shape[0] > region.shape[0] or tpl.shape[1] > region.shape[1]:
                continue
            result = cv2.matchTemplate(region, tpl, cv2.TM_CCOEFF_NORMED)
            _, max_value, _, _ = cv2.minMaxLoc(result)
            if max_value > best_score:
                best_score, best_name = float(max_value), name
    return best_name if best_score >= threshold else ""


def detect_roster_avatars(frame) -> list[dict]:
    """Detect the visible portrait cards on the『选择异人』roster screen.

    Returns one dict per occupied slot: ``slot`` (0..len(ROSTER_SLOT_CROPS)-1,
    row-major, 8 columns per row), ``image`` (155x175 BGR),
    ``guess`` (best matching known character name or ""), and ``box`` (slot crop
    rectangle in the source frame).
    """
    if frame is None or frame.size == 0:
        return []
    cards = []
    for slot, (x, y, w, h) in enumerate(_slot_rects(frame)):
        crop = frame[y:y + h, x:x + w, :3]
        if not _has_portrait(crop):
            continue
        image = _to_template_size(crop)
        cards.append({
            "slot": slot,
            "image": image,
            "guess": guess_avatar_name(frame, slot),
            "box": (x, y, w, h),
        })
    return cards


def _overlap_ratio(a, b) -> float:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    ix1, iy1 = max(ax, bx), max(ay, by)
    ix2, iy2 = min(ax + aw, bx + bw), min(ay + ah, by + bh)
    if ix2 <= ix1 or iy2 <= iy1:
        return 0.0
    inter = (ix2 - ix1) * (iy2 - iy1)
    return inter / max(1.0, float(min(aw * ah, bw * bh)))


def match_custom_avatars(frame, roi=None, threshold: float = CUSTOM_AVATAR_THRESHOLD,
                         existing=(), existing_boxes=()) -> dict:
    """Find saved custom character portraits inside ``roi``.

    Returns ``{character name: Box}`` in frame pixel coordinates. Boxes already
    recognized by built-in templates (``existing_boxes``) are suppressed so the
    same portrait never gets two character names.
    """
    templates = load_custom_templates()
    if not templates or frame is None or frame.size == 0:
        return {}
    height, width = frame.shape[:2]
    if roi is None:
        rx, ry, rw, rh = 0, 0, width, height
    else:
        rx = int(getattr(roi, "x", 0))
        ry = int(getattr(roi, "y", 0))
        rw = int(getattr(roi, "width", width))
        rh = int(getattr(roi, "height", height))
    rx = max(0, rx)
    ry = max(0, ry)
    rw = min(rw, width - rx)
    rh = min(rh, height - ry)
    if rw <= 0 or rh <= 0:
        return {}
    region = frame[ry:ry + rh, rx:rx + rw, :3]
    sx, sy = width / DESIGN_W, height / DESIGN_H
    tw = max(4, int(round(AVATAR_TEMPLATE_W * sx)))
    th = max(4, int(round(AVATAR_TEMPLATE_H * sy)))
    if tw > region.shape[1] or th > region.shape[0]:
        return {}
    skip_names = set(existing or ())
    occupied = [
        (int(getattr(b, "x", 0)), int(getattr(b, "y", 0)),
         int(getattr(b, "width", 0)), int(getattr(b, "height", 0)))
        for b in (existing_boxes or ())
    ]
    candidates = []
    for name, mats in templates.items():
        if name in skip_names:
            continue
        for mat in mats:
            tpl = mat if mat.shape[:2] == (th, tw) else cv2.resize(mat, (tw, th), interpolation=cv2.INTER_AREA)
            if tpl.shape[0] > region.shape[0] or tpl.shape[1] > region.shape[1]:
                continue
            result = cv2.matchTemplate(region, tpl, cv2.TM_CCOEFF_NORMED)
            _, max_value, _, max_loc = cv2.minMaxLoc(result)
            candidates.append((float(max_value), name, rx + int(max_loc[0]), ry + int(max_loc[1])))
    candidates.sort(key=lambda item: item[0], reverse=True)
    found = {}
    for score, name, x, y in candidates:
        if score < threshold:
            break
        if name in found:
            continue
        rect = (x, y, tw, th)
        if any(_overlap_ratio(rect, other) > 0.35 for other in occupied):
            continue
        found[name] = Box(x, y, tw, th, name=name)
        occupied.append(rect)
    return found
