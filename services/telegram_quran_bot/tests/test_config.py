import unittest

from services.telegram_quran_bot.config import load_settings, parse_schedule_time


class ConfigTests(unittest.TestCase):
    def test_default_schedule_and_timezone(self) -> None:
        settings = load_settings(
            {
                "TELEGRAM_BOT_TOKEN": "example-token",
                "TELEGRAM_CHANNEL_ID": "@example_channel",
            }
        )
        self.assertEqual(settings.timezone_name, "Africa/Algiers")
        self.assertEqual(len(settings.schedules), 5)

    def test_blank_time_disables_a_category(self) -> None:
        settings = load_settings(
            {
                "TELEGRAM_BOT_TOKEN": "example-token",
                "TELEGRAM_CHANNEL_ID": "-1001234567890",
                "POST_TIME_DUA": "",
            }
        )
        self.assertNotIn("dua", {schedule.category for schedule in settings.schedules})

    def test_missing_credentials_fail_without_exposing_values(self) -> None:
        with self.assertRaisesRegex(ValueError, "TELEGRAM_BOT_TOKEN"):
            load_settings({})

    def test_invalid_schedule_time_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "POST_TIME_QURAN_VERSE"):
            load_settings(
                {
                    "TELEGRAM_BOT_TOKEN": "example-token",
                    "TELEGRAM_CHANNEL_ID": "@example_channel",
                    "POST_TIME_QURAN_VERSE": "9am",
                }
            )

    def test_empty_schedule_time_disables_that_post(self) -> None:
        self.assertIsNone(parse_schedule_time(" ", "POST_TIME_DUA"))


if __name__ == "__main__":
    unittest.main()
