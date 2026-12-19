"""活动签到：主界面 → 活动 → 上新签到 → 扫描可领取按钮。"""
import time

from tasks.common import YirenTask


class EventSigninTask(YirenTask):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.name = "活动签到"
        self.description = "主界面『活动』→ 左侧『上新签到』→ 自动点击可领取的签到奖励"

    def reset_to_start(self):
        self.ensure_hub()
        return True

    def verify_start_state(self):
        return self._scene() == "hub"

    def run(self):
        self.ensure_hub()
        boxes = self._boxes()
        events = [b for b in self._find(boxes, ("活动",), exact=True) if b.x > self._dx(2000)]
        if not events:
            raise RuntimeError("未找到右上角『活动』入口")
        self._tap_box(events[0], wait=2.0)
        boxes = self._wait_scene("activity", timeout=10, desc="活动页")

        tabs = [b for b in self._find(boxes, ("上新签到",)) if b.x < self._dx(400)]
        if not tabs:
            raise RuntimeError("未找到活动页左侧『上新签到』入口")
        self._tap_box(tabs[0], wait=2.0)

        deadline = time.monotonic() + 10
        signin_text = ""
        while time.monotonic() < deadline:
            boxes = self._boxes()
            t = self._join(boxes)
            if ("已领取" in t or "暂未开放" in t or "签到·三" in t or "签到·四" in t) and "上新签到" in t:
                signin_text = t
                break
            self.sleep(0.8)
        if not signin_text:
            raise RuntimeError(f"等待上新签到页超时，OCR: {self._join(self._boxes())[:160]}")
        self.log_info(f"上新签到页OCR: {signin_text[:260]}")

        clicks = self._claim_visible(max_clicks=6, label="活动签到")
        final = self._join(self._boxes())
        self.log_info(f"活动签到: 点击领取 {clicks} 次; 页面状态: {final[:220]}")
        self._safe_screenshot("after_event_signin")
        self.ensure_hub()
        return True
