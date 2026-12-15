import asyncio
import json
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

from services.telegram_quran_bot.bot import post_category_once
from services.telegram_quran_bot.config import load_settings
from services.telegram_quran_bot.deduplication import claim_post, get_claimed_content_index, has_claim


class DeduplicationTests(unittest.TestCase):
    def test_claim_is_unique_per_category_and_algeria_local_date(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            state_file = Path(temp_dir) / "ledger.json"
            now = datetime(2026, 12, 3, 6, 0, tzinfo=ZoneInfo("UTC"))

            first_claim, first_date = claim_post(state_file, "morning_adhkar", now=now)
            duplicate_claim, duplicate_date = claim_post(
                state_file,
                "morning_adhkar",
                now=now,
            )
            other_category_claim, _ = claim_post(state_file, "quran_verse", now=now)

            self.assertTrue(first_claim)
            self.assertEqual(first_date, date(2026, 12, 3))
            self.assertFalse(duplicate_claim)
            self.assertEqual(duplicate_date, first_date)
            self.assertTrue(other_category_claim)
            self.assertTrue(has_claim(state_file, "morning_adhkar", first_date))
            self.assertEqual(len(json.loads(state_file.read_text())["claims"]), 2)

    def test_same_category_can_be_claimed_on_the_next_local_date(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            state_file = Path(temp_dir) / "ledger.json"
            first_day = datetime(2026, 12, 3, 6, 0, tzinfo=ZoneInfo("UTC"))
            next_day = datetime(2026, 12, 4, 6, 0, tzinfo=ZoneInfo("UTC"))

            self.assertTrue(claim_post(state_file, "dua", now=first_day)[0])
            self.assertTrue(claim_post(state_file, "dua", now=next_day)[0])

    def test_content_selection_is_persisted_and_not_reused_within_30_days(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            state_file = Path(temp_dir) / "ledger.json"
            selections = []
            for offset in range(30):
                now = datetime(2026, 12, 1 + offset, 6, 0, tzinfo=ZoneInfo("UTC"))
                claimed, post_date = claim_post(
                    state_file, "reminder", content_count=30, now=now
                )
                self.assertTrue(claimed)
                selections.append(get_claimed_content_index(state_file, "reminder", post_date))
            self.assertEqual(len(set(selections)), 30)

    def test_duplicate_claim_keeps_original_selection(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            state_file = Path(temp_dir) / "ledger.json"
            now = datetime(2026, 12, 3, 6, 0, tzinfo=ZoneInfo("UTC"))
            claim_post(state_file, "dua", content_count=5, now=now)
            first = get_claimed_content_index(state_file, "dua", date(2026, 12, 3))
            claimed, _ = claim_post(state_file, "dua", content_count=5, now=now)
            self.assertFalse(claimed)
            self.assertEqual(get_claimed_content_index(state_file, "dua", date(2026, 12, 3)), first)

    def test_invalid_ledger_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            state_file = Path(temp_dir) / "ledger.json"
            state_file.write_text("{broken", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "refusing to send"):
                claim_post(
                    state_file,
                    "dua",
                    now=datetime(2026, 12, 3, 6, 0, tzinfo=ZoneInfo("UTC")),
                )

    def test_claim_rejects_unknown_category(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(ValueError, "Unknown scheduled category"):
                claim_post(
                    Path(temp_dir) / "ledger.json",
                    "not_a_category",
                    now=datetime(2026, 12, 3, 6, 0, tzinfo=ZoneInfo("UTC")),
                )

    def test_single_post_uses_a_mock_sender(self) -> None:
        settings = load_settings(
            {
                "TELEGRAM_BOT_TOKEN": "test-token",
                "TELEGRAM_CHANNEL_ID": "@test-channel",
            }
        )
        with patch("services.telegram_quran_bot.bot.send_telegram_message") as send:
            asyncio.run(post_category_once(settings, "quran_verse", date(2026, 12, 3)))

        send.assert_called_once()
        message = send.call_args.args[1]
        self.assertIn("Source:", message)


if __name__ == "__main__":
    unittest.main()
