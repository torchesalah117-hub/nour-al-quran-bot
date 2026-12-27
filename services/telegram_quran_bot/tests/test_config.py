import unittest
from services.telegram_quran_bot.config import load_settings, parse_schedule_time

class ConfigTests(unittest.TestCase):
    def test_default_schedule_and_timezone(self):
        settings=load_settings({"TELEGRAM_BOT_TOKEN":"example-token","TELEGRAM_CHANNEL_ID":"@example_channel"})
        self.assertEqual(settings.timezone_name,"Africa/Algiers")
        self.assertEqual(len(settings.schedules),12)
    def test_blank_time_disables_only_that_slot(self):
        settings=load_settings({"TELEGRAM_BOT_TOKEN":"example-token","TELEGRAM_CHANNEL_ID":"@example_channel","POST_TIME_0800":""})
        self.assertNotIn("post_0800",{s.category for s in settings.schedules})
        self.assertIn("post_0700",{s.category for s in settings.schedules})
    def test_missing_credentials_fail(self):
        with self.assertRaisesRegex(ValueError,"TELEGRAM_BOT_TOKEN"): load_settings({})
    def test_invalid_schedule_time_is_rejected(self):
        with self.assertRaisesRegex(ValueError,"POST_TIME_0900"):
            load_settings({"TELEGRAM_BOT_TOKEN":"example-token","TELEGRAM_CHANNEL_ID":"@example_channel","POST_TIME_0900":"9am"})
    def test_empty_schedule_time_disables_post(self):
        self.assertIsNone(parse_schedule_time(" ","POST_TIME_0800"))

if __name__=="__main__": unittest.main()
