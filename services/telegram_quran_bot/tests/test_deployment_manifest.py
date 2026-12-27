import tomllib
import unittest
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parents[3]

class DeploymentManifestTests(unittest.TestCase):
    def test_reserved_vm_uses_the_12_post_text_schedule(self):
        artifact=tomllib.loads((WORKSPACE_ROOT/"artifacts"/"quran-bot-runner"/".replit-artifact"/"artifact.toml").read_text(encoding="utf-8"))
        production=next(s for s in artifact["services"] if s["name"]=="web")["production"]
        self.assertEqual(production["run"]["args"],["python","-m","services.telegram_quran_bot.bot"])
        expected={"TIMEZONE":"Africa/Algiers","PYTHONUNBUFFERED":"1"}
        expected.update({f"POST_TIME_{hour}":f"{int(hour[:2]):02d}:00" for hour in ("0700","0800","0900","1000","1100","1200","1300","1400","1500","1600","1700","1800")})
        self.assertEqual(production["run"]["env"],expected)
        self.assertNotIn("TELEGRAM_BOT_TOKEN",production["run"]["env"])
        self.assertNotIn("TELEGRAM_CHANNEL_ID",production["run"]["env"])

if __name__=="__main__": unittest.main()
