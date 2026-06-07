from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QObject, Signal


@dataclass(frozen=True)
class UndoBatch:
    label: str
    moved_pairs: tuple[tuple[str, str], ...]


class UndoManager(QObject):
    history_changed = Signal(int)

    def __init__(self, max_batches: int = 50) -> None:
        super().__init__()
        self._max_batches = max_batches
        self._stack: list[UndoBatch] = []

    def push_batch(self, label: str, moved_pairs: list[tuple[str, str]]) -> None:
        if not moved_pairs:
            return
        self._stack.append(UndoBatch(label=label, moved_pairs=tuple(moved_pairs)))
        if len(self._stack) > self._max_batches:
            self._stack.pop(0)
        self.history_changed.emit(len(self._stack))

    def pop_last_batch(self) -> UndoBatch | None:
        if not self._stack:
            return None
        batch = self._stack.pop()
        self.history_changed.emit(len(self._stack))
        return batch

    def count(self) -> int:
        return len(self._stack)

