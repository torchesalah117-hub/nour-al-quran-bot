import unittest
from services.telegram_quran_bot.content import CONTENT_PATH, choose_content, format_message, load_content
from services.telegram_quran_bot.config import SCHEDULE_DEFAULTS, load_settings

class ContentTests(unittest.TestCase):
    def test_all_slots_have_15_items(self):
        library = load_content(CONTENT_PATH)
        self.assertEqual(len(library), 12)
        self.assertTrue(all(len(items) == 15 for items in library.values()))
    def test_slot_groups(self):
        library = load_content(CONTENT_PATH)
        self.assertEqual(library["post_0700"][0].title, "🌅 أذكار الصباح")
        self.assertEqual(library["post_0900"][0].title, "📖 آية قرآنية")
        self.assertEqual(library["post_1800"][0].title, "🌙 أذكار المساء")
    def test_rotation(self):
        library = load_content(CONTENT_PATH)
        self.assertEqual(choose_content(library,"post_0900",0),choose_content(library,"post_0900",15))

    def test_repeated_groups_use_different_items_in_the_same_day(self):
        library = load_content(CONTENT_PATH)
        day = 739612
        self.assertNotEqual(
            choose_content(library, "post_0900", day),
            choose_content(library, "post_1100", day),
        )
        self.assertNotEqual(
            choose_content(library, "post_0900", day),
            choose_content(library, "post_1400", day),
        )
        self.assertNotEqual(
            choose_content(library, "post_1400", day),
            choose_content(library, "post_1700", day),
        )
        self.assertNotEqual(
            choose_content(library, "post_0800", day),
            choose_content(library, "post_1300", day),
        )
        self.assertNotEqual(
            choose_content(library, "post_1000", day),
            choose_content(library, "post_1600", day),
        )

    def test_verse_reference(self):
        message = format_message(load_content(CONTENT_PATH)["post_0900"][0])
        self.assertIn("سورة الحديد، الآية 4",message)
    def test_twelve_algeria_schedule_times(self):
        self.assertEqual(len(SCHEDULE_DEFAULTS),12)
        settings=load_settings({"TELEGRAM_BOT_TOKEN":"123:abc","TELEGRAM_CHANNEL_ID":"@channel","TIMEZONE":"Africa/Algiers"})
        self.assertEqual(len(settings.schedules),12)
        self.assertEqual(settings.schedules[0].at.isoformat(timespec="minutes"),"07:00")

if __name__ == "__main__":
    unittest.main()
