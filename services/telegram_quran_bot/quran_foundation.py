from __future__ import annotations

import json
import urllib.error
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo


API_URL = "https://api.alquran.cloud/v1"
AUDIO_EDITION = "ar.alafasy"


def api_get(path: str) -> dict | list:
    """Read Quran text and Alafasy audio from the public AlQuran Cloud API."""
    request = urllib.request.Request(
        f"{API_URL}/{path.lstrip('/')}",
        headers={
            "Accept": "application/json",
            "User-Agent": "NoorQuranTelegramBot/1.0",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Quran API returned HTTP {exc.code}.") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"Could not reach the Quran API (network error: {type(exc.reason).__name__})."
        ) from None
    except (TimeoutError, json.JSONDecodeError, UnicodeDecodeError):
        raise RuntimeError("The Quran API returned an unreadable response.") from None

    if not isinstance(payload, dict) or payload.get("code") != 200:
        raise RuntimeError("The Quran API did not return a successful response.")
    data = payload.get("data")
    if not isinstance(data, (dict, list)):
        raise RuntimeError("The Quran API returned an unexpected response.")
    return data


def get_daily_verse() -> dict:
    """Choose one verse per Algeria-local day, with its matching Alafasy audio."""
    chapters = api_get("surah")
    if not isinstance(chapters, list) or not chapters:
        raise RuntimeError("The Quran API did not return the surah list.")
    today = datetime.now(ZoneInfo("Africa/Algiers")).date()
    total_verses = sum(chapter["numberOfAyahs"] for chapter in chapters)
    day_index = today.toordinal() % total_verses

    selected_chapter = None
    verse_number = 0
    global_verse_number = 0
    preceding_verses = 0

    for chapter in chapters:
        count = chapter["numberOfAyahs"]
        if day_index < count:
            selected_chapter = chapter
            verse_number = day_index + 1
            global_verse_number = preceding_verses + verse_number
            break
        day_index -= count
        preceding_verses += count

    if selected_chapter is None:
        raise RuntimeError("Could not select a Quran verse.")

    verse = api_get(f"ayah/{global_verse_number}/{AUDIO_EDITION}")
    audio_url = verse.get("audio", "")
    if not isinstance(audio_url, str) or not audio_url.startswith("https://"):
        raise RuntimeError("The Alafasy audio URL is missing or is not HTTPS.")

    surah = verse.get("surah", {})
    return {
        "surah": surah.get("name", selected_chapter.get("name")),
        "surah_number": surah.get("number", selected_chapter["number"]),
        "verse_number": verse.get("numberInSurah", verse_number),
        "verse_key": f"{selected_chapter['number']}:{verse_number}",
        "arabic": verse.get("text", ""),
        "audio_url": audio_url,
        "reciter": "Mishari Rashid al-Afasy",
    }


if __name__ == "__main__":
    verse = get_daily_verse()
    print("Daily Quran verse:")
    print(verse["surah"])
    print(verse["arabic"])
    print(f"سورة رقم {verse['surah_number']} - الآية {verse['verse_number']}")
