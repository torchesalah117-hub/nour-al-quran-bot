
from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo


AUTH_URL = "https://oauth2.quran.foundation/oauth2/token"
API_URL = "https://apis.quran.foundation/content/api/v4"

CLIENT_ID = os.environ["QURAN_PROD_CLIENT_ID"]
CLIENT_SECRET = os.environ["QURAN_PROD_CLIENT_SECRET"]

_access_token = None
_token_expires_at = 0


def get_access_token() -> str:
    global _access_token, _token_expires_at

    if _access_token and time.time() < _token_expires_at - 30:
        return _access_token

    credentials = f"{CLIENT_ID}:{CLIENT_SECRET}".encode()
    basic_auth = base64.b64encode(credentials).decode()

    body = urllib.parse.urlencode({
        "grant_type": "client_credentials",
        "scope": "content.quran.read content.audio.read",
    }).encode()

    request = urllib.request.Request(
        AUTH_URL,
        data=body,
        headers={
            "Authorization": f"Basic {basic_auth}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))

    _access_token = data["access_token"]
    _token_expires_at = time.time() + int(data["expires_in"])

    return _access_token


def api_get(path: str) -> dict:
    token = get_access_token()

    request = urllib.request.Request(
        f"{API_URL}/{path}",
        headers={
            "x-auth-token": token,
            "x-client-id": CLIENT_ID,
            "Accept": "application/json",
        },
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def get_chapters() -> dict:
    return api_get("chapters")


def get_daily_verse() -> dict:
    chapters = get_chapters()["chapters"]

    today = datetime.now(
        ZoneInfo("Africa/Algiers")
    ).date()

    day_index = today.toordinal() % sum(
        chapter["verses_count"] for chapter in chapters
    )

    selected_chapter = None

    for chapter in chapters:
        count = chapter["verses_count"]

        if day_index < count:
            selected_chapter = chapter
            verse_number = day_index + 1
            break

        day_index -= count

    if selected_chapter is None:
        raise RuntimeError("Could not select a Quran verse.")

    chapter_id = selected_chapter["id"]
    verse_key = f"{chapter_id}:{verse_number}"

    result = api_get(
        f"verses/by_key/{verse_key}"
        "?fields=text_uthmani,verse_key,verse_number,chapter_id"
    )

    verse = result["verse"]

    audio_result = api_get(
        f"quran/recitations/7?verse_key={urllib.parse.quote(verse_key, safe=':')}"
    )
    audio_files = audio_result.get("audio_files", [])
    if not audio_files:
        raise RuntimeError(f"No Alafasy audio is available for verse {verse_key}.")
    audio_path = audio_files[0].get("url", "")
    audio_url = (
        audio_path
        if audio_path.startswith("https://")
        else urllib.parse.urljoin("https://verses.quran.foundation/", audio_path)
    )

    return {
        "surah": selected_chapter["name_arabic"],
        "surah_number": chapter_id,
        "verse_number": verse["verse_number"],
        "verse_key": verse["verse_key"],
        "arabic": verse["text_uthmani"],
        "audio_url": audio_url,
        "reciter": "Mishari Rashid al-Afasy",
    }


if __name__ == "__main__":
    verse = get_daily_verse()

    print("Daily Quran verse:")
    print(verse["surah"])
    print(verse["arabic"])
    print(
        f"سورة رقم {verse['surah_number']} "
        f"- الآية {verse['verse_number']}"
    )
