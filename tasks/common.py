"""异人之下自动化任务公共基类：OCR 画面识别、场景判断、安全返回主界面。

坐标约定：设计分辨率为 2560x1440（16:9）。固定坐标点击经 _tap() 自动按当前帧
缩放；缩放规则复用 ok-script FeatureSet 的锚点算法（右/下侧控件向右/下边缘锚定），
与 ok-ww 一样由框架按 16:9 多分辨率自动适配模板与相对坐标。
文字入口一律通过 OCR 框定位，避免写死文字坐标。
"""
import time
from ok.feature.Box import Box
from ok.feature.FeatureSet import adjust_coordinates
from ok.task.task import BaseTask

DESIGN_W, DESIGN_H = 2560, 1440
# Pynput/ok-script 默认按压仅 10–20ms，部分机器/低帧率下“光标已移上去但点击被漏掉”。
# 统一提高到 80ms，给游戏输入轮询留足按下帧。
CLICK_DOWN_TIME = 0.08

HUB_MARKERS = ("启程", "日常任务", "仓库", "冒险等级")
YANWU_CARDS = tuple(f"{e}行研武" for e in ("金", "木", "水", "火", "土"))
MIBAO_CARDS = ("炼锋与乱神", "蔓刃与震魄", "寒渊与摧元", "赤炎与破窍", "镇岳与蚀脉")

# 大厅右下角模式开关（2560x1440 设计坐标）。右侧「切磋」金色高亮=切磋模式；
# 左侧「冒险」金色高亮且主按钮为「启程」=冒险模式。切磋模式主按钮为「对决」。
HUB_DUEL_LABEL_DESIGN_BOX = (2370, 1120, 180, 100)
HUB_TOGGLE_ORB_DESIGN = (2322, 1171)


def frame_size(width=None, height=None):
    """Return the usable capture size, falling back to the design resolution."""
    return int(width or DESIGN_W), int(height or DESIGN_H)


def scale_design_point(x, y, width=None, height=None):
    """Map a 2560x1440 design coordinate to the current frame.

    Uses ok-script's ``adjust_coordinates`` anchor rule: elements right of the
    midpoint stay anchored to the right edge and elements below the midpoint
    stay anchored to the bottom edge. For exact 16:9 sizes this is identical to
    proportional scaling; for near-16:9 sizes (e.g. 1366x768) controls do not
    drift away from the screen edge.
    """
    w, h = frame_size(width, height)
    px, py, _bw, _bh, _scale = adjust_coordinates(
        float(x), float(y), 0, 0, w, h, DESIGN_W, DESIGN_H
    )
    return int(round(px)), int(round(py))


def scale_design_box(x, y, bw, bh, width=None, height=None):
    """Map a 2560x1440 design rectangle (x, y, width, height) to the frame."""
    w, h = frame_size(width, height)
    px, py, pw, ph, _scale = adjust_coordinates(
        float(x), float(y), float(bw), float(bh), w, h, DESIGN_W, DESIGN_H
    )
    return int(round(px)), int(round(py)), int(round(pw)), int(round(ph))


def uniform_scale(width=None, height=None):
    """Uniform scale factor used by ok-script for boxes and template crops."""
    w, h = frame_size(width, height)
    return min(w / DESIGN_W, h / DESIGN_H)


def _compact_name(box):
    return "".join(str(getattr(box, "name", "") or "").split())


def _bottom_right_boxes(boxes, width, height):
    return [
        b for b in boxes
        if b.x + getattr(b, "width", 0) / 2 >= width * 0.75
        and b.y + getattr(b, "height", 0) / 2 >= height * 0.72
    ]


def _mode_from_label_color(frame, x, y, bw, bh):
    """Classify by warm/gold vs gray-white bright pixels in a label crop."""
    if frame is None:
        return None
    try:
        import numpy as np

        frame_h, frame_w = frame.shape[:2]
        x1 = max(0, min(frame_w, int(round(x))))
        y1 = max(0, min(frame_h, int(round(y))))
        x2 = max(0, min(frame_w, int(round(x + bw))))
        y2 = max(0, min(frame_h, int(round(y + bh))))
        roi = frame[y1:y2, x1:x2, :3]
        if roi.size == 0:
            return None
        blue = roi[..., 0].astype(np.float32)
        green = roi[..., 1].astype(np.float32)
        red = roi[..., 2].astype(np.float32)
        bright = (red + green + blue) / 3 > 90
        if int(bright.sum()) < 12:
            return None
        warm_ratio = float(((red - blue)[bright] > 30).mean())
    except Exception:
        return None
    if warm_ratio >= 0.55:
        return "duel"
    if warm_ratio <= 0.15:
        return "adventure"
    return None


