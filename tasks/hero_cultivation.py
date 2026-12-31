"""修身之路：大厅『启程』进冒险副本，自动选副本、难度与倍数并完成战斗。

设计分辨率 2560x1440（16:9）。识别以 ok-script OCR 为主，角色头像和目标难度
的锁图标使用 ``ok_templates`` 标注后由 ``generate_templates`` 导出的命名模板；
模板随当前帧分辨率由 ok-script FeatureSet 自动重采样，与 ok-ww 相同的多分辨率
适配路径（1280x720 起的所有 16:9 分辨率）。键鼠输入全部是真实键鼠事件，
不读内存、不改游戏文件。
"""
from __future__ import annotations

import re
import threading
import time

from ok.feature.Box import Box

from tasks.characters import (
    AVATAR_FEATURES,
    CHARACTER_NAMES,
    DEFAULT_ASSISTS,
    DEFAULT_MAIN,
    canonical_character,
    candidate_character_names,
    detect_roster_avatars,
    has_avatar_template,
    match_builtin_extra_avatars,
    match_custom_avatars,
)
from tasks.common import DESIGN_H, DESIGN_W, YirenTask


ELEMENTS = ("金", "木", "水", "火", "土")
CATEGORY_CARDS = {
    "基础材料": ("异人经验", "法器经验", "佩玉经验", "铜币"),
    "异人突破": tuple(f"异人突破·{e}" for e in ELEMENTS),
    "法器突破": tuple(f"法器突破·{e}" for e in ELEMENTS),
    "异人技能": tuple(f"异人技能·{e}" for e in ELEMENTS),
}
XIUZHEN_SKILL_TARGETS = tuple(t for cards in CATEGORY_CARDS.values() for t in cards)
YANWU_CARDS = tuple(f"{e}行研武" for e in ELEMENTS)
MIBAO_CARDS = ("炼锋与乱神", "蔓刃与震魄", "寒渊与摧元", "赤炎与破窍", "镇岳与蚀脉")
ROAD_CARDS = {"修身之路": XIUZHEN_SKILL_TARGETS, "研武之路": YANWU_CARDS, "觅宝之路": MIBAO_CARDS}
ROAD_OPTIONS = tuple(ROAD_CARDS)
XIUZHEN_CATEGORIES = tuple(CATEGORY_CARDS)
YANWU_CATEGORY = "五行研武"
MIBAO_CATEGORY = "五路觅宝"
CATEGORY_LEVEL_KEYS = {category: f"{category}关卡" for category in CATEGORY_CARDS}
ALL_TARGETS = XIUZHEN_SKILL_TARGETS + YANWU_CARDS + MIBAO_CARDS
TARGET_ROAD = {t: "修身之路" for t in XIUZHEN_SKILL_TARGETS}
TARGET_ROAD.update({t: "研武之路" for t in YANWU_CARDS})
TARGET_ROAD.update({t: "觅宝之路" for t in MIBAO_CARDS})
CATEGORY_TAP = {
    "基础材料": (360, 1320),
    "异人突破": (800, 1320),
    "法器突破": (1500, 1320),
    "异人技能": (2250, 1320),
}

# 角色头像：内置模板来自 tasks.characters.AVATAR_FEATURES，自定义模板由
# 『角色管理』页（ui.character_manager）截图录入并保存在 configs/characters/。
MULTIPLIER_AUTO = "自动最高可用"
MULTIPLIER_X1 = "仅 x1"
MULTIPLIER_POLICIES = (MULTIPLIER_AUTO, MULTIPLIER_X1)
# 援助角色下拉里的“不设置”选项（两个援助位各一个下拉，天然限制最多 2 名）
ASSIST_NONE = "无"
ASSIST_NONE_VALUES = (ASSIST_NONE, "不设置", "不选", "无援助", "None", "none", "-")
# 同一异人的不同形态/立绘头像：名单中可能只出现其中一个，配置任一名都应能选中。
# 2026-12-26 实机中名单只有『张楚岚（绛宫雷）』头像，配置『张楚岚』时旧版直接报错。
SAME_CHARACTER_AVATARS = {
    "张楚岚": ("张楚岚（绛宫雷）",),
    "张楚岚（绛宫雷）": ("张楚岚",),
}


def _avatar_equiv_name(name):
    """Canonical key for comparing configured names with recognized avatar names."""
    return "张楚岚" if name in SAME_CHARACTER_AVATARS else name


def _resolve_avatar_box(avatars, name):
    """Return (recognized_name, Box) for a configured name, allowing same-character skins."""
    if name in avatars:
        return name, avatars[name]
    for alt in SAME_CHARACTER_AVATARS.get(name, ()):
        if alt in avatars:
            return alt, avatars[alt]
    return None, None


class HeroCultivationStopped(Exception):
    """Raised inside the task when the user presses F12."""


def _norm(text: str) -> str:
    """Normalize OCR punctuation/whitespace for Chinese game labels."""
    text = re.sub(r"\s+", "", str(text or ""))
    for ch in ("•", "・", "．", "‧", "∙"):
        text = text.replace(ch, "·")
    text = text.replace("(", "（").replace(")", "）")
    return text


_TARGET_LOOKUP = {_norm(name): name for name in ALL_TARGETS}


def canonical_target(name):
    return _TARGET_LOOKUP.get(_norm(name))


def category_for_target(target: str) -> str:
    for category, cards in CATEGORY_CARDS.items():
        if target in cards:
            return category
    if target in YANWU_CARDS:
        return "研武之路"
    if target in MIBAO_CARDS:
        return "觅宝之路"
    raise ValueError(f"未知副本目标: {target!r}")


def road_for_target(target: str) -> str:
    road = TARGET_ROAD.get(target)
    if road is None:
        raise ValueError(f"未知副本目标: {target!r}")
    return road


def target_selection_fields(target):
    """Map one concrete dungeon target to its cascading-dropdown field values.

    Used by legacy-config migration and tests so an old ``挑战目标`` entry lands
    on the road -> category -> specific level controls without losing meaning.
    """
    canonical = canonical_target(target)
    if canonical is None:
        raise ValueError(f"未知的挑战目标: {target!r}")
    road = road_for_target(canonical)
    if road == "研武之路":
        return {
            "挑战道路": road,
            "研武大类": YANWU_CATEGORY,
            "研武关卡": canonical,
        }
    if road == "觅宝之路":
        return {
            "挑战道路": road,
            "觅宝大类": MIBAO_CATEGORY,
            "觅宝关卡": canonical,
        }
    category = category_for_target(canonical)
    return {
        "挑战道路": road,
        "修身大类": category,
        CATEGORY_LEVEL_KEYS[category]: canonical,
    }


def parse_multiplier_ocr(text: str):
    """Parse the multiplier dialog's OCR text (labels + numbers, any order)."""
    text = re.sub(r"\s+", " ", str(text or ""))
    value = re.search(r"奖励倍数\s*(\d+)", text)
    action = re.search(r"行动力消耗\D{0,8}(\d+)", text)
    ticket = re.search(r"行动特许消耗\D{0,10}(\d+)", text)
    return {
        "multiplier": int(value.group(1)) if value else None,
        "action_cost": int(action.group(1)) if action else None,
        "ticket_cost": int(ticket.group(1)) if ticket else None,
    }


def parse_multiplier_bar_ocr(text: str):
    """Parse the standalone integer from a focused crop of the multiplier bar."""
    match = re.search(r"(\d{1,3})", str(text or ""))
    if not match:
        return None
    value = int(match.group(1))
    return value if 0 <= value <= 99 else None


def multiplier_minus_button_state(frame):
    """Inspect the dialog '-' button brightness to tell x1 (disabled) from x2+ (enabled).

    Measured across 720p..4K: x1 dimmed mean ≈22..26, x2+ bright mean ≈159..173.
    Returns ``'disabled'``, ``'enabled'``, or ``None`` when unavailable/ambiguous.
    """
    if frame is None or getattr(frame, "size", 0) == 0:
        return None
    ih, iw = frame.shape[:2]
    if iw < 100 or ih < 100:
        return None
    mx = int(round(iw * 985 / DESIGN_W))
    my = int(round(ih * 640 / DESIGN_H))
    r = max(3, int(round(14 * iw / DESIGN_W)))
    patch = frame[max(0, my - r):min(ih, my + r), max(0, mx - r):min(iw, mx + r), :3]
    if patch.size == 0:
        return None
    mean = float(patch.mean())
    if mean < 70.0:
        return "disabled"
    if mean >= 110.0:
        return "enabled"
    return None


def infer_x1_multiplier(road_or_category: str, ocr_info, dlg_text: str, minus_state=None):
    """Last-resort x1 inference when OCR drops the thin digit '1' in the dialog bar.

    Never infers x1 if the '-' button is visibly enabled (bright white, i.e. >=x2)
    or if permit cost is present. Used only after both full-dialog OCR and focused
    bar OCR fail to read the multiplier digit.
    """
    info = ocr_info or {}
    if info.get("multiplier") is not None:
        return info["multiplier"]
    text = str(dlg_text or "")
    if "行动特许消耗" in text or info.get("ticket_cost") is not None:
        return None
    if minus_state == "enabled":
        return None
    base_action = estimate_multiplier_cost(road_or_category, 1)["action_cost"]
    action_cost = info.get("action_cost")
    if minus_state == "disabled" and action_cost in (None, base_action):
        return 1
    if (
        minus_state is None
        and action_cost == base_action
        and "奖励倍数" in text
        and "行动力消耗" in text
    ):
        return 1
    return None


def estimate_multiplier_cost(road_or_category: str, multiplier: int) -> dict:
    """Canonical cost schedule for a reward multiplier on each cultivation road.

    Live 研武之路 / 觅宝之路 values (2560x1440):
      x1 action3/permits0, x2 6/2, x3 9/3, x4 12/4, x5 15/5.
    修身之路 uses action=1*m and the same permit schedule (verified live
    x1=1, x6=6/6, x10=10/10). Use :func:`resolve_multiplier_cost` when OCR
    readings are available so misread digits cannot override the schedule.
    """
    value = max(0, int(multiplier))
    action_base = 3 if road_or_category in ("研武之路", "觅宝之路") else 1
    return {
        "multiplier": value,
        "action_cost": action_base * value,
        "ticket_cost": 0 if value <= 1 else value,
    }


