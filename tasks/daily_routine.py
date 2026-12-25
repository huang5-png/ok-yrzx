"""异人之下日常（一键）：进入游戏 → 邮件 → 修身/研武/觅宝战斗 → 活动签到 → 日常领奖 → 赛季通行证。"""
from tasks.common import YirenTask
from tasks.enter_game import EnterGameTask
from tasks.claim_mail import ClaimMailTask
from tasks.event_signin import EventSigninTask
from tasks.daily_tasks import DailyTasksTask
from tasks.season_pass import SeasonPassTask
from tasks.hero_cultivation import HeroCultivationTask
from ok.task.exceptions import TaskDisabledException


DAILY_STEPS = (
    ("进入游戏", EnterGameTask),
    ("领取邮件", ClaimMailTask),
    ("修身/研武/觅宝之路", HeroCultivationTask),
    # 战斗完成后再领奖，可把刚获得的行动力/活跃度一并纳入领取判断。
    ("活动签到", EventSigninTask),
    ("日常任务领奖", DailyTasksTask),
    ("赛季通行证", SeasonPassTask),
)


class DailyRoutineTask(YirenTask):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.name = "异人之下日常（一键）"
        self.description = "进入游戏 → 邮件一键领取 → 修身/研武/觅宝之路PvE自动战斗 → 活动签到 → 日常任务领奖（含活跃度100奖励与连续弹窗）→ 赛季通行证特辑一键领取 → 返回主界面"

    def reset_to_start(self):
        self.sleep(0.2)
        return True

    def verify_start_state(self):
        return self._scene() in ("title", "hub")

    def run(self):
        self._enable_keep_on_top()
        # 一条龙开始若已在大厅，先把右下角切磋模式切到冒险模式。
        if self._scene() == "hub":
            self.ensure_adventure_mode()
        results = {}
        for label, cls in DAILY_STEPS:
            try:
                task = self.get_task_by_class(cls)
                task.run()
                results[label] = "OK"
            except TaskDisabledException:
                # 用户点击了停止：必须立即中止整条流水线，否则后续步骤会
                # 在 disabled 的 executor 上空转并报一串误导性的等待超时。
                self.log_info(f"[{label}] 用户停止任务，一键日常中止")
                raise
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