def hub_mode_from_boxes(boxes, frame=None, width=DESIGN_W, height=DESIGN_H):
    """Return ``'duel'`` / ``'adventure'`` / ``None`` for the hub bottom-right mode.

    OCR button text is the primary signal (对决/对决新 vs 启程). When OCR misses
    the button, the 「切磋」 label's gold (duel) vs gray-white (adventure) pixels
    decide; the fixed right-label crop keeps this working even if OCR misses
    the label itself.
    """
    region = _bottom_right_boxes(boxes, width, height)
    names = [_compact_name(b) for b in region]
    if any("启程" in name for name in names):
        return "adventure"
    if any("对决" in name for name in names):
        return "duel"
    if frame is None:
        return None
    label = next(
        (
            b for b in region
            if "切磋" in _compact_name(b)
            and b.x + b.width / 2 >= width * 0.80
            and height * 0.70 <= b.y + b.height / 2 <= height * 0.88
        ),
        None,
    )
    if label is not None:
        mode = _mode_from_label_color(frame, label.x, label.y, label.width, label.height)
        if mode is not None:
            return mode
    x, y, bw, bh = scale_design_box(*HUB_DUEL_LABEL_DESIGN_BOX, width, height)
    return _mode_from_label_color(frame, x, y, bw, bh)


def hub_toggle_click_targets(boxes, width=DESIGN_W, height=DESIGN_H):
    """Ordered pixel click targets for switching hub mode from 切磋 to 冒险.

    First the inactive left 「冒险」 label, then the yin-yang toggle center
    computed from the two labels (or a design fallback), finally the active
    「切磋」 label in case the game only handles label clicks.
    """
    region = _bottom_right_boxes(boxes, width, height)
    adv_candidates = []
    duel_candidates = []
    for b in region:
        name = _compact_name(b)
        cy = b.y + getattr(b, "height", 0) / 2
        if not (height * 0.72 <= cy <= height * 0.88):
            continue
        # Exact label only: the hub can also show a tooltip such as
        # 「冒险历程进行中」 above the toggle, which must never become a click target.
        if name in ("冒险", "冒", "险"):
            adv_candidates.append(b)
        elif name == "切磋":
            duel_candidates.append(b)
    duel_label = max(duel_candidates, key=lambda b: b.x, default=None)
    adv_label = None
    if adv_candidates:
        if duel_label is not None:
            duel_cy = duel_label.y + duel_label.height / 2
            row_tolerance = max(height * 0.04, duel_label.height * 1.2)
            same_row = [
                b for b in adv_candidates
                if b.x + b.width <= duel_label.x
                and abs((b.y + b.height / 2) - duel_cy) <= row_tolerance
            ]
            if same_row:
                adv_label = max(same_row, key=lambda b: b.x + b.width)
        else:
            # No 切磋 label recognized: prefer the rightmost short label on the left
            # side of the toggle area (e.g. OCR only saw 险/冒).
            short = [b for b in adv_candidates if b.width <= width * 0.06]
            if short:
                adv_label = max(short, key=lambda b: b.x)
    targets = []
    if adv_label is not None:
        targets.append((
            "『冒险』选项",
            (
                int(round(adv_label.x + adv_label.width / 2)),
                int(round(adv_label.y + adv_label.height / 2)),
            ),
        ))
    orb_px = None
    if adv_label is not None and duel_label is not None and duel_label.x >= adv_label.x + adv_label.width:
        orb_px = (
            int(round((adv_label.x + adv_label.width + duel_label.x) / 2)),
            int(round((adv_label.y + adv_label.height / 2 + duel_label.y + duel_label.height / 2) / 2)),
        )
    elif duel_label is not None:
        scale = uniform_scale(width, height)
        orb_px = (
            int(round(duel_label.x + duel_label.width / 2 - 119 * scale)),
            int(round(duel_label.y + duel_label.height / 2)),
        )
    if orb_px is None:
        orb_px = scale_design_point(*HUB_TOGGLE_ORB_DESIGN, width, height)
    targets.append(("阴阳切换按钮", orb_px))
    if duel_label is not None:
        active = (
            int(round(duel_label.x + duel_label.width / 2)),
            int(round(duel_label.y + duel_label.height / 2)),
        )
        if active not in (t[1] for t in targets):
            targets.append(("『切磋』选项", active))
    return targets


