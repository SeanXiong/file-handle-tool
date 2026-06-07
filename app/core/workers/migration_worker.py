from __future__ import annotations

import os
import shutil

from PySide6.QtCore import QObject, Signal, Slot


class MigrationWorker(QObject):
    finished = Signal(dict)
    failed = Signal(str)

    def __init__(self, plans: list[dict], target_root: str) -> None:
        super().__init__()
        self._plans = plans
        self._target_root = target_root

    @Slot()
    def run(self) -> None:
        try:
            os.makedirs(self._target_root, exist_ok=True)
            moved_pairs: list[tuple[str, str]] = []
            for plan in self._plans:
                source_path = plan["source_path"]
                new_name = plan["new_name"]
                target_path = self._dedupe_path(os.path.join(self._target_root, new_name))
                shutil.move(source_path, target_path)
                moved_pairs.append((source_path, target_path))

            self.finished.emit(
                {
                    "moved_count": len(moved_pairs),
                    "target_root": self._target_root,
                    "moved_pairs": moved_pairs,
                }
            )
        except OSError as exc:
            self.failed.emit(str(exc))

    @staticmethod
    def _dedupe_path(path: str) -> str:
        if not os.path.exists(path):
            return path
        directory, filename = os.path.split(path)
        stem, ext = os.path.splitext(filename)
        index = 1
        while True:
            candidate = os.path.join(directory, f"{stem} ({index}){ext}")
            if not os.path.exists(candidate):
                return candidate
            index += 1

