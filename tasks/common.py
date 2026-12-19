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

HUB_MARKERS = ("启程", "日常任务", "仓库", "冒险等级")
YANWU_CARDS = tuple(f"{e}行研武" for e in ("金", "木", "水", "火", "土"))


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

    def _tap(self, x, y, wait=0.8):
        px, py = self._px(x, y)
        self.click(px, py)
        if wait:
            self.sleep(wait)

    def _scroll(self, x, y, count):
        """Scroll at a design-space point (e.g. carousels / lists)."""
        px, py = self._px(x, y)
        self.scroll(px, py, count)

    def _tap_box(self, box, wait=0.8):
        cx, cy = self._center(box)
        self.click(cx, cy)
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
        if "当前波次" in t or "击败所有敌人" in t:
            return "battle"
        if ("异人推荐等级" in t or "异人等级推荐" in t) and "难度" in t:
            return "cultivation_detail"
        if "修身之路" in t and sum(
            k in t for k in ("基础材料", "异人突破", "法器突破", "异人技能")
        ) >= 3 and "异人推荐等级" not in t:
            return "cultivation_overview"
        if "研武之路" in t and sum(k in t for k in YANWU_CARDS) >= 3 and "异人等级推荐" not in t:
            return "cultivation_overview"
        if "成长" in t and "挑战" in t and "冒险" in t and "异人推荐等级" not in t:
            return "adventure_map"
        if "赛季特辑" in t and ("购买特辑" in t or "本赛季结束后刷新" in t):
            return "season_special"
        if "订阅赛季" in t and ("赛季奖励进度" in t or "赛季1·风起" in t) and "赛季特辑" not in t:
            return "season_overview"
        # 大厅 OCR 常同时读到左侧「日常任务/今日活跃度」卡片；必须先看
        # 独有的底部「启程」+其他大厅标记，否则会被误判成日常任务页。
        if "启程" in t and sum(k in t for k in HUB_MARKERS) >= 2:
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
        for _ in range(attempts):
            boxes = self._boxes()
            sc = self._scene(boxes)
            if sc == "hub":
                return boxes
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
            return boxes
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
            cands = self._find(boxes, ("领取",), exclude=("已领取",))
            # 过滤掉描述性长句（只点按钮类文本）
            cands = [b for b in cands if len(getattr(b, "name", "") or "") <= 12]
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
