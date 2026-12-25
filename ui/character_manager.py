"""『角色管理』页：模仿 ok-nte 的角色管理思路，用游戏『选择异人』界面截图录入头像。

使用流程：
1. 在游戏里打开冒险副本 → 快速编队的『选择异人』界面（多排网格、每排最多 8 个头像卡片，旧界面为单排 6 个）；
2. 在软件左侧进入本页，点击【识别屏幕头像】；
3. 页面会列出当前屏幕识别到的头像（已能匹配内置/自定义模板的会自动预选名字），
   为每个头像选择已有角色名或直接输入新角色名；
4. 点击【保存已命名头像】写入 configs/characters/，之后主战/援助下拉和
   快捷编队的头像识别都会使用这些自定义角色。
"""
from __future__ import annotations

import time

from ok.ui.qt.kit import Button, Card, ComboBox, FlowLayout, Label, show_toast
from ok.ui.qt.widget.CustomTab import CustomTab
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QComboBox, QCompleter, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from tasks.characters import (
    BUILTIN_CHARACTER_NAMES,
    OFFICIAL_CHARACTER_NAMES,
    UPCOMING_CHARACTER_NAMES,
    candidate_character_names,
    canonical_character,
    custom_characters,
    detect_roster_avatars,
    remove_custom_character,
    save_avatar_template,
)


def _bgr_to_pixmap(image) -> QPixmap:
    import cv2

    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    height, width = rgb.shape[:2]
    qimage = QImage(
        rgb.data, width, height, int(rgb.strides[0]), QImage.Format.Format_RGB888
    ).copy()
    return QPixmap.fromImage(qimage)


def _populate_name_combo(combo, names, text: str = ""):
    """Fill an editable character-name combo with searchable completion."""
    combo.blockSignals(True)
    combo.clear()
    combo.addItems(list(names))
    combo.setCurrentIndex(-1)
    completer = QCompleter(list(names), combo)
    completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
    completer.setFilterMode(Qt.MatchFlag.MatchContains)
    completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
    combo.setCompleter(completer)
    if text:
        combo.setEditText(text)
    combo.blockSignals(False)


def _capture_game_frame(executor, timeout: float = 5.0):
    """Grab one frame from the game capture method (runs on the executor thread)."""
    dm = getattr(executor, "device_manager", None)
    method = getattr(dm, "capture_method", None) if dm is not None else None
    if method is None and dm is not None:
        try:
            dm.do_start(notify=False)
        except Exception:
            pass
        method = getattr(dm, "capture_method", None)
    if method is None:
        try:
            method = executor.method
        except Exception:
            method = None
    if method is None:
        raise RuntimeError("未连接游戏窗口：请先启动《异人之下》并保持窗口未最小化")
    connected = getattr(method, "connected", None)
    if callable(connected) and not connected():
        raise RuntimeError("游戏窗口未连接：请确认游戏已启动且窗口未最小化")
    deadline = time.monotonic() + timeout
    last_error = None
    while time.monotonic() < deadline:
        try:
            frame = method.get_frame(busy_wait=0.2)
        except Exception as e:  # noqa: BLE001 - surface capture error to the UI
            last_error = e
            frame = None
        if frame is not None and getattr(frame, "shape", (0,))[0] > 10:
            return frame
        time.sleep(0.1)
    detail = f"：{last_error}" if last_error else "（请确认游戏窗口可见、未最小化）"
    raise RuntimeError(f"截取游戏画面失败{detail}")


