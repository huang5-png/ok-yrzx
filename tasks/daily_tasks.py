"""日常任务领奖：主界面 → 左侧日常任务卡片 → 扫描可领取奖励并点击。"""
import time

from tasks.common import YirenTask


class DailyTasksTask(YirenTask):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.name = "日常任务领奖"
        self.description = "主界面点击『日常任务』卡片 → 扫描可领取奖励（含今日活跃度100里程碑）→ 自动点继续关闭所有获得奖励弹窗"

    def reset_to_start(self):
        self.ensure_hub()
        return True

    def verify_start_state(self):
        return self._scene() == "hub"

    def run(self):
        self.ensure_hub()
        # 主界面左侧「日常任务」卡片（设计坐标 320,645 点进日常任务页）
        self._tap(320, 645, wait=2.0)
        boxes = self._wait_scene("tasks", timeout=10, desc="日常任务页")
        t = self._join(boxes)
        self.log_info(f"日常任务页OCR: {t[:300]}")

        clicks = self._claim_visible(max_clicks=8, label="日常任务")
        final = self._join(self._boxes())
        if clicks == 0:
            if "已领取" in final:
                self.log_info("日常任务: 未发现可领取项（活跃度奖励可能已领取）")
            else:
                self.log_info(f"日常任务: 未发现可领取项; 页面: {final[:200]}")
        else:
            self.log_info(f"日常任务: 点击领取 {clicks} 次; 页面: {final[:220]}")
        self._safe_screenshot("after_daily_claim")
        self.ensure_hub()
        return True