class YirenTask(BaseTask):
    """带场景识别与主界面恢复的任务基类。"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    # ---------- OCR 基础 ----------
    def _boxes(self):
        return self.ocr() or []

    @staticmethod
    def _join(boxes):
        return " ".join((getattr(b, "name", "") or "") for b in boxes)

    @staticmethod
    def _center(box):
        return int(box.x + box.width / 2), int(box.y + box.height / 2)

    def _frame_size(self):
        return frame_size(getattr(self, "width", None), getattr(self, "height", None))

    def _scale(self):
        return uniform_scale(*self._frame_size())

    def _px(self, x, y):
        return scale_design_point(x, y, *self._frame_size())

    def _dx(self, x):
        """Scale a design-space x coordinate for comparisons with OCR boxes."""
        return scale_design_point(x, 0, *self._frame_size())[0]

    def _dy(self, y):
        """Scale a design-space y coordinate for comparisons with OCR boxes."""
        return scale_design_point(0, y, *self._frame_size())[1]

    def _pbox(self, x, y, bw, bh, name=None):
        """Design-space rectangle -> current-frame Box."""
        px, py, pw, ph = scale_design_box(x, y, bw, bh, *self._frame_size())
        return Box(px, py, pw, ph, name=name)

    def click(self, x=-1, y=-1, move_back=False, name=None, interval=-1, move=True,
              down_time=CLICK_DOWN_TIME, after_sleep=0, key="left", hcenter=False, vcenter=False):
        """Use a human-detectable press duration instead of ok-script's 10–20ms default."""
        return super().click(
            x, y, move_back=move_back, name=name, interval=interval, move=move,
            down_time=max(CLICK_DOWN_TIME, down_time), after_sleep=after_sleep,
            key=key, hcenter=hcenter, vcenter=vcenter,
        )

    def _enable_keep_on_top(self):
        """Allow Pynput to auto-raise the game window before any input."""
        try:
            interaction = self.executor.device_manager.interaction
            if hasattr(interaction, "keep_on_top") and not interaction.keep_on_top:
                interaction.keep_on_top = True
                self.log_info("输入模式: Pynput keep_on_top 已启用（窗口不在前台时自动置前再输入）")
        except Exception as e:
            self.log_info(f"启用 keep_on_top 跳过: {e}")

    def _focus_game(self):
        """Bring the game to foreground before real mouse input."""
        try:
            self.ensure_in_front()
        except Exception as e:
            log = getattr(self, "log_info", None)
            if log:
                log(f"ensure_in_front skipped: {e}")

    def _tap(self, x, y, wait=0.8):
        self._focus_game()
        px, py = self._px(x, y)
        self.click(px, py, down_time=CLICK_DOWN_TIME)
        if wait:
            self.sleep(wait)

    def _scroll(self, x, y, count):
        """Scroll at a design-space point (e.g. carousels / lists)."""
        self._focus_game()
        px, py = self._px(x, y)
        self.scroll(px, py, count)

    def hub_mode(self, boxes=None, frame=None):
        """Return current hub mode ('adventure'/'duel') from bottom-right controls."""
        boxes = self._boxes() if boxes is None else boxes
        if frame is None:
            frame = getattr(self, "frame", None)
        w, h = self._frame_size()
        return hub_mode_from_boxes(boxes, frame=frame, width=w, height=h)

    def ensure_adventure_mode(self, boxes=None, attempts=3, wait=1.5):
        """On hub, switch bottom-right mode 切磋 → 冒险 by one click and verify.

        Returns True when already/now in adventure mode, False when the mode
        cannot be recognized. Raises when duel mode persists after all click
        attempts so callers never continue into PvP by accident.
        """
        boxes = self._boxes() if boxes is None else boxes
        w, h = self._frame_size()
        clicked = False
        for attempt in range(max(1, attempts)):
            frame = getattr(self, "frame", None)
            mode = hub_mode_from_boxes(boxes, frame=frame, width=w, height=h)
            if mode == "adventure":
                if clicked:
                    self.log_info("大厅模式: 已切换到『冒险』")
                return True
            if mode is None:
                self.log_warning("大厅模式识别失败：右下角未识别到『切磋/对决』或『冒险/启程』")
                return False
            targets = hub_toggle_click_targets(boxes, w, h)
            label, (px, py) = targets[min(attempt, len(targets) - 1)]
            self.log_info(f"大厅模式: 右下角当前为『切磋』，点击{label}@{px},{py} 切换『冒险』")
            try:
                self.ensure_in_front()
            except Exception as e:
                self.log_info(f"ensure_in_front skipped: {e}")
            self.sleep(0.2)
            self.click(px, py)
            clicked = True
            self.sleep(wait)
            boxes = self._boxes()
        frame = getattr(self, "frame", None)
        mode = hub_mode_from_boxes(boxes, frame=frame, width=w, height=h)
        if mode == "adventure":
            if clicked:
                self.log_info("大厅模式: 已切换到『冒险』")
            return True
        if mode == "duel":
            raise RuntimeError(
                f"大厅右下角仍为『切磋』，点击切换『冒险』失败；OCR: {self._join(boxes)[-200:]}"
            )
        self.log_warning("大厅模式: 切换后识别失败")
        return False

    def _tap_box(self, box, wait=0.8):
        self._focus_game()
        cx, cy = self._center(box)
        self.click(cx, cy, down_time=CLICK_DOWN_TIME)
        if wait:
            self.sleep(wait)

    def _find(self, boxes, keywords, exact=False, exclude=None, x_lt=None, x_gt=None):
        out = []
        for b in boxes:
            name = getattr(b, "name", "") or ""
            if exclude and any(e in name for e in exclude):
                continue
            if exact:
                ok = any(name == k for k in keywords)
            else:
                ok = any(k in name for k in keywords)
            if not ok:
                continue
            if x_lt is not None and b.x >= x_lt:
                continue
            if x_gt is not None and b.x <= x_gt:
                continue
            out.append(b)
        return out

    # ---------- 场景识别 ----------
    def _scene(self, boxes=None):
        boxes = self._boxes() if boxes is None else boxes
        t = self._join(boxes)
        if not t:
            return "unknown"
        # ---- 冒险 / 修身之路 / 战斗（日常助手新增流程） ----
        if "请选择本场奖励倍数" in t:
            return "multiplier_dialog"
        if "退出战斗" in t and ("显示设置" in t or "画质设置" in t):
            return "battle_settings"
        if "挑战成功" in t or "挑战失败" in t:
            return "battle_result"
        if "选择异人" in t and "异人详情" in t:
            return "roster"
        if "阵容编辑" in t and "快捷编队" in t:
            return "formation"
        # 研武/觅宝之路 HUD 用「击败全部敌人 / 击败敌人：x/12」，没有「当前波次」
        # 也没有「击败所有敌人」；旧版漏判会令「出战/再次挑战」后空等超时、挂机不动。
        if (
            "当前波次" in t
            or "击败所有敌人" in t
            or "击败全部敌人" in t
            or "击败敌人" in t
        ):
            return "battle"
        if ("异人推荐等级" in t or "异人等级推荐" in t) and "难度" in t:
            return "cultivation_detail"
        if "修身之路" in t and sum(
            k in t for k in ("基础材料", "异人突破", "法器突破", "异人技能")
        ) >= 3 and "异人推荐等级" not in t:
            return "cultivation_overview"
        if "研武之路" in t and sum(k in t for k in YANWU_CARDS) >= 3 and "异人等级推荐" not in t:
            return "cultivation_overview"
        if "觅宝之路" in t and sum(k in t for k in MIBAO_CARDS) >= 3 and "异人等级推荐" not in t:
            return "cultivation_overview"
        # 日常任务页左侧也有「成长之路/挑战之路/冒险任务」等栏目文案，
        # 必须先于 adventure_map 判定，否则整页被误判为冒险地图而跳过领奖。
        # 大厅卡片和冒险地图也会出现「今日活跃度(0/100)」，因此用任务页
        # 独有的「主界面」页签/「活跃度+XX」行文案区分，并排除带「启程」的大厅。
        if "今日活跃度" in t and "启程" not in t and (
            "主界面" in t
            or ("活跃度+" in t and ("已结束" in t or "立即前往" in t))
        ):
            return "tasks"
        if "成长" in t and "挑战" in t and "冒险" in t and "异人推荐等级" not in t:
            return "adventure_map"
        if "赛季特辑" in t and ("购买特辑" in t or "本赛季结束后刷新" in t):
            return "season_special"
        if "订阅赛季" in t and ("赛季奖励进度" in t or "赛季1·风起" in t) and "赛季特辑" not in t:
            return "season_overview"
        # 大厅 OCR 常同时读到左侧「日常任务/今日活跃度」卡片；必须先看
        # 独有的底部「启程」+其他大厅标记，否则会被误判成日常任务页。
        # 冒险模式右下角主按钮为「启程」；切磋模式为「对决」。两种模式都必须
        # 先判为 hub，否则带「今日活跃度(0/100)」卡片时会被下面的 tasks 规则抢走。
        if ("启程" in t or "对决" in t) and sum(k in t for k in HUB_MARKERS) >= 2:
            return "hub"
        if "收件箱" in t or ("赠礼记录" in t and "键领取" in t):
            return "mail"
        if "今日活跃度" in t:
            return "tasks"
        if "收藏" in t and "好友" in t and "问题反馈" in t:
            return "function"
        if ("命途齐天" in t or "会武奇遇" in t) and ("青云有道" in t or "上新签到" in t):
            return "activity"
        if "开始游戏" in t or ("版本号" in t and "资源版本号" in t):
            return "title"
        if sum(k in t for k in HUB_MARKERS) >= 2:
            return "hub"
        if "键鼠按键自定义" in t or "画质设置" in t:
            return "settings"
        return "other"

    def _wait_scene(self, wanted, timeout=12.0, interval=0.8, desc=""):
        if isinstance(wanted, str):
            wanted = {wanted}
        deadline = time.monotonic() + timeout
        last_scene, last_boxes = "unknown", []
        while True:
            last_boxes = self._boxes()
            last_scene = self._scene(last_boxes)
            if last_scene in wanted:
                return last_boxes
            if time.monotonic() >= deadline:
                raise RuntimeError(
                    f"等待画面[{desc or ','.join(sorted(wanted))}]超时，当前画面[{last_scene}]，"
                    f"OCR: {self._join(last_boxes)[:160]}"
                )
            self.sleep(interval)

    # ---------- 主界面恢复 ----------
    def ensure_hub(self, attempts=6):
        """通过 ESC 逐级返回主界面；ESC 在大厅本身不发送。"""
        self._enable_keep_on_top()
        for _ in range(attempts):
            boxes = self._boxes()
            sc = self._scene(boxes)
            if sc == "hub":
                self.ensure_adventure_mode(boxes)
                return self._boxes()
            if sc == "title":
                raise RuntimeError("当前在标题页，请先执行进入游戏")
            try:
                self.ensure_in_front()
            except Exception as e:
                self.log_info(f"ensure_in_front skipped: {e}")
            self.sleep(0.2)
            self.send_key("esc")
            self.sleep(1.2)
        boxes = self._boxes()
        sc = self._scene(boxes)
        if sc == "hub":
            self.ensure_adventure_mode(boxes)
            return self._boxes()
        raise RuntimeError(f"无法返回主界面，当前画面[{sc}]，OCR: {self._join(boxes)[:160]}")

    def _safe_screenshot(self, name):
        try:
            self.screenshot(name)
        except Exception as e:
            self.log_info(f"screenshot({name}) skipped: {e}")

    # ---------- 通用领奖扫描 ----------
    def _dismiss_reward_popups(self, label="领奖", max_clicks=12):
        """Dismiss sequential『恭喜获得…点击继续』cards after claiming a reward.

        Real OCR places『点击继续』at the bottom center (~y=1322 at 2560x1440);
        clicking it by OCR box is reliable. The button may reappear once per
        reward item, so keep going until the page is visible again.
        """
        closed = 0
        for _ in range(max_clicks):
            boxes = self._boxes()
            text = self._join(boxes)
            if "恭喜获得" not in text:
                break
            cont = [
                b for b in boxes
                if any(k in (getattr(b, "name", "") or "") for k in ("点击继续", "点击空白处继续", "点击任意处继续"))
            ]
            if not cont:
                break
            self.log_info(f"{label}: 奖励弹窗点击『继续』({closed + 1})")
            self._tap_box(cont[-1], wait=1.4)
            closed += 1
        return closed

    @staticmethod
    def _claim_button_candidates(boxes):
        """Return clickable『领取』button boxes, skipping status descriptions.

        The page can also show status text such as『活跃度100可领取』or『已领取』
        that contains『领取』but is not a button; clicking it does nothing and
        would previously consume the scan turn. Exact『领取』buttons come first,
        then rightmost/topmost so the top-right activity reward is claimed first.
        """
        out = []
        for b in boxes:
            name = "".join((getattr(b, "name", "") or "").split())
            if "领取" not in name:
                continue
            if any(k in name for k in ("已领取", "可领取", "未领取", "待领取", "不可领取")):
                continue
            if len(name) > 12:
                continue
            out.append((b, name))
        out.sort(
            key=lambda item: (
                0 if item[1] == "领取" else 1,
                getattr(item[0], "y", 0),
                -getattr(item[0], "x", 0),
            )
        )
        return [b for b, _name in out]

    def _activity_claim_button(self, frame=None):
        """Locate the orange 活跃度领取 button when OCR cannot read its label.

        2026-12-24 实机：日常任务页 100/100 里程碑的『领取』按钮渲染成无文字的
        橙色渐变长条，OCR 只读到旁边的『280』，纯文字扫描会漏领。橙色按钮位于
        右上角活跃度条（设计坐标约 2215,244,207,59）；已领取时该处没有橙色块。
        """
        import cv2
        import numpy as np

        frame = getattr(self, "frame", None) if frame is None else frame
        if frame is None or getattr(frame, "size", 0) == 0:
            return None
        height, width = frame.shape[:2]
        sx, sy = width / DESIGN_W, height / DESIGN_H
        rx, ry, rw, rh = 2140, 215, 330, 120
        x1, y1 = int(round(rx * sx)), int(round(ry * sy))
        x2 = min(width, int(round((rx + rw) * sx)))
        y2 = min(height, int(round((ry + rh) * sy)))
        if x2 <= x1 or y2 <= y1:
            return None
        roi = frame[y1:y2, x1:x2, :3]
        b, g, r = cv2.split(roi)
        mask = ((r > 150) & (g > 90) & (b < 120) & (r > g)).astype(np.uint8)
        if not mask.any():
            return None
        _num, _labels, stats, _centroids = cv2.connectedComponentsWithStats(mask, 8)
        min_area = max(40, int(round(6000 * sx * sy)))
        min_w, min_h = 60 * sx, 25 * sy
        best = None
        for stat in stats[1:]:
            x, y, w, h, area = (int(v) for v in stat)
            if area < min_area or w < min_w or h < min_h:
                continue
            if best is None or area > best[4]:
                best = (x, y, w, h, area)
        if best is None:
            return None
        x, y, w, h, _area = best
        return Box(x1 + x, y1 + y, w, h, name="活跃度领取")

    def _claim_visible(self, max_clicks=6, label="领取"):
        """在当前页面 OCR 查找含“领取”但不含“已领取”的按钮并逐个点击。
        返回点击次数。相同位置连续出现视为点击无效并停止，避免死循环。
        """
        clicks = 0
        last_pos = None
        scale = self._scale()
        tol_x = max(2, int(round(30 * scale)))
        tol_y = max(2, int(round(20 * scale)))
        for _ in range(max_clicks):
            boxes = self._boxes()
            cands = self._claim_button_candidates(boxes)
            if not cands:
                # OCR 可能读不出无文字的橙色活跃度按钮，退回到像素色块定位。
                fallback = self._activity_claim_button()
                cands = [fallback] if fallback is not None else []
            if not cands:
                break
            b = cands[0]
            pos = self._center(b)
            if last_pos and abs(pos[0] - last_pos[0]) <= tol_x and abs(pos[1] - last_pos[1]) <= tol_y:
                self.log_info(f"{label}: 同一入口点击后未改变({b.name} @{pos})，停止扫描")
                break
            self.log_info(f"{label}: 点击 {b.name!r} @{pos}")
            self._tap_box(b, wait=1.6)
            clicks += 1
            last_pos = pos
            if self._dismiss_reward_popups(label=label):
                # A successful claim may reveal the next reward in the same slot.
                last_pos = None
        return clicks
