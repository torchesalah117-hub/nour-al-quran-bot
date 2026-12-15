from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import shutil
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, time, timedelta
from pathlib import Path

from services.telegram_quran_bot.config import Schedule, Settings, load_settings
from services.telegram_quran_bot.content import (
    CONTENT_PATH,
    choose_content,
    format_message,
    load_content,
)
from services.telegram_quran_bot.deduplication import claim_post, get_claimed_content_index, has_claim


LOGGER = logging.getLogger("telegram_quran_bot")


def next_occurrence(now: datetime, at: time) -> datetime:
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware.")
    local_now = now
    candidate = local_now.replace(
        hour=at.hour,
        minute=at.minute,
        second=0,
        microsecond=0,
    )
    if candidate <= local_now:
        candidate += timedelta(days=1)
    return candidate


def send_telegram_message(settings: Settings, message: str) -> None:
    endpoint = f"https://api.telegram.org/bot{settings.bot_token}/sendMessage"
    payload = json.dumps(
        {
            "chat_id": settings.channel_id,
            "text": message,
            "disable_web_page_preview": True,
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        endpoint,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Telegram API returned HTTP {exc.code}.") from None
    except urllib.error.URLError as exc:
        reason_type = type(exc.reason).__name__
        raise RuntimeError(f"Could not reach Telegram (network error: {reason_type}).") from None
    except (TimeoutError, json.JSONDecodeError, UnicodeDecodeError):
        raise RuntimeError("Telegram returned a response that could not be read.") from None

    if not result.get("ok"):
        error_code = result.get("error_code", "unknown")
        raise RuntimeError(f"Telegram rejected the message (error code {error_code}).")


def send_telegram_video(settings: Settings, video_path: Path, caption: str) -> None:
    endpoint = f"https://api.telegram.org/bot{settings.bot_token}/sendVideo"
    boundary = "----NoorQuranBotBoundary7MA4YWxkTrZu0gW"
    video_bytes = video_path.read_bytes()
    fields = {
        "chat_id": settings.channel_id,
        "caption": caption,
        "supports_streaming": "true",
    }
    parts: list[bytes] = []
    for name, value in fields.items():
        parts.extend([
            f"--{boundary}\r\n".encode(),
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode(),
            value.encode("utf-8"),
            b"\r\n",
        ])
    parts.extend([
        f"--{boundary}\r\n".encode(),
        b'Content-Disposition: form-data; name="video"; filename="daily-verse.mp4"\r\n',
        b"Content-Type: video/mp4\r\n\r\n",
        video_bytes,
        b"\r\n",
        f"--{boundary}--\r\n".encode(),
    ])
    request = urllib.request.Request(
        endpoint,
        data=b"".join(parts),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Telegram video upload returned HTTP {exc.code}.") from None
    except urllib.error.URLError as exc:
        reason_type = type(exc.reason).__name__
        raise RuntimeError(f"Could not upload video to Telegram (network error: {reason_type}).") from None
    except (TimeoutError, json.JSONDecodeError, UnicodeDecodeError):
        raise RuntimeError("Telegram returned an unreadable video-upload response.") from None
    if not result.get("ok"):
        error_code = result.get("error_code", "unknown")
        raise RuntimeError(f"Telegram rejected the video (error code {error_code}).")


async def publish_daily_verse_video(settings: Settings, post_date: date) -> None:
    from services.telegram_quran_bot.quran_foundation import get_daily_verse
    from services.telegram_quran_bot.daily_video import create_daily_video

    verse = await asyncio.to_thread(get_daily_verse)
    video_path = await asyncio.to_thread(create_daily_video, verse)
    caption = (
        f"آية اليوم من سورة {verse['surah']} "
        f"({verse['surah_number']}:{verse['verse_number']})\n"
        f"تلاوة الشيخ مشاري العفاسي\n"
        f"الصوت: AlQuran Cloud · ar.alafasy"
    )
    try:
        await asyncio.to_thread(send_telegram_video, settings, video_path, caption)
    finally:
        shutil.rmtree(video_path.parent, ignore_errors=True)
    LOGGER.info("Published daily Quran video for %s.", post_date.isoformat())


def telegram_api_get(
    settings: Settings,
    method: str,
    parameters: dict[str, str] | None = None,
) -> dict:
    query = urllib.parse.urlencode(parameters or {})
    endpoint = f"https://api.telegram.org/bot{settings.bot_token}/{method}"
    if query:
        endpoint = f"{endpoint}?{query}"
    request = urllib.request.Request(
        endpoint,
        headers={"Accept": "application/json"},
        method="GET",
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Telegram API returned HTTP {exc.code} during {method}.") from None
    except urllib.error.URLError as exc:
        reason_type = type(exc.reason).__name__
        raise RuntimeError(f"Could not reach Telegram (network error: {reason_type}).") from None
    except (TimeoutError, json.JSONDecodeError, UnicodeDecodeError):
        raise RuntimeError(f"Telegram returned an unreadable response during {method}.") from None

    if not isinstance(payload, dict) or not payload.get("ok"):
        error_code = payload.get("error_code", "unknown") if isinstance(payload, dict) else "unknown"
        raise RuntimeError(f"Telegram rejected {method} (error code {error_code}).")

    result = payload.get("result")
    if not isinstance(result, dict):
        raise RuntimeError(f"Telegram returned an unexpected result during {method}.")
    return result


def verify_telegram_connection(settings: Settings) -> None:
    """Check bot identity and channel posting access without sending a message."""
    bot = telegram_api_get(settings, "getMe")
    bot_id = bot.get("id")
    if not isinstance(bot_id, int):
        raise RuntimeError("Telegram did not return a valid bot identity.")

    chat = telegram_api_get(
        settings,
        "getChat",
        {"chat_id": settings.channel_id},
    )
    if chat.get("type") != "channel":
        raise RuntimeError("TELEGRAM_CHANNEL_ID does not point to a Telegram channel.")

    membership = telegram_api_get(
        settings,
        "getChatMember",
        {"chat_id": settings.channel_id, "user_id": str(bot_id)},
    )
    status = membership.get("status")
    can_post = status == "creator" or (
        status == "administrator" and membership.get("can_post_messages") is True
    )
    if not can_post:
        raise RuntimeError(
            "The bot can reach Telegram, but it lacks channel posting permission. "
            "Add it as a channel administrator with permission to post messages."
        )


async def post_for_schedule(
    settings: Settings,
    schedule: Schedule,
    day_index: int,
) -> None:
    if schedule.category == "quran_verse":
        try:
            await publish_daily_verse_video(settings, datetime.now(settings.timezone).date())
            return
        except Exception as exc:
            LOGGER.exception("Daily Quran video failed; sending the text verse instead: %s", exc)

    library = load_content(CONTENT_PATH)
    item = choose_content(library, schedule.category, day_index)
    message = format_message(item)
    await asyncio.to_thread(send_telegram_message, settings, message)
    LOGGER.info(
        "Published %s post using source %s.",
        schedule.category,
        item.source,
    )


async def post_category_once(
    settings: Settings,
    category: str,
    post_date: date,
    content_index: int = 0,
) -> None:
    schedule = next(
        (item for item in settings.schedules if item.category == category),
        None,
    )
    if schedule is None:
        raise ValueError(f"No enabled schedule is configured for category: {category}.")

    if category == "quran_verse":
        try:
            await publish_daily_verse_video(settings, post_date)
            return
        except Exception as exc:
            LOGGER.exception("Daily Quran video failed; sending the text verse instead: %s", exc)

    library = load_content(CONTENT_PATH)
    items = library.get(category, ())
    if not items:
        raise ValueError(f"No content is configured for category: {category}.")
    if content_index >= len(items):
        raise ValueError("The reserved content index is outside the current library; refusing to send.")
    item = items[content_index]
    message = format_message(item)
    await asyncio.to_thread(send_telegram_message, settings, message)
    LOGGER.info(
        "Published %s post for %s using source %s.",
        category,
        post_date.isoformat(),
        item.source,
    )


async def schedule_loop(settings: Settings, schedule: Schedule) -> None:
    while True:
        now = datetime.now(settings.timezone)
        next_post = next_occurrence(now, schedule.at)
        delay = max((next_post - now).total_seconds(), 0)
        LOGGER.info(
            "Next %s post scheduled for %s (%s).",
            schedule.category,
            next_post.isoformat(timespec="minutes"),
            settings.timezone_name,
        )
        await asyncio.sleep(delay)
        day_index = datetime.now(settings.timezone).date().toordinal()
        try:
            await post_for_schedule(settings, schedule, day_index)
        except Exception as exc:
            LOGGER.error("Could not publish %s post: %s", schedule.category, exc)


def print_preview(categories: list[str] | None = None) -> None:
    library = load_content(CONTENT_PATH)
    selected = categories or list(library)
    for category in selected:
        item = choose_content(library, category, date.today().toordinal())
        print(format_message(item))
        print()


async def run_bot() -> None:
    settings = load_settings()
    library = load_content(CONTENT_PATH)
    unknown = sorted({schedule.category for schedule in settings.schedules} - library.keys())
    if unknown:
        raise ValueError(f"Scheduled categories have no content: {', '.join(unknown)}.")

    LOGGER.info(
        "Bot scheduler started in %s with %d enabled daily posts.",
        settings.timezone_name,
        len(settings.schedules),
    )
    LOGGER.info("No message is sent at startup; the first post waits for its scheduled time.")
    await asyncio.gather(*(schedule_loop(settings, schedule) for schedule in settings.schedules))


def main() -> None:
    parser = argparse.ArgumentParser(description="Scheduled Quran and adhkar Telegram posts.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--preview",
        nargs="*",
        metavar="CATEGORY",
        help="print today's sample posts without requiring credentials or sending messages",
    )
    mode.add_argument(
        "--check-connection",
        action="store_true",
        help="verify Telegram bot and channel access without sending a message",
    )
    mode.add_argument(
        "--claim-once",
        metavar="CATEGORY",
        help="claim a category for today's Algeria date without contacting Telegram",
    )
    mode.add_argument(
        "--send-claimed",
        metavar="CATEGORY",
        help="send a previously claimed category once, then exit",
    )
    parser.add_argument(
        "--state-file",
        type=Path,
        help="persistent post ledger path required by claim and send modes",
    )
    parser.add_argument(
        "--post-date",
        help="Algeria-local date (YYYY-MM-DD) associated with a claimed post",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    if args.preview is not None:
        try:
            print_preview(args.preview or None)
        except ValueError as exc:
            parser.error(str(exc))
        return

    if args.check_connection:
        try:
            settings = load_settings()
            verify_telegram_connection(settings)
        except (ValueError, RuntimeError) as exc:
            parser.exit(1, f"Connection check failed: {exc}\n")
        print("Telegram connection and channel posting permission verified. No message was sent.")
        return

    if args.claim_once is not None:
        if args.state_file is None:
            parser.error("--claim-once requires --state-file.")
        try:
            library = load_content(CONTENT_PATH)
            if args.claim_once not in library:
                raise ValueError(f"No content is configured for category: {args.claim_once}.")
            should_send, post_date = claim_post(
                args.state_file,
                args.claim_once,
                content_count=len(library[args.claim_once]),
                timezone_name=os.environ.get("TIMEZONE", "Africa/Algiers"),
            )
        except ValueError as exc:
            parser.exit(1, f"Could not claim post: {exc}\n")
        print(f"should_send={'true' if should_send else 'false'}")
        print(f"post_date={post_date.isoformat()}")
        if should_send:
            print(f"content_index={get_claimed_content_index(args.state_file, args.claim_once, post_date)}")
        return

    if args.send_claimed is not None:
        if args.state_file is None or args.post_date is None:
            parser.error("--send-claimed requires --state-file and --post-date.")
        try:
            post_date = date.fromisoformat(args.post_date)
            if not has_claim(args.state_file, args.send_claimed, post_date):
                raise ValueError("No matching post claim exists; refusing to send.")
            settings = load_settings()
            content_index = get_claimed_content_index(args.state_file, args.send_claimed, post_date)
            asyncio.run(post_category_once(settings, args.send_claimed, post_date, content_index))
        except (ValueError, RuntimeError) as exc:
            parser.exit(1, f"Could not publish claimed post: {exc}\n")
        return

    try:
        asyncio.run(run_bot())
    except KeyboardInterrupt:
        LOGGER.info("Bot scheduler stopped.")
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
