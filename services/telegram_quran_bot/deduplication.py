from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from services.telegram_quran_bot.config import SCHEDULE_DEFAULTS, SCHEDULE_CONTENT_OFFSETS


VALID_CATEGORIES = frozenset(category for category, _, _ in SCHEDULE_DEFAULTS)
LEDGER_VERSION = 1
LEDGER_RETENTION_DAYS = 45
CONTENT_NO_REPEAT_DAYS = 30


def _load_ledger(state_file: Path) -> dict:
    if not state_file.exists():
        return {"version": LEDGER_VERSION, "claims": []}
    try:
        ledger = json.loads(state_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("The post ledger is unreadable; refusing to send.") from exc
    if not isinstance(ledger, dict) or ledger.get("version") != LEDGER_VERSION or not isinstance(ledger.get("claims"), list):
        raise ValueError("The post ledger has an unsupported format; refusing to send.")
    for entry in ledger["claims"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("date"), str) or entry.get("category") not in VALID_CATEGORIES:
            raise ValueError("The post ledger contains an invalid entry; refusing to send.")
        try:
            date.fromisoformat(entry["date"])
        except ValueError as exc:
            raise ValueError("The post ledger contains an invalid date; refusing to send.") from exc
        index = entry.get("content_index")
        if index is not None and (not isinstance(index, int) or index < 0):
            raise ValueError("The post ledger contains an invalid content index; refusing to send.")
    return ledger


def _save_ledger(state_file: Path, ledger: dict) -> None:
    state_file.parent.mkdir(parents=True, exist_ok=True)
    temporary_file = state_file.with_name(f".{state_file.name}.tmp")
    temporary_file.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary_file.replace(state_file)


def claim_post(
    state_file: Path,
    category: str,
    *,
    content_count: int = 1,
    timezone_name: str = "Africa/Algiers",
    now: datetime | None = None,
) -> tuple[bool, date]:
    """Reserve a category/date and a content item before contacting Telegram."""
    if category not in VALID_CATEGORIES:
        raise ValueError(f"Unknown scheduled category: {category}.")
    if not isinstance(content_count, int) or content_count < 1:
        raise ValueError("content_count must be a positive integer.")
    try:
        timezone = ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"Unknown TIMEZONE: {timezone_name}.") from exc
    current = datetime.now(timezone) if now is None else now
    if current.tzinfo is None:
        raise ValueError("now must be timezone-aware.")
    post_date = current.astimezone(timezone).date()
    ledger = _load_ledger(state_file)
    claims = ledger["claims"]
    for entry in claims:
        if entry["date"] == post_date.isoformat() and entry["category"] == category:
            return False, post_date

    oldest = post_date - timedelta(days=CONTENT_NO_REPEAT_DAYS)
    recent_indices = {
        entry["content_index"]
        for entry in claims
        if entry["category"] == category
        and entry.get("content_index") is not None
        and oldest <= date.fromisoformat(entry["date"]) < post_date
    }
    available = [index for index in range(content_count) if index not in recent_indices]
    if available:
        # Stable daily rotation among items not used in the previous 30 days.
        content_index = available[(post_date.toordinal() + SCHEDULE_CONTENT_OFFSETS.get(category, 0)) % len(available)]
    else:
        # If the library has fewer than 30 distinct items, reuse the least-recent slot.
        content_index = (post_date.toordinal() + SCHEDULE_CONTENT_OFFSETS.get(category, 0)) % content_count

    cutoff = post_date - timedelta(days=LEDGER_RETENTION_DAYS)
    ledger["claims"] = [
        entry for entry in claims if date.fromisoformat(entry["date"]) >= cutoff
    ]
    ledger["claims"].append({
        "date": post_date.isoformat(),
        "category": category,
        "content_index": content_index,
    })
    _save_ledger(state_file, ledger)
    return True, post_date


def get_claimed_content_index(state_file: Path, category: str, post_date: date) -> int:
    if category not in VALID_CATEGORIES:
        raise ValueError(f"Unknown scheduled category: {category}.")
    for entry in _load_ledger(state_file)["claims"]:
        if entry["date"] == post_date.isoformat() and entry["category"] == category:
            index = entry.get("content_index")
            if index is not None:
                return index
            return 0
    raise ValueError("No matching content selection exists in the post ledger; refusing to send.")


def has_claim(state_file: Path, category: str, post_date: date) -> bool:
    if category not in VALID_CATEGORIES:
        raise ValueError(f"Unknown scheduled category: {category}.")
    return any(
        entry["date"] == post_date.isoformat() and entry["category"] == category
        for entry in _load_ledger(state_file)["claims"]
    )
