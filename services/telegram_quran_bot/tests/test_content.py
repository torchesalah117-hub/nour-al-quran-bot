import unittest

from services.telegram_quran_bot.content import (
    CONTENT_PATH,
    choose_content,
    format_message,
    load_content,
)


class ContentTests(unittest.TestCase):
    def test_library_has_all_scheduled_categories_and_sources(self) -> None:
        library = load_content(CONTENT_PATH)
        expected = {
            "quran_verse",
            "morning_adhkar",
            "evening_adhkar",
            "dua",
            "reminder",
        }
        self.assertTrue(expected.issubset(library))
        for category in expected:
            self.assertTrue(library[category])
            for item in library[category]:
                self.assertTrue(item.source)
                self.assertTrue(item.source_url.startswith("https://"))

    def test_content_selection_rotates_by_day(self) -> None:
        library = load_content(CONTENT_PATH)
        items = library["quran_verse"]
        self.assertEqual(choose_content(library, "quran_verse", 0), items[0])
        self.assertEqual(choose_content(library, "quran_verse", 1), items[1])
        self.assertEqual(choose_content(library, "quran_verse", len(items)), items[0])

    def test_formatted_post_includes_reference_and_source_link(self) -> None:
        library = load_content(CONTENT_PATH)
        message = format_message(library["quran_verse"][0])
        self.assertIn("Qur'an 13:28", message)
        self.assertIn("https://quran.com/13/28", message)

    def test_unknown_category_fails_explicitly(self) -> None:
        with self.assertRaisesRegex(ValueError, "No content is configured"):
            choose_content(load_content(CONTENT_PATH), "not_a_category", 0)


if __name__ == "__main__":
    unittest.main()
