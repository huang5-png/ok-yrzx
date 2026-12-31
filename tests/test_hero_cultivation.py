"""Offline recognition/config tests for the 修身之路 automation."""
from __future__ import annotations

import copy
import os
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import cv2
import numpy as np

# Isolate custom character templates from the real configs/characters folder.
_CUSTOM_CHARS_TMP = tempfile.TemporaryDirectory(prefix="yrzx_custom_chars_")
os.environ["OK_YRZX_CHARACTERS_DIR"] = _CUSTOM_CHARS_TMP.name

from config import config as project_config
from tasks.common import (
    CLICK_DOWN_TIME,
    DESIGN_H,
    DESIGN_W,
    YirenTask,
    scale_design_box,
    scale_design_point,
    hub_mode_from_boxes,
    hub_toggle_click_targets,
    uniform_scale,
)
from tasks.hero_cultivation import (
    ALL_TARGETS,
    AVATAR_FEATURES,
    CATEGORY_CARDS,
    CATEGORY_LEVEL_KEYS,
    CHARACTER_NAMES,
    HeroCultivationStopped,
    HeroCultivationTask,
    MIBAO_CARDS,
    MIBAO_CATEGORY,
    MULTIPLIER_AUTO,
    MULTIPLIER_X1,
    ROAD_CARDS,
    ROAD_OPTIONS,
    XIUZHEN_CATEGORIES,
    YANWU_CATEGORY,
    YANWU_CARDS,
    _norm as norm_label,
    category_for_target,
    estimate_multiplier_cost,
    highest_unlocked_difficulty,
    infer_x1_multiplier,
    multiplier_minus_button_state,
    normalize_multiplier_policy,
    parse_multiplier_bar_ocr,
    parse_multiplier_ocr,
    resolve_multiplier_cost,
    road_for_target,
    target_selection_fields,
)
from tasks.daily_routine import DAILY_STEPS, DailyRoutineTask
from tasks.season_pass import find_season_claim_button, find_season_entry
from ok.task.exceptions import TaskDisabledException

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "ok_templates"
HAS_PRIVATE_FIXTURES = (TEMPLATES / "roster_empty.png").exists()
HAS_EIGHT_SLOT_FIXTURE = (TEMPLATES / "roster_eight_1920x1080.jpg").exists()


def bare_task(**cfg):
    """Production methods only; config/logging supplied without a live executor."""
    task = HeroCultivationTask.__new__(HeroCultivationTask)
    task.config = cfg
    task.log_info = MagicMock()
    task.log_warning = MagicMock()
    return task


