from __future__ import annotations

import os
import shutil

from PySide6.QtCore import QObject, Signal, Slot


class SeriesApplyWorker(QObject):
    finished = Signal(dict)
    failed = Signal(str)

    def __init__(
        self,
        plans: list[dict],
        target_root: str,
        series_name: str,
        conflict_mode: str,
        clean_empty_folders: bool,
    ) -> None:
        super().__init__()
        self._plans = plans
        self._target_root = target_root
        self._series_name = series_name
        self._conflict_mode = conflict_mode
        self._clean_empty_folders = clean_empty_folders

    @Slot()
    def run(self) -> None:
        try:
            moved = 0
            moved_pairs: list[tuple[str, str]] = []
            series_root = os.path.join(self._target_root, self._series_name)
            os.makedirs(series_root, exist_ok=True)

            touched_source_dirs: set[str] = set()
            for plan in self._plans:
                source_path = plan["source_path"]
                relative_dir = plan["relative_dir"]
                new_name = plan["new_name"]
                source_dir = os.path.dirname(source_path)
                touched_source_dirs.add(source_dir)

                target_dir = series_root
                if self._conflict_mode == "preserve_structure" and relative_dir and relative_dir != ".":
                    target_dir = os.path.join(series_root, relative_dir)
                os.makedirs(target_dir, exist_ok=True)

                target_path = os.path.join(target_dir, new_name)
                if self._conflict_mode == "auto_suffix":
                    target_path = self._dedupe_path(target_path)
                elif os.path.exists(target_path):
                    target_path = self._dedupe_path(target_path)

                shutil.move(source_path, target_path)
                moved_pairs.append((source_path, target_path))
                moved += 1

            removed_dirs = 0
            if self._clean_empty_folders:
                for directory in sorted(touched_source_dirs, key=len, reverse=True):
                    removed_dirs += self._remove_empty_ancestors(directory)

            self.finished.emit(
                {
                    "moved_count": moved,
                    "series_root": series_root,
                    "removed_dirs": removed_dirs,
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

    def _remove_empty_ancestors(self, start_dir: str) -> int:
        removed = 0
        current = start_dir
        root_guard = os.path.abspath(self._target_root)
        while os.path.isdir(current):
            try:
                if os.listdir(current):
                    break
                if os.path.abspath(current).startswith(root_guard):
                    break
                os.rmdir(current)
                removed += 1
                parent = os.path.dirname(current)
                if parent == current:
                    break
                current = parent
            except OSError:
                break
        return removed

