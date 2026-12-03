from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import time
from typing import Mapping
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


@dataclass(frozen=True)
class Schedule:
    category: str
    env_name: str
    default_time: str
    at: time


@dataclass(frozen=True)
class Settings:
    bot_token: str
    channel_id: str
    timezone_name: str
    timezone: ZoneInfo
    schedules: tuple[Schedule, ...]


SCHEDULE_DEFAULTS = (
    ("morning_adhkar", "POST_TIME_MORNING_ADHKAR", "07:00"),
    ("quran_verse", "POST_TIME_QURAN_VERSE", "09:00"),
    ("dua", "POST_TIME_DUA", "13:00"),
    ("evening_adhkar", "POST_TIME_EVENING_ADHKAR", "18:00"),
    ("reminder", "POST_TIME_REMINDER", "20:00"),
)


def parse_schedule_time(value: str, env_name: str) -> time | None:
    """Parse a local 24-hour time. An empty value disables that post."""
    value = value.strip()
    if not value:
        return None

    try:
        parsed = time.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{env_name} must use HH:MM format or be blank.") from exc

    if parsed.second or parsed.microsecond or parsed.tzinfo:
        raise ValueError(f"{env_name} must use HH:MM format or be blank.")
    return parsed


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    env = os.environ if environ is None else environ
    token = env.get("TELEGRAM_BOT_TOKEN", "").strip()
    channel_id = env.get("TELEGRAM_CHANNEL_ID", "").strip()

    if not token:
        raise ValueError("Missing required secret: TELEGRAM_BOT_TOKEN.")
    if not channel_id:
        raise ValueError("Missing required secret: TELEGRAM_CHANNEL_ID.")
    if any(character.isspace() for character in token):
        raise ValueError("TELEGRAM_BOT_TOKEN contains whitespace; check the saved secret.")
    if any(character.isspace() for character in channel_id):
        raise ValueError("TELEGRAM_CHANNEL_ID must not contain whitespace.")

    timezone_name = env.get("TIMEZONE", "Africa/Algiers").strip() or "Africa/Algiers"
    try:
        timezone = ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"Unknown TIMEZONE: {timezone_name}.") from exc

    schedules: list[Schedule] = []
    for category, env_name, default_time in SCHEDULE_DEFAULTS:
        raw_time = env.get(env_name, default_time)
        parsed = parse_schedule_time(raw_time, env_name)
        if parsed is not None:
            schedules.append(
                Schedule(
                    category=category,
                    env_name=env_name,
                    default_time=default_time,
                    at=parsed,
                )
            )

    if not schedules:
        raise ValueError("All posting times are disabled. Set at least one POST_TIME_* value.")

    return Settings(
        bot_token=token,
        channel_id=channel_id,
        timezone_name=timezone_name,
        timezone=timezone,
        schedules=tuple(schedules),
    )
