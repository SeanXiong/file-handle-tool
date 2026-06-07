from __future__ import annotations

import os

from PySide6.QtCore import QObject, Signal, Slot

from app.core.services.file_types import category_for_extension


class DeepScanWorker(QObject):
    finished = Signal(list)
    failed = Signal(str)
    progress = Signal(int)

    def __init__(self, root_dir: str) -> None:
        super().__init__()
        self._root_dir = root_dir

    @Slot()
    def run(self) -> None:
        if not os.path.isdir(self._root_dir):
            self.failed.emit(f"路径不存在：{self._root_dir}")
            return

        try:
            results: list[dict] = []
            stack = [self._root_dir]
            count = 0
            while stack:
                current = stack.pop()
                with os.scandir(current) as entries:
                    for entry in entries:
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(entry.path)
                            continue
                        if not entry.is_file(follow_symlinks=False):
                            continue

                        rel = os.path.relpath(entry.path, self._root_dir)
                        _, ext = os.path.splitext(entry.name)
                        size = entry.stat(follow_symlinks=False).st_size
                        results.append(
                            {
                                "abs_path": entry.path,
                                "rel_path": rel,
                                "name": entry.name,
                                "ext": ext.lower(),
                                "size_bytes": size,
                                "category": category_for_extension(ext),
                            }
                        )
                        count += 1
                        if count % 200 == 0:
                            self.progress.emit(count)

            self.progress.emit(count)
            self.finished.emit(results)
        except OSError as exc:
            self.failed.emit(str(exc))

