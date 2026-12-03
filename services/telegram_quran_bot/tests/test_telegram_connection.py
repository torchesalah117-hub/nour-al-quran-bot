import unittest
from unittest.mock import call, patch

from services.telegram_quran_bot.bot import verify_telegram_connection
from services.telegram_quran_bot.config import load_settings


class TelegramConnectionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.settings = load_settings(
            {
                "TELEGRAM_BOT_TOKEN": "example-token",
                "TELEGRAM_CHANNEL_ID": "@example_channel",
            }
        )

    @patch("services.telegram_quran_bot.bot.telegram_api_get")
    def test_checks_bot_channel_and_post_permission_without_sending(self, api_get) -> None:
        api_get.side_effect = [
            {"id": 12345, "is_bot": True},
            {"type": "channel"},
            {"status": "administrator", "can_post_messages": True},
        ]

        verify_telegram_connection(self.settings)

        self.assertEqual(
            api_get.call_args_list,
            [
                call(self.settings, "getMe"),
                call(self.settings, "getChat", {"chat_id": "@example_channel"}),
                call(
                    self.settings,
                    "getChatMember",
                    {"chat_id": "@example_channel", "user_id": "12345"},
                ),
            ],
        )
        self.assertNotIn("sendMessage", [entry.args[1] for entry in api_get.call_args_list])

    @patch("services.telegram_quran_bot.bot.telegram_api_get")
    def test_rejects_bot_without_post_permission(self, api_get) -> None:
        api_get.side_effect = [
            {"id": 12345, "is_bot": True},
            {"type": "channel"},
            {"status": "administrator", "can_post_messages": False},
        ]

        with self.assertRaisesRegex(RuntimeError, "lacks channel posting permission"):
            verify_telegram_connection(self.settings)

    @patch("services.telegram_quran_bot.bot.telegram_api_get")
    def test_rejects_non_channel_destination(self, api_get) -> None:
        api_get.side_effect = [
            {"id": 12345, "is_bot": True},
            {"type": "private"},
        ]

        with self.assertRaisesRegex(RuntimeError, "does not point to a Telegram channel"):
            verify_telegram_connection(self.settings)


if __name__ == "__main__":
    unittest.main()
