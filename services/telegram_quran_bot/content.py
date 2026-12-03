from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


CONTENT_PATH = Path(__file__).with_name("content.json")


@dataclass(frozen=True)
class ContentItem:
    category: str
    title: str
    arabic: str
    meaning: str
    source: str
    source_url: str
    note: str = ""


def load_content(path: Path = CONTENT_PATH) -> dict[str, tuple[ContentItem, ...]]:
    try:
        raw: Any = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Unable to read content library: {path}") from exc

    if not isinstance(raw, dict) or not raw:
        raise ValueError("The content library must be a non-empty JSON object.")

    result: dict[str, tuple[ContentItem, ...]] = {}
    for category, entries in raw.items():
        if not isinstance(category, str) or not isinstance(entries, list) or not entries:
            raise ValueError(f"Content category {category!r} must contain at least one item.")

        items: list[ContentItem] = []
        for index, entry in enumerate(entries):
            if not isinstance(entry, dict):
                raise ValueError(f"{category}[{index}] must be an object.")

            required = ("title", "meaning", "source", "source_url")
            missing = [field for field in required if not isinstance(entry.get(field), str) or not entry[field].strip()]
            if missing:
                raise ValueError(f"{category}[{index}] is missing: {', '.join(missing)}.")

            arabic = entry.get("arabic", "")
            note = entry.get("note", "")
            if not isinstance(arabic, str) or not isinstance(note, str):
                raise ValueError(f"{category}[{index}] has an invalid Arabic text or note.")

            parsed_url = urlparse(entry["source_url"])
            if parsed_url.scheme != "https" or not parsed_url.netloc:
                raise ValueError(f"{category}[{index}] source_url must be an HTTPS URL.")

            items.append(
                ContentItem(
                    category=category,
                    title=entry["title"].strip(),
                    arabic=arabic.strip(),
                    meaning=entry["meaning"].strip(),
                    source=entry["source"].strip(),
                    source_url=entry["source_url"].strip(),
                    note=note.strip(),
                )
            )
        result[category] = tuple(items)

    return result


def choose_content(
    library: dict[str, tuple[ContentItem, ...]],
    category: str,
    day_index: int,
) -> ContentItem:
    items = library.get(category)
    if not items:
        raise ValueError(f"No content is configured for category: {category}.")
    return items[day_index % len(items)]


def format_message(item: ContentItem) -> str:
    title = item.title.upper()
    parts = [title]
    if item.arabic:
        parts.append(item.arabic)
    parts.append(item.meaning)
    if item.note:
        parts.append(item.note)
    parts.extend((f"Source: {item.source}", item.source_url))
    return "\n\n".join(parts)
