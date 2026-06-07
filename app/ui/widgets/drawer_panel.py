from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class DrawerPanel(QWidget):
    def __init__(self, title: str, description: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("DrawerPanel")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(6)

        title_label = QLabel(title, self)
        title_label.setObjectName("DrawerTitle")
        desc_label = QLabel(description, self)
        desc_label.setObjectName("DrawerDesc")
        desc_label.setWordWrap(True)

        layout.addWidget(title_label)
        layout.addWidget(desc_label)
        layout.addStretch(1)

        self._opacity = 1.0
        self._fade = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade.setDuration(220)
        self._fade.setEasingCurve(QEasingCurve.Type.InOutCubic)

    def fade_in(self) -> None:
        self._fade.stop()
        self._fade.setStartValue(max(self.windowOpacity(), 0.0))
        self._fade.setEndValue(1.0)
        self._fade.start()

    def fade_out(self) -> None:
        self._fade.stop()
        self._fade.setStartValue(min(self.windowOpacity(), 1.0))
        self._fade.setEndValue(0.75)
        self._fade.start()

