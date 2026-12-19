"""领取邮件：主界面 → 功能 → 信封(邮件) → 一键领取。"""
from tasks.common import YirenTask


class ClaimMailTask(YirenTask):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.name = "领取邮件"
        self.description = "主界面右上角『功能』→ 邮件 → 一键领取（没有可领邮件时安全返回）"

    def reset_to_start(self):
        self.ensure_hub()
        return True

    def verify_start_state(self):
        return self._scene() == "hub"

    def run(self):
        self.ensure_hub()
        boxes = self._boxes()
        funcs = [b for b in self._find(boxes, ("功能",), exact=True) if b.x > self._dx(2000)]
        if not funcs:
            raise RuntimeError("未找到右上角『功能』入口")
        self._tap_box(funcs[0], wait=1.6)
        self._wait_scene("function", timeout=8, desc="功能页")

        # 功能页底部右下图标行：信封(邮件) ≈ 设计坐标 (2150,1268)
        self._tap(2150, 1268, wait=1.8)
        boxes = self._wait_scene("mail", timeout=8, desc="邮件页")

        btns = self._find(boxes, ("键领取",))
        if btns:
            self._tap_box(btns[0], wait=1.8)
        else:
            self.log_info("OCR未定位到一键领取按钮，使用固定坐标 (465,1294)")
            self._tap(465, 1294, wait=1.8)
        boxes = self._boxes()
        t = self._join(boxes)
        if "无可领取" in t:
            self.log_info("邮件: 当前无可领取邮件")
        else:
            self.log_info(f"邮件: 点击一键领取后页面文字: {t[:180]}")
        self._safe_screenshot("after_mail_claim")
        self.ensure_hub()
        return True
