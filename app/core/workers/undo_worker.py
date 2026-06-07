from __future__ import annotations

import os
import shutil

from PySide6.QtCore import QObject, Signal, Slot


class UndoWorker(QObject):
    finished = Signal(dict)
    failed = Signal(str)

    def __init__(self, label: str, moved_pairs: list[tuple[str, str]]) -> None:
        super().__init__()
        self._label = label
        self._moved_pairs = moved_pairs

    @Slot()
    def run(self) -> None:
        restored = 0
        try:
            for source_path, moved_path in reversed(self._moved_pairs):
                if not os.path.exists(moved_path):
                    raise FileNotFoundError(f"找不到待撤销文件：{moved_path}")
                os.makedirs(os.path.dirname(source_path), exist_ok=True)
                if os.path.exists(source_path):
                    raise FileExistsError(f"原路径已存在同名文件：{source_path}")
                shutil.move(moved_path, source_path)
                restored += 1
            self.finished.emit({"label": self._label, "restored_count": restored})
        except OSError as exc:
            self.failed.emit(str(exc))

