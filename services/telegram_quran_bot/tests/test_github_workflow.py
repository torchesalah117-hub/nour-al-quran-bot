import unittest
from pathlib import Path


WORKSPACE_ROOT = Path(__file__).resolve().parents[3]
WORKFLOW_PATH = WORKSPACE_ROOT / ".github" / "workflows" / "quran-telegram-schedule.yml"


class GitHubWorkflowTests(unittest.TestCase):
    def test_workflow_has_all_algeria_schedule_times_in_utc(self) -> None:
        workflow = WORKFLOW_PATH.read_text(encoding="utf-8")
        expected_crons = (
            "0 6 * * *",
            "0 8 * * *",
            "0 12 * * *",
            "0 17 * * *",
            "0 19 * * *",
        )
        for cron in expected_crons:
            with self.subTest(cron=cron):
                self.assertIn(f'cron: "{cron}"', workflow)
        for category in (
            "morning_adhkar",
            "quran_verse",
            "dua",
            "evening_adhkar",
            "reminder",
        ):
            with self.subTest(category=category):
                self.assertIn(f'category="{category}"', workflow)

    def test_manual_dispatch_only_runs_preview_without_telegram_secrets(self) -> None:
        workflow = WORKFLOW_PATH.read_text(encoding="utf-8")
        preview_job = workflow.split("  preview:", 1)[1].split("  scheduled-post:", 1)[0]
        self.assertIn("if: github.event_name == 'workflow_dispatch'", preview_job)
        self.assertIn("python -m services.telegram_quran_bot.bot --preview", preview_job)
        self.assertNotIn("TELEGRAM_BOT_TOKEN", preview_job)
        self.assertNotIn("TELEGRAM_CHANNEL_ID", preview_job)


if __name__ == "__main__":
    unittest.main()
