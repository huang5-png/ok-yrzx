"""异人之下日常（一键）：进入游戏 → 邮件 → 活动签到 → 日常领奖 → 赛季通行证 → 修身/研武之路。"""
from tasks.common import YirenTask
from tasks.enter_game import EnterGameTask
from tasks.claim_mail import ClaimMailTask
from tasks.event_signin import EventSigninTask
from tasks.daily_tasks import DailyTasksTask
from tasks.season_pass import SeasonPassTask
from tasks.hero_cultivation import HeroCultivationTask


class DailyRoutineTask(YirenTask):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.name = "异人之下日常（一键）"
        self.description = "进入游戏 → 邮件一键领取 → 活动签到 → 日常任务领奖（含今日活跃度100奖励与连续弹窗）→ 赛季通行证特辑一键领取 → 返回主界面 → 修身/研武之路PvE自动战斗"

    def reset_to_start(self):
        self.sleep(0.2)
        return True

    def verify_start_state(self):
        return self._scene() in ("title", "hub")

    def run(self):
        steps = [
            ("进入游戏", EnterGameTask),
            ("领取邮件", ClaimMailTask),
            ("活动签到", EventSigninTask),
            ("日常任务领奖", DailyTasksTask),
            ("赛季通行证", SeasonPassTask),
            ("修身之路", HeroCultivationTask),
        ]
        results = {}
        for label, cls in steps:
            try:
                task = self.get_task_by_class(cls)
                task.run()
                results[label] = "OK"
            except Exception as e:
                results[label] = f"失败: {e}"
                self.log_info(f"[{label}] 失败: {e}")
                if label == "进入游戏":
                    break
        summary = "; ".join(f"{k}={v}" for k, v in results.items())
        self.log_info("日常汇总: " + summary)
        failed = {k: v for k, v in results.items() if v != "OK"}
        if failed:
            raise RuntimeError("日常部分步骤失败: " + summary)
        return True
