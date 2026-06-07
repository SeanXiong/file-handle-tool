from __future__ import annotations

import os
import shutil

from PySide6.QtCore import QObject, Signal, Slot

from app.core.models import PocketRule


class FileMoveWorker(QObject):
    finished = Signal(dict)
    failed = Signal(str)

    def __init__(self, source_paths: list[str], target_root: str, rule: PocketRule) -> None:
        super().__init__()
        self._source_paths = source_paths
        self._target_root = target_root
        self._rule = rule

    @Slot()
    def run(self) -> None:
        target_dir = os.path.join(self._target_root, self._rule.folder_name)
        os.makedirs(target_dir, exist_ok=True)

        allowed = {ext.lower() for ext in self._rule.suffixes}
        moved: list[tuple[str, str]] = []
        rejected = 0
        failed: list[str] = []

        for source in self._source_paths:
            if not os.path.isfile(source):
                rejected += 1
                continue

            _, ext = os.path.splitext(source)
            if allowed and ext.lower() not in allowed:
                rejected += 1
                continue

            file_name = os.path.basename(source)
            dest = self._dedupe_path(os.path.join(target_dir, file_name))
            try:
                result = shutil.move(source, dest)
                moved.append((source, result))
            except OSError as exc:
                failed.append(f"{source}: {exc}")

        if failed:
            self.failed.emit("\n".join(failed))
            return

        self.finished.emit(
            {
                "rule_name": self._rule.name,
                "target_dir": target_dir,
                "moved_count": len(moved),
                "rejected_count": rejected,
                "moved_pairs": moved,
            }
        )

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