def resolve_multiplier_cost(road_or_category: str, multiplier: int, ocr_info=None):
    """Authoritative cost for the chosen multiplier, cross-checked with OCR.

    The game's cost schedule is deterministic, while dialog OCR can misread a
    small digit or pick up an adjacent number. On 2026-12-22 live logs 修身 x1
    was read as 行动力消耗 7 even though each run only deducted 1; the wrong
    cost made the task stop with 6 stamina left. The schedule therefore wins,
    and OCR discrepancies are returned as a diagnostic warning for logging.

    Returns ``(cost_dict, warning_text_or_None)``.
    """
    expected = estimate_multiplier_cost(road_or_category, multiplier)
    info = ocr_info or {}
    problems = []
    ocr_action = info.get("action_cost")
    if ocr_action not in (None, 0) and ocr_action != expected["action_cost"]:
        problems.append(f"行动力消耗OCR={ocr_action}，规则={expected['action_cost']}")
    ocr_ticket = info.get("ticket_cost")
    if ocr_ticket not in (None, 0) and ocr_ticket != expected["ticket_cost"]:
        problems.append(f"行动特许消耗OCR={ocr_ticket}，规则={expected['ticket_cost']}")
    warning = "；".join(problems) if problems else None
    return expected, warning


def highest_unlocked_difficulty(entries):
    """Pick the highest number among rows marked available; never return locked ones."""
    unlocked = [int(row["number"]) for row in entries if not row.get("locked")]
    return max(unlocked) if unlocked else None


def normalize_multiplier_policy(raw):
    """Map config aliases to 'auto' (game max) or 'x1' (never raise multiplier)."""
    token = _norm(raw).lower()
    if token in ("", "自动最高可用", "自动最高", "自动", "最高可用", "auto", "max"):
        return "auto"
    if token in ("仅x1", "只选x1", "只选1倍", "仅1倍", "只打1倍", "x1", "1倍", "1x"):
        return "x1"
    raise ValueError(f"奖励倍数策略不受支持: {raw!r}")


