from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QEasingCurve, QEvent, QPoint, QPropertyAnimation, QThread, QTimer, Qt, Slot
from PySide6.QtGui import QDragEnterEvent, QDragLeaveEvent, QDragMoveEvent, QDropEvent
from PySide6.QtWidgets import QApplication, QFrame, QGraphicsOpacityEffect, QLabel, QVBoxLayout, QWidget

from app.core.models import PocketRule
from app.core.workers.file_move_worker import FileMoveWorker

if TYPE_CHECKING:
    from app.core.services.undo_manager import UndoManager


class PocketCard(QFrame):
    def __init__(self, rule: PocketRule, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.rule = rule
        self.setObjectName("PocketCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedHeight(88)

        self._is_active = False
        self._height_anim = QPropertyAnimation(self, b"maximumHeight", self)
        self._height_anim.setDuration(180)
        self._height_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._height_anim.setStartValue(88)
        self._height_anim.setEndValue(98)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)

        title = QLabel(rule.name, self)
        title.setObjectName("PocketTitle")
        filters = " / ".join(rule.suffixes) if rule.suffixes else "任意文件"
        desc = QLabel(filters, self)
        desc.setObjectName("PocketDesc")

        layout.addWidget(title)
        layout.addWidget(desc)

    def set_active(self, active: bool) -> None:
        if self._is_active == active:
            return
        self._is_active = active
        self.setProperty("active", active)
        self.style().unpolish(self)
        self.style().polish(self)

    def enterEvent(self, event: QEvent) -> None:
        super().enterEvent(event)
        self._height_anim.stop()
        self._height_anim.setDirection(QPropertyAnimation.Direction.Forward)
        self._height_anim.start()

    def leaveEvent(self, event: QEvent) -> None:
        super().leaveEvent(event)
        self._height_anim.stop()
        self._height_anim.setDirection(QPropertyAnimation.Direction.Backward)
        self._height_anim.start()


class EdgeDropZone(QWidget):
    def __init__(self, undo_manager: UndoManager | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlag(Qt.WindowType.Tool, True)
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAcceptDrops(True)

        self._collapsed_width = 10
        self._expanded_width = 264
        self._zone_height = 400
        self._expanded = False

        self._target_root = str(Path.home() / "OrganizerDrops")
        self._undo_manager = undo_manager
        self._move_thread: QThread | None = None
        self._worker: FileMoveWorker | None = None

        self._rules = [
            PocketRule("图片口袋", "images", (".jpg", ".jpeg", ".png", ".webp", ".gif")),
            PocketRule("文档口袋", "documents", (".pdf", ".doc", ".docx", ".txt", ".md", ".xlsx")),
            PocketRule("视频口袋", "videos", (".mp4", ".mkv", ".mov", ".avi", ".flv")),
            PocketRule("大文件口袋", "large-files", ()),
        ]

        self._build_ui()
        self._install_animations()
        self._position_on_screen()
        self._collapse(animate=False)

    def _build_ui(self) -> None:
        self._surface = QFrame(self)
        self._surface.setObjectName("DropZoneSurface")
        self._surface.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        layout = QVBoxLayout(self._surface)
        layout.setContentsMargins(10, 12, 10, 12)
        layout.setSpacing(8)

        title = QLabel("智能传送带", self._surface)
        title.setObjectName("DropZoneTitle")
        self._status = QLabel("拖动文件到口袋即可分流", self._surface)
        self._status.setObjectName("DropZoneStatus")

        layout.addWidget(title)
        layout.addWidget(self._status)

        self._cards: list[PocketCard] = []
        for rule in self._rules:
            card = PocketCard(rule, self._surface)
            self._cards.append(card)
            layout.addWidget(card)

        layout.addStretch(1)

        self._clear_status_timer = QTimer(self)
        self._clear_status_timer.setSingleShot(True)
        self._clear_status_timer.timeout.connect(self._clear_status)

    def _install_animations(self) -> None:
        self._geom_anim = QPropertyAnimation(self, b"geometry", self)
        self._geom_anim.setDuration(220)
        self._geom_anim.setEasingCurve(QEasingCurve.Type.InOutCubic)

        self._opacity_effect = QGraphicsOpacityEffect(self._surface)
        self._surface.setGraphicsEffect(self._opacity_effect)
        self._opacity_anim = QPropertyAnimation(self._opacity_effect, b"opacity", self)
        self._opacity_anim.setDuration(220)
        self._opacity_anim.setEasingCurve(QEasingCurve.Type.InOutCubic)

    def showEvent(self, event) -> None:  # type: ignore[override]
        super().showEvent(event)
        self._position_on_screen()

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        self._surface.setGeometry(0, 0, self.width(), self.height())

    def _position_on_screen(self) -> None:
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        geo = screen.availableGeometry()
        y = geo.y() + (geo.height() - self._zone_height) // 2
        self.setGeometry(geo.x() + geo.width() - self._collapsed_width, y, self._collapsed_width, self._zone_height)

    def _collapsed_geometry(self):
        screen = QApplication.primaryScreen()
        if screen is None:
            return self.geometry()
        geo = screen.availableGeometry()
        y = geo.y() + (geo.height() - self._zone_height) // 2
        return geo.x() + geo.width() - self._collapsed_width, y, self._collapsed_width, self._zone_height

    def _expanded_geometry(self):
        screen = QApplication.primaryScreen()
        if screen is None:
            return self.geometry()
        geo = screen.availableGeometry()
        y = geo.y() + (geo.height() - self._zone_height) // 2
        return geo.x() + geo.width() - self._expanded_width, y, self._expanded_width, self._zone_height

    def _expand(self, animate: bool = True) -> None:
        if self._expanded:
            return
        self._expanded = True
        x, y, w, h = self._expanded_geometry()
        self._move_and_fade(x, y, w, h, 1.0, animate)

    def _collapse(self, animate: bool = True) -> None:
        if not self._expanded and animate:
            return
        self._expanded = False
        x, y, w, h = self._collapsed_geometry()
        self._move_and_fade(x, y, w, h, 0.25, animate)
        self._set_active_card(None)

    def _move_and_fade(self, x: int, y: int, w: int, h: int, opacity: float, animate: bool) -> None:
        if not animate:
            self.setGeometry(x, y, w, h)
            self._opacity_effect.setOpacity(opacity)
            return
        self._geom_anim.stop()
        self._geom_anim.setStartValue(self.geometry())
        self._geom_anim.setEndValue(self._rect_from_tuple(x, y, w, h))
        self._geom_anim.start()

        self._opacity_anim.stop()
        self._opacity_anim.setStartValue(self._opacity_effect.opacity())
        self._opacity_anim.setEndValue(opacity)
        self._opacity_anim.start()

    @staticmethod
    def _rect_from_tuple(x: int, y: int, w: int, h: int):
        from PySide6.QtCore import QRect

        return QRect(x, y, w, h)

    def _set_status(self, text: str, is_error: bool = False) -> None:
        self._status.setText(text)
        self._status.setProperty("error", is_error)
        self._status.style().unpolish(self._status)
        self._status.style().polish(self._status)
        self._clear_status_timer.start(2800)

    def _clear_status(self) -> None:
        self._status.setText("拖动文件到口袋即可分流")
        self._status.setProperty("error", False)
        self._status.style().unpolish(self._status)
        self._status.style().polish(self._status)

    def _set_active_card(self, card: PocketCard | None) -> None:
        for item in self._cards:
            item.set_active(item is card)

    def _card_at_global_pos(self, global_pos: QPoint) -> PocketCard | None:
        local = self.mapFromGlobal(global_pos)
        widget = self.childAt(local)
        while widget is not None:
            if isinstance(widget, PocketCard):
                return widget
            widget = widget.parentWidget()
        return None

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self._expand()
            return
        event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        if not event.mimeData().hasUrls():
            event.ignore()
            return
        event.acceptProposedAction()
        self._expand()
        card = self._card_at_global_pos(event.globalPosition().toPoint())
        self._set_active_card(card)

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        super().dragLeaveEvent(event)
        if self._move_thread is None:
            self._collapse()

    def dropEvent(self, event: QDropEvent) -> None:
        card = self._card_at_global_pos(event.globalPosition().toPoint())
        if card is None:
            self._set_status("请放到某个口袋卡片上", is_error=True)
            event.ignore()
            return

        urls = [url for url in event.mimeData().urls() if url.isLocalFile()]
        source_paths = [url.toLocalFile() for url in urls]
        if not source_paths:
            self._set_status("未识别到本地文件", is_error=True)
            event.ignore()
            return

        if self._move_thread is not None:
            self._set_status("正在处理上一批文件", is_error=True)
            event.ignore()
            return

        if card.rule.folder_name == "large-files":
            source_paths = [path for path in source_paths if os.path.isfile(path) and os.path.getsize(path) >= 500 * 1024 * 1024]

        self._set_status(f"处理中：{len(source_paths)} 个文件")
        self._start_worker(source_paths, card.rule)
        event.acceptProposedAction()

    def _start_worker(self, source_paths: list[str], rule: PocketRule) -> None:
        self._move_thread = QThread(self)
        self._worker = FileMoveWorker(source_paths, self._target_root, rule)
        self._worker.moveToThread(self._move_thread)
        self._move_thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_move_finished)
        self._worker.failed.connect(self._on_move_failed)
        self._worker.finished.connect(self._move_thread.quit)
        self._worker.failed.connect(self._move_thread.quit)
        self._move_thread.finished.connect(self._cleanup_worker)
        self._move_thread.start()

    @Slot(dict)
    def _on_move_finished(self, payload: dict) -> None:
        moved = payload["moved_count"]
        rejected = payload["rejected_count"]
        moved_pairs = payload.get("moved_pairs", [])
        if moved_pairs and self._undo_manager is not None:
            self._undo_manager.push_batch(f"口袋分流：{payload['rule_name']}", moved_pairs)
        if rejected > 0:
            self._set_status(f"{payload['rule_name']}：已处理 {moved} 个，{rejected} 个不符", is_error=True)
        else:
            self._set_status(f"{payload['rule_name']}：成功处理 {moved} 个文件")
        QApplication.beep()
        self._collapse()

    @Slot(str)
    def _on_move_failed(self, message: str) -> None:
        self._set_status("处理失败，详见日志", is_error=True)
        print(message)
        QApplication.beep()
        self._collapse()

    @Slot()
    def _cleanup_worker(self) -> None:
        if self._worker is not None:
            self._worker.deleteLater()
            self._worker = None
        if self._move_thread is not None:
            self._move_thread.deleteLater()
            self._move_thread = None

