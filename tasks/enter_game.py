"""进入游戏：标题页 → 点击开始游戏 → 跳过过场 → 等待主界面。"""
import time

from tasks.common import YirenTask


class EnterGameTask(YirenTask):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.name = "进入游戏"
        self.description = "标题页点『开始游戏』、跳过过场，等待进入主界面（已在大厅则直接通过）"

    def reset_to_start(self):
        self.sleep(0.2)
        return True

    def verify_start_state(self):
        return self._scene() in ("title", "hub")

    def run(self):
        self._enable_keep_on_top()
        boxes = self._boxes()
        sc = self._scene(boxes)
        self.log_info(f"进入游戏: 起始画面[{sc}]")
        if sc == "hub":
            self.ensure_adventure_mode(boxes)
            self.log_info("已经在游戏主界面")
            return True
        if sc in ("activity", "function", "mail", "tasks", "settings"):
            # 停在游戏内某个子页面：尝试退回大厅
            try:
                self.ensure_hub()
                self.log_info("已退回游戏主界面")
                return True
            except Exception as e:
                self.log_info(f"当前不在标题/主界面: {e}")

        deadline = time.monotonic() + 150
        clicked_start = False
        skipped = False
        while time.monotonic() < deadline:
            boxes = self._boxes()
            t = self._join(boxes)
            sc = self._scene(boxes)
            if sc == "hub":
                self.ensure_adventure_mode(boxes)
                self.log_info("已进入游戏主界面")
                return True
            if sc == "title":
                if not clicked_start:
                    starts = self._find(boxes, ("开始游戏",))
                    if starts:
                        self._tap_box(starts[0], wait=2.0)
                    else:
                        self._tap(2340, 1283, wait=2.0)
                    clicked_start = True
                    self.log_info("已点击『开始游戏』")
                else:
                    self.sleep(1.0)
                continue
            skips = self._find(boxes, ("跳过",))
            if skips:
                self._tap_box(skips[0], wait=2.0)
                skipped = True
                self.log_info("已点击过场『跳过』")
                continue
            if any(k in t for k in ("用户协议", "隐私政策", "同意并继续", "扫码登录", "切换账号")):
                raise RuntimeError(f"需要人工处理登录/协议页面, OCR: {t[:120]}")
            if any(k in t for k in ("点击屏幕继续", "点击空白处继续", "点击继续", "点击任意处")):
                self._tap(1280, 720, wait=1.5)
                continue
            # 过场/加载：静默等待
            self.sleep(1.2)
        raise RuntimeError("等待进入主界面超时（150s）")
