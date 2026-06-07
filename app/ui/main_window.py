from __future__ import annotations

import os
from dataclasses import dataclass
from typing import TYPE_CHECKING

from PySide6.QtCore import QThread, Qt, Slot
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QHeaderView,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QAbstractItemView,
)

from app.core.models import ScannedFile
from app.core.services.series_standardizer import extract_episode_number, format_episode
from app.core.services.undo_manager import UndoManager
from app.core.workers.deep_scan_worker import DeepScanWorker
from app.core.workers.migration_worker import MigrationWorker
from app.core.workers.undo_worker import UndoWorker
from app.ui.styles.theme import build_app_qss

if TYPE_CHECKING:
    from app.core.services.undo_manager import UndoBatch


@dataclass(frozen=True)
class QueueItem:
    source_path: str
    file_name: str
    ext: str
    predicted_name: str


class MainWindow(QMainWindow):
    def __init__(self, undo_manager: UndoManager | None = None) -> None:
        super().__init__()
        self.setWindowTitle("双栏穿梭视频规整器")
        self.resize(1360, 860)
        self.setMinimumSize(1100, 720)

        self._undo_manager = undo_manager or UndoManager()
        self._is_dark = True

        self._scan_thread: QThread | None = None
        self._scan_worker: DeepScanWorker | None = None
        self._migrate_thread: QThread | None = None
        self._migrate_worker: MigrationWorker | None = None
        self._undo_thread: QThread | None = None
        self._undo_worker: UndoWorker | None = None
        self._pending_undo_batch: UndoBatch | None = None

        self._source_pool: dict[str, ScannedFile] = {}
        self._queue_pool: dict[str, QueueItem] = {}

        self._build_ui()
        self._bind_events()
        self._bind_shortcuts()
        self._apply_theme()
        self._undo_manager.history_changed.connect(self._update_undo_button_state)
        self._update_undo_button_state(self._undo_manager.count())

    def _build_ui(self) -> None:
        root = QWidget(self)
        self.setCentralWidget(root)
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(16, 16, 16, 16)
        root_layout.setSpacing(12)

        top_bar = QFrame(root)
        top_bar.setObjectName("TopBar")
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(14, 10, 14, 10)
        top_layout.setSpacing(8)
        title = QLabel("双栏双向穿梭工作台", top_bar)
        title.setObjectName("TitleLabel")
        self.theme_btn = QPushButton("切换浅色", top_bar)
        self.undo_btn = QPushButton("撤销 Ctrl+Z", top_bar)
        top_layout.addWidget(title)
        top_layout.addStretch(1)
        top_layout.addWidget(self.undo_btn)
        top_layout.addWidget(self.theme_btn)
        root_layout.addWidget(top_bar, 0)

        splitter = QSplitter(Qt.Orientation.Horizontal, root)
        splitter.setHandleWidth(10)
        splitter.addWidget(self._build_left_column())
        splitter.addWidget(self._build_center_column())
        splitter.addWidget(self._build_right_column())
        splitter.setStretchFactor(0, 45)
        splitter.setStretchFactor(1, 10)
        splitter.setStretchFactor(2, 45)
        root_layout.addWidget(splitter, 1)

        self.global_status = QLabel("准备就绪", root)
        self.global_status.setObjectName("HintLabel")
        root_layout.addWidget(self.global_status, 0)

    def _build_left_column(self) -> QWidget:
        panel = QFrame(self)
        panel.setObjectName("CardPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        header = QLabel("源文件池", panel)
        header.setObjectName("SectionTitle")
        layout.addWidget(header)

        row = QHBoxLayout()
        self.pick_source_btn = QPushButton("选择根文件夹", panel)
        self.scan_btn = QPushButton("深度扫描", panel)
        row.addWidget(self.pick_source_btn)
        row.addWidget(self.scan_btn)
        layout.addLayout(row)

        self.source_path_edit = QLineEdit(panel)
        self.source_path_edit.setPlaceholderText("扫描根路径")
        layout.addWidget(self.source_path_edit)

        self.source_table = QTableWidget(panel)
        self.source_table.setColumnCount(3)
        self.source_table.setHorizontalHeaderLabels(["文件名", "相对目录", "大小(MB)"])
        self.source_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.source_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.source_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.source_table.setAlternatingRowColors(True)
        self.source_table.verticalHeader().setVisible(False)
        self.source_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.source_table.horizontalHeader().setStretchLastSection(False)
        self.source_table.setColumnWidth(0, 240)
        self.source_table.setColumnWidth(1, 360)
        self.source_table.setColumnHidden(2, True)
        layout.addWidget(self.source_table, 1)

        return panel

    def _build_center_column(self) -> QWidget:
        panel = QFrame(self)
        panel.setObjectName("CenterRail")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(12)
        layout.addStretch(1)

        self.to_right_btn = QPushButton("➔\n移至右侧", panel)
        self.to_right_btn.setObjectName("RailActionBtn")
        self.to_left_btn = QPushButton("⇦\n移回左侧", panel)
        self.to_left_btn.setObjectName("RailActionBtn")
        layout.addWidget(self.to_right_btn)
        layout.addWidget(self.to_left_btn)
        layout.addStretch(1)
        return panel

    def _build_right_column(self) -> QWidget:
        panel = QFrame(self)
        panel.setObjectName("CardPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        header = QLabel("待迁移规整队列", panel)
        header.setObjectName("SectionTitle")
        layout.addWidget(header)

        target_row = QHBoxLayout()
        self.target_path_edit = QLineEdit(panel)
        self.target_path_edit.setPlaceholderText("目标迁移目录")
        self.pick_target_btn = QPushButton("选择目标目录", panel)
        target_row.addWidget(self.target_path_edit, 1)
        target_row.addWidget(self.pick_target_btn)
        layout.addLayout(target_row)

        self.queue_table = QTableWidget(panel)
        self.queue_table.setColumnCount(2)
        self.queue_table.setHorizontalHeaderLabels(["原始文件名", "规整后预期新名称"])
        self.queue_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.queue_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.queue_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.queue_table.setAlternatingRowColors(True)
        self.queue_table.verticalHeader().setVisible(False)
        self.queue_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.queue_table.horizontalHeader().setStretchLastSection(False)
        self.queue_table.setColumnWidth(0, 260)
        self.queue_table.setColumnWidth(1, 360)
        layout.addWidget(self.queue_table, 1)

        config = QFrame(panel)
        config.setObjectName("ConfigPanel")
        config_layout = QVBoxLayout(config)
        config_layout.setContentsMargins(12, 12, 12, 12)
        config_layout.setSpacing(8)

        config_title = QLabel("重命名与规整配置", config)
        config_title.setObjectName("SectionTitle")
        config_layout.addWidget(config_title)

        name_row = QHBoxLayout()
        name_row.addWidget(QLabel("统一前缀", config))
        self.prefix_edit = QLineEdit(config)
        self.prefix_edit.setPlaceholderText("例如：大主宰")
        name_row.addWidget(self.prefix_edit, 1)
        config_layout.addLayout(name_row)

        digit_row = QHBoxLayout()
        digit_row.addWidget(QLabel("集数补零位数", config))
        self.pad_spin = QSpinBox(config)
        self.pad_spin.setRange(2, 4)
        self.pad_spin.setValue(2)
        digit_row.addWidget(self.pad_spin)
        digit_row.addStretch(1)
        config_layout.addLayout(digit_row)

        self.naming_hint = QLabel("命名规则：[前缀] - [第XX集].[原后缀]", config)
        self.naming_hint.setObjectName("HintLabel")
        config_layout.addWidget(self.naming_hint)
        layout.addWidget(config, 0)

        self.migrate_btn = QPushButton("一键开始迁移", panel)
        self.migrate_btn.setObjectName("PrimaryActionBtn")
        layout.addWidget(self.migrate_btn, 0)
        return panel

    def _bind_events(self) -> None:
        self.theme_btn.clicked.connect(self._toggle_theme)
        self.undo_btn.clicked.connect(self.undo_last_action)
        self.pick_source_btn.clicked.connect(self.pick_source_folder)
        self.pick_target_btn.clicked.connect(self.pick_target_folder)
        self.scan_btn.clicked.connect(self.start_scan)
        self.to_right_btn.clicked.connect(self.move_selected_to_right)
        self.to_left_btn.clicked.connect(self.move_selected_to_left)
        self.prefix_edit.textChanged.connect(self.refresh_predictions)
        self.pad_spin.valueChanged.connect(self.refresh_predictions)
        self.migrate_btn.clicked.connect(self.start_migration)

    def _bind_shortcuts(self) -> None:
        self._undo_shortcut = QShortcut(QKeySequence("Ctrl+Z"), self)
        self._undo_shortcut.activated.connect(self.undo_last_action)

    def _apply_theme(self) -> None:
        self.setStyleSheet(build_app_qss(self._is_dark))
        self.theme_btn.setText("切换浅色" if self._is_dark else "切换深色")

    def _toggle_theme(self) -> None:
        self._is_dark = not self._is_dark
        self._apply_theme()

    def pick_source_folder(self) -> None:
        selected = QFileDialog.getExistingDirectory(self, "选择扫描根目录", self.source_path_edit.text().strip() or os.path.expanduser("~"))
        if selected:
            self.source_path_edit.setText(selected)

    def pick_target_folder(self) -> None:
        selected = QFileDialog.getExistingDirectory(self, "选择目标迁移目录", self.target_path_edit.text().strip() or os.path.expanduser("~"))
        if selected:
            self.target_path_edit.setText(selected)

    def start_scan(self) -> None:
        root = self.source_path_edit.text().strip()
        if not root:
            self._set_status("请先选择根文件夹")
            return
        if self._scan_thread is not None:
            self._set_status("扫描进行中，请稍候")
            return
        self.scan_btn.setEnabled(False)
        self._set_status("开始深度扫描...")

        self._scan_thread = QThread(self)
        self._scan_worker = DeepScanWorker(root)
        self._scan_worker.moveToThread(self._scan_thread)
        self._scan_thread.started.connect(self._scan_worker.run)
        self._scan_worker.progress.connect(self._on_scan_progress)
        self._scan_worker.finished.connect(self._on_scan_finished)
        self._scan_worker.failed.connect(self._on_scan_failed)
        self._scan_worker.finished.connect(self._scan_thread.quit)
        self._scan_worker.failed.connect(self._scan_thread.quit)
        self._scan_thread.finished.connect(self._cleanup_scan_thread)
        self._scan_thread.start()

    @Slot(int)
    def _on_scan_progress(self, count: int) -> None:
        self._set_status(f"扫描中... 已发现 {count} 个文件")

    @Slot(list)
    def _on_scan_finished(self, payload: list) -> None:
        self._source_pool = {item["abs_path"]: ScannedFile(**item) for item in payload}
        self._queue_pool.clear()
        self._render_source_table()
        self._render_queue_table()
        self._set_status(f"扫描完成：{len(self._source_pool)} 个文件")

    @Slot(str)
    def _on_scan_failed(self, message: str) -> None:
        self._set_status(f"扫描失败：{message}")
        QApplication.beep()

    @Slot()
    def _cleanup_scan_thread(self) -> None:
        self.scan_btn.setEnabled(True)
        if self._scan_worker is not None:
            self._scan_worker.deleteLater()
            self._scan_worker = None
        if self._scan_thread is not None:
            self._scan_thread.deleteLater()
            self._scan_thread = None

    def move_selected_to_right(self) -> None:
        selected = self._selected_source_paths()
        if not selected:
            self._set_status("请先在左栏选中文件")
            return
        moved = 0
        for path in selected:
            item = self._source_pool.pop(path, None)
            if item is None:
                continue
            self._queue_pool[path] = QueueItem(
                source_path=path,
                file_name=item.name,
                ext=item.ext or "",
                predicted_name=item.name,
            )
            moved += 1
        self.refresh_predictions()
        self._render_source_table()
        self._render_queue_table()
        self._set_status(f"已加入右侧队列：{moved} 个文件")

    def move_selected_to_left(self) -> None:
        selected = self._selected_queue_paths()
        if not selected:
            self._set_status("请先在右栏选中待移回文件")
            return
        moved = 0
        for path in selected:
            queue_item = self._queue_pool.pop(path, None)
            if queue_item is None:
                continue
            if path in self._source_pool:
                continue
            size = os.path.getsize(path) if os.path.exists(path) else 0
            rel = os.path.basename(path)
            self._source_pool[path] = ScannedFile(
                abs_path=path,
                rel_path=rel,
                name=os.path.basename(path),
                ext=os.path.splitext(path)[1].lower(),
                size_bytes=size,
                category="other",
            )
            moved += 1
        self.refresh_predictions()
        self._render_source_table()
        self._render_queue_table()
        self._set_status(f"已移回左侧：{moved} 个文件")

    def refresh_predictions(self) -> None:
        prefix = self.prefix_edit.text().strip()
        pad = self.pad_spin.value()
        unresolved = 0
        for index, path in enumerate(sorted(self._queue_pool.keys()), start=1):
            item = self._queue_pool[path]
            stem, ext = os.path.splitext(item.file_name)
            episode = extract_episode_number(stem)
            if episode is None:
                episode = index
                unresolved += 1
            ep_text = format_episode(episode, width=pad)
            core = f"{prefix} - {ep_text}" if prefix else ep_text
            predicted = f"{core}{ext.lower()}"
            self._queue_pool[path] = QueueItem(
                source_path=item.source_path,
                file_name=item.file_name,
                ext=item.ext,
                predicted_name=predicted,
            )
        self._render_queue_table()
        if unresolved:
            self.naming_hint.setText(f"命名规则：[前缀] - [第XX集].[原后缀]（{unresolved} 项未识别，已按顺序补位）")
        else:
            self.naming_hint.setText("命名规则：[前缀] - [第XX集].[原后缀]")

    def start_migration(self) -> None:
        if self._migrate_thread is not None:
            self._set_status("迁移执行中，请稍候")
            return
        if not self._queue_pool:
            self._set_status("右侧队列为空，无法迁移")
            return
        target_root = self.target_path_edit.text().strip()
        if not target_root:
            self._set_status("请先选择目标迁移目录")
            return

        plans = [
            {"source_path": item.source_path, "new_name": item.predicted_name}
            for item in self._queue_pool.values()
        ]
        self.migrate_btn.setEnabled(False)
        self._set_status(f"准备迁移 {len(plans)} 个文件...")

        self._migrate_thread = QThread(self)
        self._migrate_worker = MigrationWorker(plans=plans, target_root=target_root)
        self._migrate_worker.moveToThread(self._migrate_thread)
        self._migrate_thread.started.connect(self._migrate_worker.run)
        self._migrate_worker.finished.connect(self._on_migration_finished)
        self._migrate_worker.failed.connect(self._on_migration_failed)
        self._migrate_worker.finished.connect(self._migrate_thread.quit)
        self._migrate_worker.failed.connect(self._migrate_thread.quit)
        self._migrate_thread.finished.connect(self._cleanup_migration_thread)
        self._migrate_thread.start()

    @Slot(dict)
    def _on_migration_finished(self, payload: dict) -> None:
        self._undo_manager.push_batch("双栏迁移", payload.get("moved_pairs", []))
        self._queue_pool.clear()
        self._render_queue_table()
        self._set_status(f"迁移完成：{payload['moved_count']} 个文件 -> {payload['target_root']}")
        QApplication.beep()

    @Slot(str)
    def _on_migration_failed(self, message: str) -> None:
        self._set_status(f"迁移失败：{message}")
        QApplication.beep()

    @Slot()
    def _cleanup_migration_thread(self) -> None:
        self.migrate_btn.setEnabled(True)
        if self._migrate_worker is not None:
            self._migrate_worker.deleteLater()
            self._migrate_worker = None
        if self._migrate_thread is not None:
            self._migrate_thread.deleteLater()
            self._migrate_thread = None

    def undo_last_action(self) -> None:
        if self._undo_thread is not None:
            self._set_status("撤销进行中，请稍候")
            return
        batch = self._undo_manager.pop_last_batch()
        if batch is None:
            self._set_status("没有可撤销的历史")
            return

        self._pending_undo_batch = batch
        self._undo_thread = QThread(self)
        self._undo_worker = UndoWorker(batch.label, list(batch.moved_pairs))
        self._undo_worker.moveToThread(self._undo_thread)
        self._undo_thread.started.connect(self._undo_worker.run)
        self._undo_worker.finished.connect(self._on_undo_finished)
        self._undo_worker.failed.connect(self._on_undo_failed)
        self._undo_worker.finished.connect(self._undo_thread.quit)
        self._undo_worker.failed.connect(self._undo_thread.quit)
        self._undo_thread.finished.connect(self._cleanup_undo_thread)
        self._undo_thread.start()
        self._set_status(f"正在撤销：{batch.label}")

    @Slot(dict)
    def _on_undo_finished(self, payload: dict) -> None:
        self._pending_undo_batch = None
        self._set_status(f"撤销完成：恢复 {payload['restored_count']} 个文件")
        QApplication.beep()

    @Slot(str)
    def _on_undo_failed(self, message: str) -> None:
        if self._pending_undo_batch is not None:
            self._undo_manager.push_batch(self._pending_undo_batch.label, list(self._pending_undo_batch.moved_pairs))
            self._pending_undo_batch = None
        self._set_status(f"撤销失败：{message}")
        QApplication.beep()

    @Slot()
    def _cleanup_undo_thread(self) -> None:
        if self._undo_worker is not None:
            self._undo_worker.deleteLater()
            self._undo_worker = None
        if self._undo_thread is not None:
            self._undo_thread.deleteLater()
            self._undo_thread = None
        self._update_undo_button_state(self._undo_manager.count())

    @Slot(int)
    def _update_undo_button_state(self, count: int) -> None:
        self.undo_btn.setEnabled(count > 0 and self._undo_thread is None)
        self.undo_btn.setText(f"撤销 Ctrl+Z ({count})")

    def _selected_source_paths(self) -> list[str]:
        rows = sorted({index.row() for index in self.source_table.selectionModel().selectedRows()})
        keys = sorted(self._source_pool.keys())
        return [keys[row] for row in rows if 0 <= row < len(keys)]

    def _selected_queue_paths(self) -> list[str]:
        rows = sorted({index.row() for index in self.queue_table.selectionModel().selectedRows()})
        keys = sorted(self._queue_pool.keys())
        return [keys[row] for row in rows if 0 <= row < len(keys)]

    def _render_source_table(self) -> None:
        keys = sorted(self._source_pool.keys())
        self.source_table.setRowCount(len(keys))
        for row, path in enumerate(keys):
            item = self._source_pool[path]
            relative_dir = os.path.dirname(item.rel_path) or "."
            self.source_table.setItem(row, 0, QTableWidgetItem(item.name))
            self.source_table.setItem(row, 1, QTableWidgetItem(relative_dir))
            self.source_table.setItem(row, 2, QTableWidgetItem(f"{item.size_bytes / (1024 * 1024):.2f}"))

    def _render_queue_table(self) -> None:
        keys = sorted(self._queue_pool.keys())
        self.queue_table.setRowCount(len(keys))
        for row, path in enumerate(keys):
            item = self._queue_pool[path]
            self.queue_table.setItem(row, 0, QTableWidgetItem(item.file_name))
            self.queue_table.setItem(row, 1, QTableWidgetItem(item.predicted_name))

    def _set_status(self, text: str) -> None:
        self.global_status.setText(text)

