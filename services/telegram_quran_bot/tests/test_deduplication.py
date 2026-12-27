import asyncio, json, tempfile, unittest
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo
from services.telegram_quran_bot.bot import publish_category
from services.telegram_quran_bot.config import load_settings
from services.telegram_quran_bot.deduplication import claim_post, get_claimed_content_index, has_claim

class DeduplicationTests(unittest.TestCase):
    def test_claim_unique_per_slot_and_local_date(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"ledger.json"; now=datetime(2026,12,3,6,0,tzinfo=ZoneInfo("UTC"))
            first,day=claim_post(p,"post_0700",now=now)
            duplicate,_=claim_post(p,"post_0700",now=now)
            other,_=claim_post(p,"post_0900",now=now)
            self.assertTrue(first); self.assertFalse(duplicate); self.assertTrue(other)
            self.assertEqual(day,date(2026,12,3)); self.assertTrue(has_claim(p,"post_0700",day))
            self.assertEqual(len(json.loads(p.read_text())["claims"]),2)
    def test_same_slot_can_be_claimed_next_day(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"ledger.json"
            a=datetime(2026,12,3,6,0,tzinfo=ZoneInfo("UTC")); b=datetime(2026,12,4,6,0,tzinfo=ZoneInfo("UTC"))
            self.assertTrue(claim_post(p,"post_0800",now=a)[0]); self.assertTrue(claim_post(p,"post_0800",now=b)[0])
    def test_content_selection_is_saved(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"ledger.json"; now=datetime(2026,12,3,6,0,tzinfo=ZoneInfo("UTC"))
            claim_post(p,"post_0900",content_count=15,now=now)
            first=get_claimed_content_index(p,"post_0900",date(2026,12,3))
            self.assertEqual(first,get_claimed_content_index(p,"post_0900",date(2026,12,3)))
    def test_invalid_ledger_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"ledger.json"; p.write_text("{broken")
            with self.assertRaisesRegex(ValueError,"refusing to send"):
                claim_post(p,"post_0800",now=datetime(2026,12,3,6,0,tzinfo=ZoneInfo("UTC")))
    def test_single_text_post_uses_mock_sender(self):
        settings=load_settings({"TELEGRAM_BOT_TOKEN":"test-token","TELEGRAM_CHANNEL_ID":"@test-channel"})
        with patch("services.telegram_quran_bot.bot.send_telegram_message") as send:
            asyncio.run(publish_category(settings,"post_0900",0))
        send.assert_called_once()
        self.assertIn("سورة الحديد، الآية 4",send.call_args.args[1])

if __name__=="__main__": unittest.main()