class TestCultivationLogic(unittest.TestCase):
    def test_16_9_resolution_declaration_matches_okww_style(self):
        res = project_config["supported_resolution"]
        self.assertEqual(res["ratio"], "16:9")
        self.assertEqual(tuple(res["min_size"]), (1280, 720))
        self.assertEqual(
            [tuple(size) for size in res["resize_to"]],
            [(2560, 1440), (1920, 1080), (1600, 900), (1280, 720)],
        )

    def test_design_coordinates_follow_anchor_scaling_at_16_9(self):
        for w, h in (
            (1280, 720), (1366, 768), (1600, 900),
            (1920, 1080), (2560, 1440), (3840, 2160),
        ):
            with self.subTest(size=f"{w}x{h}"):
                self.assertEqual(scale_design_point(0, 0, w, h), (0, 0))
                self.assertEqual(scale_design_point(1280, 720, w, h), (w // 2, h // 2))
                scale = uniform_scale(w, h)
                self.assertAlmostEqual(scale, h / DESIGN_H, places=6)
                # Right/bottom side controls are anchored to the right/bottom edge.
                self.assertEqual(
                    scale_design_point(2300, 1325, w, h),
                    (w - round((DESIGN_W - 2300) * scale), h - round((DESIGN_H - 1325) * scale)),
                )
                bx, by, bw, bh = scale_design_box(300, 305, 155, 175, w, h)
                self.assertEqual((bx, by), (round(300 * scale), round(305 * scale)))
                self.assertEqual((bw, bh), (round(155 * scale), round(175 * scale)))
        # 1366x768 is slightly wider than 16:9: right-anchored click shifts to the edge rule.
        self.assertEqual(scale_design_point(2300, 1325, 1366, 768), (1227, 707))
        self.assertEqual(scale_design_point(2000, 0, 1366, 768), (1067, 0))

    def test_taps_and_scrolls_are_scaled_to_current_frame(self):
        class FakeTask(YirenTask):
            @property
            def width(self):
                return 1280

            @property
            def height(self):
                return 720

        fake = FakeTask.__new__(FakeTask)
        fake.click = MagicMock()
        fake.sleep = MagicMock()
        fake.scroll = MagicMock()
        fake.ensure_in_front = MagicMock()
        fake.log_info = MagicMock()
        YirenTask._tap(fake, 2300, 1325, wait=0.5)
        fake.click.assert_called_once_with(1150, 662, down_time=CLICK_DOWN_TIME)
        fake.sleep.assert_called_once_with(0.5)
        fake.ensure_in_front.assert_called_once()
        YirenTask._scroll(fake, 1800, 1280, -20)
        # 1280x720: x=900, y=640.
        fake.scroll.assert_called_once_with(900, 640, -20)

    def test_click_uses_slow_enough_press_duration_by_default(self):
        from unittest.mock import patch
        from ok.task.task import BaseTask

        self.assertGreaterEqual(CLICK_DOWN_TIME, 0.08)
        fake = YirenTask.__new__(YirenTask)
        with patch.object(BaseTask, "click", MagicMock(return_value=True)) as base_click:
            self.assertTrue(YirenTask.click(fake, 100, 200))
            self.assertEqual(base_click.call_args.kwargs["down_time"], CLICK_DOWN_TIME)
            YirenTask.click(fake, 100, 200, down_time=0.2)
            self.assertEqual(base_click.call_args.kwargs["down_time"], 0.2)

    def test_season_entry_filter_scales_with_frame_dimensions(self):
        # At 1280x720 the decoy would pass the old fixed 2560x1440 thresholds.
        decoy = SimpleNamespace(name="赛季1·风起", x=600, y=200, width=120, height=30)
        entry = SimpleNamespace(name="赛季1·风起", x=75, y=152, width=60, height=15)
        found = find_season_entry([decoy, entry], 1280, 720)
        self.assertIs(found, entry)

    def test_hub_mode_detection_uses_button_text_and_gold_color_fallback(self):
        duel_boxes = [
            SimpleNamespace(name="冒险", x=2144, y=1149, width=117, height=45),
            SimpleNamespace(name="切磋", x=2381, y=1149, width=120, height=45),
            SimpleNamespace(name="对决新", x=2264, y=1305, width=117, height=43),
        ]
        adventure_boxes = [
            SimpleNamespace(name="险", x=2211, y=1154, width=40, height=32),
            SimpleNamespace(name="切磋", x=2381, y=1146, width=115, height=48),
            SimpleNamespace(name="启程", x=2275, y=1305, width=82, height=50),
        ]
        self.assertEqual(hub_mode_from_boxes(duel_boxes), "duel")
        self.assertEqual(hub_mode_from_boxes(adventure_boxes), "adventure")

        # OCR drops the primary button: label color decides.
        label_only = [
            SimpleNamespace(name="冒险", x=2144, y=1149, width=117, height=45),
            SimpleNamespace(name="切磋", x=2381, y=1149, width=120, height=45),
        ]
        gold_frame = np.zeros((1440, 2560, 3), dtype=np.uint8)
        gold_frame[1120:1220, 2370:2550] = (60, 170, 220)  # BGR gold
        white_frame = np.zeros((1440, 2560, 3), dtype=np.uint8)
        white_frame[1120:1220, 2370:2550] = (200, 200, 200)
        blank = np.zeros((1440, 2560, 3), dtype=np.uint8)
        self.assertEqual(hub_mode_from_boxes(label_only, frame=gold_frame), "duel")
        self.assertEqual(hub_mode_from_boxes(label_only, frame=white_frame), "adventure")
        self.assertIsNone(hub_mode_from_boxes(label_only, frame=blank))

        # Even if OCR misses 切磋 too, the fixed right-label crop still decides.
        self.assertEqual(hub_mode_from_boxes([], frame=gold_frame), "duel")
        self.assertEqual(hub_mode_from_boxes([], frame=white_frame), "adventure")

        targets = hub_toggle_click_targets(duel_boxes, 2560, 1440)
        self.assertEqual([t[0] for t in targets], ["『冒险』选项", "阴阳切换按钮", "『切磋』选项"])
        self.assertEqual(targets[0][1], (2202, 1172))
        self.assertEqual(targets[1][1], (2321, 1172))
        self.assertEqual(targets[2][1], (2441, 1172))

        # Live tooltip 「冒险历程进行中」 above the toggle must not be mistaken for
        # the 「冒险」 option; use the real OCR coordinates from the live hub.
        live_with_tooltip = [
            SimpleNamespace(name="冒险历程进行中", x=2120, y=1085, width=192, height=35),
            SimpleNamespace(name="冒险", x=2147, y=1149, width=114, height=45),
            SimpleNamespace(name="切磋", x=2381, y=1149, width=115, height=45),
            SimpleNamespace(name="对决新", x=2267, y=1305, width=117, height=42),
        ]
        live_targets = hub_toggle_click_targets(live_with_tooltip, 2560, 1440)
        self.assertEqual([t[0] for t in live_targets],
                         ["『冒险』选项", "阴阳切换按钮", "『切磋』选项"])
        self.assertEqual(live_targets[0][1], (2204, 1172))
        self.assertEqual(live_targets[1][1], (2321, 1172))

    def test_duel_mode_hub_with_activity_card_is_not_misclassified_as_tasks(self):
        # Live OCR in 切磋模式: main button is 对决, while the daily card can show 今日活跃度.
        boxes = [
            SimpleNamespace(name=name)
            for name in (
                "日常任务", "今日活跃度(0/100)", "冒险等级微显识能（12级）",
                "仓库", "异人", "切磋", "冒险", "对决新",
            )
        ]
        self.assertEqual(YirenTask._scene(bare_task(), boxes), "hub")

    def _hub_task(self, boxes_sequence):
        class FakeTask(YirenTask):
            @property
            def width(self):
                return 2560

            @property
            def height(self):
                return 1440

            @property
            def frame(self):
                return None

        fake = FakeTask.__new__(FakeTask)
        fake._boxes = MagicMock(side_effect=list(boxes_sequence))
        fake.click = MagicMock()
        fake.sleep = MagicMock()
        fake.ensure_in_front = MagicMock()
        fake.log_info = MagicMock()
        fake.log_warning = MagicMock()
        return fake

    def test_ensure_adventure_mode_clicks_once_then_verifies(self):
        duel = [SimpleNamespace(name="对决新", x=2264, y=1305, width=117, height=43),
                SimpleNamespace(name="冒险", x=2144, y=1149, width=117, height=45),
                SimpleNamespace(name="切磋", x=2381, y=1149, width=120, height=45)]
        adventure = [SimpleNamespace(name="启程", x=2275, y=1305, width=82, height=50)]
        fake = self._hub_task([duel, adventure])
        self.assertTrue(YirenTask.ensure_adventure_mode(fake))
        fake.click.assert_called_once_with(2202, 1172)
        self.assertTrue(any("已切换到『冒险』" in c.args[0] for c in fake.log_info.call_args_list))

        # Already adventure: no click at all.
        already = self._hub_task([adventure])
        self.assertTrue(YirenTask.ensure_adventure_mode(already))
        already.click.assert_not_called()

        # First click didn't take effect: retry with yin-yang toggle center.
        retry = self._hub_task([duel, duel, adventure])
        self.assertTrue(YirenTask.ensure_adventure_mode(retry))
        self.assertEqual([c.args for c in retry.click.call_args_list],
                         [(2202, 1172), (2321, 1172)])

        # Unknown mode: warn, never blind-click.
        unknown = self._hub_task([[SimpleNamespace(name="仓库", x=1789, y=1305, width=83, height=48)]])
        self.assertFalse(YirenTask.ensure_adventure_mode(unknown))
        unknown.click.assert_not_called()
        unknown.log_warning.assert_called_once()

        # Still duel after all three targets: fail loudly, never continue into PvP.
        stuck = self._hub_task([duel, duel, duel, duel])
        with self.assertRaisesRegex(RuntimeError, "仍为『切磋』"):
            YirenTask.ensure_adventure_mode(stuck)
        self.assertEqual([c.args for c in stuck.click.call_args_list],
                         [(2202, 1172), (2321, 1172), (2441, 1172)])

    def test_enter_game_and_daily_routine_ensure_adventure_mode(self):
        from unittest.mock import patch
        from tasks.daily_routine import DailyRoutineTask
        from tasks.enter_game import EnterGameTask

        enter = SimpleNamespace(
            _boxes=MagicMock(return_value=[]),
            _scene=MagicMock(return_value="hub"),
            _enable_keep_on_top=MagicMock(),
            ensure_adventure_mode=MagicMock(),
            log_info=MagicMock(),
        )
        self.assertTrue(EnterGameTask.run(enter))
        enter._enable_keep_on_top.assert_called_once_with()
        enter.ensure_adventure_mode.assert_called_once_with([])

        daily = SimpleNamespace(
            _scene=MagicMock(return_value="hub"),
            _enable_keep_on_top=MagicMock(),
            ensure_adventure_mode=MagicMock(),
            get_task_by_class=MagicMock(),
            log_info=MagicMock(),
        )
        with patch("tasks.daily_routine.DAILY_STEPS", ()):
            self.assertTrue(DailyRoutineTask.run(daily))
        daily._enable_keep_on_top.assert_called_once_with()
        daily.ensure_adventure_mode.assert_called_once_with()

    def test_catalog_has_all_29_dungeons(self):
        self.assertEqual(len(ALL_TARGETS), 29)
        self.assertEqual(len(CATEGORY_CARDS["基础材料"]), 4)
        for name in ("异人突破", "法器突破", "异人技能"):
            self.assertEqual(len(CATEGORY_CARDS[name]), 5)
        self.assertEqual(len(set(ROAD_CARDS["修身之路"])), 19)
        self.assertEqual(category_for_target("铜币"), "基础材料")
        self.assertEqual(category_for_target("异人技能·火"), "异人技能")
        self.assertEqual(YANWU_CARDS, ("金行研武", "木行研武", "水行研武", "火行研武", "土行研武"))
        self.assertEqual(set(ROAD_CARDS["研武之路"]), set(YANWU_CARDS))
        self.assertEqual(
            MIBAO_CARDS,
            ("炼锋与乱神", "蔓刃与震魄", "寒渊与摧元", "赤炎与破窍", "镇岳与蚀脉"),
        )
        self.assertEqual(set(ROAD_CARDS["觅宝之路"]), set(MIBAO_CARDS))
        self.assertEqual(len(set(ALL_TARGETS)), 29)
        for target in YANWU_CARDS:
            self.assertEqual(category_for_target(target), "研武之路")
            self.assertEqual(road_for_target(target), "研武之路")
        for target in MIBAO_CARDS:
            self.assertEqual(category_for_target(target), "觅宝之路")
            self.assertEqual(road_for_target(target), "觅宝之路")
        self.assertEqual(road_for_target("异人经验"), "修身之路")
        with self.assertRaises(ValueError):
            road_for_target("不存在")

    def test_team_config_supports_aliases_duplicates_and_slot_limit(self):
        task = bare_task(主战角色="张楚岚（绛宫雷）", 援助角色=["如花", "张楚岚（绛宫雷）", "如花（双头蛇）", "夏禾", "诸葛青"])
        main, assists = task._team_settings()
        self.assertEqual(main, "张楚岚（绛宫雷）")
        self.assertEqual(assists, ["如花（双头蛇）", "夏禾"])
        task.log_warning.assert_called_once()
        # Full-width and ASCII parentheses should resolve to the same character.
        task2 = bare_task(主战角色="如花(双头蛇)", 援助角色=["张楚岚"])
        self.assertEqual(task2._team_settings(), ("如花（双头蛇）", ["张楚岚"]))
        self.assertEqual(set(CHARACTER_NAMES), set(AVATAR_FEATURES))

    def test_team_config_assists_use_two_dropdowns_and_limit_two(self):
        from tasks.hero_cultivation import ASSIST_NONE

        task = bare_task(主战角色="张楚岚（绛宫雷）", 援助角色1="如花", 援助角色2="夏禾")
        self.assertEqual(task._team_settings(), ("张楚岚（绛宫雷）", ["如花（双头蛇）", "夏禾"]))
        task2 = bare_task(主战角色="冯宝宝", 援助角色1="张灵玉", 援助角色2=ASSIST_NONE)
        self.assertEqual(task2._team_settings(), ("冯宝宝", ["张灵玉"]))
        task3 = bare_task(主战角色="冯宝宝", 援助角色1=ASSIST_NONE, 援助角色2=ASSIST_NONE)
        self.assertEqual(task3._team_settings(), ("冯宝宝", []))
        dup = bare_task(主战角色="冯宝宝", 援助角色1="如花", 援助角色2="如花")
        self.assertEqual(dup._team_settings(), ("冯宝宝", ["如花（双头蛇）"]))
        dup.log_warning.assert_called_once()
        with self.assertRaisesRegex(RuntimeError, "援助角色不受支持"):
            bare_task(主战角色="冯宝宝", 援助角色1="不存在", 援助角色2=ASSIST_NONE)._team_settings()

        proto = HeroCultivationTask(MagicMock(), None)
        self.assertNotIn("援助角色", proto.default_config)
        self.assertNotIn("援助角色", proto.config_type)
        for key in ("主战角色", "援助角色1", "援助角色2"):
            self.assertEqual(proto.config_type[key]["type"], "drop_down")
        for key in ("援助角色1", "援助角色2"):
            self.assertEqual(proto.config_type[key]["options"][0], ASSIST_NONE)
        for name in ("张灵玉", "王也（入世）", "如花（火器）", "憨蛋儿", "希", "云"):
            self.assertIn(name, proto.config_type["主战角色"]["options"])
            self.assertIn(name, proto.config_type["援助角色1"]["options"])
            self.assertIn(name, proto.config_type["援助角色2"]["options"])
        # Defaults remain the original two assist names, each in its own dropdown.
        self.assertEqual(proto.default_config["援助角色1"], "如花（双头蛇）")
        self.assertEqual(proto.default_config["援助角色2"], "张楚岚")

    def test_legacy_assist_multiselect_migrates_to_two_dropdowns(self):
        task = bare_task()
        task.config = {}
        task._migrate_legacy_assists(["如花", "张楚岚", "夏禾", "诸葛青"])
        self.assertEqual(task.config["援助角色1"], "如花（双头蛇）")
        self.assertEqual(task.config["援助角色2"], "张楚岚")
        task.log_warning.assert_called_once()
        single = bare_task()
        single.config = {}
        single._migrate_legacy_assists(["张灵玉"])
        self.assertEqual(single.config["援助角色1"], "张灵玉")
        self.assertEqual(single.config["援助角色2"], "无")
        empty = bare_task()
        empty.config = {}
        empty._migrate_legacy_assists([])
        self.assertEqual((empty.config["援助角色1"], empty.config["援助角色2"]), ("无", "无"))
        self.assertIsNone(HeroCultivationTask._legacy_assists_from({"援助角色1": "无"}))

    def test_invalid_team_config_is_rejected_before_actions(self):
        with self.assertRaisesRegex(RuntimeError, "主战角色不受支持"):
            bare_task(主战角色="不存在")._team_settings()
        with self.assertRaisesRegex(RuntimeError, "援助角色不受支持"):
            bare_task(主战角色="冯宝宝", 援助角色=["不存在"])._team_settings()

    def test_target_selection_uses_road_category_level_for_all_29_targets(self):
        self.assertEqual(ROAD_OPTIONS, ("修身之路", "研武之路", "觅宝之路"))
        self.assertEqual(XIUZHEN_CATEGORIES, ("基础材料", "异人突破", "法器突破", "异人技能"))
        self.assertEqual(YANWU_CATEGORY, "五行研武")
        self.assertEqual(MIBAO_CATEGORY, "五路觅宝")
        for target in ALL_TARGETS:
            with self.subTest(target=target):
                fields = target_selection_fields(target)
                self.assertEqual(fields["挑战道路"], road_for_target(target))
                if road_for_target(target) == "研武之路":
                    self.assertEqual(fields["研武大类"], YANWU_CATEGORY)
                    self.assertEqual(fields["研武关卡"], target)
                elif road_for_target(target) == "觅宝之路":
                    self.assertEqual(fields["觅宝大类"], MIBAO_CATEGORY)
                    self.assertEqual(fields["觅宝关卡"], target)
                else:
                    category = category_for_target(target)
                    self.assertEqual(fields["修身大类"], category)
                    self.assertEqual(fields[CATEGORY_LEVEL_KEYS[category]], target)
                task = bare_task(**fields)
                self.assertEqual(task._target_settings(), [target])
        with self.assertRaisesRegex(ValueError, "未知的挑战目标"):
            target_selection_fields("不存在")

    def test_target_selection_rejects_invalid_or_cross_category_choices(self):
        with self.assertRaisesRegex(RuntimeError, "挑战道路不受支持"):
            bare_task(挑战道路="不存在")._target_settings()
        with self.assertRaisesRegex(RuntimeError, "修身大类不受支持"):
            bare_task(挑战道路="修身之路", 修身大类="不存在")._target_settings()
        with self.assertRaisesRegex(RuntimeError, "基础材料关卡不受支持"):
            # 异人技能·金 belongs to another category and must not leak through.
            bare_task(
                挑战道路="修身之路", 修身大类="基础材料", 基础材料关卡="异人技能·金"
            )._target_settings()
        with self.assertRaisesRegex(RuntimeError, "研武大类不受支持"):
            bare_task(挑战道路="研武之路", 研武大类="不存在")._target_settings()
        with self.assertRaisesRegex(RuntimeError, "研武关卡不受支持"):
            bare_task(挑战道路="研武之路", 研武关卡="异人经验")._target_settings()
        with self.assertRaisesRegex(RuntimeError, "觅宝大类不受支持"):
            bare_task(挑战道路="觅宝之路", 觅宝大类="不存在")._target_settings()
        with self.assertRaisesRegex(RuntimeError, "觅宝关卡不受支持"):
            bare_task(挑战道路="觅宝之路", 觅宝关卡="金行研武")._target_settings()

    def test_legacy_multi_target_config_migrates_to_first_valid_dropdown_target(self):
        task = bare_task()
        task._migrate_legacy_targets(["不存在", "土行研武", "异人技能·火"])
        self.assertEqual(task.config["挑战道路"], "研武之路")
        self.assertEqual(task.config["研武大类"], YANWU_CATEGORY)
        self.assertEqual(task.config["研武关卡"], "土行研武")
        self.assertEqual(task._target_settings(), ["土行研武"])
        task.log_warning.assert_called_once()

        xiuzhen = bare_task()
        xiuzhen._migrate_legacy_targets(["法器经验"])
        self.assertEqual(xiuzhen.config["挑战道路"], "修身之路")
        self.assertEqual(xiuzhen.config["修身大类"], "基础材料")
        self.assertEqual(xiuzhen.config["基础材料关卡"], "法器经验")
        self.assertEqual(xiuzhen._target_settings(), ["法器经验"])
        xiuzhen.log_info.assert_called_once()

        mibao = bare_task()
        mibao._migrate_legacy_targets(["镇岳与蚀脉"])
        self.assertEqual(mibao.config["挑战道路"], "觅宝之路")
        self.assertEqual(mibao.config["觅宝大类"], MIBAO_CATEGORY)
        self.assertEqual(mibao.config["觅宝关卡"], "镇岳与蚀脉")
        self.assertEqual(mibao._target_settings(), ["镇岳与蚀脉"])

    def test_cascading_dropdown_fields_follow_road_and_category_visibility(self):
        from ok.core.config_schema import build_config_fields

        prototype = HeroCultivationTask(MagicMock(), None)
        defaults = prototype.default_config
        self.assertNotIn("挑战目标", defaults)
        base_visible = ["主战角色", "援助角色1", "援助角色2", "挑战道路"]
        tail_visible = ["最大挑战次数", "奖励倍数策略"]

        for road in ROAD_OPTIONS:
            if road == "修身之路":
                choices = [(category, CATEGORY_LEVEL_KEYS[category], list(cards))
                           for category, cards in CATEGORY_CARDS.items()]
            elif road == "研武之路":
                choices = [(YANWU_CATEGORY, "研武关卡", list(YANWU_CARDS))]
            else:
                choices = [(MIBAO_CATEGORY, "觅宝关卡", list(MIBAO_CARDS))]
            category_key = {"修身之路": "修身大类", "研武之路": "研武大类", "觅宝之路": "觅宝大类"}[road]
            for category, level_key, level_options in choices:
                with self.subTest(road=road, category=category):
                    cfg = dict(defaults)
                    cfg["挑战道路"] = road
                    cfg[category_key] = category
                    fields = build_config_fields(
                        cfg,
                        prototype.config_description,
                        prototype.config_type,
                        defaults,
                    )
                    visible_keys = [f["key"] for f in fields]
                    self.assertEqual(
                        visible_keys,
                        base_visible + [category_key, level_key] + tail_visible,
                    )
                    by_key = {f["key"]: f for f in fields}
                    self.assertEqual(by_key[category_key]["kind"], "select")
                    self.assertEqual(by_key[level_key]["kind"], "select")
                    self.assertEqual(by_key[level_key]["options"], level_options)

    def test_max_runs_zero_means_until_stamina_empty_and_limits_are_clamped(self):
        self.assertEqual(bare_task()._max_runs(), 0)
        self.assertEqual(bare_task(最大挑战次数=3)._max_runs(), 3)
        self.assertEqual(bare_task(最大挑战次数=999)._max_runs(), 200)
        self.assertEqual(bare_task(最大挑战次数="bad")._max_runs(), 0)

    def test_again_challenge_affordability_uses_stamina_and_permits(self):
        can_afford = HeroCultivationTask._can_afford
        x8 = {"multiplier": 8, "action_cost": 8, "ticket_cost": 8}
        x1 = {"multiplier": 1, "action_cost": 1, "ticket_cost": 0}
        # x1 needs no permit: with zero permits keep repeating while stamina lasts.
        self.assertTrue(can_afford(x1, 1, 0))
        self.assertTrue(can_afford(x1, 10, None))
        self.assertFalse(can_afford(x1, 0, 0))
        # High multiplier needs both currencies; otherwise exit and recalculate.
        self.assertTrue(can_afford(x8, 8, 8))
        self.assertFalse(can_afford(x8, 12, 0))
        self.assertFalse(can_afford(x8, 7, 8))
        self.assertFalse(can_afford(x8, 20, None))

    def test_multiplier_dialog_ocr_parsing(self):
        text = (
            "请选择本场奖励倍数 奖励倍数 8 5 预计获得 B 800 8 24 "
            "行动力消耗 8 行动特许消耗 国 8 取消 确认"
        )
        self.assertEqual(
            parse_multiplier_ocr(text),
            {"multiplier": 8, "action_cost": 8, "ticket_cost": 8},
        )
        self.assertEqual(
            parse_multiplier_ocr("奖励倍数 2 + 预计获得 200 4 8 行动力消耗 2"),
            {"multiplier": 2, "action_cost": 2, "ticket_cost": None},
        )
        self.assertEqual(
            parse_multiplier_ocr("奖励倍数x9 行动力消耗 01"),
            {"multiplier": None, "action_cost": 1, "ticket_cost": None},
        )

    def test_yanwu_multiplier_cost_fallback_matches_live_values(self):
        # Measured on real 研武之路 and 觅宝之路 dialogs: x1..x5 -> action/tickets.
        expected = {
            1: (3, 0), 2: (6, 2), 3: (9, 3), 4: (12, 4), 5: (15, 5),
        }
        for road in ("研武之路", "觅宝之路"):
            for multiplier, (action, tickets) in expected.items():
                with self.subTest(road=road, multiplier=multiplier):
                    got = estimate_multiplier_cost(road, multiplier)
                    self.assertEqual((got["action_cost"], got["ticket_cost"]), (action, tickets))
        self.assertEqual(
            estimate_multiplier_cost("基础材料", 8),
            {"multiplier": 8, "action_cost": 8, "ticket_cost": 8},
        )
        self.assertEqual(estimate_multiplier_cost("研武之路", 1)["ticket_cost"], 0)
        self.assertEqual(estimate_multiplier_cost("觅宝之路", 1)["ticket_cost"], 0)
        # 修身之路: x1=1/0, x6=6/6 (live 2026-12-22: 15 stamina -> 6 after 9 x1 runs).
        self.assertEqual(
            estimate_multiplier_cost("异人技能", 1),
            {"multiplier": 1, "action_cost": 1, "ticket_cost": 0},
        )
        self.assertEqual(
            estimate_multiplier_cost("异人技能", 6),
            {"multiplier": 6, "action_cost": 6, "ticket_cost": 6},
        )

    def test_multiplier_cost_resolution_rejects_misread_ocr_digits(self):
        # Live bug 2026-12-22: 修身 x1 dialog OCR read 行动力消耗 7 while every
        # run actually deducted 1, so the task stopped with 6 stamina left.
        resolved, warning = resolve_multiplier_cost(
            "异人技能", 1, {"multiplier": 1, "action_cost": 7, "ticket_cost": None}
        )
        self.assertEqual(resolved, {"multiplier": 1, "action_cost": 1, "ticket_cost": 0})
        self.assertIsNotNone(warning)
        self.assertIn("7", warning)
        # Matching OCR is accepted without warning.
        resolved, warning = resolve_multiplier_cost(
            "研武之路", 3, {"multiplier": 3, "action_cost": 9, "ticket_cost": 3}
        )
        self.assertEqual(resolved, {"multiplier": 3, "action_cost": 9, "ticket_cost": 3})
        self.assertIsNone(warning)
        # x1 must never charge permits even if OCR is noisy, and missing
        # fields fall back to the schedule silently.
        resolved, warning = resolve_multiplier_cost(
            "异人技能", 1, {"multiplier": 1, "action_cost": 1, "ticket_cost": 5}
        )
        self.assertEqual(resolved["ticket_cost"], 0)
        self.assertIsNotNone(warning)
        resolved, warning = resolve_multiplier_cost(
            "觅宝之路", 2, {"multiplier": 2, "action_cost": 6, "ticket_cost": None}
        )
        self.assertEqual(resolved, {"multiplier": 2, "action_cost": 6, "ticket_cost": 2})
        self.assertIsNone(warning)

    def test_multiplier_policy_config_defaults_aliases_and_invalid(self):
        self.assertEqual(MULTIPLIER_AUTO, "自动最高可用")
        self.assertEqual(MULTIPLIER_X1, "仅 x1")
        self.assertEqual(bare_task()._multiplier_policy(), "auto")
        self.assertEqual(bare_task(奖励倍数策略="自动最高可用")._multiplier_policy(), "auto")
        self.assertEqual(bare_task(奖励倍数策略="最高可用")._multiplier_policy(), "auto")
        self.assertEqual(bare_task(奖励倍数策略="仅 x1")._multiplier_policy(), "x1")
        self.assertEqual(bare_task(奖励倍数策略="只选1倍")._multiplier_policy(), "x1")
        self.assertEqual(normalize_multiplier_policy("X1"), "x1")
        with self.assertRaisesRegex(RuntimeError, "奖励倍数策略不受支持"):
            bare_task(奖励倍数策略="随便")._multiplier_policy()

    def _mock_multiplier_task(self, policy):
        task = bare_task(奖励倍数策略=policy)
        task._tap = MagicMock()
        task._wait_text = MagicMock()
        task._read_multiplier_dialog = MagicMock()
        task._boxes = MagicMock(return_value=[])
        task.sleep = MagicMock()
        return task

    def test_multiplier_strategy_auto_uses_max_but_x1_never_clicks_max(self):
        # Auto (default/legacy behavior): press max -> x3 -> pay 9 action, 3 permits.
        auto = self._mock_multiplier_task("自动最高可用")
        auto._read_multiplier_dialog.return_value = (
            {"multiplier": 3, "action_cost": 9, "ticket_cost": 3}, "dialog x3"
        )
        got_auto = auto._set_max_multiplier("研武之路", 9, 9)
        self.assertEqual(got_auto, {"multiplier": 3, "action_cost": 9, "ticket_cost": 3})
        auto_positions = [c.args[:2] for c in auto._tap.call_args_list]
        self.assertIn((1705, 640), auto_positions)
        self.assertIn((1440, 1006), auto_positions)
        self.assertNotIn((985, 640), auto_positions)

        # x1 policy: never press max. If dialog persisted at x3, decrement twice to x1.
        only1 = self._mock_multiplier_task("仅 x1")
        only1._read_multiplier_dialog.side_effect = [
            ({"multiplier": 3, "action_cost": 9, "ticket_cost": 3}, "dialog x3"),
            ({"multiplier": 2, "action_cost": 6, "ticket_cost": 2}, "dialog x2"),
            ({"multiplier": 1, "action_cost": 3, "ticket_cost": None}, "dialog x1"),
        ]
        got_x1 = only1._set_max_multiplier("研武之路", 9, 9)
        self.assertEqual(got_x1, {"multiplier": 1, "action_cost": 3, "ticket_cost": 0})
        x1_positions = [c.args[:2] for c in only1._tap.call_args_list]
        self.assertNotIn((1705, 640), x1_positions)
        self.assertEqual(x1_positions.count((985, 640)), 2)
        self.assertIn((1440, 1006), x1_positions)

        # Already at x1: simply confirm, no max/minus manipulation.
        fresh = self._mock_multiplier_task("仅 x1")
        fresh._read_multiplier_dialog.return_value = (
            {"multiplier": 1, "action_cost": 1, "ticket_cost": None}, "dialog x1"
        )
        got_xiuzhen = fresh._set_max_multiplier("基础材料", 9, 9)
        self.assertEqual(got_xiuzhen, {"multiplier": 1, "action_cost": 1, "ticket_cost": 0})
        fresh_positions = [c.args[:2] for c in fresh._tap.call_args_list]
        self.assertNotIn((1705, 640), fresh_positions)
        self.assertNotIn((985, 640), fresh_positions)

        # Regression 2026-12-22: 修身 x1 OCR read action cost 7 while 6 stamina
        # was actually enough for x1 (cost 1). The schedule must win so the
        # remaining stamina is still spent instead of stopping early.
        misread = self._mock_multiplier_task("自动最高可用")
        misread._read_multiplier_dialog.return_value = (
            {"multiplier": 1, "action_cost": 7, "ticket_cost": None}, "行动力消耗 7"
        )
        got = misread._set_max_multiplier("异人技能", 6, 0)
        self.assertEqual(got, {"multiplier": 1, "action_cost": 1, "ticket_cost": 0})
        misread.log_warning.assert_called()
        self.assertIn((1440, 1006), [c.args[:2] for c in misread._tap.call_args_list])
        self.assertTrue(HeroCultivationTask._can_afford(got, 6, 0))
        self.assertFalse(HeroCultivationTask._can_afford(got, 0, 0))

    def test_activity_reward_claim_dismisses_all_continue_popups(self):
        fake = bare_task()
        popup1 = [SimpleNamespace(name="恭喜获得 280"), SimpleNamespace(name="点击继续")]
        popup2 = [SimpleNamespace(name="恭喜获得 金鳞币"), SimpleNamespace(name="点击继续")]
        done = [SimpleNamespace(name="今日活跃度 100/100"), SimpleNamespace(name="已领取")]
        fake._boxes = MagicMock(side_effect=[popup1, popup2, done])
        fake._join = lambda boxes: " ".join(b.name for b in boxes)
        fake._tap_box = MagicMock()
        closed = fake._dismiss_reward_popups(label="日常任务")
        self.assertEqual(closed, 2)
        self.assertEqual(fake._tap_box.call_count, 2)
        self.assertEqual(fake._tap_box.call_args_list[0].args[0].name, "点击继续")
        self.assertEqual(fake._tap_box.call_args.kwargs["wait"], 1.4)

    def test_daily_tasks_scene_with_growth_and_challenge_columns_is_not_adventure_map(self):
        boxes = [
            SimpleNamespace(name=n)
            for n in (
                "任务", "主界面", "新手历程", "日常任务", "今日活跃度 100/100",
                "活跃度100可领取", "280", "领取", "成长之路", "挑战之路",
                "冒险任务", "活跃度+50", "已结束", "快速对决或极速单挑",
            )
        ]
        self.assertEqual(YirenTask._scene(bare_task(), boxes), "tasks")
        # Adventure-map / hub OCR also contains 今日活跃度(0/100), 成长 and 挑战.
        adventure_map = [
            SimpleNamespace(name=n)
            for n in (
                "冒险等级初窥世相（8级）", "冒险任务", "日常任务",
                "今日活跃度(0/100)", "章节进度4/33", "成长", "挑战",
            )
        ]
        self.assertEqual(YirenTask._scene(bare_task(), adventure_map), "adventure_map")

    def test_claim_visible_clicks_top_right_button_and_skips_status_text(self):
        status = SimpleNamespace(name="活跃度100可领取", x=2190, y=268, width=240, height=28)
        claimed = SimpleNamespace(name="已领取", x=2360, y=268, width=90, height=40)
        claim = SimpleNamespace(name="领取", x=2350, y=262, width=110, height=52)

        fake = bare_task()
        fake._scale = MagicMock(return_value=1.0)
        fake._boxes = MagicMock(side_effect=[
            [status, claimed, claim],
            [status, claimed],
        ])
        fake._tap_box = MagicMock()
        fake._dismiss_reward_popups = MagicMock(return_value=0)
        clicks = fake._claim_visible(max_clicks=4, label="日常任务")
        self.assertEqual(clicks, 1)
        fake._tap_box.assert_called_once()
        self.assertIs(fake._tap_box.call_args.args[0], claim)
        self.assertEqual(fake._tap_box.call_args.kwargs["wait"], 1.6)

        # Status text alone must not be treated as a clickable claim button.
        only_status = bare_task()
        only_status._scale = MagicMock(return_value=1.0)
        only_status._boxes = MagicMock(return_value=[status, claimed])
        only_status._tap_box = MagicMock()
        only_status._dismiss_reward_popups = MagicMock(return_value=0)
        self.assertEqual(only_status._claim_visible(max_clicks=4, label="日常任务"), 0)
        only_status._tap_box.assert_not_called()

    @unittest.skipUnless(
        (TEMPLATES / "daily_activity_orange_1920x1080.jpg").exists(),
        "需要本地无文字橙色活跃度按钮截图 fixture",
    )
    def test_claim_visible_falls_back_to_orange_activity_button(self):
        # 2026-12-24 live: 100/100 milestone button rendered as a textless orange
        # bar; OCR only read the adjacent '280' and skipped claiming entirely.
        src = cv2.imdecode(
            np.fromfile(str(TEMPLATES / "daily_activity_orange_1920x1080.jpg"), dtype=np.uint8),
            cv2.IMREAD_COLOR,
        )
        self.assertEqual(src.shape[:2], (1080, 1920))
        for w, h in ((1920, 1080), (2560, 1440), (1280, 720)):
            with self.subTest(resolution=f"{w}x{h}"):
                frame = src if (w, h) == (1920, 1080) else cv2.resize(
                    src, (w, h),
                    interpolation=cv2.INTER_AREA if w < 1920 else cv2.INTER_CUBIC,
                )
                fake = bare_task()
                fake._executor = SimpleNamespace(
                    frame=frame, method=SimpleNamespace(width=w, height=h)
                )
                fake._scale = MagicMock(return_value=w / 2560)
                fake._boxes = MagicMock(return_value=[
                    SimpleNamespace(name="今日活跃度 100/100"),
                    SimpleNamespace(name="280"),
                ])
                fake._tap_box = MagicMock()
                claimed_frame = cv2.imread(str(TEMPLATES / "daily_tasks_pve.png"))
                self.assertIsNotNone(claimed_frame)

                def _dismiss(_frame=claimed_frame, **_kwargs):
                    # Claiming removes the orange bar from the live screen.
                    fake._executor.frame = _frame
                    return 1

                fake._dismiss_reward_popups = MagicMock(side_effect=_dismiss)
                self.assertEqual(fake._claim_visible(max_clicks=4, label="日常任务"), 1)
                box = fake._tap_box.call_args.args[0]
                self.assertEqual(box.name, "活跃度领取")
                self.assertAlmostEqual(
                    (box.x + box.width / 2) / w,
                    (2215 + 207 / 2) / 2560,
                    delta=0.01,
                )
                self.assertAlmostEqual(
                    (box.y + box.height / 2) / h,
                    (244 + 59 / 2) / 1440,
                    delta=0.01,
                )

        # Claimed/older daily tasks screen has no orange bar -> no blind click.
        claimed = cv2.imread(str(TEMPLATES / "daily_tasks_pve.png"))
        self.assertIsNotNone(claimed)
        fake = bare_task()
        fake._executor = SimpleNamespace(
            frame=claimed, method=SimpleNamespace(width=2560, height=1440)
        )
        fake._scale = MagicMock(return_value=1.0)
        fake._boxes = MagicMock(return_value=[SimpleNamespace(name="活跃度100可领取")])
        fake._tap_box = MagicMock()
        self.assertEqual(fake._claim_visible(max_clicks=4, label="日常任务"), 0)
        fake._tap_box.assert_not_called()

    def test_character_manager_tab_is_registered_and_importable(self):
        from ui.character_manager import CharacterManagerTab

        self.assertIn(["ui.character_manager", "CharacterManagerTab"], project_config["custom_tabs"])
        self.assertEqual(CharacterManagerTab.__name__, "CharacterManagerTab")

    def test_official_character_roster_is_offered_for_naming(self):
        from tasks import characters as chars

        self.assertEqual(len(chars.OFFICIAL_CHARACTER_NAMES), 19)
        self.assertEqual(len(set(chars.OFFICIAL_CHARACTER_NAMES)), 19)
        # Built-in templates (6 COCO + 4 extra avatars) are all part of the official roster.
        self.assertTrue(set(CHARACTER_NAMES).issubset(chars.OFFICIAL_CHARACTER_NAMES))
        self.assertTrue(set(chars.BUILTIN_CHARACTER_NAMES).issubset(chars.OFFICIAL_CHARACTER_NAMES))
        for name in ("张灵玉", "希", "云", "柳妍妍", "诸葛观", "苑陶", "凌九",
                     "荣山", "诸葛升", "憨蛋儿", "巴伦", "薛幡", "如花（火器）"):
            self.assertIn(name, chars.OFFICIAL_CHARACTER_NAMES)
        candidates = chars.candidate_character_names()
        for name in (*chars.OFFICIAL_CHARACTER_NAMES, *chars.UPCOMING_CHARACTER_NAMES):
            self.assertIn(name, candidates)
        self.assertEqual(set(chars.character_names()), set(chars.BUILTIN_CHARACTER_NAMES))
        self.assertEqual(chars.canonical_character("张灵玉"), "张灵玉")
        self.assertEqual(chars.canonical_character("如花(火器)"), "如花（火器）")
        self.assertEqual(chars.canonical_character("火如花"), "如花（火器）")
        self.assertEqual(chars.canonical_character("憨蛋"), "憨蛋儿")
        self.assertEqual(chars.canonical_character("王也"), "王也（入世）")
        self.assertEqual(chars.canonical_character("王也(入世)"), "王也（入世）")

    def test_custom_character_store_save_dedupe_delete_and_refresh_options(self):
        from tasks import characters as chars

        def make_avatar(seed):
            rng = np.random.default_rng(seed)
            image = np.zeros((175, 155, 3), dtype=np.uint8)
            image[:, :] = rng.integers(20, 230, size=(1, 1, 3), dtype=np.uint8)
            cv2.circle(image, (int(rng.integers(30, 120)), int(rng.integers(40, 130))),
                       int(rng.integers(20, 45)), (40, 200, 240), -1)
            cv2.rectangle(image, (10, 100), (140, 170), (180, 60, 40), -1)
            return image

        old = os.environ.get("OK_YRZX_CHARACTERS_DIR")
        with tempfile.TemporaryDirectory(prefix="yrzx_store_") as tmp:
            os.environ["OK_YRZX_CHARACTERS_DIR"] = tmp
            try:
                img1 = make_avatar(1)
                path, added = chars.save_avatar_template("新角色·甲", img1)
                self.assertTrue(added)
                self.assertTrue(path.is_file())
                self.assertIn("新角色·甲", chars.character_names())
                self.assertEqual(chars.canonical_character("新角色·甲"), "新角色·甲")
                self.assertEqual(chars.canonical_character(" 新角色·甲 "), "新角色·甲")

                # Saving the same portrait again is deduplicated.
                _path2, added_again = chars.save_avatar_template("新角色·甲", img1)
                self.assertFalse(added_again)
                self.assertEqual(len(chars.load_custom_templates()["新角色·甲"]), 1)

                # A different portrait for the same character adds a second template.
                _path3, added_second = chars.save_avatar_template("新角色·甲", make_avatar(2))
                self.assertTrue(added_second)
                self.assertEqual(len(chars.load_custom_templates()["新角色·甲"]), 2)

                # Template cap keeps only the newest N files.
                for seed in range(3, 7):
                    chars.save_avatar_template("限两张某", make_avatar(seed), max_templates=2)
                self.assertEqual(len(chars.load_custom_templates()["限两张某"]), 2)

                # Task dropdown options refresh from the saved custom characters.
                task = bare_task()
                task.config_type = {
                    "主战角色": {"type": "drop_down", "options": list(CHARACTER_NAMES)},
                    "援助角色1": {"type": "drop_down", "options": ["无"] + list(CHARACTER_NAMES)},
                    "援助角色2": {"type": "drop_down", "options": ["无"] + list(CHARACTER_NAMES)},
                }
                task.config_description = {"主战角色": ""}
                task.refresh_character_options()
                self.assertIn("新角色·甲", task.config_type["主战角色"]["options"])
                self.assertIn("新角色·甲", task.config_type["援助角色1"]["options"])
                self.assertIn("新角色·甲", task.config_type["援助角色2"]["options"])
                self.assertIn("张灵玉", task.config_type["主战角色"]["options"])
                self.assertIn("王也（入世）", task.config_type["援助角色2"]["options"])
                self.assertIn("新角色·甲", task.config_description["主战角色"])

                removed = chars.remove_custom_character("新角色·甲")
                self.assertEqual(removed, 2)
                self.assertNotIn("新角色·甲", chars.character_names())
                self.assertEqual(chars.canonical_character("新角色·甲"), None)
                self.assertFalse(path.exists())
                # Built-in names and aliases remain available.
                self.assertEqual(chars.canonical_character("如花"), "如花（双头蛇）")
                self.assertEqual(chars.canonical_character("张楚岚(绛宫雷)"), "张楚岚（绛宫雷）")
            finally:
                if old is None:
                    os.environ.pop("OK_YRZX_CHARACTERS_DIR", None)
                else:
                    os.environ["OK_YRZX_CHARACTERS_DIR"] = old

    def test_difficulty_text_markers_take_priority_and_choose_highest_unlocked(self):
        fake = bare_task()
        locked_box = SimpleNamespace(name="难度3未解锁", x=2260, y=360, width=120, height=32)
        unlocked_box = SimpleNamespace(name="难度2已解锁", x=2260, y=302, width=120, height=32)
        self.assertTrue(fake._is_difficulty_locked(locked_box))
        self.assertFalse(fake._is_difficulty_locked(unlocked_box))
        # Also support OCR returning 未解锁 as a separate nearby token.
        plain_row = SimpleNamespace(name="难度3", x=2264, y=360, width=80, height=32)
        marker = SimpleNamespace(name="未解锁", x=2350, y=360, width=90, height=32)
        self.assertTrue(fake._is_difficulty_locked(plain_row, [plain_row, marker]))
        rows = [
            {"number": 1, "locked": False},
            {"number": 2, "locked": False},
            {"number": 3, "locked": True},
        ]
        self.assertEqual(highest_unlocked_difficulty(rows), 2)
        self.assertIsNone(highest_unlocked_difficulty([{"number": 3, "locked": True}]))

    def test_season_claim_button_recognition_and_claimed_exclusion(self):
        boxes = [
            SimpleNamespace(name="赛季1·风起", x=149, y=304),
            SimpleNamespace(name="一键领取", x=2024, y=1096),
            SimpleNamespace(name="已领取", x=2024, y=1096),
            SimpleNamespace(name="购买特辑", x=2267, y=1096),
        ]
        self.assertEqual(find_season_entry(boxes).name, "赛季1·风起")
        found = find_season_claim_button(boxes)
        self.assertEqual([b.name for b in found], ["一键领取"])
        # Real OCR frequently drops the leading 一.
        self.assertEqual(find_season_claim_button([SimpleNamespace(name="键领取", x=2024, y=1096)])[0].name, "键领取")
        self.assertEqual(find_season_claim_button(boxes[2:]), [])

    def test_daily_routine_order_mail_then_battle_then_claims(self):
        from tasks.daily_routine import DAILY_STEPS

        labels = [label for label, _cls in DAILY_STEPS]
        self.assertEqual(
            labels,
            ["进入游戏", "领取邮件", "修身/研武/觅宝之路", "活动签到", "日常任务领奖", "赛季通行证"],
        )
        self.assertLess(labels.index("领取邮件"), labels.index("修身/研武/觅宝之路"))
        self.assertEqual(labels[-2:], ["日常任务领奖", "赛季通行证"])


@unittest.skipUnless(
    HAS_PRIVATE_FIXTURES,
    "ok_templates 原始截图含个人游戏信息，未随公开仓库发布；这些 OCR/模板回归在本地素材齐全时运行",
)
class TestCultivationRecognition(unittest.TestCase):
    """Real OCR + exported template recognition using TaskTestCase runtime."""

    @classmethod
    def setUpClass(cls):
        from ok.test.TaskTestCase import TaskTestCase

        # Reuse the library's managed test runtime without duplicating its setup.
        class Harness(TaskTestCase):
            task_class = HeroCultivationTask
            config = copy.deepcopy(project_config)

        Harness.config["gui"] = None
        Harness.config["use_gui"] = False
        Harness.config["mcp"] = {**Harness.config.get("mcp", {}), "enabled": False}
        Harness.setUpClass()
        cls.harness_cls = Harness
        cls.task = Harness.task
        cls.h = Harness()
        cls._res_tempdir = tempfile.TemporaryDirectory(prefix="yrzx_res_")

    @classmethod
    def tearDownClass(cls):
        try:
            cls.harness_cls.tearDownClass()
        finally:
            cls._res_tempdir.cleanup()

    def tearDown(self):
        self.task.reset_scene()

    def _image(self, name):
        path = TEMPLATES / name
        self.assertTrue(path.exists(), f"missing fixture: {path}")
        self.h.set_image(str(path))
        self.task.reset_scene()
        self.h.set_image(str(path))
        return path

    def _scaled_image(self, name, width, height):
        """Down/up-sample a real fixture to another 16:9 resolution and load it."""
        src = cv2.imdecode(
            np.fromfile(str(TEMPLATES / name), dtype=np.uint8), cv2.IMREAD_COLOR
        )
        self.assertIsNotNone(src, f"unreadable fixture: {name}")
        interpolation = cv2.INTER_AREA if width < src.shape[1] else cv2.INTER_CUBIC
        resized = cv2.resize(src, (width, height), interpolation=interpolation)
        path = Path(self._res_tempdir.name) / f"{Path(name).stem}_{width}x{height}.png"
        ok, encoded = cv2.imencode(".png", resized)
        self.assertTrue(ok)
        encoded.tofile(str(path))
        self.h.set_image(str(path))
        self.task.reset_scene()
        self.h.set_image(str(path))
        return path

    def test_16_9_resolutions_keep_ocr_and_template_recognition(self):
        resolutions = (
            (1280, 720), (1366, 768), (1600, 900),
            (1920, 1080), (2560, 1440), (3840, 2160),
        )
        for w, h in resolutions:
            with self.subTest(resolution=f"{w}x{h}"):
                # Hub + season card OCR anchored to frame-relative positions.
                self._scaled_image("season_hub_entry.png", w, h)
                boxes = self.task._boxes()
                self.assertEqual(self.task._scene(boxes), "hub", self.task._join(boxes)[:240])
                self.assertIsNotNone(find_season_entry(boxes, w, h))
                self.assertEqual(self.task.hub_mode(boxes), "adventure")

                # User-supplied 切磋模式 hub: recognized across all resolutions.
                self._scaled_image("hub_duel_mode.jpg", w, h)
                boxes = self.task._boxes()
                self.assertEqual(self.task._scene(boxes), "hub", self.task._join(boxes)[:240])
                self.assertEqual(self.task.hub_mode(boxes), "duel", self.task._join(boxes)[-160:])

                # Overview scene uses current-height fractions.
                self._scaled_image("cultivation_overview.png", w, h)
                boxes = self.task._boxes()
                self.assertEqual(
                    self.task._scene(boxes), "cultivation_overview", self.task._join(boxes)[:240]
                )

                # Detail cards + difficulty text locks.
                self._scaled_image("difficulty_dropdown_locked.png", w, h)
                boxes = self.task._boxes()
                entries = self.task._difficulty_entries(boxes)
                self.assertEqual([n for n, _b in entries], [1, 2, 3, 4])
                locked = {n for n, b in entries if self.task._is_difficulty_locked(b, boxes)}
                self.assertEqual(locked, {2, 3, 4})

                # 研武详情页同款锁图标（更低对比度/不同行高）。
                self._scaled_image("yanwu_detail_dropdown_locked.png", w, h)
                boxes = self.task._boxes()
                entries = self.task._difficulty_entries(boxes)
                self.assertEqual([n for n, _b in entries], [1, 2, 3, 4])
                locked = {n for n, b in entries if self.task._is_difficulty_locked(b, boxes)}
                self.assertEqual(locked, {2, 3, 4})

                # Five visible skill cards in a detail page.
                self._scaled_image("cultivation_skill.png", w, h)
                boxes = self.task._boxes()
                cards = {
                    norm_label(b.name) for b in self.task._cards_on_detail(boxes).values()
                }
                self.assertEqual(cards, {norm_label(x) for x in CATEGORY_CARDS["异人技能"]})

                # Resampled avatar templates: all six portraits on the roster.
                self._scaled_image("roster_empty.png", w, h)
                avatars = self.task._detect_avatars(frame=self.task.frame)
                self.assertEqual(set(avatars), set(CHARACTER_NAMES))

                # Filled formation fast path + support-avatar template matching.
                self._scaled_image("formation_filled.png", w, h)
                boxes = self.task._boxes()
                self.assertTrue(self.task._support_slots_filled())
                support = self.task._detect_avatars(
                    frame=self.task.frame, roi=self.task._formation_support_roi()
                )
                self.assertEqual(set(support), {"如花（双头蛇）", "张楚岚"})
                self.assertTrue(
                    self.task._formation_ready_matching(
                        boxes, "冯宝宝", ["如花（双头蛇）", "张楚岚"]
                    )
                )

                # Multiplier dialog crop is resolution-relative; numbers may fall
                # back to estimate_multiplier_cost when OCR drops a tiny ticket field.
                self._scaled_image("multiplier_dialog.png", w, h)
                self.assertEqual(self.task._scene(), "multiplier_dialog")
                info, text = self.task._read_multiplier_dialog()
                self.assertEqual(info["multiplier"], 9, text)
                self.assertIn(info["action_cost"], (None, 9), text)
                self.assertIn(info["ticket_cost"], (None, 9), text)

                # Settlement HUD + top resource OCR.
                self._scaled_image("battle_success.png", w, h)
                boxes = self.task._boxes()
                self.assertEqual(self.task._scene(boxes), "battle_result")
                stamina, tickets, raw = self.task._read_resources()
                self.assertEqual((stamina, tickets), (19, 8), raw)

    def test_hub_mode_recognition_on_real_duel_and_adventure_fixtures(self):
        for name, expected in (
            ("hub_duel_mode.jpg", "duel"),
            ("season_hub_entry.png", "adventure"),
        ):
            with self.subTest(fixture=name):
                self._image(name)
                boxes = self.task._boxes()
                self.assertEqual(self.task._scene(boxes), "hub", self.task._join(boxes)[:240])
                self.assertEqual(self.task.hub_mode(boxes), expected, self.task._join(boxes))

    def test_blank_frame_has_no_avatar_or_support_matches(self):
        path = Path(self._res_tempdir.name) / "blank_1280x720.png"
        ok, encoded = cv2.imencode(".png", np.zeros((720, 1280, 3), dtype=np.uint8))
        self.assertTrue(ok)
        encoded.tofile(str(path))
        self.h.set_image(str(path))
        self.task.reset_scene()
        self.h.set_image(str(path))
        self.assertEqual(self.task._detect_avatars(frame=self.task.frame), {})
        self.assertFalse(self.task._support_slots_filled())

    def test_roster_detection_guesses_builtin_names_and_matches_custom_templates(self):
        from tasks import characters as chars

        path = self._image("roster_empty.png")
        frame = self.task.frame
        cards = chars.detect_roster_avatars(frame)
        self.assertEqual([c["slot"] for c in cards], [0, 1, 2, 3, 4, 5])
        for card in cards:
            self.assertEqual(card["image"].shape[:2], (175, 155))
        self.assertEqual([c["guess"] for c in cards], list(CHARACTER_NAMES))

        # Real play resolutions: 6 cards detected and built-in names still prefilled.
        src = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_COLOR)
        for w, h in ((1920, 1080), (1280, 720)):
            resized = cv2.resize(src, (w, h), interpolation=cv2.INTER_AREA)
            found = chars.detect_roster_avatars(resized)
            self.assertEqual([c["slot"] for c in found], [0, 1, 2, 3, 4, 5], f"{w}x{h}")
            self.assertEqual([c["guess"] for c in found], list(CHARACTER_NAMES), f"{w}x{h}")

        # A blank frame must not produce avatar cards.
        blank = np.zeros((720, 1280, 3), dtype=np.uint8)
        self.assertEqual(chars.detect_roster_avatars(blank), [])

        old = os.environ.get("OK_YRZX_CHARACTERS_DIR")
        with tempfile.TemporaryDirectory(prefix="yrzx_roster_") as tmp:
            os.environ["OK_YRZX_CHARACTERS_DIR"] = tmp
            try:
                chars.save_avatar_template("自定义甲", cards[0]["image"])
                chars.save_avatar_template("自定义乙", cards[3]["image"])
                found = chars.match_custom_avatars(frame, self.task._roster_roi(), existing=())
                self.assertEqual(set(found), {"自定义甲", "自定义乙"})
                self.assertAlmostEqual(found["自定义甲"].x, 300, delta=8)
                self.assertAlmostEqual(found["自定义甲"].y, 305, delta=8)
                self.assertAlmostEqual(found["自定义乙"].x, 1085, delta=8)
                self.assertAlmostEqual(found["自定义乙"].y, 315, delta=8)
                # Existing built-in matches win; the same slot is never labeled twice.
                avatars = self.task._detect_avatars(frame=frame)
                self.assertEqual(set(avatars), set(CHARACTER_NAMES))
            finally:
                if old is None:
                    os.environ.pop("OK_YRZX_CHARACTERS_DIR", None)
                else:
                    os.environ["OK_YRZX_CHARACTERS_DIR"] = old

    @unittest.skipUnless(
        HAS_EIGHT_SLOT_FIXTURE, "需要本地 8 槽位『选择异人』截图 fixture"
    )
    def test_roster_detection_supports_multi_row_grid(self):
        from tasks import characters as chars

        path = TEMPLATES / "roster_eight_1920x1080.jpg"
        self.assertTrue(path.exists(), f"missing fixture: {path}")
        src = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_COLOR)
        self.assertEqual(src.shape[:2], (1080, 1920))
        expected_guesses = [
            "冯宝宝", "张楚岚", "如花（双头蛇）", "诸葛青", "夏禾", "柳妍妍", "张楚岚（绛宫雷）", "薛幡"
        ]
        for w, h in ((1920, 1080), (2560, 1440), (1280, 720)):
            with self.subTest(resolution=f"{w}x{h}"):
                frame = src if (w, h) == (1920, 1080) else cv2.resize(
                    src, (w, h),
                    interpolation=cv2.INTER_AREA if w < 1920 else cv2.INTER_CUBIC,
                )
                cards = chars.detect_roster_avatars(frame)
                self.assertEqual([c["slot"] for c in cards], list(range(8)))
                self.assertEqual([c["guess"] for c in cards], expected_guesses)
                for card in cards:
                    self.assertEqual(card["image"].shape[:2], (175, 155))

        # Two-row grid: duplicate the sharp card band into the second row.
        # The blurred background must never create phantom cards in empty rows.
        two_rows = src.copy()
        shift = round(chars.ROSTER_ROW_PITCH * (1920 / 2560))
        two_rows[180 + shift:420 + shift, 150:1780] = src[180:420, 150:1780]
        cards = chars.detect_roster_avatars(two_rows)
        self.assertEqual([c["slot"] for c in cards], list(range(16)))
        self.assertEqual([c["guess"] for c in cards], expected_guesses * 2)

        # Auto-battle roster ROI must reach the multi-row grid while never
        # treating right-side 援助位 portraits as roster avatars.
        self._image("roster_eight_1920x1080.jpg")
        roi = self.task._roster_roi()
        last_x, last_y, last_w, last_h = chars.ROSTER_SLOT_CROPS[15]
        scale = (getattr(self.task, "width", 2560) or 2560) / 2560
        self.assertGreaterEqual(roi.x + roi.width, (last_x + last_w) * scale)
        self.assertGreaterEqual(roi.y + roi.height, (last_y + last_h) * scale)
        self._image("formation_filled.png")
        custom_dir = Path(os.environ["OK_YRZX_CHARACTERS_DIR"])
        for old in custom_dir.glob("*"):
            if old.is_file():
                old.unlink()
        support_crop = self.task.frame[472:647, 2020:2175]
        chars.save_avatar_template("援助位测试角色", support_crop)
        self.assertNotIn("援助位测试角色", self.task._detect_avatars())

    def test_daily_pve_button_is_selected_not_pvp(self):
        self._image("daily_tasks_pve.png")
        boxes = self.task._boxes()
        button = self.task._find_daily_pve_button(boxes)
        self.assertIsNotNone(button, self.task._join(boxes)[:400])
        # PvE rows are lower than the two 切磋 rows in every supplied version.
        self.assertGreater(button.y, 850)
        self.assertIn("立即前往", button.name)

    def test_entry_scenes_and_cultivation_overview(self):
        for name, expected in (
            ("adventure_map.png", "adventure_map"),
            ("adventure_map_initial.png", "adventure_map"),
            ("adventure_cultivation.jpg", "cultivation_overview"),
            ("cultivation_overview.png", "cultivation_overview"),
        ):
            with self.subTest(name=name):
                self._image(name)
                boxes = self.task._boxes()
                text = self.task._join(boxes)
                self.assertEqual(self.task._scene(boxes), expected, text[:300])
                if expected == "adventure_map":
                    self.assertIn("成长", text)
                    self.assertIn("挑战", text)
                else:
                    for category in CATEGORY_CARDS:
                        self.assertIn(category, text)

    def test_all_dungeon_card_names_are_recognized(self):
        fixtures = {
            "基础材料": ("cultivation_basic_materials.png", "cultivation_basic_detail.png"),
            "异人突破": ("cultivation_hero_breakthrough.png",),
            "法器突破": ("cultivation_artifact_breakthrough.png",),
            "异人技能": ("cultivation_skill.png",),
        }
        for category, names in fixtures.items():
            for name in names:
                with self.subTest(category=category, fixture=name):
                    self._image(name)
                    boxes = self.task._boxes()
                    self.assertEqual(self.task._scene(boxes), "cultivation_detail")
                    cards = list(self.task._cards_on_detail(boxes).values())
                    got = {norm_label(c.name) for c in cards}
                    expected = {norm_label(c) for c in CATEGORY_CARDS[category]}
                    self.assertEqual(got, expected, self.task._join(boxes)[:400])
                    self.assertIn("难度1", self.task._join(boxes).replace(" ", ""))

    def test_difficulty_lock_template_distinguishes_locked_rows(self):
        self._image("difficulty_dropdown_locked.png")
        boxes = self.task._boxes()
        entries = self.task._difficulty_entries(boxes)
        self.assertEqual([n for n, _b in entries], [1, 2, 3, 4])
        locked = {n for n, b in entries if self.task._is_difficulty_locked(b)}
        self.assertEqual(locked, {2, 3, 4})
        self.assertEqual(max(n for n, _b in entries if n not in locked), 1)

    def test_yanwu_overview_has_all_five_cards_across_carousel(self):
        seen = set()
        for name, expected in (
            ("yanwu_overview_left.png", ("金行研武", "木行研武", "水行研武", "火行研武")),
            ("yanwu_overview_right.png", ("木行研武", "水行研武", "火行研武", "土行研武")),
        ):
            with self.subTest(name=name):
                self._image(name)
                boxes = self.task._boxes()
                self.assertEqual(self.task._scene(boxes), "cultivation_overview", self.task._join(boxes)[:300])
                got = set(self.task._visible_yanwu_cards(boxes))
                expected_norm = {norm_label(x) for x in expected}
                self.assertEqual(got, expected_norm)
                seen.update(got)
        self.assertEqual(seen, {norm_label(x) for x in YANWU_CARDS})

    def test_yanwu_detail_difficulty_locks_and_multiplier_cost_ocr(self):
        self._image("yanwu_detail_dropdown_locked.png")
        boxes = self.task._boxes()
        self.assertEqual(self.task._scene(boxes), "cultivation_detail", self.task._join(boxes)[:300])
        entries = self.task._difficulty_entries(boxes)
        self.assertEqual([n for n, _b in entries], [1, 2, 3, 4])
        locked = {n for n, b in entries if self.task._is_difficulty_locked(b)}
        self.assertEqual(locked, {2, 3, 4})
        self.assertEqual(max(n for n, _b in entries if n not in locked), 1)
        self.assertIn("木行研武", self.task._join(boxes))
        self.assertIn("消耗", self.task._join(boxes))

        self._image("yanwu_multiplier_x3.png")
        info, text = self.task._read_multiplier_dialog()
        self.assertEqual(info, {"multiplier": 3, "action_cost": 9, "ticket_cost": 3}, text)
        self.assertEqual(self.task._scene(), "multiplier_dialog")

    def test_mibao_overview_cards_detail_and_multiplier_cost_ocr(self):
        seen = set()
        for name, expected in (
            ("live_mibao_overview_left.png", ("炼锋与乱神", "蔓刃与震魄", "寒渊与摧元", "赤炎与破窍")),
            ("live_mibao_overview_right.png", ("蔓刃与震魄", "寒渊与摧元", "赤炎与破窍", "镇岳与蚀脉")),
        ):
            with self.subTest(name=name):
                self._image(name)
                boxes = self.task._boxes()
                self.assertEqual(self.task._scene(boxes), "cultivation_overview", self.task._join(boxes)[:300])
                got = set(self.task._visible_mibao_cards(boxes))
                self.assertEqual(got, {norm_label(x) for x in expected})
                seen.update(got)
        self.assertEqual(seen, {norm_label(x) for x in MIBAO_CARDS})

        self._image("live_mibao_detail_lianfeng.png")
        boxes = self.task._boxes()
        text = self.task._join(boxes)
        self.assertEqual(self.task._scene(boxes), "cultivation_detail", text[:300])
        self.assertIn("炼锋与乱神", text)
        self.assertIn("异人等级推荐", text)
        self.assertIn("难度1", text.replace(" ", ""))
        self.assertIn("消耗", text)

        for name, expected in (
            ("live_mibao_multiplier_x1.png", {"multiplier": 1, "action_cost": 3, "ticket_cost": None}),
            ("live_mibao_multiplier_x2.png", {"multiplier": 2, "action_cost": 6, "ticket_cost": 2}),
            ("live_mibao_multiplier_x5.png", {"multiplier": 5, "action_cost": 15, "ticket_cost": 5}),
        ):
            with self.subTest(name=name):
                self._image(name)
                info, dialog_text = self.task._read_multiplier_dialog()
                self.assertEqual(info, expected, dialog_text)
                self.assertEqual(self.task._scene(), "multiplier_dialog")

    def test_season_pass_entry_special_page_and_claim_button_states(self):
        self._image("season_hub_entry.png")
        boxes = self.task._boxes()
        self.assertEqual(self.task._scene(boxes), "hub")
        self.assertIsNotNone(find_season_entry(boxes), self.task._join(boxes)[:280])

        self._image("season_overview.png")
        boxes = self.task._boxes()
        self.assertEqual(self.task._scene(boxes), "season_overview", self.task._join(boxes)[:280])
        tabs = [b for b in self.task._find(boxes, ("特辑",), exact=True) if b.y > 1440 * 0.65]
        self.assertEqual(len(tabs), 1)

        self._image("season_special_claimable.png")
        boxes = self.task._boxes()
        self.assertEqual(self.task._scene(boxes), "season_special", self.task._join(boxes)[:280])
        buttons = find_season_claim_button(boxes)
        self.assertEqual(len(buttons), 1, self.task._join(boxes)[:400])
        self.assertIn("键领取", buttons[0].name)

        self._image("season_special_claimed.png")
        boxes = self.task._boxes()
        self.assertEqual(self.task._scene(boxes), "season_special")
        self.assertEqual(find_season_claim_button(boxes), [])
        self.assertIn("购买特辑", self.task._join(boxes))

        self._image("season_reward_popup.png")
        text = self.task._join(self.task._boxes())
        self.assertIn("恭喜获得", text)
        self.assertIn("点击继续", text)

    def test_avatar_templates_work_when_roster_order_changes(self):
        self._image("roster_empty.png")
        boxes = self.task._boxes()
        avatars = self.task._detect_avatars(frame=self.task.frame)
        self.assertEqual(set(avatars), set(CHARACTER_NAMES))
        self.assertEqual(self.task._roster_roles(boxes, avatars), {})
        empty_zhang = avatars["张楚岚"].x
        empty_zhuge = avatars["诸葛青"].x
        self.assertLess(empty_zhang, empty_zhuge)

        self._image("roster_initial_selected.png")
        boxes = self.task._boxes()
        avatars = self.task._detect_avatars(frame=self.task.frame)
        self.assertEqual(set(avatars), set(CHARACTER_NAMES))
        # In this saved preset roster order differs: 诸葛青 appears before 张楚岚.
        self.assertLess(avatars["诸葛青"].x, avatars["张楚岚"].x)
        roles = self.task._roster_roles(boxes, avatars)
        self.assertEqual(roles.get("冯宝宝"), "主战")
        self.assertEqual(roles.get("如花（双头蛇）"), "援助")
        self.assertEqual(roles.get("诸葛青"), "援助")
        self.assertEqual(len(roles), 3)

    def test_avatar_templates_negative_on_non_roster_screen(self):
        self._image("battle_success.png")
        self.assertEqual(self.task._detect_avatars(frame=self.task.frame), {})

    def test_filled_formation_matches_config_and_skips_reselection(self):
        self._image("formation_filled.png")
        boxes = self.task._boxes()
        self.assertEqual(self.task._scene(boxes), "formation")
        self.assertTrue(self.task._support_slots_filled())
        support_avatars = self.task._detect_avatars(
            frame=self.task.frame, roi=self.task._formation_support_roi()
        )
        self.assertEqual(set(support_avatars), {"如花（双头蛇）", "张楚岚"})
        self.assertTrue(
            self.task._formation_ready_matching(
                boxes, "冯宝宝", ["如花（双头蛇）", "张楚岚"]
            )
        )
        # Full but different configured support -> must not blindly deploy.
        self.assertFalse(
            self.task._formation_ready_matching(boxes, "冯宝宝", ["如花（双头蛇）", "夏禾"])
        )
        # Empty team -> must go through quick formation.
        self._image("team_edit_empty.png")
        boxes = self.task._boxes()
        self.assertFalse(self.task._support_slots_filled())
        self.assertFalse(
            self.task._formation_ready_matching(
                boxes, "冯宝宝", ["如花（双头蛇）", "张楚岚"]
            )
        )

    def test_battle_settings_overlay_is_its_own_scene(self):
        self._image("settings_overlay.png")
        boxes = self.task._boxes()
        text = self.task._join(boxes)
        self.assertEqual(self.task._scene(boxes), "battle_settings")
        self.assertIn("显示设置", text)
        self.assertIn("退出战斗", text)

    def test_battle_states_results_and_resources(self):
        self._image("battle_active.png")
        boxes = self.task._boxes()
        text = self.task._join(boxes)
        self.assertEqual(self.task._scene(boxes), "battle")
        self.assertIn("当前波次2/3", text.replace(" ", ""))
        self._image("battle_success.png")
        boxes = self.task._boxes()
        self.assertEqual(self.task._scene(boxes), "battle_result")
        self.assertIn("挑战成功", self.task._join(boxes))
        stamina, tickets, raw = self.task._read_resources()
        self.assertEqual((stamina, tickets), (19, 8), raw)
        self._image("battle_failure.png")
        boxes = self.task._boxes()
        self.assertEqual(self.task._scene(boxes), "battle_result")
        self.assertIn("挑战失败", self.task._join(boxes))

    def test_level_up_notice_is_recognized_by_real_ocr(self):
        self._image("adventure_level_up.png")
        boxes = self.task._boxes()
        text = self.task._join(boxes)
        self.assertIn("冒险等级提升", text)
        self.assertIn("点击继续", text)
        self.assertEqual(self.task._scene(boxes), "other")

    def test_multiplier_dialog_is_recognized_and_parsed(self):
        self._image("multiplier_dialog.png")
        boxes = self.task._boxes()
        self.assertEqual(self.task._scene(boxes), "multiplier_dialog")
        dlg = self.task.ocr(x=0.29, y=0.30, to_x=0.70, to_y=0.68) or []
        parsed = parse_multiplier_ocr(self.task._join(dlg))
        self.assertEqual(parsed["multiplier"], 9)
        self.assertEqual(parsed["action_cost"], 9)
        self.assertEqual(parsed["ticket_cost"], 9)

    def test_x1_multiplier_dialog_real_fixtures_all_resolutions(self):
        # 2026-12-31 反馈回归：720p~1080p 整框 OCR 易漏单字「1」，局部倍率栏 OCR + 减号灰态须全分辨率稳定。
        cases = (
            ("live_mibao_multiplier_x1.png", 1, "disabled"),
            ("live_mibao_multiplier_x2.png", 2, "enabled"),
            ("multiplier_dialog.png", 9, "enabled"),
        )
        for name, expected_m, expected_minus in cases:
            for w, h in ((1280, 720), (1920, 1080), (2560, 1440)):
                with self.subTest(fixture=name, res=f"{w}x{h}"):
                    self._scaled_image(name, w, h)
                    info, text = self.task._read_multiplier_dialog()
                    self.assertEqual(info["multiplier"], expected_m, text)
                    self.assertEqual(
                        multiplier_minus_button_state(self.task.frame),
                        expected_minus,
                    )


