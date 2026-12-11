
from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request


AUTH_URL = "https://oauth2.quran.foundation/oauth2/token"
API_URL = "https://apis.quran.foundation/content/api/v4"

_client_id = os.environ["QURAN_PROD_CLIENT_ID"]
_client_secret = os.environ["QURAN_PROD_CLIENT_SECRET"]

_access_token = None
_token_expires_at = 0


def get_access_token() -> str:
    global _access_token, _token_expires_at

    if _access_token and time.time() < _token_expires_at - 30:
        return _access_token

    credentials = f"{_client_id}:{_client_secret}".encode()
    basic_auth = base64.b64encode(credentials).decode()

    body = urllib.parse.urlencode({
        "grant_type": "client_credentials",
        "scope": "content.quran.read",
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

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(
            f"Quran Foundation authentication failed: HTTP {exc.code}"
        ) from exc

    _access_token = data["access_token"]
    _token_expires_at = time.time() + int(data["expires_in"])

    return _access_token


def get_chapters() -> dict:
    token = get_access_token()

    request = urllib.request.Request(
        f"{API_URL}/chapters",
        headers={
            "x-auth-token": token,
            "x-client-id": _client_id,
            "Accept": "application/json",
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(
            f"Quran Foundation API failed: HTTP {exc.code}"
        ) from exc


if __name__ == "__main__":
    chapters = get_chapters()
    print("Quran Foundation connection successful.")
    print("Number of chapters:", len(chapters.get("chapters", [])))
    for chapter in chapters.get("chapters", [])[:3]:
        print(chapter.get("id"), chapter.get("name_arabic"))
