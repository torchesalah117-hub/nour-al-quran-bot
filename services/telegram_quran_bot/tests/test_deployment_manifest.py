import tomllib
import unittest
from pathlib import Path


WORKSPACE_ROOT = Path(__file__).resolve().parents[3]


class DeploymentManifestTests(unittest.TestCase):
    def test_reserved_vm_runs_the_existing_python_bot_at_requested_times(self) -> None:
        repl_config = tomllib.loads((WORKSPACE_ROOT / ".replit").read_text(encoding="utf-8"))
        artifact = tomllib.loads(
            (
                WORKSPACE_ROOT
                / "artifacts"
                / "quran-bot-runner"
                / ".replit-artifact"
                / "artifact.toml"
            ).read_text(encoding="utf-8")
        )
        production = next(service for service in artifact["services"] if service["name"] == "web")[
            "production"
        ]

        self.assertEqual(repl_config["deployment"]["deploymentTarget"], "vm")
        self.assertEqual(
            production["run"]["args"],
            ["python", "-m", "services.telegram_quran_bot.bot"],
        )
        self.assertEqual(
            production["run"]["env"],
            {
                "TIMEZONE": "Africa/Algiers",
                "POST_TIME_MORNING_ADHKAR": "07:00",
                "POST_TIME_QURAN_VERSE": "09:00",
                "POST_TIME_DUA": "13:00",
                "POST_TIME_EVENING_ADHKAR": "18:00",
                "POST_TIME_REMINDER": "20:00",
                "PYTHONUNBUFFERED": "1",
            },
        )
        self.assertNotIn("TELEGRAM_BOT_TOKEN", production["run"]["env"])
        self.assertNotIn("TELEGRAM_CHANNEL_ID", production["run"]["env"])


if __name__ == "__main__":
    unittest.main()
