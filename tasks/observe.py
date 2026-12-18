"""临时窗口观察任务：截图并记录窗口尺寸，不做任何输入。"""
from ok.task.task import BaseTask


class ObserveScreenTask(BaseTask):
    __description__ = "观察当前游戏画面（仅截图，不操作）"

    def reset_to_start(self):
        return True

    def verify_start_state(self):
        return True

    def run(self):
        frame = self.next_frame()
        h, w = frame.shape[:2]
        self.log_info(f"captured frame {w}x{h}")
        self.screenshot("observe")
        return True