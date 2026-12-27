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

SCHEDULE_CONTENT_OFFSETS = {
    "post_1300": 1,
    "post_1100": 1,
    "post_1400": 2,
    "post_1700": 3,
    "post_1500": 1,
    "post_1600": 1,
}

SCHEDULE_DEFAULTS = (
    ("post_0700", "POST_TIME_0700", "07:00"),
    ("post_0800", "POST_TIME_0800", "08:00"),
    ("post_0900", "POST_TIME_0900", "09:00"),
    ("post_1000", "POST_TIME_1000", "10:00"),
    ("post_1100", "POST_TIME_1100", "11:00"),
    ("post_1200", "POST_TIME_1200", "12:00"),
    ("post_1300", "POST_TIME_1300", "13:00"),
    ("post_1400", "POST_TIME_1400", "14:00"),
    ("post_1500", "POST_TIME_1500", "15:00"),
    ("post_1600", "POST_TIME_1600", "16:00"),
    ("post_1700", "POST_TIME_1700", "17:00"),
    ("post_1800", "POST_TIME_1800", "18:00"),
)

def parse_schedule_time(value: str, env_name: str) -> time | None:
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
    token, channel_id = env.get("TELEGRAM_BOT_TOKEN", "").strip(), env.get("TELEGRAM_CHANNEL_ID", "").strip()
    if not token:
        raise ValueError("Missing required secret: TELEGRAM_BOT_TOKEN.")
    if not channel_id:
        raise ValueError("Missing required secret: TELEGRAM_CHANNEL_ID.")
    if any(c.isspace() for c in token) or any(c.isspace() for c in channel_id):
        raise ValueError("Telegram credentials must not contain whitespace.")
    timezone_name = env.get("TIMEZONE", "Africa/Algiers").strip() or "Africa/Algiers"
    try:
        timezone = ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"Unknown TIMEZONE: {timezone_name}.") from exc
    schedules = []
    for category, env_name, default_time in SCHEDULE_DEFAULTS:
        parsed = parse_schedule_time(env.get(env_name, default_time), env_name)
        if parsed is not None:
            schedules.append(Schedule(category, env_name, default_time, parsed))
    if not schedules:
        raise ValueError("All posting times are disabled.")
    return Settings(token, channel_id, timezone_name, timezone, tuple(schedules))
