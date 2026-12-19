"""赛季通行证领奖：主界面赛季1卡片 → 底部特辑 → 一键领取 → 返回主界面。"""
import re

from tasks.common import DESIGN_H, DESIGN_W, YirenTask


def _compact(text):
    return re.sub(r"\s+", "", getattr(text, "name", str(text or "")) or "")


def find_season_claim_button(boxes, width=DESIGN_W, height=DESIGN_H):
    """Find the orange 一键领取 button on the 赛季特辑 page.

    Real OCR sometimes drops the leading 一 and returns 键领取. Already-claimed
    or unavailable labels are never returned.
    """
    found = []
    for box in boxes:
        name = _compact(box)
        if "已领取" in name or "不可领取" in name:
            continue
        if not ("一键领取" in name or "键领取" in name or name == "领取"):
            continue
        if box.x > width * 0.60 and box.y > height * 0.55:
            found.append(box)
    return found


def find_season_entry(boxes, width=DESIGN_W, height=DESIGN_H):
    """Locate 赛季1·风起 among the left-column hub cards."""
    for box in boxes:
        name = _compact(box)
        if "赛季1" in name and "风起" in name and box.x < width * 0.25 and box.y < height * 0.40:
            return box
    return None


class SeasonPassTask(YirenTask):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.name = "赛季通行证领奖"
        self.description = "主界面『赛季1·风起』→ 底部『特辑』→ 若有一键领取则领取，逐页点『继续』关闭奖励提示 → ESC回主界面"

    def reset_to_start(self):
        self.ensure_hub()
        return True

    def verify_start_state(self):
        return self._scene() == "hub"

    def _claim_button(self, boxes):
        w = getattr(self, "width", None) or DESIGN_W
        h = getattr(self, "height", None) or DESIGN_H
        return find_season_claim_button(boxes, w, h)

    def run(self):
        try:
            self.ensure_hub()
            boxes = self._boxes()
            w = getattr(self, "width", None) or DESIGN_W
            h = getattr(self, "height", None) or DESIGN_H
            entry = find_season_entry(boxes, w, h)
            if entry is None:
                raise RuntimeError(f"大厅未识别到『赛季1·风起』卡片；OCR: {self._join(boxes)[:220]}")
            self.log_info("赛季通行证: 点击大厅左侧『赛季1·风起』")
            self._tap_box(entry, wait=2.2)
            boxes = self._wait_scene("season_overview", timeout=10, desc="赛季主界面")
            tabs = [b for b in self._find(boxes, ("特辑",), exact=True) if b.y > h * 0.65]
            if not tabs:
                raise RuntimeError(f"赛季界面未识别到底部『特辑』页签；OCR: {self._join(boxes)[:240]}")
            self.log_info("赛季通行证: 点击底部『特辑』")
            self._tap_box(tabs[0], wait=2.2)
            boxes = self._wait_scene("season_special", timeout=10, desc="赛季特辑页")

            claims = 0
            popups = 0
            for _ in range(3):
                buttons = self._claim_button(boxes)
                if not buttons:
                    break
                self.log_info(f"赛季通行证: 发现『一键领取』@{self._center(buttons[0])}，点击领取")
                self._tap_box(buttons[0], wait=2.2)
                claims += 1
                popups += self._dismiss_reward_popups(label="赛季特辑", max_clicks=20)
                self.sleep(0.5)
                boxes = self._boxes()
            if claims:
                self.log_info(f"赛季通行证: 领取完成（点击一键领取{claims}次，关闭奖励弹窗{popups}次）")
            else:
                self.log_info("赛季通行证: 当前没有『一键领取』按钮（可能已领取），跳过")
            self._safe_screenshot("after_season_pass_claim")
            return True
        finally:
            # Always leave the season pages, including popup-closed/already-claimed runs.
            try:
                self.ensure_hub()
                self.log_info("赛季通行证: 已返回主界面")
            except Exception as e:
                self.log_warning(f"赛季通行证返回主界面失败: {e}")