class TestBackgroundModeFlag(unittest.TestCase):
    def test_keep_on_top_is_enabled_on_pynput_interaction(self):
        fake = SimpleNamespace(
            log_info=MagicMock(),
            executor=SimpleNamespace(
                device_manager=SimpleNamespace(interaction=SimpleNamespace(keep_on_top=False))
            ),
        )
        HeroCultivationTask._enable_keep_on_top(fake)
        self.assertTrue(fake.executor.device_manager.interaction.keep_on_top)
        fake.log_info.assert_called_once()

    def test_f11_pauses_then_resumes_and_releases_held_mouse(self):
        executor = SimpleNamespace(paused=False, pause=MagicMock(), start=MagicMock())
        fake = SimpleNamespace(
            _hotkey_paused=False,
            _hotkey_pause_started=None,
            _hotkey_paused_total=0.0,
            _hotkey_resume_generation=0,
            _stop_requested=threading.Event(),
            _release_mouse_for_hotkey=MagicMock(),
            log_info=MagicMock(),
            log_warning=MagicMock(),
            executor=executor,
        )
        HeroCultivationTask._toggle_pause_hotkey(fake)
        self.assertTrue(fake._hotkey_paused)
        fake._release_mouse_for_hotkey.assert_called_once()
        executor.pause.assert_called_once()
        executor.start.assert_not_called()
        HeroCultivationTask._toggle_pause_hotkey(fake)
        self.assertFalse(fake._hotkey_paused)
        executor.start.assert_called_once()
        self.assertEqual(fake._hotkey_resume_generation, 1)
        self.assertGreaterEqual(fake._hotkey_paused_total, 0)

    def test_f12_stops_task_only_without_closing_runtime(self):
        event = threading.Event()
        executor = SimpleNamespace(paused=False, start=MagicMock(), stop=MagicMock())
        fake = SimpleNamespace(
            _hotkey_paused=False,
            _hotkey_pause_started=None,
            _hotkey_paused_total=0.0,
            _stop_requested=event,
            _release_mouse_for_hotkey=MagicMock(),
            log_info=MagicMock(),
            log_warning=MagicMock(),
            executor=executor,
        )
        HeroCultivationTask._request_stop_hotkey(fake)
        self.assertTrue(event.is_set())
        fake._release_mouse_for_hotkey.assert_called_once()
        # F12 stops the running task; ok-script GUI/runtime must remain alive.
        executor.stop.assert_not_called()
        fake.log_info.assert_called_once()
        with self.assertRaises(HeroCultivationStopped):
            HeroCultivationTask._check_stop(fake)


