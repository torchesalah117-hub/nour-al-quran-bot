from __future__ import annotations

import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path

import arabic_reshaper
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFont


WIDTH = 1080
HEIGHT = 1920
MAX_AUDIO_BYTES = 35 * 1024 * 1024


def _shape_arabic(text: str) -> str:
    return get_display(arabic_reshaper.reshape(text))


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf" if bold else
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    raise RuntimeError("No Arabic-capable font is installed for video rendering.")


def _wrap_arabic(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        shaped = _shape_arabic(candidate)
        if current and draw.textbbox((0, 0), shaped, font=font)[2] > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return [_shape_arabic(line) for line in lines]


def _make_card(verse: dict, output: Path) -> None:
    image = Image.new("RGB", (WIDTH, HEIGHT))
    pixels = image.load()
    for y in range(HEIGHT):
        blend = y / max(HEIGHT - 1, 1)
        top = (8, 35, 39)
        bottom = (12, 18, 34)
        color = tuple(int(top[i] * (1 - blend) + bottom[i] * blend) for i in range(3))
        for x in range(WIDTH):
            pixels[x, y] = color

    draw = ImageDraw.Draw(image)
    gold = (218, 184, 112)
    pale = (247, 241, 220)
    muted = (190, 202, 192)

    draw.rounded_rectangle((54, 90, WIDTH - 54, HEIGHT - 90), radius=42, outline=gold, width=4)
    draw.rounded_rectangle((78, 114, WIDTH - 78, HEIGHT - 114), radius=32, outline=(75, 111, 103), width=2)

    header_font = _font(58, True)
    small_font = _font(38)
    draw.text((WIDTH // 2, 270), _shape_arabic("نور القرآن الكريم"), font=header_font, fill=gold, anchor="mm")
    draw.line((250, 355, WIDTH - 250, 355), fill=gold, width=3)
    draw.text((WIDTH // 2, 450), _shape_arabic("آية اليوم"), font=small_font, fill=muted, anchor="mm")

    verse_text = verse["arabic"]
    font_size = 66
    verse_font = _font(font_size)
    max_width = WIDTH - 210
    lines = _wrap_arabic(draw, verse_text, verse_font, max_width)
    while (len(lines) > 9 or any(draw.textbbox((0, 0), line, font=verse_font)[2] > max_width for line in lines)) and font_size > 42:
        font_size -= 4
        verse_font = _font(font_size)
        lines = _wrap_arabic(draw, verse_text, verse_font, max_width)

    line_height = font_size + 48
    total_height = len(lines) * line_height
    y = (HEIGHT - total_height) // 2
    for line in lines:
        draw.text((WIDTH // 2, y), line, font=verse_font, fill=pale, anchor="mm")
        y += line_height

    reference_font = _font(42, True)
    draw.line((250, HEIGHT - 440, WIDTH - 250, HEIGHT - 440), fill=gold, width=2)
    reference = f"{verse['surah']}  |  {verse['surah_number']}:{verse['verse_number']}"
    draw.text((WIDTH // 2, HEIGHT - 350), _shape_arabic(reference), font=reference_font, fill=gold, anchor="mm")
    draw.text((WIDTH // 2, HEIGHT - 255), _shape_arabic("تلاوة مشاري العفاسي"), font=small_font, fill=muted, anchor="mm")
    draw.text((WIDTH // 2, HEIGHT - 175), "AlQuran Cloud · ar.alafasy", font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 25), fill=muted, anchor="mm")
    image.save(output, format="PNG", optimize=True)


def create_daily_video(verse: dict) -> Path:
    if not verse.get("audio_url", "").startswith("https://"):
        raise RuntimeError("The verse audio URL is missing or is not HTTPS.")
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg is not installed; cannot render the daily recitation video.")

    workdir = Path(tempfile.mkdtemp(prefix="noor-quran-video-"))
    audio_path = workdir / "recitation.mp3"
    image_path = workdir / "verse-card.png"
    video_path = workdir / "daily-verse.mp4"

    request = urllib.request.Request(
        verse["audio_url"],
        headers={"User-Agent": "NoorQuranTelegramBot/1.0", "Accept": "audio/mpeg"},
    )
    with urllib.request.urlopen(request, timeout=60) as response, audio_path.open("wb") as audio_file:
        total = 0
        while True:
            chunk = response.read(1024 * 256)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_AUDIO_BYTES:
                raise RuntimeError("The recitation audio is larger than the safe video limit.")
            audio_file.write(chunk)

    _make_card(verse, image_path)
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-loop", "1", "-framerate", "25", "-i", str(image_path),
        "-i", str(audio_path),
        "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage",
        "-c:a", "aac", "-b:a", "128k", "-pix_fmt", "yuv420p",
        "-shortest", "-movflags", "+faststart", str(video_path),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=300)
    if result.returncode != 0 or not video_path.exists():
        raise RuntimeError("Could not render the recitation video with ffmpeg.")
    return video_path
