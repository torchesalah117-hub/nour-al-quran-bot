import unittest
from datetime import datetime, time
from zoneinfo import ZoneInfo

from services.telegram_quran_bot.bot import next_occurrence


class SchedulerTests(unittest.TestCase):
    def test_next_occurrence_is_today_when_time_is_ahead(self) -> None:
        zone = ZoneInfo("Africa/Algiers")
        now = datetime(2026, 12, 3, 6, 30, tzinfo=zone)
        result = next_occurrence(now, time(7, 0))
        self.assertEqual(result, datetime(2026, 12, 3, 7, 0, tzinfo=zone))

    def test_next_occurrence_moves_to_tomorrow_after_time_passes(self) -> None:
        zone = ZoneInfo("Africa/Algiers")
        now = datetime(2026, 12, 3, 7, 0, tzinfo=zone)
        result = next_occurrence(now, time(7, 0))
        self.assertEqual(result, datetime(2026, 12, 4, 7, 0, tzinfo=zone))

    def test_naive_datetime_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            next_occurrence(datetime(2026, 12, 3, 6, 30), time(7, 0))


if __name__ == "__main__":
    unittest.main()
