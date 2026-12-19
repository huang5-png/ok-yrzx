"""Thin MCP validation harness for the registered 修身之路 task."""
from ok.task.task import BaseTask
from tasks.hero_cultivation import HeroCultivationTask


class Task(BaseTask):
    def reset_to_start(self):
        return self.get_task_by_class(HeroCultivationTask).reset_to_start()

    def verify_start_state(self):
        return self.get_task_by_class(HeroCultivationTask).verify_start_state()

    def run(self):
        return self.get_task_by_class(HeroCultivationTask).run()
