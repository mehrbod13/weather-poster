import pathlib
import sys
import tempfile
import unittest

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient

from src.config_manager import (
    AppConfig,
    build_schedule_snippets,
    format_caption,
    load_config,
)
from src.telegram import chats_from_updates
from web.app import app, mask_token


class TestConfigAndWeb(unittest.TestCase):
    def test_quality_preset_sync_and_custom_width(self):
        cfg = AppConfig.model_validate({"output": {"quality": "medium", "width": 4800}})
        self.assertEqual(cfg.output.width, 2400)

        cfg_custom = AppConfig.model_validate({"output": {"quality": "custom", "width": 2000}})
        self.assertEqual(cfg_custom.output.width, 2000)

    def test_legacy_v1_config_migration(self):
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "config.json"
            p.write_text(
                '{"city":{"name_fa":"رشت","name_en":"Rasht","region_fa":"گیلان","latitude":37.28,"longitude":49.58,"timezone":"Asia/Tehran"},'
                '"caption_template":"هوای {city}","schedule":"daily 07:30 Asia/Tehran"}',
                encoding="utf-8",
            )
            cfg = load_config(p)
            self.assertEqual(cfg.city.slug, "rasht")
            self.assertEqual(cfg.telegram.caption_template, "هوای {city}")
            self.assertEqual(cfg.schedule.time, "07:30")

    def test_safe_caption_formatting(self):
        cfg = AppConfig()
        render_res = {
            "city": "مشهد",
            "region": "خراسان رضوی",
            "date": "2026-12-28",
            "calendar": {"weekday": "دوشنبه", "day": "۷", "month": "دی", "year": "۱۴۰۵"},
            "weather": {"temp_min": 2, "temp_max": 11, "condition": "آفتابی"},
        }
        caption = format_caption("🌦 {city} | {temp_min}°..{temp_max}° | {unknown_var}", render_res, cfg)
        self.assertEqual(caption, "🌦 مشهد | 2°..11° | {unknown_var}")

    def test_schedule_snippets_generation(self):
        cfg = AppConfig.model_validate({"schedule": {"time": "07:15", "timezone": "Asia/Tehran"}})
        snippets = build_schedule_snippets(cfg, pathlib.Path("/srv/weather"))
        self.assertIn("15 7 * * *", snippets["cron"])
        self.assertIn("OnCalendar=*-*-* 07:15:00", snippets["systemd_timer"])

    def test_mask_token(self):
        masked = mask_token("123456789:AAHxyz1234567890abcdefghijklmnopQRS9")
        self.assertTrue(masked.startswith("123456789:**************"))
        self.assertTrue(masked.endswith("QRS9"))
        self.assertNotIn("AAHxyz", masked)
        self.assertEqual(mask_token(""), "")

    def test_chats_from_updates_includes_private_and_sorts_recent_first(self):
        updates = {
            "ok": True,
            "result": [
                {
                    "update_id": 10,
                    "message": {
                        "chat": {"id": -100999, "type": "supergroup", "title": "Weather Group"},
                        "from": {"id": 111, "is_bot": False, "first_name": "Ali"},
                    },
                },
                {
                    "update_id": 25,
                    "message": {
                        "chat": {"id": 555123, "type": "private", "first_name": "Sara", "last_name": "K", "username": "sarak"},
                        "from": {"id": 555123, "is_bot": False, "first_name": "Sara", "last_name": "K", "username": "sarak"},
                    },
                },
                {
                    "update_id": 30,
                    "callback_query": {
                        "from": {"id": 777888, "is_bot": False, "first_name": "Reza", "username": "reza_dev"},
                    },
                },
            ],
        }
        chats = chats_from_updates(updates)
        self.assertEqual([c["id"] for c in chats], [777888, 555123, -100999])
        self.assertEqual(chats[1]["type"], "private")
        self.assertEqual(chats[1]["type_fa"], "چت شخصی")
        self.assertEqual(chats[1]["title"], "Sara K")

    def test_fastapi_endpoints(self):
        client = TestClient(app)
        res = client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn("پوستر هواشناسی", res.text)
        self.assertNotIn("Lazy Load", res.text)
        self.assertIn("npmModal", res.text)
        self.assertNotIn("popularCities", res.text)
        # Ensure zero emojis in UI template
        for emoji in ("🌦", "📍", "🎨", "✈️", "⏰", "⚠️", "✅", "🚀"):
            self.assertNotIn(emoji, res.text)

        cfg_res = client.get("/api/config")
        self.assertEqual(cfg_res.status_code, 200)
        body = cfg_res.json()
        self.assertIn("quality_presets", body)
        self.assertIn("token_masked", body)
        self.assertIn("schedule_snippets", body)

        city_res = client.get("/api/cities?q=a&offset=0&limit=8")
        self.assertEqual(city_res.status_code, 200)
        self.assertEqual(city_res.json()["results"], [])
        self.assertFalse(city_res.json()["has_more"])

        bad = client.get("/api/output/..%2Fconfig.example.json")
        self.assertIn(bad.status_code, (400, 404))


if __name__ == "__main__":
    unittest.main()
