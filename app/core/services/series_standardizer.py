from __future__ import annotations

import os
import re

from app.core.models import RenamePlan

_PATTERNS = [
    re.compile(r"(?:\bEP?|\bEpisode)[\s._-]*(\d{1,3})", re.IGNORECASE),
    re.compile(r"第\s*(\d{1,3})\s*[话話集]", re.IGNORECASE),
    re.compile(r"[\s._-](\d{1,3})(?:[\s._-]|$)", re.IGNORECASE),
]


def extract_episode_number(file_stem: str) -> int | None:
    for pattern in _PATTERNS:
        match = pattern.search(file_stem)
        if match:
            value = int(match.group(1))
            if 0 < value <= 300:
                return value

    fallback = [int(m.group()) for m in re.finditer(r"\d{1,3}", file_stem)]
    filtered = [value for value in fallback if 0 < value <= 300 and value not in {720, 1080, 2160}]
    if filtered:
        return filtered[-1]
    return None


def format_episode(value: int, width: int = 2) -> str:
    return f"第{value:0{width}d}集"


def build_new_name(series_name: str, episode_no: int, ext: str, template: str) -> str:
    episode_text = format_episode(episode_no)
    normalized_ext = ext if ext.startswith(".") else f".{ext}"
    return (
        template.replace("[剧集名]", series_name)
        .replace("[集数格式]", episode_text)
        .replace("[原后缀]", normalized_ext.lstrip("."))
    )


def build_rename_plans(
    source_items: list[tuple[str, str]],
    series_name: str,
    template: str,
) -> tuple[list[RenamePlan], list[str]]:
    plans: list[RenamePlan] = []
    unresolved: list[str] = []
    for source_path, relative_dir in source_items:
        old_name = os.path.basename(source_path)
        stem, ext = os.path.splitext(old_name)
        episode = extract_episode_number(stem)
        if episode is None:
            unresolved.append(old_name)
            continue
        new_name = build_new_name(series_name, episode, ext, template)
        plans.append(
            RenamePlan(
                source_path=source_path,
                relative_dir=relative_dir,
                old_name=old_name,
                new_name=new_name,
            )
        )
    plans.sort(key=lambda item: item.new_name)
    return plans, unresolved