class HeroCultivationTask(YirenTask):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.name = "修身/研武/觅宝之路（自动战斗）"
        self.description = (
            "大厅启程→冒险副本→成长→修身之路/研武之路/觅宝之路；识别副本卡片、最高未锁难度、"
            "最高可用奖励倍数，快捷编队自动战斗，胜利后连续『再次挑战』直到行动力耗尽；"
            "运行中 F11 暂停/继续，F12 停止本次脚本（保留 ok-script GUI/运行时）"
        )
        self.default_config = {
            "主战角色": DEFAULT_MAIN,
            "援助角色1": DEFAULT_ASSISTS[0],
            "援助角色2": DEFAULT_ASSISTS[1],
            "挑战道路": ROAD_OPTIONS[0],
            "修身大类": XIUZHEN_CATEGORIES[0],
            **{
                CATEGORY_LEVEL_KEYS[category]: cards[0]
                for category, cards in CATEGORY_CARDS.items()
            },
            "研武大类": YANWU_CATEGORY,
            "研武关卡": YANWU_CARDS[0],
            "觅宝大类": MIBAO_CATEGORY,
            "觅宝关卡": MIBAO_CARDS[0],
            "最大挑战次数": 0,
            "奖励倍数策略": MULTIPLIER_AUTO,
        }
        names = list(candidate_character_names())
        assist_options = [ASSIST_NONE] + names
        self.config_description = {
            "主战角色": "快捷编队的主战位（下拉选择，含官方已上线/预告角色与已保存的自定义角色）",
            "援助角色1": "第一个援助位（下拉选择；选『无』表示不设置；与主战或援助角色2重复时自动忽略）",
            "援助角色2": "第二个援助位（下拉选择；选『无』表示不设置；两个援助位最多 2 名）",
            "挑战道路": "第一步：选择修身之路、研武之路或觅宝之路；下方会自动切换对应的大类和具体关卡下拉框",
            "修身大类": "第二步（修身之路）：选择基础材料、异人突破、法器突破或异人技能",
            "基础材料关卡": "第三步（基础材料）：选择异人经验、法器经验、佩玉经验或铜币",
            "异人突破关卡": "第三步（异人突破）：选择金/木/水/火/土其中一个具体关卡",
            "法器突破关卡": "第三步（法器突破）：选择金/木/水/火/土其中一个具体关卡",
            "异人技能关卡": "第三步（异人技能）：选择金/木/水/火/土其中一个具体关卡",
            "研武大类": "第二步（研武之路）：当前研武之路总览为五行研武，先选大类再选具体行",
            "研武关卡": "第三步（五行研武）：选择金行研武、木行研武、水行研武、火行研武或土行研武",
            "觅宝大类": "第二步（觅宝之路）：当前觅宝之路总览为五路觅宝，先选大类再选具体关卡",
            "觅宝关卡": "第三步（五路觅宝）：选择炼锋与乱神、蔓刃与震魄、寒渊与摧元、赤炎与破窍或镇岳与蚀脉",
            "最大挑战次数": "0=不限制，一直打到行动力耗尽；也可设 1-200 限制本次最多战斗场数",
            "奖励倍数策略": "自动最高可用=按当前资源让游戏最大按钮选最高倍率；仅 x1=始终只选1倍、不调高（修身/研武/觅宝通用，独立于挑战次数）",
        }
        self.config_type = {
            "主战角色": {"type": "drop_down", "options": names},
            "援助角色1": {"type": "drop_down", "options": assist_options},
            "援助角色2": {"type": "drop_down", "options": assist_options},
            "挑战道路": {
                "type": "drop_down",
                "options": list(ROAD_OPTIONS),
                "sub_configs": {
                    "修身之路": ["修身大类"],
                    "研武之路": ["研武大类"],
                    "觅宝之路": ["觅宝大类"],
                },
            },
            "修身大类": {
                "type": "drop_down",
                "options": list(XIUZHEN_CATEGORIES),
                "sub_configs": {
                    category: [CATEGORY_LEVEL_KEYS[category]]
                    for category in CATEGORY_CARDS
                },
            },
            **{
                CATEGORY_LEVEL_KEYS[category]: {
                    "type": "drop_down",
                    "options": list(cards),
                }
                for category, cards in CATEGORY_CARDS.items()
            },
            "研武大类": {
                "type": "drop_down",
                "options": [YANWU_CATEGORY],
                "sub_configs": {YANWU_CATEGORY: ["研武关卡"]},
            },
            "研武关卡": {"type": "drop_down", "options": list(YANWU_CARDS)},
            "觅宝大类": {
                "type": "drop_down",
                "options": [MIBAO_CATEGORY],
                "sub_configs": {MIBAO_CATEGORY: ["觅宝关卡"]},
            },
            "觅宝关卡": {"type": "drop_down", "options": list(MIBAO_CARDS)},
            "最大挑战次数": {"min": 0, "max": 200},
            "奖励倍数策略": {"type": "drop_down", "options": list(MULTIPLIER_POLICIES)},
        }
        self._last_battle_result = None
        self._hotkey_listener = None
        self._hotkey_down = set()
        self._hotkey_paused = False
        self._hotkey_pause_started = None
        self._hotkey_paused_total = 0.0
        self._hotkey_resume_generation = 0
        self._stop_requested = threading.Event()

    # ------------------------------------------------------- config migration
    def _read_legacy_config(self):
        """Read raw saved JSON before ok-script drops removed/renamed keys."""
        try:
            from ok.util.config import Config
            from ok.util.file import get_relative_path, read_json_file

            path = get_relative_path(
                Config.config_folder, f"{self.__class__.__name__}.json"
            )
            raw = read_json_file(path)
        except Exception as e:
            self.log_warning(f"读取旧版配置失败（忽略迁移）: {e}")
            return None
        return raw if isinstance(raw, dict) else None

    @staticmethod
    def _legacy_targets_from(raw):
        if not isinstance(raw, dict):
            return None
        if "挑战道路" in raw or "挑战目标" not in raw:
            return None
        return raw.get("挑战目标")

    @staticmethod
    def _legacy_assists_from(raw):
        if not isinstance(raw, dict):
            return None
        if "援助角色1" in raw or "援助角色2" in raw or "援助角色" not in raw:
            return None
        return raw.get("援助角色")

    def _read_legacy_targets(self):
        """Read pre-dropdown ``挑战目标`` before ok-script rewrites the config."""
        return self._legacy_targets_from(self._read_legacy_config())

    def _read_legacy_assists(self):
        """Read old multi-selection ``援助角色`` list before config rewrite."""
        return self._legacy_assists_from(self._read_legacy_config())

    def load_config(self):
        raw = self._read_legacy_config()
        legacy_targets = self._legacy_targets_from(raw)
        legacy_assists = self._legacy_assists_from(raw)
        super().load_config()
        self._migrate_legacy_targets(legacy_targets)
        self._migrate_legacy_assists(legacy_assists)

    def _migrate_legacy_assists(self, legacy_assists):
        """Old 援助角色 multi-select list -> two dropdown fields (max 2)."""
        if legacy_assists is None:
            return
        if isinstance(legacy_assists, str):
            legacy_assists = re.split(r"[,，\n]", legacy_assists)
        valid = []
        for raw in legacy_assists or []:
            if raw is None or str(raw).strip() in ("", *ASSIST_NONE_VALUES):
                continue
            name = canonical_character(raw)
            if name and name not in valid:
                valid.append(name)
        chosen = valid[:2]
        try:
            self.config["援助角色1"] = chosen[0] if len(chosen) > 0 else ASSIST_NONE
            self.config["援助角色2"] = chosen[1] if len(chosen) > 1 else ASSIST_NONE
        except Exception as e:
            self.log_warning(f"旧版援助角色迁移失败（保留默认）: {e}")
            return
        if len(valid) > 2:
            self.log_warning(
                f"旧版援助角色多选 {valid} 超过 2 名，已迁移为两个下拉并只保留前两名: {chosen}"
            )
        else:
            self.log_info(f"旧版援助角色已迁移为两个下拉: {chosen}")

    def _migrate_legacy_targets(self, legacy_targets):
        if legacy_targets is None:
            return
        if isinstance(legacy_targets, str):
            legacy_targets = [legacy_targets]
        valid = []
        for raw in legacy_targets or []:
            target = canonical_target(raw)
            if target and target not in valid:
                valid.append(target)
        if not valid:
            self.log_warning(
                f"旧版挑战目标为空或无法识别，已使用默认关卡: {legacy_targets!r}"
            )
            return
        chosen = valid[0]
        try:
            for key, value in target_selection_fields(chosen).items():
                self.config[key] = value
        except Exception as e:
            self.log_warning(f"旧版挑战目标迁移失败（保留默认关卡）: {e}")
            return
        if len(valid) > 1:
            self.log_warning(
                f"旧版多选挑战目标 {valid} 已迁移为三级下拉单选，仅保留首个: {chosen}"
            )
        else:
            self.log_info(f"旧版挑战目标已迁移为三级下拉: {chosen}")

    # ------------------------------------------------------------------ input
    def _start_hotkeys(self):
        if getattr(self, "_hotkey_listener", None) is not None:
            return
        from pynput import keyboard

        self._hotkey_down = set()
        self._hotkey_paused = False
        self._hotkey_pause_started = None
        self._hotkey_paused_total = 0.0
        self._hotkey_resume_generation = 0
        self._stop_requested = threading.Event()

        def on_press(key):
            if key in self._hotkey_down:
                return
            self._hotkey_down.add(key)
            try:
                if key == keyboard.Key.f11:
                    self._toggle_pause_hotkey()
                elif key == keyboard.Key.f12:
                    self._request_stop_hotkey()
            except Exception as e:
                self.log_warning(f"热键处理异常: {e}")

        def on_release(key):
            self._hotkey_down.discard(key)

        listener = keyboard.Listener(on_press=on_press, on_release=on_release)
        listener.daemon = True
        listener.start()
        self._hotkey_listener = listener
        self.log_info("热键已启用: F11 暂停/继续，F12 停止本次脚本（GUI保持打开）")

    def _stop_hotkeys(self):
        listener = getattr(self, "_hotkey_listener", None)
        self._hotkey_listener = None
        if listener is not None:
            try:
                listener.stop()
            except Exception:
                pass
        self._hotkey_down = set()

    def _release_mouse_for_hotkey(self):
        try:
            from pynput.mouse import Button, Controller

            controller = Controller()
            controller.release(Button.left)
        except Exception as e:
            self.log_warning(f"热键松开左键失败: {e}")

    def _toggle_pause_hotkey(self):
        if getattr(self, "_stop_requested", None) is not None and self._stop_requested.is_set():
            return
        if not self._hotkey_paused:
            self._hotkey_paused = True
            self._hotkey_pause_started = time.monotonic()
            # Release held basic-attack button immediately; resume re-holds it.
            self._release_mouse_for_hotkey()
            self.log_info("F11: 已暂停（松开鼠标左键）；再按 F11 继续")
            self.executor.pause()
        else:
            self._hotkey_paused = False
            if self._hotkey_pause_started is not None:
                self._hotkey_paused_total += time.monotonic() - self._hotkey_pause_started
                self._hotkey_pause_started = None
            self._hotkey_resume_generation += 1
            self.log_info("F11: 继续运行")
            self.executor.start()

    def _request_stop_hotkey(self):
        if getattr(self, "_stop_requested", None) is not None and self._stop_requested.is_set():
            return
        self._stop_requested.set()
        self._release_mouse_for_hotkey()
        was_paused = getattr(self, "_hotkey_paused", False)
        self._hotkey_paused = False
        if self._hotkey_pause_started is not None:
            self._hotkey_paused_total += time.monotonic() - self._hotkey_pause_started
            self._hotkey_pause_started = None
        if was_paused or getattr(self.executor, "paused", False):
            try:
                self.executor.start()
            except Exception:
                pass
        # F12 stops only this task. Do NOT call executor.stop(): GUI/runtime must
        # stay open so the user can edit settings or start again.
        self.log_info("F12: 收到停止指令，已松开鼠标，正在停止本次修身之路（不关闭GUI）…")

    def _paused_seconds(self):
        total = getattr(self, "_hotkey_paused_total", 0.0)
        started = getattr(self, "_hotkey_pause_started", None)
        if started is not None:
            total += time.monotonic() - started
        return total

    def _check_stop(self):
        event = getattr(self, "_stop_requested", None)
        if event is not None and event.is_set():
            raise HeroCultivationStopped("F12 用户停止运行")

    # ------------------------------------------------------------------ config
    def refresh_character_options(self):
        """Refresh 主战/援助 dropdown options after 『角色管理』 saves characters."""
        names = list(candidate_character_names())
        assist_options = [ASSIST_NONE] + names
        config_type = getattr(self, "config_type", None)
        if isinstance(config_type, dict):
            main_entry = config_type.get("主战角色")
            if isinstance(main_entry, dict):
                main_entry["options"] = names
            for key in ("援助角色1", "援助角色2"):
                entry = config_type.get(key)
                if isinstance(entry, dict):
                    entry["options"] = assist_options
        description = getattr(self, "config_description", None)
        if isinstance(description, dict):
            description["主战角色"] = (
                "快捷编队的主战位（下拉选择，共 "
                f"{len(names)} 名官方/预告/自定义角色；当前："
                + "、".join(names)
                + "）"
            )

    def _team_settings(self):
        cfg = getattr(self, "config", None) or {}
        raw_main = cfg.get("主战角色", DEFAULT_MAIN)
        main = canonical_character(raw_main)
        if not main:
            raise RuntimeError(f"软件设置里的主战角色不受支持: {raw_main!r}")
        # 新版两个援助下拉（每项最多 1 名，天然限制最多 2 名援助）；旧版
        # 多选列表「援助角色」仍兼容读取，避免旧配置/脚本调用失效。
        if "援助角色1" in cfg or "援助角色2" in cfg:
            raw_assists = [cfg.get("援助角色1", ASSIST_NONE), cfg.get("援助角色2", ASSIST_NONE)]
        else:
            raw_assists = cfg.get("援助角色", DEFAULT_ASSISTS)
        if isinstance(raw_assists, str):
            raw_assists = re.split(r"[,，\n]", raw_assists)
        assists = []
        ignored = []
        for raw in raw_assists or []:
            if raw is None or str(raw).strip() in ("", *ASSIST_NONE_VALUES):
                continue
            name = canonical_character(raw)
            if not name:
                raise RuntimeError(f"软件设置里的援助角色不受支持: {raw!r}")
            if name == main or name in assists:
                ignored.append(name)
                continue
            assists.append(name)
        if len(assists) > 2:
            ignored.extend(assists[2:])
            assists = assists[:2]
        if ignored:
            self.log_warning(f"援助角色重复或超过2个，已忽略: {ignored}")
        return main, assists

    def _target_settings(self):
        """Return the single dungeon selected by road -> category -> level."""
        cfg = getattr(self, "config", None) or {}
        road = cfg.get("挑战道路", ROAD_OPTIONS[0])
        if road not in ROAD_CARDS:
            raise RuntimeError(
                f"挑战道路不受支持: {road!r}；可选 {list(ROAD_OPTIONS)}"
            )
        if road == "研武之路":
            category = cfg.get("研武大类", YANWU_CATEGORY)
            if category != YANWU_CATEGORY:
                raise RuntimeError(
                    f"研武大类不受支持: {category!r}；可选 {[YANWU_CATEGORY]}"
                )
            raw = cfg.get("研武关卡", YANWU_CARDS[0])
            target = canonical_target(raw)
            if target not in YANWU_CARDS:
                raise RuntimeError(
                    f"研武关卡不受支持: {raw!r}；可选 {list(YANWU_CARDS)}"
                )
            return [target]
        if road == "觅宝之路":
            category = cfg.get("觅宝大类", MIBAO_CATEGORY)
            if category != MIBAO_CATEGORY:
                raise RuntimeError(
                    f"觅宝大类不受支持: {category!r}；可选 {[MIBAO_CATEGORY]}"
                )
            raw = cfg.get("觅宝关卡", MIBAO_CARDS[0])
            target = canonical_target(raw)
            if target not in MIBAO_CARDS:
                raise RuntimeError(
                    f"觅宝关卡不受支持: {raw!r}；可选 {list(MIBAO_CARDS)}"
                )
            return [target]
        category = cfg.get("修身大类", XIUZHEN_CATEGORIES[0])
        if category not in CATEGORY_CARDS:
            raise RuntimeError(
                f"修身大类不受支持: {category!r}；可选 {list(XIUZHEN_CATEGORIES)}"
            )
        level_key = CATEGORY_LEVEL_KEYS[category]
        raw = cfg.get(level_key, CATEGORY_CARDS[category][0])
        target = canonical_target(raw)
        if target is None or target not in CATEGORY_CARDS[category]:
            raise RuntimeError(
                f"{category}关卡不受支持: {raw!r}；可选 {list(CATEGORY_CARDS[category])}"
            )
        return [target]

    def _max_runs(self):
        cfg = getattr(self, "config", None) or {}
        try:
            value = int(cfg.get("最大挑战次数", 0))
        except (TypeError, ValueError):
            value = 0
        return max(0, min(200, value))

    def _multiplier_policy(self):
        cfg = getattr(self, "config", None) or {}
        raw = cfg.get("奖励倍数策略", MULTIPLIER_AUTO)
        try:
            return normalize_multiplier_policy(raw)
        except ValueError:
            raise RuntimeError(f"奖励倍数策略不受支持: {raw!r}；可选 {list(MULTIPLIER_POLICIES)}")

    # -------------------------------------------------------------- OCR utils
    def _wait_text(self, predicate, timeout=12.0, interval=0.6, desc="页面"):
        started = time.monotonic()
        last_boxes, last_text = [], ""
        while True:
            self._check_stop()
            last_boxes = self._boxes()
            last_text = self._join(last_boxes)
            if predicate(last_boxes, last_text):
                return last_boxes
            if time.monotonic() - started - self._paused_seconds() >= timeout:
                raise RuntimeError(
                    f"等待{desc}超时，OCR: {last_text[:220]}"
                )
            self.sleep(interval)

    @staticmethod
    def _exact_boxes(boxes, wanted, where=None):
        wanted_norm = _norm(wanted)
        result = []
        for b in boxes:
            if _norm(getattr(b, "name", "")) != wanted_norm:
                continue
            if where is not None and not where(b):
                continue
            result.append(b)
        return result

    def _find_daily_pve_button(self, boxes):
        """在日常任务页找【冒险/行动力】描述同行的『立即前往』按钮。"""
        descs = []
        for b in boxes:
            name = getattr(b, "name", "") or ""
            if "冒险" not in name:
                continue
            if not any(k in name for k in ("行动力", "修身之路", "研武之路", "觅宝之路")):
                continue
            descs.append(b)
        buttons = [
            b for b in boxes
            if "立即前往" in (getattr(b, "name", "") or "") and b.x > self._dx(1600)
        ]
        scale = self._scale()
        pairs = []
        for b in buttons:
            cy = b.y + b.height / 2
            for d in descs:
                dy = d.y + d.height / 2
                if abs(cy - dy) <= max(28 * scale, 0.55 * max(b.height, d.height)):
                    pairs.append((d.y, b))
        if not pairs:
            return None
        pairs.sort(key=lambda item: item[0])
        return pairs[0][1]

    def _read_resources(self):
        """Read action power (x/100) and action-permit tickets from top HUD."""
        boxes = self.ocr(x=0.70, y=0.0, to_x=0.972, to_y=0.12) or []
        text = self._join(boxes)
        m = re.search(r"(\d{1,3})\s*/\s*(\d{1,3})", text)
        stamina = int(m.group(1)) if m else None
        tickets = None
        w = getattr(self, "width", None) or DESIGN_W
        for b in boxes:
            token = (getattr(b, "name", "") or "").strip()
            if b.x > w * 0.895 and re.fullmatch(r"\d{1,3}", token):
                tickets = int(token)
        return stamina, tickets, text

    # ------------------------------------------------------ cultivation entry
    def _recover_to_hub(self, attempts=16):
        """Like ensure_hub, but first exits leftover battle/settlement/roster overlays.

        ESC does not dismiss a battle settlement, so generic ensure_hub would
        spin there when an attempt starts just after the previous fight. If the
        task starts while a fight is still running (or paused on ESC settings),
        use the menu's bottom-right 退出战斗 + 确认, which returns 挑战失败.
        """
        self._enable_keep_on_top()
        for _ in range(attempts):
            boxes = self._dismiss_post_battle_notices()
            scene = self._scene(boxes)
            if scene == "hub":
                self.ensure_adventure_mode(boxes)
                return self._boxes()
            if scene == "battle":
                self.log_info("收尾: 检测到未打完的战斗，按 ESC 打开战斗设置")
                self._focus_game()
                self.send_key("esc", down_time=0.08)
                self.sleep(1.6)
                continue
            if scene == "battle_settings":
                text = _norm(self._join(boxes))
                if "确认退出" in text or "视为挑战失败" in text:
                    confirms = [
                        b for b in self._exact_boxes(boxes, "确认")
                        if b.x > (self.width or DESIGN_W) * 0.50
                    ]
                    self.log_info("残留战斗: 确认退出（本场记为挑战失败）")
                    if confirms:
                        self._tap_box(confirms[-1], wait=4.0)
                    else:
                        self._tap(1436, 908, wait=4.0)
                else:
                    exits = [
                        b for b in boxes
                        if "退出战斗" in _norm(getattr(b, "name", ""))
                        and b.x > (self.width or DESIGN_W) * 0.75
                    ]
                    self.log_info("残留战斗: 点击 ESC 设置页右下角『退出战斗』")
                    if exits:
                        self._tap_box(exits[-1], wait=1.6)
                    else:
                        self._tap(2269, 1308, wait=1.6)
                continue
            if scene == "unknown":
                # Loading/transition after exiting a battle: do not send ESC
                # blindly into an unknown modal; give the game a moment.
                self.sleep(1.5)
                continue
            if scene == "multiplier_dialog":
                self.log_info("收尾: 取消未确认的奖励倍数弹窗")
                self._tap(1120, 1007, wait=0.9)
                continue
            if scene == "battle_result":
                exits = [
                    b for b in self._exact_boxes(boxes, "退出")
                    if b.x > (self.width or DESIGN_W) * 0.70
                ]
                if exits:
                    self.log_info("收尾: 退出上一场战斗结算")
                    self._tap_box(exits[-1], wait=2.0)
                    continue
                # OCR miss fallback: button is fixed at bottom-right.
                self._tap(2260, 1310, wait=2.0)
                continue
            try:
                self.ensure_in_front()
            except Exception as e:
                self.log_info(f"ensure_in_front skipped: {e}")
            self.sleep(0.2)
            self._focus_game()
            self.send_key("esc")
            self.sleep(1.2)
        boxes = self._boxes()
        scene = self._scene(boxes)
        if scene == "hub":
            self.ensure_adventure_mode(boxes)
            return self._boxes()
        raise RuntimeError(f"无法返回主界面，当前画面[{scene}]，OCR: {self._join(boxes)[:180]}")

    def _dismiss_post_battle_notices(self, max_clicks=4):
        """Dismiss full-screen level-up notices, which need one click to continue."""
        boxes = self._boxes()
        for _ in range(max_clicks):
            text = self._join(boxes)
            if not any(k in text for k in ("冒险等级提升", "点击继续")):
                return boxes
            self.log_info("识别到『冒险等级提升/点击继续』提示，点击一下继续")
            self._tap(1280, 720, wait=1.8)
            boxes = self._boxes()
        return boxes

    def _enter_cultivation_from_hub(self, road="修身之路"):
        """主界面右下角『启程』→ 冒险地图 → 成长 → 指定道路（修身/研武/觅宝）。

        实测日常任务推进到一半（如行动力 10/20）时同行的『立即前往』会点不动；
        大厅『启程』始终能进冒险副本，因此作为稳定入口。日常页只用于识别/回归，
        不再依赖它的按钮可点性。
        """
        boxes = self._recover_to_hub()
        entries = [
            b for b in self._exact_boxes(boxes, "启程")
            if b.x > (self.width or DESIGN_W) * 0.75
            and b.y > (self.height or DESIGN_H) * 0.80
        ]
        if entries:
            self.log_info("从大厅右下角『启程』进入冒险副本（日常进度过半时仍可用）")
            self._tap_box(entries[0], wait=2.6)
        else:
            self.log_info("OCR未定位启程按钮，使用已实测的大厅右下角坐标")
            self._tap(2300, 1325, wait=2.6)
        boxes = self._wait_text(
            lambda b, t: self._scene(b) == "adventure_map",
            timeout=12,
            desc="冒险地图（启程后的 PvE 副本页）",
        )
        text = self._join(boxes)
        if road not in text:
            self.log_info("冒险地图: 点击右下角成长图标")
            self._tap(2062, 1250, wait=1.8)
            boxes = self._wait_text(
                lambda _b, t: "修身之路" in t and "研武之路" in t,
                timeout=8,
                desc="成长面板",
            )
        rows = [b for b in boxes if road in (getattr(b, "name", "") or "")]
        if not rows:
            raise RuntimeError(f"找不到{road}入口；OCR: {self._join(boxes)[:220]}")
        h = getattr(self, "height", None) or DESIGN_H
        row_cy = rows[0].y + rows[0].height / 2
        self._tap(2200, int(round(row_cy * DESIGN_H / h)), wait=2.2)
        self._wait_text(
            lambda b, t: self._scene(b) == "cultivation_overview",
            timeout=10,
            desc=f"{road}总览",
        )
        self.log_info(f"已进入: 冒险 → 成长 → {road}")

    def _open_target_card(self, target):
        """From overview (or current detail) open category and click target card."""
        cat = category_for_target(target)
        boxes, sc = None, "unknown"
        for _ in range(5):
            boxes = self._dismiss_post_battle_notices()
            sc = self._scene(boxes)
            if sc in ("cultivation_detail", "cultivation_overview"):
                break
            self.sleep(0.7)
        if sc == "cultivation_detail":
            self._focus_game()
            self.send_key("esc")
            self.sleep(1.4)
            boxes = self._dismiss_post_battle_notices()
            sc = self._scene(boxes)
        if sc != "cultivation_overview":
            raise RuntimeError(
                f"不在副本道路总览，当前[{sc}]，OCR: {self._join(boxes)[:180]}"
            )
        if cat in ("研武之路", "觅宝之路"):
            self._open_carousel_card(target, boxes, cat)
            return
        labels = [
            b for b in boxes
            if _norm(b.name) == _norm(cat)
        ]
        if not labels:
            raise RuntimeError(f"总览未识别到副本入口 {cat!r}，OCR: {self._join(boxes)[:220]}")
        self.log_info(f"识别到副本分支 {cat}，点击进入")
        self._tap(*CATEGORY_TAP[cat], wait=2.0)
        cat_norm = _norm(cat)

        def detail_ready(candidate_boxes, _text):
            if self._scene(candidate_boxes) != "cultivation_detail":
                return False
            height = getattr(self, "height", None) or DESIGN_H
            return any(
                _norm(getattr(x, "name", "")) == cat_norm and x.y < height * 0.35
                for x in candidate_boxes
            )

        boxes = self._wait_text(
            detail_ready,
            timeout=10,
            desc=f"{cat}副本页",
        )
        cards_here = self._cards_on_detail(boxes)
        expected = set(CATEGORY_CARDS[cat])
        missing = sorted(expected - set(cards_here))
        if missing:
            raise RuntimeError(f"{cat} 页面未识别到卡片 {missing}；OCR: {self._join(boxes)[:260]}")
        wanted_norm = _norm(target)
        found = cards_here.get(wanted_norm)
        if found is None:
            raise RuntimeError(
                f"{cat} 页面未识别到目标 {target!r}，已识别: {list(cards_here.values())}"
            )
        h = getattr(self, "height", None) or DESIGN_H
        cx = int(found.x + found.width / 2)
        # 点击卡片中部，避开可能变化的标题字形；横向由识别到的标题锚定。
        cy = int(round(500 * h / DESIGN_H))
        self._focus_game()
        self.click(cx, cy)
        self.sleep(1.1)
        self.log_info(f"已选择副本: {target}")

    def _cards_on_detail(self, boxes):
        """Return normalized card title -> OCR box for the current category."""
        h = getattr(self, "height", None) or DESIGN_H
        result = {}
        for b in boxes:
            name = _norm(getattr(b, "name", ""))
            if name in _TARGET_LOOKUP and b.y > h * 0.45 and b.y < h * 0.72:
                result[name] = b
        return result

    def _visible_carousel_cards(self, boxes, card_names):
        """Return normalized road titles in the bottom horizontal carousel."""
        h = getattr(self, "height", None) or DESIGN_H
        wanted = {_norm(name) for name in card_names}
        result = {}
        for b in boxes:
            name = _norm(getattr(b, "name", ""))
            if name in wanted and b.y > h * 0.76:
                result[name] = b
        return result

    def _visible_yanwu_cards(self, boxes):
        """Return normalized training-road titles in the bottom horizontal carousel."""
        return self._visible_carousel_cards(boxes, YANWU_CARDS)

    def _visible_mibao_cards(self, boxes):
        """Return normalized treasure-road titles in the bottom horizontal carousel."""
        return self._visible_carousel_cards(boxes, MIBAO_CARDS)

    def _open_yanwu_card(self, target, boxes):
        """Backward-compatible wrapper for the training-road carousel."""
        return self._open_carousel_card(target, boxes, "研武之路")

    def _open_mibao_card(self, target, boxes):
        """Open one of the five 觅宝之路 cards from its carousel overview."""
        return self._open_carousel_card(target, boxes, "觅宝之路")

    def _open_carousel_card(self, target, boxes, road):
        """Locate one of five cards in a road's horizontal carousel and open detail.

        The carousel shows four titles at a time. Wheel-up (positive scroll_amount)
        moves the list right to reveal the fifth card; wheel-down resets to the left end.
        研武之路 and 觅宝之路 share the same layout and interaction.
        Selection only opens detail; it does not spend stamina or enter combat.
        """
        wanted = _norm(target)
        card_names = ROAD_CARDS[road]
        self._focus_game()
        self._scroll(1800, 1280, -20)
        self.sleep(0.8)
        found = None
        found_boxes = None
        for attempt in range(7):
            found_boxes = self._boxes()
            if self._scene(found_boxes) != "cultivation_overview":
                raise RuntimeError(
                    f"查找{road}卡片时离开总览，OCR: {self._join(found_boxes)[:200]}"
                )
            visible = self._visible_carousel_cards(found_boxes, card_names)
            found = visible.get(wanted)
            if found is not None:
                break
            if attempt < 6:
                self._focus_game()
                self._scroll(1800, 1280, 5)
                self.sleep(0.8)
        if found is None:
            raise RuntimeError(
                f"{road}总览未识别到 {target!r}；可见卡片: "
                f"{list(self._visible_carousel_cards(found_boxes or [], card_names).values())}；"
                f"OCR: {self._join(found_boxes or [])[:240]}"
            )
        cx = int(found.x + found.width / 2)
        cy = int(found.y + found.height / 2)
        self._focus_game()
        self.click(cx, cy)
        self.log_info(f"{road}卡片: 识别到 {target} @({cx},{cy})，打开详情")

        def detail_ready(_candidate_boxes, text):
            normalized = _norm(text)
            return (
                wanted in normalized
                and ("异人等级推荐" in normalized or "异人推荐等级" in normalized)
                and "难度" in normalized
                and "请选择本场奖励倍数" not in normalized
            )

        boxes = self._wait_text(detail_ready, timeout=8.0, interval=0.5, desc=f"{target}详情")
        self.log_info(f"已选择副本: {target}")
        return boxes

    # --------------------------------------------------------------- multiplier
    def _read_multiplier_dialog(self):
        dlg_boxes = self.ocr(x=0.29, y=0.30, to_x=0.70, to_y=0.68) or []
        text = self._join(dlg_boxes)
        info = parse_multiplier_ocr(text)
        if info["multiplier"] is None:
            # 720p~1080p 整框 OCR 经常漏检宽黑条正中的细体单字「1」；
            # 单独对倍率数值条重跑一次局部 OCR 可稳定读出。
            bar_boxes = self.ocr(x=0.38, y=0.36, to_x=0.68, to_y=0.425) or []
            bar_text = self._join(bar_boxes)
            bar_value = parse_multiplier_bar_ocr(bar_text)
            if bar_value is not None:
                info["multiplier"] = bar_value
                text = f"{text} [倍率栏:{bar_text}]" if text else f"[倍率栏:{bar_text}]"
        return info, text

    def _set_max_multiplier(self, category, stamina, tickets):
        """Choose multiplier by configured policy and verify displayed costs.

        auto: use the game's max control (highest affordable multiplier).
        x1:   never press max; keep/default x1, decrement if a previous choice
              persisted, then confirm only when OCR reads multiplier == 1.
        修身 x1=行动力1；研武/觅宝 x1=行动力3，其余倍率均按各自基数递增。
        """
        policy = self._multiplier_policy()
        self._tap(1910, 1305, wait=1.0)
        self._wait_text(
            lambda _b, t: "请选择本场奖励倍数" in t,
            timeout=6,
            desc="奖励倍数弹窗",
        )

        def read_dialog():
            info, dlg_text = self._read_multiplier_dialog()
            if info["multiplier"] is None:
                minus_state = multiplier_minus_button_state(getattr(self, "frame", None))
                inferred = infer_x1_multiplier(category, info, dlg_text, minus_state=minus_state)
                if inferred == 1:
                    info = dict(info, multiplier=1)
                    self.log_info(
                        "奖励倍数弹窗漏检倍率数字「1」，按减号置灰/1倍行动力且无特许消耗兜底判定为 x1"
                    )
            return info, dlg_text

        if policy == "auto":
            self._tap(1705, 640, wait=0.8)
            # Dialog text only: avoids reward names/icons behind the mask.
            info, dlg_text = read_dialog()
            if info["multiplier"] is None:
                self._tap(1705, 640, wait=0.6)
                info, dlg_text = read_dialog()
        else:
            # Only x1: do NOT click the max button. Normally the dialog opens
            # at x1 already; if a higher value persisted, decrement explicitly.
            info, dlg_text = read_dialog()
            for _ in range(3):
                if info["multiplier"] is not None:
                    break
                self.sleep(0.4)
                info, dlg_text = read_dialog()
            for _ in range(30):
                if info["multiplier"] == 1:
                    break
                self._tap(985, 640, wait=0.35)
                info, dlg_text = read_dialog()
        value = info["multiplier"]
        if value is None:
            self._tap(1120, 1007, wait=0.8)
            raise RuntimeError(f"奖励倍数弹窗未能识别倍率数值: {dlg_text[:220]}")
        if policy == "x1" and value != 1:
            self._tap(1120, 1007, wait=0.8)
            raise RuntimeError(f"倍数策略仅x1，但未能把弹窗降到x1（读到x{value}）: {dlg_text[:180]}")
        if value <= 0:
            self._tap(1120, 1007, wait=0.8)
            return None
        resolved, cost_warning = resolve_multiplier_cost(category, value, info)
        action_cost = resolved["action_cost"]
        ticket_cost = resolved["ticket_cost"]
        if cost_warning:
            self.log_warning(
                f"奖励倍数弹窗费用识别异常（{cost_warning}），按道路/倍率规则修正为 "
                f"行动力{action_cost}、行动特许{ticket_cost}；OCR: {dlg_text[:160]}"
            )
        affordable = value > 0 and action_cost is not None and stamina >= action_cost
        if affordable and ticket_cost > 0:
            affordable = tickets is not None and tickets >= ticket_cost
        if not affordable:
            self.log_info(
                f"资源不足，跳过本场: 选择 x{value} 需行动力{action_cost}"
                + (f"、行动特许{ticket_cost}" if ticket_cost > 0 else "")
                + f"；当前行动力{stamina}、行动特许{tickets}"
            )
            self._tap(1120, 1007, wait=0.8)
            return None
        self._tap(1440, 1006, wait=1.0)
        after = self._join(self._boxes())
        m = re.search(r"奖励倍数\s*[xX×]?\s*(\d+)", after)
        shown = int(m.group(1)) if m else None
        if shown is not None and shown != value:
            self.log_warning(f"奖励倍数确认后界面为 x{shown}，弹窗读到 x{value}")
            if policy == "x1":
                raise RuntimeError(f"倍数策略仅x1，但确认后界面显示x{shown}")
        mode = "仅x1（未调用最大按钮）" if policy == "x1" else "自动取最高可用"
        self.log_info(
            f"奖励倍数: {mode} x{value}（行动力-{action_cost}"
            + (f"，行动特许-{ticket_cost}" if ticket_cost > 0 else "")
            + "）"
        )
        return {"multiplier": value, "action_cost": action_cost, "ticket_cost": ticket_cost}

    # --------------------------------------------------------------- difficulty
    def _difficulty_entries(self, boxes):
        """Parse dropdown OCR rows -> list of (number, box) below the header."""
        h = getattr(self, "height", None) or DESIGN_H
        rows = []
        # 顶部当前难度（约 y=246）与第一行（约 y=302）只隔56px；排除顶部
        # 标题/当前值，否则WGC OCR会把顶部难度1也当成下拉项而不展开列表。
        threshold = h * 0.19
        for b in boxes:
            name = _norm(getattr(b, "name", ""))
            m = re.fullmatch(r"难度(\d+)(?:未解锁|未开放|锁定|已解锁|已开放|可用)?", name)
            if not m:
                continue
            if b.y + b.height / 2 <= threshold:
                continue
            rows.append((int(m.group(1)), b))
        # One row per number: repeated OCR tokens/top header are discarded in
        # favour of the lowest (dropdown list) occurrence.
        by_number = {}
        for n, b in rows:
            if n not in by_number or b.y > by_number[n].y:
                by_number[n] = b
        return sorted(by_number.items(), key=lambda item: item[0])

    def _is_difficulty_locked(self, box, boxes=None):
        """Prefer explicit OCR words; fall back to the exported lock icon template.

        Examples: OCR「难度3未解锁」or a nearby「未解锁」token is locked;
        「难度2已解锁/可用」is available without image matching. Current game
        rows mostly show only a lock glyph, so the template remains the fallback
        and is still validated against the real fixtures.
        """
        name = _norm(getattr(box, "name", ""))
        if any(k in name for k in ("未解锁", "未开放", "锁定", "尚未解锁", "不可挑战")):
            return True
        if any(k in name for k in ("已解锁", "已开放", "可用")):
            return False
        if boxes:
            scale = self._scale()
            w, _h = self._frame_size()
            cy = box.y + getattr(box, "height", 0) / 2
            tolerance = max(24.0 * scale, getattr(box, "height", 0) * 0.9)
            for other in boxes:
                if other is box:
                    continue
                other_name = _norm(getattr(other, "name", ""))
                if not any(k in other_name for k in ("未解锁", "未开放", "锁定", "尚未解锁", "不可挑战")):
                    continue
                ocy = other.y + getattr(other, "height", 0) / 2
                if abs(ocy - cy) <= tolerance and abs(getattr(other, "x", 0) - box.x) <= w * 0.12:
                    return True
        scale = self._scale()
        roi = Box(
            max(0, int(round(box.x - 18 * scale))),
            max(0, int(round(box.y - 12 * scale))),
            int(round(92 * scale)),
            max(int(round(box.height + 24 * scale)), int(round(48 * scale))),
            name="difficulty_lock_roi",
        )
        # 高分辨率缩到 720p 后锁图标仅约 12px；实测各分辨率最低置信度约 0.92。
        return self.find_one("difficulty_lock", threshold=0.88, box=roi) is not None

    def _difficulty_scan(self, boxes=None):
        boxes = self._boxes() if boxes is None else boxes
        entries = self._difficulty_entries(boxes)
        if not entries:
            self._tap(2280, 233, wait=0.9)
            boxes = self._boxes()
            entries = self._difficulty_entries(boxes)
        if not entries:
            entries = self._difficulty_entries(boxes)
        scanned = []
        for number, box in sorted(entries, key=lambda x: x[0]):
            locked = self._is_difficulty_locked(box, boxes)
            scanned.append({"number": number, "box": box, "locked": locked})
        return boxes, scanned

    def _select_difficulty(self):
        boxes, entries = self._difficulty_scan()
        if not entries:
            raise RuntimeError(f"难度下拉未识别到任何难度项；OCR: {self._join(boxes)[:220]}")
        state = "，".join(f"难度{x['number']}={'锁' if x['locked'] else '可用'}" for x in entries)
        self.log_info(f"难度识别: {state}")
        highest = highest_unlocked_difficulty(entries)
        if highest is None:
            raise RuntimeError("难度下拉没有识别到任何未锁定的难度")
        choice = next(x for x in entries if x["number"] == highest)
        self._tap_box(choice["box"], wait=1.0)
        after = self._join(self._boxes())
        if not re.search(rf"难度\s*{highest}(?!\d)", after):
            raise RuntimeError(f"选择最高可用难度 {highest} 后界面未确认；OCR: {after[:180]}")
        # Dropdown should be closed now (only one 难度 token in header/current).
        self.log_info(f"难度: 选择当前可打的最高未锁难度 {highest}")
        return highest

    # ------------------------------------------------------------ roster / team
    def _roster_roi(self):
        # Covers the whole multi-row 『选择异人』 grid (8 columns x up to 3 rows).
        return self.box_of_screen(0.07, 0.155, 0.90, 0.86, name="roster_roi")

    def _formation_support_roi(self):
        return self.box_of_screen(0.765, 0.27, 0.955, 0.56, name="formation_support_roi")

    def _detect_avatars(self, frame=None, threshold=0.92, roi=None):
        frame = self.frame if frame is None else frame
        if roi is None:
            # On the 阵容 screen (after selecting a team) no roster grid is shown,
            # but the right-side 援助位 portraits can match avatar templates. Guard
            # the default roster ROI so they are never mistaken for roster slots.
            if frame is not None and not detect_roster_avatars(frame):
                return {}
            roi = self._roster_roi()
        found = {}
        for canonical, feature in AVATAR_FEATURES.items():
            box = self.find_one(feature, threshold=threshold, box=roi, frame=frame)
            if box is not None:
                found[canonical] = box
        # 补充内置头像模板（assets/avatars/，含柳妍妍/张灵玉/如花（火器）/薛幡及常见替换立绘）。
        frame = self.frame if frame is None else frame
        if frame is not None:
            found.update(
                match_builtin_extra_avatars(
                    frame,
                    roi,
                    threshold=min(threshold, 0.90),
                    existing=set(found),
                    existing_boxes=list(found.values()),
                )
            )
        # 用户在『角色管理』录入的自定义头像模板（configs/characters/）。
        # 已被内置模板命中的头像/名字不再重复分配，避免同一头像出现两个角色名。
        if frame is not None:
            found.update(
                match_custom_avatars(
                    frame,
                    roi,
                    existing=set(found),
                    existing_boxes=list(found.values()),
                )
            )
        return found

    def _support_slots_filled(self, frame=None):
        """True when both 援助位 cards visibly contain portraits (not + placeholders)."""
        import numpy as np

        frame = self.frame if frame is None else frame
        if frame is None:
            return False
        h, w = frame.shape[:2]
        roi = frame[int(h * 0.285):int(h * 0.545), int(w * 0.79):int(w * 0.94), :3]
        if roi.size == 0:
            return False
        lum = roi.astype(np.float32).mean(axis=2)
        # Measured 2560x1440 fixtures: filled ≈17% pixels brighter than 75,
        # empty support placeholders ≈0.2%. Threshold 6% leaves wide margin.
        return float((lum > 75).mean()) > 0.06

    def _formation_ready_matching(self, boxes, main, assists):
        """Fast path: configured main name + both configured assist portraits present."""
        if len(assists) != 2:
            return False
        joined = _norm(self._join(boxes))
        main_names = (main, *SAME_CHARACTER_AVATARS.get(main, ()))
        if not any(_norm(n) in joined for n in main_names):
            return False
        if not self._support_slots_filled():
            return False
        found = self._detect_avatars(frame=self.frame, roi=self._formation_support_roi())
        return {_avatar_equiv_name(n) for n in found} == {
            _avatar_equiv_name(n) for n in assists
        }

    @staticmethod
    def _extract_roster_badges(boxes, width=DESIGN_W, height=DESIGN_H):
        """Extract all OCR 主战/援助 badges across the full multi-row roster grid."""
        badges = []
        for b in boxes or ():
            if not (hasattr(b, "x") and hasattr(b, "y")):
                continue
            raw = re.sub(r"\s+", "", getattr(b, "name", "") or "")
            if len(raw) > 6:
                continue
            role = "主战" if "主战" in raw else ("援助" if "援助" in raw else None)
            if role is None:
                continue
            cx = b.x + getattr(b, "width", 0) / 2
            # Covers rows 1..3 of the 『选择异人』 grid (row 1 ≈0.177, row 2 ≈0.403, row 3 ≈0.628).
            if not (width * 0.07 < cx < width * 0.90 and height * 0.14 < b.y < height * 0.85):
                continue
            badges.append((role, b))
        return badges

    @staticmethod
    def _match_badge_to_avatar(badge_box, avatars, width=DESIGN_W, height=DESIGN_H):
        """Match a 主战/援助 badge to its own portrait in 2D (both X and Y).

        On every row (measured on 1080p/1440p real screenshots), the badge sits
        at the upper-right of its card:
          badge_cx - avatar_cx ≈ +42..+60 design px
          avatar_cy - badge_cy ≈ +119..+130 design px
        Neighboring columns are ±260 design px away and neighboring rows are
        -197 / +445 design px away, so requiring both X and Y proximity prevents
        a row-1 badge on an unrecognized character from matching row-2 below it.
        """
        if not avatars:
            return None
        sx = (width or DESIGN_W) / DESIGN_W
        sy = (height or DESIGN_H) / DESIGN_H
        bcx = badge_box.x + getattr(badge_box, "width", 0) / 2
        bcy = badge_box.y + getattr(badge_box, "height", 0) / 2
        best_name = None
        best_score = None
        for name, av in avatars.items():
            acx = av.x + getattr(av, "width", 0) / 2
            acy = av.y + getattr(av, "height", 0) / 2
            dx = (bcx - acx) / sx
            dy = (acy - bcy) / sy
            if abs(dx) > 125.0 or not (40.0 <= dy <= 215.0):
                continue
            score = (dx - 50.0) ** 2 + (dy - 125.0) ** 2
            if best_score is None or score < best_score:
                best_score = score
                best_name = name
        return best_name

    @staticmethod
    def _badge_card_box(badge_box, role, width=DESIGN_W, height=DESIGN_H):
        """Estimate the clickable portrait rectangle directly beneath a role badge."""
        sx = (width or DESIGN_W) / DESIGN_W
        sy = (height or DESIGN_H) / DESIGN_H
        bcx = badge_box.x + getattr(badge_box, "width", 0) / 2
        bcy = badge_box.y + getattr(badge_box, "height", 0) / 2
        cx = int(round(bcx - 50.0 * sx))
        cy = int(round(bcy + 125.0 * sy))
        pw = max(4, int(round(155.0 * sx)))
        ph = max(4, int(round(175.0 * sy)))
        return Box(max(0, cx - pw // 2), max(0, cy - ph // 2), pw, ph, name=f"unmatched_{role}")

    @staticmethod
    def _unmatched_roster_badges(task_like, boxes, avatars):
        """Badges on the roster grid that do not match any recognized portrait."""
        w = getattr(task_like, "width", None) or DESIGN_W
        h = getattr(task_like, "height", None) or DESIGN_H
        unmatched = []
        for role, badge in HeroCultivationTask._extract_roster_badges(boxes, w, h):
            if HeroCultivationTask._match_badge_to_avatar(badge, avatars, w, h) is None:
                unmatched.append((role, badge))
        return unmatched

    def _roster_roles(self, boxes=None, avatars=None):
        """Map OCR 主战/援助 badges across all rows to their own recognized portrait."""
        boxes = self._boxes() if boxes is None else boxes
        avatars = self._detect_avatars() if avatars is None else avatars
        roles = {}
        if not avatars:
            return roles
        w = getattr(self, "width", None) or DESIGN_W
        h = getattr(self, "height", None) or DESIGN_H
        for role, badge in self._extract_roster_badges(boxes, w, h):
            matched = self._match_badge_to_avatar(badge, avatars, w, h)
            if matched is not None:
                roles[matched] = role
        return roles

    def _click_avatar(self, box, wait=0.65):
        self._focus_game()
        self.click(int(box.x + box.width / 2), int(box.y + box.height / 2))
        self.sleep(wait)

    def _configure_team(self, main, assists):
        """在快捷编队界面清空旧选择并按 主战→援助 的顺序重新选择。"""
        self.log_info(f"角色识别: 配置阵容 主战={main} 援助={assists}")
        desired = [main] + list(assists)
        # Pre-check before clearing: if a configured character has neither a
        # recognized portrait on screen nor any built-in/custom template, fail
        # immediately without wiping out the user's existing formation.
        initial_avatars = self._detect_avatars(frame=self.frame)
        missing_templates = [
            name for name in desired
            if _resolve_avatar_box(initial_avatars, name)[1] is None
            and not has_avatar_template(name, extra_names=SAME_CHARACTER_AVATARS.get(name, ()))
        ]
        if missing_templates:
            raise RuntimeError(
                f"快捷编队无法识别角色 {missing_templates}：暂无内置或自定义头像模板。"
                f"请先在软件左侧『角色管理』页录入头像，或在任务设置中更换已录入角色"
                f"（当前已识别: {list(initial_avatars)}）"
            )

        # Clear all currently assigned characters across all rows, including
        # unrecognized characters whose cards still hold a 主战/援助 badge.
        w = getattr(self, "width", None) or DESIGN_W
        h = getattr(self, "height", None) or DESIGN_H
        roles = {}
        unmatched = []
        for _ in range(10):
            boxes = self._boxes()
            avatars = self._detect_avatars(frame=self.frame)
            roles = self._roster_roles(boxes, avatars)
            unmatched = HeroCultivationTask._unmatched_roster_badges(self, boxes, avatars)
            if not roles and not unmatched:
                break
            assist_role = next((n for n, r in roles.items() if r == "援助"), None)
            assist_unmatched = next(((r, b) for r, b in unmatched if r == "援助"), None)
            if assist_role is not None:
                if assist_role not in avatars:
                    raise RuntimeError(f"无法定位已选角色头像 {assist_role}")
                self._click_avatar(avatars[assist_role])
            elif assist_unmatched is not None:
                role, badge = assist_unmatched
                self.log_info(f"快捷编队: 清空未录入角色的已选状态（{role}）")
                self._click_avatar(HeroCultivationTask._badge_card_box(badge, role, w, h))
            elif roles:
                name = next(iter(roles))
                if name not in avatars:
                    raise RuntimeError(f"无法定位已选角色头像 {name}")
                self._click_avatar(avatars[name])
            else:
                role, badge = unmatched[0]
                self.log_info(f"快捷编队: 清空未录入角色的已选状态（{role}）")
                self._click_avatar(HeroCultivationTask._badge_card_box(badge, role, w, h))
        else:
            detail = f"{roles}"
            if unmatched:
                detail += f"；未识别角色徽标: {[r for r, _b in unmatched]}"
            raise RuntimeError(f"快捷编队清空旧阵容失败，仍有: {detail}")

        for index, name in enumerate(desired):
            boxes = self._boxes()
            avatars = self._detect_avatars(frame=self.frame)
            avatar_name, box = _resolve_avatar_box(avatars, name)
            if box is None:
                raise RuntimeError(
                    f"快捷编队名单未识别到角色 {name}（如已更换立绘/未录入模板，请到左侧『角色管理』录入）；"
                    f"已识别: {list(avatars)}"
                )
            if avatar_name != name:
                self.log_info(f"名单中仅识别到同角色形态 {avatar_name}，用于替代 {name}")
            self._click_avatar(box, wait=0.75)
            # Re-read OCR + templates after each pick; roster order can change.
            roles = {}
            for _ in range(3):
                boxes = self._boxes()
                avatars = self._detect_avatars(frame=self.frame)
                roles = self._roster_roles(boxes, avatars)
                expected_role = "主战" if index == 0 else "援助"
                if roles.get(avatar_name) == expected_role:
                    break
                self.sleep(0.35)
            expected_role = "主战" if index == 0 else "援助"
            if roles.get(avatar_name) != expected_role:
                raise RuntimeError(
                    f"选择 {name} 后未识别为{expected_role}；当前角色: {roles}"
                )

        boxes = self._boxes()
        avatars = self._detect_avatars(frame=self.frame)
        roles = self._roster_roles(boxes, avatars)
        unmatched = HeroCultivationTask._unmatched_roster_badges(self, boxes, avatars)
        got_main = [_avatar_equiv_name(n) for n, r in roles.items() if r == "主战"]
        got_assists = [_avatar_equiv_name(n) for n, r in roles.items() if r == "援助"]
        want_main = _avatar_equiv_name(main)
        want_assists = {_avatar_equiv_name(n) for n in assists}
        if (
            got_main != [want_main]
            or set(got_assists) != want_assists
            or len(roles) != len(desired)
            or unmatched
        ):
            extra = f"；额外未识别徽标: {[r for r, _b in unmatched]}" if unmatched else ""
            raise RuntimeError(
                f"快捷编队校验失败: 期望 主战[{main}] 援助{assists}，实际 {roles}{extra}"
            )
        self.log_info(f"快捷编队校验通过: {roles}")
        self._tap(2290, 1310, wait=1.6)

    # ------------------------------------------------------------------ battle
    def _combat_loop(self, timeout=175.0):
        """Hold basic attack and weave timed skill/assist presses until result."""
        px, py = self._px(1280, 720)
        started = time.monotonic()
        i = 0
        last_wave = None
        result = None
        self.log_info("战斗: 按住普攻（自动连段），按节奏穿插 Q/E/R/C/1/2")
        self._focus_game()
        self.mouse_down(px, py)
        resume_generation = getattr(self, "_hotkey_resume_generation", 0)
        try:
            while time.monotonic() - started - self._paused_seconds() < timeout:
                self._check_stop()
                if getattr(self, "_hotkey_paused", False):
                    # F11 may arrive just after/before executor.sleep starts.
                    # It has already released LMB in the listener thread.
                    self.sleep(0.05)
                    continue
                current_generation = getattr(self, "_hotkey_resume_generation", 0)
                if current_generation != resume_generation:
                    resume_generation = current_generation
                    # Resume after F11: re-acquire foreground and hold LMB again.
                    self._focus_game()
                    self.mouse_down(px, py)
                if i and i % 36 == 0:
                    # Some overlays return focus to a system window; restore it
                    # without releasing the held attack button.
                    self._focus_game()
                # Rhythm validated in the live level-10 异人经验 fight: held LMB
                # chains the five-hit combo while skills and assists fire as ready.
                if i % 10 == 0:
                    self.send_key("q", down_time=0.06)
                if i % 10 in (3, 6):
                    self.send_key("q", down_time=0.06)
                if i % 15 == 2:
                    self.send_key("e", down_time=0.06)
                if i % 15 in (5, 9):
                    self.send_key("e", down_time=0.06)
                if i % 8 == 0:
                    self.send_key("r", down_time=0.06)
                if i % 20 == 7:
                    self.send_key("c", down_time=0.06)
                if i % 12 == 0:
                    self.send_key("1", down_time=0.06)
                if i % 12 == 5:
                    self.send_key("2", down_time=0.06)
                i += 1
                self.sleep(0.045)
                if i % 6 == 0:
                    status_boxes = self.ocr(x=0.0, y=0.0, to_x=0.46, to_y=0.36) or []
                    text = self._join(status_boxes)
                    if "挑战成功" in text:
                        result = "success"
                        break
                    if "挑战失败" in text:
                        result = "failure"
                        break
                    if "显示设置" in text or ("退出战斗" in text and "当前波次" not in text):
                        # The ESC settings overlay pauses battle. Release the
                        # held attack, wait 2s, press ESC to resume, re-hold.
                        self.log_info("战斗中检测到 ESC 设置界面：等待2秒后按 ESC 继续战斗")
                        self.mouse_up()
                        self.sleep(2.0)
                        self._focus_game()
                        self.send_key("esc", down_time=0.08)
                        self.sleep(1.0)
                        self._focus_game()
                        self.mouse_down(px, py)
                        continue
                    m = re.search(r"当前波次\s*(\d+)\s*/\s*(\d+)", text)
                    if m and m.group(0) != last_wave:
                        last_wave = m.group(0)
                        self.log_info(f"战斗进度: {last_wave}")
                    if i and i % 198 == 0:
                        self.log_info(
                            f"战斗输出中（已 {time.monotonic() - started - self._paused_seconds():.0f}s），"
                            f"OCR: {text[:120]}"
                        )
        except HeroCultivationStopped:
            result = "stopped"
        finally:
            self.mouse_up()
        self._last_battle_result = result
        elapsed = time.monotonic() - started - self._paused_seconds()
        self.log_info(f"战斗结果: {result or 'timeout'}（活跃用时 {elapsed:.1f}s）")
        return result

    @staticmethod
    def _can_afford(chosen, stamina, tickets):
        if stamina is None or stamina < chosen["action_cost"]:
            return False
        if chosen["ticket_cost"] > 0 and (tickets is None or tickets < chosen["ticket_cost"]):
            return False
        return True

    # Scenes that are definitively NOT an active combat view. 研武之路 combat
    # HUD may not expose the 「当前波次/击败所有敌人」 OCR text used by 修身/觅宝,
    # so _scene() can return "other"/"unknown" while the fight is already live.
    _NON_BATTLE_SCENES = frozenset({
        "multiplier_dialog", "battle_settings", "battle_result", "roster",
        "formation", "cultivation_detail", "cultivation_overview",
        "adventure_map", "tasks", "season_special", "season_overview",
        "hub", "mail", "function", "activity", "title", "settings",
    })

    def _wait_for_battle_hud(self, context="出战", timeout=32.0):
        """Wait until combat is live, with a fallback for HUDs lacking wave text.

        Normal path: OCR sees 「当前波次/击败所有敌人」 (scene == "battle").
        Fallback: once the view has left every known non-battle scene and stayed
        stable for a few seconds, start the combat loop anyway so 研武之路 never
        sits idle after 出战. The loop itself detects 挑战成功/挑战失败 to finish.
        """
        started = time.monotonic()
        last_scene, last_text = "unknown", ""
        unknown_since = None
        last_log_at = started
        while True:
            self._check_stop()
            elapsed = time.monotonic() - started - self._paused_seconds()
            if elapsed >= timeout:
                self._safe_screenshot("wait_battle_hud_timeout")
                raise RuntimeError(
                    f"{context}后未进入战斗（画面[{last_scene}]），OCR: {last_text[:220]}"
                )
            boxes = self._boxes()
            sc = self._scene(boxes)
            last_scene, last_text = sc, self._join(boxes)
            if sc == "battle":
                return True
            if sc not in HeroCultivationTask._NON_BATTLE_SCENES:
                if unknown_since is None:
                    unknown_since = time.monotonic()
                stable = time.monotonic() - unknown_since - self._paused_seconds()
                if stable >= 5.0 and elapsed >= 8.0:
                    self.log_warning(
                        f"{context}后未识别到波次文案（画面[{sc}]），"
                        f"按通用战斗流程开始操作；OCR: {last_text[:160]}"
                    )
                    return True
            else:
                unknown_since = None
            if elapsed - last_log_at >= 8.0:
                last_log_at = elapsed
                self.log_info(f"{context}后等待战斗画面[{sc}]，OCR: {last_text[:160]}")
            self.sleep(0.8)

    def _combat_until_settlement(self, target):
        """Run combat from an active HUD until settlement; leave success page open."""
        self._check_stop()
        result = self._combat_loop()
        if result is None:
            self._safe_screenshot("cultivation_battle_timeout")
            raise RuntimeError(f"{target} 战斗超时，未识别到挑战成功/失败")
        if result == "stopped":
            self._safe_screenshot("cultivation_stopped_by_hotkey")
            raise HeroCultivationStopped("F12 用户停止运行")
        self.sleep(1.2)
        if result == "success":
            self._safe_screenshot("after_cultivation_win")
            return result
        self._safe_screenshot("cultivation_battle_failed")
        self.log_info(f"{target}: 挑战失败，点退出结束本次")
        self._tap(2260, 1310, wait=2.0)
        raise RuntimeError(f"{target} 挑战失败（阵容/等级不足；失败未扣除资源，本次已停止）")

    def _deploy_and_fight(self, target):
        self._tap(2265, 1310, wait=0.0)
        self._wait_for_battle_hud("点击出战")
        return self._combat_until_settlement(target)

    def _again_starts_battle(self, target, timeout=50.0):
        """Click settlement 左下角『再次挑战』 and wait for a new battle HUD.

        Returns True when a fresh battle actually started. If the click did
        not leave settlement (for example an insufficient-resource toast),
        returns False so the caller can exit and recompute the multiplier.
        """
        boxes = self._boxes()
        again = [b for b in boxes if "再次挑战" in _norm(getattr(b, "name", ""))]
        if not again:
            self.log_warning("结算页未识别到『再次挑战』按钮")
            return False
        self.log_info("结算页: 仍有可用资源，点击『再次挑战』继续")
        self._tap_box(again[0], wait=0.0)
        started = time.monotonic()
        last, last_scene = "", "unknown"
        unknown_since = None
        while True:
            self._check_stop()
            elapsed = time.monotonic() - started - self._paused_seconds()
            boxes = self._boxes()
            sc = self._scene(boxes)
            last, last_scene = self._join(boxes), sc
            if sc == "battle":
                self.log_info("再次挑战: 已进入下一场战斗")
                return True
            if sc in ("multiplier_dialog", "formation", "roster", "hub"):
                self.log_warning(f"再次挑战后出现其他界面[{sc}]，退出结算重新进入流程")
                return False
            # Still on the same settlement after a short grace period means
            # the click was rejected (e.g. a transient '不足' toast).
            if sc == "battle_result" and elapsed > 3.2:
                self.log_warning(f"点击再次挑战后仍停留结算: {last[:180]}")
                return False
            # 与 _wait_for_battle_hud 同款兜底：研武/觅宝 HUD 可能漏掉波次文案，
            # 离开所有已知非战斗界面并稳定后即认定为新战斗，避免空等超时挂机。
            if sc not in self._NON_BATTLE_SCENES and last:
                if unknown_since is None:
                    unknown_since = time.monotonic()
                stable = time.monotonic() - unknown_since - self._paused_seconds()
                if stable >= 3.0 and elapsed >= 5.0:
                    self.log_warning(
                        f"再次挑战后未识别到波次文案（画面[{sc}]），按新战斗继续操作；"
                        f"OCR: {last[:160]}"
                    )
                    return True
            else:
                unknown_since = None
            if elapsed >= timeout:
                if last_scene not in self._NON_BATTLE_SCENES and last:
                    self.log_warning(
                        f"再次挑战等待新战斗超时但画面已在战斗中（[{last_scene}]），"
                        f"按新战斗继续；OCR: {last[:160]}"
                    )
                    return True
                self.log_warning(f"再次挑战等待新战斗超时: {last[:180]}")
                return False
            self.sleep(0.7)

    def _fight_one(self, target, main, assists, difficulty, chosen, max_more):
        """Configure team once, then keep using 再次挑战 for consecutive fights.

        Returns number of consecutive victories completed in this group.
        """
        self._tap(2260, 1310, wait=2.5)
        boxes = self._wait_text(
            lambda _b, t: "阵容编辑" in t and "快捷编队" in t,
            timeout=12,
            desc="阵容编辑",
        )
        if self._formation_ready_matching(boxes, main, assists):
            self.log_info(
                f"角色选择界面已满且与配置一致（主战{main}+援助{assists}），跳过快捷编队直接出战"
            )
        else:
            self.log_info("角色位为空或与配置不一致，打开快捷编队重选")
            self._tap(1930, 1310, wait=1.8)
            boxes = self._wait_text(
                lambda _b, t: "选择异人" in t and "异人详情" in t,
                timeout=8,
                desc="选择异人（快捷编队）",
            )
            # Confirm the roster page belongs to the selected target card.
            if _norm(target) not in _norm(self._join(self._boxes())):
                # OCR may split at middle dot; retry once with a short settle.
                self.sleep(0.6)
                boxes = self._boxes()
            self._configure_team(main, assists)
            boxes = self._wait_text(
                lambda b, _t: self._scene(b) == "formation",
                timeout=8,
                desc="确认编队后的阵容编辑页",
            )
        text_norm = _norm(self._join(boxes))
        main_base = _norm(main).split("（", 1)[0]
        if main_base not in text_norm:
            raise RuntimeError(f"编队确认后主战位未识别到 {main}；OCR: {text_norm[:200]}")
        self.log_info(
            f"{target}: 已确认阵容 主战={main} 援助={assists}，准备出战 "
            f"(难度{difficulty}/奖励x{chosen['multiplier']})"
        )
        result = self._deploy_and_fight(target)
        wins = 1 if result == "success" else 0
        while result == "success" and wins < max_more:
            stamina, tickets, raw = self._read_resources()
            if stamina is None:
                self.log_warning(f"结算页行动力识别失败，退出结算: {raw[:120]}")
                break
            if not self._can_afford(chosen, stamina, tickets):
                self.log_info(
                    f"结算资源: 行动力{stamina}、行动特许{tickets}；不足以按 "
                    f"x{chosen['multiplier']}续战（需{chosen['action_cost']}行动力、"
                    f"{chosen['ticket_cost']}特许），将退出后重新按最高可用倍数进入"
                )
                break
            if not self._again_starts_battle(target):
                break
            result = self._combat_until_settlement(target)
            if result == "success":
                wins += 1
        self.log_info(f"{target}: 本组连续挑战成功 {wins} 场（奖励x{chosen['multiplier']}）")
        self._tap(2260, 1310, wait=2.0)
        self._dismiss_post_battle_notices()
        return wins

    # --------------------------------------------------------------------- run
    def reset_to_start(self):
        self._enable_keep_on_top()
        self._start_hotkeys()
        try:
            self._recover_to_hub()
        except Exception:
            self._stop_hotkeys()
            raise
        return True

    def verify_start_state(self):
        return self._scene() == "hub"

    def run(self):
        self._enable_keep_on_top()
        self._start_hotkeys()
        try:
            return self._run_pipeline()
        except HeroCultivationStopped:
            self.log_info("F12: 用户停止本次脚本；正在松开按键、退出未完成战斗并回到大厅，GUI保持打开…")
            try:
                self._recover_to_hub()
                self.log_info("F12: 已安全停止，游戏已回到大厅")
            except Exception as e:
                self.log_warning(f"F12: 自动收尾未完全成功，但输入已停止: {e}")
            self.info_set("停止", "F12 用户手动停止")
            return True
        finally:
            self._stop_hotkeys()

    def on_destroy(self):
        self._stop_hotkeys()

    def _run_pipeline(self):
        main, assists = self._team_settings()
        targets = self._target_settings()
        max_runs = self._max_runs()
        policy = self._multiplier_policy()
        self.log_info(
            f"修身/研武/觅宝之路配置: 主战={main} 援助={assists} 目标={targets} "
            f"上限={max_runs if max_runs else '不限（打到行动力耗尽）'}场 "
            f"倍数策略={'仅x1' if policy == 'x1' else '自动最高可用'}"
        )
        total = 0
        history = []
        current_road = None
        while max_runs == 0 or total < max_runs:
            progressed = False
            for target in targets:
                if max_runs > 0 and total >= max_runs:
                    break
                road = road_for_target(target)
                if current_road != road:
                    self._enter_cultivation_from_hub(road)
                    current_road = road
                self._open_target_card(target)
                difficulty = self._select_difficulty()
                stamina, tickets, raw = self._read_resources()
                if stamina is None:
                    raise RuntimeError(f"顶部行动力识别失败；OCR: {raw[:160]}")
                if stamina <= 0:
                    self.log_info(
                        f"行动力已耗尽（{stamina}），跳过 {target}；行动特许={tickets}"
                    )
                    continue
                # 行动特许只限制倍数：没有特许时界面 max 会回到 x1，自动
                # 逐场消耗剩余行动力，而不是跳过该副本。
                chosen = self._set_max_multiplier(category_for_target(target), stamina, tickets)
                if chosen is None:
                    continue
                remaining_budget = (max_runs - total) if max_runs > 0 else 10 ** 9
                wins = self._fight_one(
                    target, main, assists, difficulty, chosen, remaining_budget
                )
                if wins <= 0:
                    raise RuntimeError(f"{target} 挑战结果异常: 未完成任何胜利场次")
                total += wins
                progressed = True
                record = (
                    f"{target}:难度{difficulty}/奖励x{chosen['multiplier']}×{wins}场"
                    f"(行动力-{chosen['action_cost']}"
                    + (f",行动特许-{chosen['ticket_cost']}" if chosen["ticket_cost"] > 0 else "")
                    + "每场)"
                )
                history.append(record)
                self.info_set("最近挑战", record)
                self.info_set("成功场次", total)
                self.log_info(f"已完成第{total}场: {record}")
            if not progressed:
                break
        summary = "；".join(history) if history else "无可支付资源的挑战，已跳过"
        self.log_info(f"修身/研武/觅宝之路结束: 成功{total}场；{summary}")
        self.info_set("修身之路汇总", summary)
        return True
