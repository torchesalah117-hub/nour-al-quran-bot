from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from services.telegram_quran_bot.config import SCHEDULE_DEFAULTS


VALID_CATEGORIES = frozenset(category for category, _, _ in SCHEDULE_DEFAULTS)
LEDGER_VERSION = 1
LEDGER_RETENTION_DAYS = 45


def _load_claims(state_file: Path) -> set[tuple[date, str]]:
    if not state_file.exists():
        return set()

    try:
        ledger = json.loads(state_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("The post ledger is unreadable; refusing to send.") from exc

    if (
        not isinstance(ledger, dict)
        or ledger.get("version") != LEDGER_VERSION
        or not isinstance(ledger.get("claims"), list)
    ):
        raise ValueError("The post ledger has an unsupported format; refusing to send.")

    claims: set[tuple[date, str]] = set()
    for entry in ledger["claims"]:
        if not isinstance(entry, dict):
            raise ValueError("The post ledger contains an invalid entry; refusing to send.")
        raw_date = entry.get("date")
        category = entry.get("category")
        if (
            not isinstance(raw_date, str)
            or not isinstance(category, str)
            or category not in VALID_CATEGORIES
        ):
            raise ValueError("The post ledger contains an invalid entry; refusing to send.")
        try:
            claimed_date = date.fromisoformat(raw_date)
        except ValueError as exc:
            raise ValueError("The post ledger contains an invalid date; refusing to send.") from exc
        claims.add((claimed_date, category))
    return claims


def claim_post(
    state_file: Path,
    category: str,
    *,
    timezone_name: str = "Africa/Algiers",
    now: datetime | None = None,
) -> tuple[bool, date]:
    """Persist a category/date claim before sending so workflow retries cannot duplicate it."""
    if category not in VALID_CATEGORIES:
        raise ValueError(f"Unknown scheduled category: {category}.")

    try:
        timezone = ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"Unknown TIMEZONE: {timezone_name}.") from exc

    current = datetime.now(timezone) if now is None else now
    if current.tzinfo is None:
        raise ValueError("now must be timezone-aware.")
    post_date = current.astimezone(timezone).date()

    claims = _load_claims(state_file)
    key = (post_date, category)
    if key in claims:
        return False, post_date

    oldest_retained_date = post_date - timedelta(days=LEDGER_RETENTION_DAYS)
    claims = {entry for entry in claims if entry[0] >= oldest_retained_date}
    claims.add(key)
    state_file.parent.mkdir(parents=True, exist_ok=True)
    temporary_file = state_file.with_name(f".{state_file.name}.tmp")
    serialized = {
        "version": LEDGER_VERSION,
        "claims": [
            {"date": claimed_date.isoformat(), "category": claimed_category}
            for claimed_date, claimed_category in sorted(claims)
        ],
    }
    temporary_file.write_text(
        json.dumps(serialized, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary_file.replace(state_file)
    return True, post_date


def has_claim(state_file: Path, category: str, post_date: date) -> bool:
    if category not in VALID_CATEGORIES:
        raise ValueError(f"Unknown scheduled category: {category}.")
    return (post_date, category) in _load_claims(state_file)
