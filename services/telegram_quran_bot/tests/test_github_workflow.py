import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / ".github" / "workflows" / "quran-telegram-schedule.yml"


class GitHubWorkflowTests(unittest.TestCase):
    def test_workflow_has_all_12_algeria_times_in_utc(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        for hour in range(6, 18):
            cron = f"0 {hour} * * *"
            with self.subTest(cron=cron):
                self.assertIn(f'cron: "{cron}"', workflow)
        for hour in range(7, 19):
            slot = f"post_{hour:02d}00"
            with self.subTest(slot=slot):
                self.assertIn(f'category="{slot}"', workflow)

    def test_push_and_manual_runs_only_validate_and_preview(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        preview = workflow.split("  preview:", 1)[1].split("  temporary-telegram-test:", 1)[0]
        self.assertIn("if: github.event_name != 'schedule'", preview)
        self.assertIn("python -m unittest discover -s services/telegram_quran_bot/tests -v", preview)
        self.assertIn("python -m services.telegram_quran_bot.bot --preview", preview)
        self.assertNotIn("TELEGRAM_BOT_TOKEN", preview)
        self.assertNotIn("TELEGRAM_CHANNEL_ID", preview)


if __name__ == "__main__":
    unittest.main()
