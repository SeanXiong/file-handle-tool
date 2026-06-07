from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PocketRule:
    name: str
    folder_name: str
    suffixes: tuple[str, ...]


@dataclass(frozen=True)
class ScannedFile:
    abs_path: str
    rel_path: str
    name: str
    ext: str
    size_bytes: int
    category: str


@dataclass(frozen=True)
class RenamePlan:
    source_path: str
    relative_dir: str
    old_name: str
    new_name: str