class _AvatarCard(Card):
    """One detected roster portrait with an editable character-name selector."""

    def __init__(self, slot: int, image, names, guess: str, parent=None):
        super().__init__(parent, look="inset")
        self.slot = slot
        self.image = image
        self.guess = guess
        self.setFixedWidth(172)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        preview = QLabel(self)
        preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview.setFixedSize(144, 162)
        preview.setPixmap(
            _bgr_to_pixmap(image).scaled(
                144,
                162,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )
        layout.addWidget(preview)

        layout.addWidget(Label(f"槽位 {slot + 1}", "caption", self))
        self.match_label = Label(
            f"预选：{guess}" if guess else "未匹配到已有角色", "caption", self, word_wrap=True
        )
        layout.addWidget(self.match_label)

        self.combo = ComboBox(parent=self)
        self.combo.setEditable(True)
        self.combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.combo.lineEdit().setPlaceholderText("选择或输入角色名")
        _populate_name_combo(self.combo, names, guess)
        layout.addWidget(self.combo)


class CharacterManagerTab(CustomTab):
    icon = "users"
    scan_done = Signal(object)

    def __init__(self):
        super().__init__()
        self.setObjectName("CharacterManagerTab")
        self._scanning = False
        self._disposed = False
        self._cards: list[_AvatarCard] = []
        self._build_ui()
        self._refresh_saved_list()
        self.scan_done.connect(self._on_scan_done)

    @property
    def name(self):
        return "角色管理"

    # ---------------------------------------------------------------- ui
    def _build_ui(self):
        header = QWidget(self.view)
        row = QHBoxLayout(header)
        row.setContentsMargins(0, 0, 0, 0)
        titles = QVBoxLayout()
        titles.setSpacing(4)
        titles.addWidget(Label("角色管理", "display", header))
        titles.addWidget(
            Label("自定义头像识别：内置模板未覆盖的角色，可在『选择异人』界面截图录入", "secondary", header)
        )
        row.addLayout(titles, 1)
        self.scan_btn = Button("识别屏幕头像", icon="scan", variant="primary", parent=header)
        self.scan_btn.clicked.connect(self.on_scan_clicked)
        row.addWidget(self.scan_btn, 0, Qt.AlignmentFlag.AlignTop)
        self.add_widget(header)

        tips = Label(
            "使用方法：① 在游戏里进入冒险副本 → 选择关卡 → 快速编队，打开『选择异人』界面"
            "（界面左上角显示『选择异人』、底部有『异人详情/确定』，多排网格每排 6~8 个角色头像，空槽会自动跳过）；"
            "② 保持游戏窗口不要最小化，切回本页点击【识别屏幕头像】；"
            "③ 为每个识别出的头像选择角色名（名字下拉已内置官方已上线的 19 名异人及王也、诸葛萌等后续预告角色，"
            "可输入关键字搜索，也可直接输入新名字），再点击【保存已命名头像】。"
            "保存后即可在任务设置的『主战角色/援助角色』下拉中选择，快捷编队时也会按头像自动识别。",
            "secondary",
            self.view,
            word_wrap=True,
        )
        self.add_widget(tips)

        self.status_label = Label(
            "尚未识别。请先打开游戏『选择异人』界面，再点击右上角【识别屏幕头像】。",
            "body",
            self.view,
            word_wrap=True,
        )
        self.add_widget(self.status_label)

        self.results_host = QWidget(self.view)
        self.results_layout = FlowLayout(self.results_host)
        self.results_container = self.add_card("本次识别结果", self.results_host)
        self.results_container.setVisible(False)

        self.actions_host = QWidget(self.view)
        actions = QHBoxLayout(self.actions_host)
        actions.setContentsMargins(0, 0, 0, 0)
        self.save_btn = Button(
            "保存已命名头像", icon="check", variant="primary", parent=self.actions_host
        )
        self.save_btn.clicked.connect(self.on_save_clicked)
        actions.addWidget(self.save_btn)
        self.clear_btn = Button(
            "清空本次结果", icon="refresh", variant="secondary", parent=self.actions_host
        )
        self.clear_btn.clicked.connect(self.on_clear_clicked)
        actions.addWidget(self.clear_btn)
        actions.addStretch(1)
        self.actions_host.setVisible(False)
        self.add_widget(self.actions_host)

        self.saved_host = QWidget(self.view)
        self.saved_layout = QVBoxLayout(self.saved_host)
        self.saved_layout.setContentsMargins(0, 0, 0, 0)
        self.saved_layout.setSpacing(8)
        self.add_card("已保存的角色模板（自定义）", self.saved_host)

    # ---------------------------------------------------------------- scanning
    def _set_scanning(self, scanning: bool):
        self._scanning = scanning
        self.scan_btn.setEnabled(not scanning)
        self.scan_btn.setText("识别中…" if scanning else "识别屏幕头像")

    def on_scan_clicked(self):
        if self._scanning:
            return
        executor = self.executor
        if executor is None:
            show_toast(self, "任务执行器尚未就绪", title="无法识别", tone="danger")
            return
        current = getattr(executor, "current_task", None)
        if current is not None and getattr(current, "running", False):
            show_toast(self, "请先停止当前正在运行的任务，再识别角色头像", title="无法识别", tone="danger")
            return
        if getattr(executor, "exclusive_owner", None) is not None:
            show_toast(self, "其他工具正在占用执行器，请稍后再试", title="无法识别", tone="danger")
            return
        self._set_scanning(True)
        self.status_label.setText("正在截取游戏画面并识别角色头像…")
        try:
            job = executor.submit(self._scan_job, name="角色头像识别", owner="CharacterManagerTab")
        except Exception as e:  # noqa: BLE001
            self._set_scanning(False)
            self.status_label.setText(f"识别失败：{e}")
            show_toast(self, str(e), title="识别失败", tone="danger")
            return
        job.future.add_done_callback(self._scan_finished)

    def _scan_job(self):
        """Runs on the executor thread: capture one frame and detect roster avatars."""
        try:
            frame = _capture_game_frame(self.executor)
            cards = detect_roster_avatars(frame)
            if not cards:
                raise RuntimeError(
                    "未识别到角色头像：请先在游戏里打开副本快速编队的『选择异人』界面"
                )
            return {
                "cards": cards,
                "size": (int(frame.shape[1]), int(frame.shape[0])),
            }
        except Exception as e:  # noqa: BLE001
            return {"error": str(e).strip() or e.__class__.__name__}

    def _scan_finished(self, future):
        try:
            data = future.result()
        except Exception as e:  # noqa: BLE001
            data = {"error": str(e).strip() or e.__class__.__name__}
        try:
            self.scan_done.emit(data)
        except RuntimeError:
            pass

    def _on_scan_done(self, data):
        if self._disposed:
            return
        self._set_scanning(False)
        if not isinstance(data, dict) or data.get("error"):
            message = data.get("error") if isinstance(data, dict) else "识别失败"
            self.status_label.setText(f"识别失败：{message}")
            show_toast(self, str(message), title="识别失败", tone="danger", duration=5000)
            return
        cards = data.get("cards") or []
        self._render_cards(cards)
        width, height = data.get("size") or (0, 0)
        self.status_label.setText(
            f"已识别 {len(cards)} 个头像（画面 {width}×{height}）。"
            "请为每个头像选择或输入角色名，然后点击【保存已命名头像】。"
        )
        self.logger.info(f"角色管理: 识别到 {len(cards)} 个头像，画面 {width}x{height}")

    # ---------------------------------------------------------------- results
    def _clear_results(self):
        while self.results_layout.count():
            item = self.results_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self._cards = []

    def _render_cards(self, cards):
        self._clear_results()
        names = list(candidate_character_names())
        for card in cards:
            widget = _AvatarCard(
                card["slot"], card["image"], names, card.get("guess", ""), self.results_host
            )
            self._cards.append(widget)
            self.results_layout.addWidget(widget)
        has_cards = bool(self._cards)
        self.results_container.setVisible(has_cards)
        self.actions_host.setVisible(has_cards)

    def on_clear_clicked(self):
        self._clear_results()
        self.results_container.setVisible(False)
        self.actions_host.setVisible(False)
        self.status_label.setText("已清空本次识别结果。")

    # ---------------------------------------------------------------- saving
    def on_save_clicked(self):
        if not self._cards:
            show_toast(self, "请先识别屏幕头像", title="无法保存", tone="danger")
            return
        added = dup = unnamed = builtin_skipped = 0
        saved_names = set()
        errors = []
        for card in self._cards:
            raw = card.combo.currentText().strip()
            if not raw:
                unnamed += 1
                continue
            canonical = canonical_character(raw) or raw
            # 预选即为内置角色：内置模板已经能识别该头像，无需再存一份自定义模板。
            if canonical in BUILTIN_CHARACTER_NAMES and card.guess == canonical:
                builtin_skipped += 1
                card.match_label.setText(f"内置角色：{canonical}（已内置，无需保存）")
                continue
            try:
                _path, is_new = save_avatar_template(canonical, card.image)
            except Exception as e:  # noqa: BLE001
                errors.append(f"{raw}: {e}")
                continue
            if is_new:
                added += 1
            else:
                dup += 1
            saved_names.add(canonical)
            card.combo.setEditText(canonical)
            card.match_label.setText(f"已保存：{canonical}")
        if added or dup:
            self._refresh_saved_list()
            self._refresh_combo_items()
            self._refresh_task_options()
        parts = [f"新增 {added} 张头像模板"]
        if dup:
            parts.append(f"重复跳过 {dup} 张")
        if builtin_skipped:
            parts.append(f"内置角色已存在跳过 {builtin_skipped} 个")
        if unnamed:
            parts.append(f"未命名忽略 {unnamed} 个")
        summary = "，".join(parts)
        self.status_label.setText("保存完成：" + summary + ("。" if not errors else "；" + "；".join(errors)))
        if errors and not (added or dup):
            show_toast(self, "；".join(errors), title="保存失败", tone="danger", duration=5000)
        elif errors:
            show_toast(self, "；".join(errors), title="部分保存失败", tone="warning", duration=5000)
        elif added or dup:
            names = "、".join(sorted(saved_names))
            show_toast(self, f"{summary}（{names}）。重新打开任务设置即可在『主战角色/援助角色』下拉中选择。", title="保存成功", tone="success", duration=4500)
            self.logger.info(f"角色管理: 保存头像模板 {summary} -> {sorted(saved_names)}")
        elif builtin_skipped and not unnamed:
            show_toast(self, "所选头像均匹配内置角色，无需保存自定义模板", title="无需保存", tone="neutral")
        else:
            show_toast(self, "请先为头像选择或输入角色名", title="未保存", tone="warning")

    # ---------------------------------------------------------------- saved list
    def _refresh_saved_list(self):
        while self.saved_layout.count():
            item = self.saved_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self.saved_layout.addWidget(
            Label("内置角色：" + "、".join(BUILTIN_CHARACTER_NAMES), "caption", self.saved_host, word_wrap=True)
        )
        customs = custom_characters()
        if not customs:
            self.saved_layout.addWidget(
                Label(
                    "尚未保存自定义角色。识别『选择异人』界面并为头像命名保存后会显示在这里。",
                    "secondary",
                    self.saved_host,
                    word_wrap=True,
                )
            )
            return
        for name, files in customs.items():
            row_host = QWidget(self.saved_host)
            row = QHBoxLayout(row_host)
            row.setContentsMargins(6, 2, 6, 2)
            row.addWidget(Label(name, "strong", row_host))
            row.addWidget(Label(f"{len(files)} 张头像模板", "caption", row_host))
            row.addStretch(1)
            remove_btn = Button("删除", icon="trash", variant="danger", size="small", parent=row_host)
            remove_btn.clicked.connect(lambda _checked=False, n=name: self.on_delete_character(n))
            row.addWidget(remove_btn)
            self.saved_layout.addWidget(row_host)

    def on_delete_character(self, name: str):
        removed = remove_custom_character(name)
        self._refresh_saved_list()
        self._refresh_combo_items()
        self._refresh_task_options()
        show_toast(self, f"已删除 {name} 的 {removed} 张自定义模板", title="已删除", tone="success")

    def _refresh_combo_items(self):
        names = list(candidate_character_names())
        for card in self._cards:
            _populate_name_combo(card.combo, names, card.combo.currentText())

    def _refresh_task_options(self):
        if self.executor is None:
            return
        try:
            from tasks.hero_cultivation import HeroCultivationTask

            task = self.executor.get_task_by_class(HeroCultivationTask)
            if task is not None and hasattr(task, "refresh_character_options"):
                task.refresh_character_options()
        except Exception as e:  # noqa: BLE001
            self.logger.debug(f"角色管理: 刷新任务角色下拉跳过 {e}")

    def dispose(self):
        self._disposed = True
        self._clear_results()
