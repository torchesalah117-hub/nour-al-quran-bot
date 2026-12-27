from __future__ import annotations
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from services.telegram_quran_bot.config import SCHEDULE_CONTENT_OFFSETS

# The 15-day library is the single source of all post text.
CONTENT_PATH = Path(__file__).with_name("library_15_days.json")

@dataclass(frozen=True)
class ContentItem:
    category: str
    title: str
    arabic: str
    source: str = ""

def load_content(path: Path = CONTENT_PATH) -> dict[str, tuple[ContentItem, ...]]:
    try:
        raw: Any = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Unable to read content library: {path}") from exc
    if not isinstance(raw, dict) or not isinstance(raw.get("groups"), dict) or not isinstance(raw.get("schedule"), dict):
        raise ValueError("The 15-day library must contain groups and schedule objects.")
    result = {}
    for scheduled_time, group_id in raw["schedule"].items():
        if not isinstance(scheduled_time, str) or len(scheduled_time) != 5 or scheduled_time[2] != ":":
            raise ValueError(f"Invalid scheduled time in library: {scheduled_time!r}.")
        slot = "post_" + scheduled_time.replace(":", "")
        group = raw["groups"].get(group_id)
        if not isinstance(group, dict) or not isinstance(group.get("items"), list) or len(group["items"]) != 15:
            raise ValueError(f"Group {group_id!r} must contain exactly 15 items.")
        title = str(group.get("title", group_id))
        items = []
        for i, entry in enumerate(group["items"]):
            if isinstance(entry, str):
                arabic, source = entry, ""
            elif isinstance(entry, dict):
                arabic, source = entry.get("text", ""), entry.get("reference", "")
            else:
                raise ValueError(f"{group_id}[{i}] must be text or an object.")
            if not isinstance(arabic, str) or not arabic.strip():
                raise ValueError(f"{group_id}[{i}] has empty text.")
            items.append(ContentItem(slot, title, arabic.strip(), source.strip() if isinstance(source, str) else ""))
        result[slot] = tuple(items)
    return result

def choose_content(library, category: str, day_index: int) -> ContentItem:
    items = library.get(category)
    if not items:
        raise ValueError(f"No content is configured for category: {category}.")
    offset = SCHEDULE_CONTENT_OFFSETS.get(category, 0)
    return items[(day_index + offset) % len(items)]

def format_message(item: ContentItem) -> str:
    parts = [item.title, item.arabic]
    if item.source:
        parts.append(item.source)
    return (chr(10) + chr(10)).join(parts)