class TestBattleEntryAndStopHandling(unittest.TestCase):
    """Regression tests for 研武之路 battle HUD fallback and user stop handling."""

    @staticmethod
    def _battle_wait_fake(scene, clock):
        return SimpleNamespace(
            log_info=MagicMock(),
            log_warning=MagicMock(),
            _check_stop=MagicMock(),
            _paused_seconds=MagicMock(return_value=0.0),
            _safe_screenshot=MagicMock(),
            sleep=MagicMock(side_effect=lambda _dt: clock.advance(0.8)),
            _boxes=MagicMock(side_effect=lambda: (clock.advance(0.8), [])[1]),
            _join=MagicMock(return_value="战斗 击败 目标 技能"),
            _scene=MagicMock(return_value=scene),
        )

    def test_wait_for_battle_hud_falls_back_when_wave_text_missing(self):
        # 研武之路 HUD may not expose 「当前波次/击败所有敌人」; _scene returns
        # "other"/"unknown" while the fight is already running.
        class Clock:
            now = 0.0

            def __call__(self):
                return self.now

            def advance(self, dt):
                self.now += dt

        clock = Clock()
        fake = self._battle_wait_fake("other", clock)
        with patch("tasks.hero_cultivation.time.monotonic", clock):
            self.assertTrue(HeroCultivationTask._wait_for_battle_hud(fake, "点击出战"))
        fake.log_warning.assert_called()
        self.assertIn("按通用战斗流程开始操作", fake.log_warning.call_args[0][0])
        fake._safe_screenshot.assert_not_called()

    def test_wait_for_battle_hud_does_not_enter_combat_from_known_overlay(self):
        class Clock:
            now = 0.0

            def __call__(self):
                return self.now

            def advance(self, dt):
                self.now += dt

        clock = Clock()
        fake = self._battle_wait_fake("formation", clock)
        with patch("tasks.hero_cultivation.time.monotonic", clock):
            with self.assertRaises(RuntimeError) as ctx:
                HeroCultivationTask._wait_for_battle_hud(fake, "点击出战", timeout=16.0)
        self.assertIn("画面[formation]", str(ctx.exception))
        fake._safe_screenshot.assert_called_once()
        fake.log_warning.assert_not_called()

    def test_yanwu_hud_without_wave_text_is_battle_scene(self):
        # 研武/觅宝 HUD 用「击败全部敌人 / 击败敌人：x/12」，没有「当前波次」或「击败所有敌人」。
        fake = SimpleNamespace(
            _boxes=MagicMock(return_value=[
                SimpleNamespace(name="冯宝宝"),
                SimpleNamespace(name="击败全部敌人"),
                SimpleNamespace(name="击败敌人：0/12"),
                SimpleNamespace(name="Esc设置"),
                SimpleNamespace(name="切换目标"),
            ]),
            _join=YirenTask._join,
        )
        self.assertEqual(HeroCultivationTask._scene(fake), "battle")

    def test_again_starts_battle_recovers_when_yanwu_hud_lacks_wave_text(self):
        class Clock:
            now = 0.0

            def __call__(self):
                return self.now

            def advance(self, dt):
                self.now += dt

        clock = Clock()

        def build_fake(scene):
            return SimpleNamespace(
                log_info=MagicMock(),
                log_warning=MagicMock(),
                _check_stop=MagicMock(),
                _paused_seconds=MagicMock(return_value=0.0),
                _boxes=MagicMock(return_value=[SimpleNamespace(name="再次挑战")]),
                _join=MagicMock(
                    return_value="冯宝宝 击败全部敌人 击败敌人：0/12 设置 切换目标"
                ),
                _scene=MagicMock(return_value=scene),
                _tap_box=MagicMock(side_effect=lambda *_a, **_kw: clock.advance(0.7)),
                sleep=MagicMock(side_effect=lambda _dt: clock.advance(0.7)),
                _NON_BATTLE_SCENES=HeroCultivationTask._NON_BATTLE_SCENES,
            )

        # New fight is live but OCR did not expose wave text: must enter combat, not time out.
        clock.now = 0.0
        fake = build_fake("other")
        with patch("tasks.hero_cultivation.time.monotonic", clock):
            self.assertTrue(
                HeroCultivationTask._again_starts_battle(fake, "金行研武", timeout=50.0)
            )
        fake.log_warning.assert_called()
        self.assertIn("按新战斗继续操作", fake.log_warning.call_args[0][0])

        # Still on settlement (e.g. insufficient resources toast): must not falsely enter combat.
        clock.now = 0.0
        fake_result = build_fake("battle_result")
        with patch("tasks.hero_cultivation.time.monotonic", clock):
            self.assertFalse(
                HeroCultivationTask._again_starts_battle(fake_result, "金行研武", timeout=50.0)
            )
        self.assertIn("仍停留结算", fake_result.log_warning.call_args[0][0])

    def test_configure_team_accepts_same_character_skin(self):
        # 2026-12-26 实机：名单里只有『张楚岚（绛宫雷）』头像，配置『张楚岚』时仍能选人。
        from tasks.hero_cultivation import _resolve_avatar_box

        avatar_boxes = {
            "冯宝宝": SimpleNamespace(x=300, y=305, width=155, height=175),
            "张楚岚（绛宫雷）": SimpleNamespace(x=1611, y=315, width=155, height=175),
        }
        name, box = _resolve_avatar_box(avatar_boxes, "张楚岚")
        self.assertEqual((name, box), ("张楚岚（绛宫雷）", avatar_boxes["张楚岚（绛宫雷）"]))

        roles = [
            {"冯宝宝": "主战"},  # stale preset to clear
            {},
            {"冯宝宝": "主战"},  # after selecting main
            {"冯宝宝": "主战", "张楚岚（绛宫雷）": "援助"},  # after selecting assist
        ]
        fake = SimpleNamespace(
            log_info=MagicMock(),
            log_warning=MagicMock(),
            _boxes=MagicMock(return_value=[SimpleNamespace(name="主战")]),
            frame=None,
            _detect_avatars=MagicMock(return_value=avatar_boxes),
            _roster_roles=MagicMock(side_effect=roles + [roles[-1]] * 6),
            _click_avatar=MagicMock(),
            _tap=MagicMock(),
            sleep=MagicMock(),
        )
        HeroCultivationTask._configure_team(fake, "冯宝宝", ["张楚岚"])
        self.assertEqual(fake._click_avatar.call_count, 3)
        self.assertTrue(
            any("同角色形态" in str(c) for c in fake.log_info.call_args_list)
        )

    def test_multiplier_dialog_recovers_x1_via_bar_ocr_and_minus_fallback(self):
        # 2026-12-31 1920x1080 实机日志：降到 x1 后整框 OCR 漏检单字「1」。
        self.assertEqual(parse_multiplier_bar_ocr("1"), 1)
        self.assertEqual(parse_multiplier_bar_ocr("  10 "), 10)
        self.assertIsNone(parse_multiplier_bar_ocr(""))

        # 1) _read_multiplier_dialog falls back to focused bar OCR when dialog OCR drops "1".
        reader = bare_task()
        reader.ocr = MagicMock(side_effect=[
            [
                SimpleNamespace(name="请选择本场奖励倍数"),
                SimpleNamespace(name="奖励倍数"),
                SimpleNamespace(name="+"),
                SimpleNamespace(name="预计获得"),
                SimpleNamespace(name="100"),
                SimpleNamespace(name="行动力消耗"),
                SimpleNamespace(name="1"),
            ],
            [SimpleNamespace(name="1")],
        ])
        info, text = reader._read_multiplier_dialog()
        self.assertEqual(info, {"multiplier": 1, "action_cost": 1, "ticket_cost": None})
        self.assertIn("[倍率栏:1]", text)
        self.assertEqual(reader.ocr.call_count, 2)

        # 2) infer_x1_multiplier recovers x1 from dimmed '-' button / x1 cost without permits,
        #    and strictly refuses when '-' button is enabled (x2+) or permit cost is shown.
        raw_x1 = "请选择本场奖励倍数 奖励倍数 + 预计获得 100 行动力消耗 1"
        parsed_x1 = parse_multiplier_ocr(raw_x1)
        self.assertIsNone(parsed_x1["multiplier"])
        self.assertEqual(infer_x1_multiplier("异人技能", parsed_x1, raw_x1, minus_state="disabled"), 1)
        self.assertEqual(infer_x1_multiplier("异人技能", parsed_x1, raw_x1, minus_state=None), 1)
        self.assertIsNone(infer_x1_multiplier("异人技能", parsed_x1, raw_x1, minus_state="enabled"))
        self.assertIsNone(
            infer_x1_multiplier(
                "异人技能",
                {"multiplier": None, "action_cost": 2, "ticket_cost": 2},
                "奖励倍数 行动力消耗 2 行动特许消耗 2",
                minus_state="disabled",
            )
        )

        # 3) _set_max_multiplier in 仅x1 mode steps down from x18 (> old cap 15) and recovers x1
        #    even when full-dialog + bar OCR both miss "1", using disabled '-' button state.
        dimmed_frame = np.full((1080, 1920, 3), 24, dtype=np.uint8)
        bright_frame = np.full((1080, 1920, 3), 170, dtype=np.uint8)
        self.assertEqual(multiplier_minus_button_state(dimmed_frame), "disabled")
        self.assertEqual(multiplier_minus_button_state(bright_frame), "enabled")

        task = bare_task(奖励倍数策略="仅 x1")
        task._executor = SimpleNamespace(
            frame=bright_frame, method=SimpleNamespace(width=1920, height=1080)
        )
        task._tap = MagicMock()
        task._wait_text = MagicMock()
        task._boxes = MagicMock(return_value=[SimpleNamespace(name="奖励倍数 x1")])
        task.sleep = MagicMock()
        # Simulate x18 -> x17 -> ... -> x2 -> x1 (where OCR returns multiplier=None at x1)
        seq = [
            ({"multiplier": m, "action_cost": m, "ticket_cost": m}, f"奖励倍数 {m} 行动力消耗 {m} 行动特许消耗 {m}")
            for m in range(18, 1, -1)
        ] + [({"multiplier": None, "action_cost": 1, "ticket_cost": None}, raw_x1)]
        idx = {"n": 0}

        def fake_read():
            i = min(idx["n"], len(seq) - 1)
            idx["n"] += 1
            task._executor.frame = dimmed_frame if i == len(seq) - 1 else bright_frame
            return seq[i]

        task._read_multiplier_dialog = MagicMock(side_effect=fake_read)
        chosen = task._set_max_multiplier("异人技能", 20, 20)
        self.assertEqual(chosen, {"multiplier": 1, "action_cost": 1, "ticket_cost": 0})
        taps = [c.args[:2] for c in task._tap.call_args_list]
        self.assertEqual(taps.count((985, 640)), 17)
        self.assertIn((1440, 1006), taps)

    def test_roster_roles_matches_2d_across_rows_and_never_crosses_rows(self):
        # 2026-12-31 1920x1080 实机日志场景：第一排第3列（未识别角色）带「援助」徽标，
        # 第二排第3列是「如花（双头蛇）」带「主战」徽标；旧版只按 X 匹配且忽略第二排，
        # 导致把第一排「援助」错挂到第二排「如花」并连续误点 6 次报错。
        task = bare_task()
        task._executor = SimpleNamespace(
            frame=None, method=SimpleNamespace(width=1920, height=1080)
        )
        avatars = {
            "冯宝宝": SimpleNamespace(x=225, y=229, width=116, height=131),
            "张楚岚": SimpleNamespace(x=423, y=236, width=116, height=131),
            "如花（双头蛇）": SimpleNamespace(x=616, y=473, width=116, height=131),
        }
        boxes = [
            SimpleNamespace(name="援助", x=690, y=191, width=52, height=27),   # Row 1 Col 2 (unrecognized)
            SimpleNamespace(name="主战", x=670, y=435, width=72, height=28),   # Row 2 Col 2 (如花)
        ]
        roles = task._roster_roles(boxes, avatars)
        self.assertEqual(roles, {"如花（双头蛇）": "主战"})
        unmatched = HeroCultivationTask._unmatched_roster_badges(task, boxes, avatars)
        self.assertEqual(len(unmatched), 1)
        self.assertEqual(unmatched[0][0], "援助")
        card = HeroCultivationTask._badge_card_box(unmatched[0][1], "援助", 1920, 1080)
        # Click target must land on Row 1 Col 2 (~677, 301), never Row 2 (~674, 538).
        self.assertAlmostEqual(card.x + card.width / 2, 677, delta=12)
        self.assertAlmostEqual(card.y + card.height / 2, 301, delta=12)

    def test_configure_team_clears_unrecognized_and_row2_badges_and_checks_missing_templates(self):
        # A) Unrecognized Row-1 assist + Row-2 如花 main: both are cleared cleanly,
        #    then Row-1 冯宝宝 (主战) + Row-2 如花 (援助) + Row-1 张楚岚 (援助) are selected.
        avatars = {
            "冯宝宝": SimpleNamespace(x=225, y=229, width=116, height=131),
            "张楚岚": SimpleNamespace(x=423, y=236, width=116, height=131),
            "如花（双头蛇）": SimpleNamespace(x=616, y=473, width=116, height=131),
        }
        badge_r1_c2 = SimpleNamespace(name="援助", x=690, y=191, width=52, height=27)
        badge_r2_c2 = SimpleNamespace(name="主战", x=670, y=435, width=72, height=28)
        badge_r1_c0_main = SimpleNamespace(name="主战", x=280, y=191, width=72, height=28)
        badge_r2_c2_assist = SimpleNamespace(name="援助", x=690, y=435, width=52, height=27)
        badge_r1_c1_assist = SimpleNamespace(name="援助", x=495, y=191, width=52, height=27)

        state = {"badges": [badge_r1_c2, badge_r2_c2]}
        clicked = []

        def fake_click_avatar(box, wait=0.65):
            cx = box.x + box.width / 2
            cy = box.y + box.height / 2
            clicked.append((round(cx), round(cy)))
            if abs(cx - 677) < 25 and abs(cy - 301) < 25:
                state["badges"] = [b for b in state["badges"] if b is not badge_r1_c2]
            elif abs(cx - 674) < 25 and abs(cy - 538) < 25:
                if badge_r2_c2 in state["badges"]:
                    state["badges"] = [b for b in state["badges"] if b is not badge_r2_c2]
                else:
                    state["badges"].append(badge_r2_c2_assist)
            elif abs(cx - 283) < 25 and abs(cy - 294) < 25:
                state["badges"].append(badge_r1_c0_main)
            elif abs(cx - 481) < 25 and abs(cy - 301) < 25:
                state["badges"].append(badge_r1_c1_assist)

        task = bare_task()
        task._executor = SimpleNamespace(
            frame=None, method=SimpleNamespace(width=1920, height=1080)
        )
        task._boxes = MagicMock(side_effect=lambda: list(state["badges"]))
        task._detect_avatars = MagicMock(return_value=avatars)
        task._click_avatar = MagicMock(side_effect=fake_click_avatar)
        task._tap = MagicMock()
        task.sleep = MagicMock()

        task._configure_team("冯宝宝", ["如花（双头蛇）", "张楚岚"])
        # First click must clear Row-1 unrecognized assist (~678, 298), second clears Row-2 如花,
        # then picks 冯宝宝, 如花 (Row-2!), 张楚岚 -> 5 clicks total.
        self.assertEqual(len(clicked), 5)
        self.assertLess(clicked[0][1], 360)  # Row 1 unrecognized card
        self.assertGreater(clicked[1][1], 450)  # Row 2 如花
        task._tap.assert_called_once_with(2290, 1310, wait=1.6)

        # B) Configured character with no template at all fails BEFORE clearing existing team.
        no_tpl = bare_task()
        no_tpl._executor = SimpleNamespace(
            frame=None, method=SimpleNamespace(width=1920, height=1080)
        )
        no_tpl._boxes = MagicMock(return_value=[badge_r1_c2])
        no_tpl._detect_avatars = MagicMock(return_value=avatars)
        no_tpl._click_avatar = MagicMock()
        no_tpl._tap = MagicMock()
        with self.assertRaisesRegex(RuntimeError, "角色管理"):
            no_tpl._configure_team("冯宝宝", ["王也（入世）"])
        no_tpl._click_avatar.assert_not_called()

    def test_daily_routine_stops_immediately_when_task_disabled(self):
        disabled = MagicMock()
        disabled.run.side_effect = TaskDisabledException()
        later = MagicMock()
        steps = list(DAILY_STEPS)
        self.assertGreaterEqual(len(steps), 3)
        fake = SimpleNamespace(
            _enable_keep_on_top=MagicMock(),
            _scene=MagicMock(return_value="hub"),
            ensure_adventure_mode=MagicMock(),
            get_task_by_class=MagicMock(side_effect=[disabled] + [later] * len(steps)),
            log_info=MagicMock(),
        )
        with self.assertRaises(TaskDisabledException):
            DailyRoutineTask.run(fake)
        later.run.assert_not_called()
        self.assertTrue(any("用户停止任务" in str(c) for c in fake.log_info.call_args_list))


if __name__ == "__main__":
    unittest.main()
