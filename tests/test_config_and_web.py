import os
import pathlib
import stat
import sys
import tempfile
import unittest
from unittest import mock

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from pydantic import ValidationError

from src.config_manager import (
    AppConfig,
    CityConfig,
    OutputConfig,
    ScheduleConfig,
    build_schedule_snippets,
    format_caption,
    load_config,
    load_env_into_os,
    read_env,
    save_env,
)
from src.telegram import call as tg_call
from src.telegram import chats_from_updates
from web.app import app
from web.services import ServiceError
from web.services import poster_service
from web.services.config_service import mask_token

try:
    from fastapi.testclient import TestClient

    HAS_TESTCLIENT = True
except (ImportError, RuntimeError):
    TestClient = None
    HAS_TESTCLIENT = False


class TestConfigAndWeb(unittest.TestCase):
    def test_quality_preset_sync_and_custom_width(self):
        cfg = AppConfig.model_validate({"output": {"quality": "medium", "width": 4800}})
        self.assertEqual(cfg.output.width, 2400)

        cfg_custom = AppConfig.model_validate({"output": {"quality": "custom", "width": 2000}})
        self.assertEqual(cfg_custom.output.width, 2000)

    def test_filename_template_rejects_traversal_and_non_png(self):
        valid = OutputConfig(filename_template="weather-{slug}-{date}.png")
        self.assertEqual(valid.filename_template, "weather-{slug}-{date}.png")

        for bad in (
            "../evil.png",
            "sub/file.png",
            "sub\\file.png",
            ".hidden.png",
            "poster.svg",
            "poster.txt",
            "weather-{bad}-{date}.png",
            "a..b.png",
        ):
            with self.subTest(bad=bad):
                with self.assertRaises(ValidationError):
                    OutputConfig(filename_template=bad)

    def test_timezone_validation_blocks_injection(self):
        self.assertEqual(CityConfig(timezone="Asia/Tehran").timezone, "Asia/Tehran")
        self.assertEqual(ScheduleConfig(timezone="UTC").timezone, "UTC")
        for bad_tz in ("Asia/Tehran;id", "Asia/Tehran\nExecStart=/bin/sh", "Not/A_Zone", " "):
            with self.subTest(bad_tz=bad_tz):
                with self.assertRaises(ValidationError):
                    CityConfig(timezone=bad_tz)
                with self.assertRaises(ValidationError):
                    ScheduleConfig(timezone=bad_tz)

    def test_legacy_v1_config_migration_preserves_city_timezone(self):
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "config.json"
            p.write_text(
                '{"city":{"name_fa":"توکیو","name_en":"Tokyo","region_fa":"توکیو","latitude":35.68,"longitude":139.65,"timezone":"Asia/Tokyo"},'
                '"caption_template":"هوای {city}","schedule":"daily 07:30"}',
                encoding="utf-8",
            )
            cfg = load_config(p)
            self.assertEqual(cfg.city.slug, "tokyo")
            self.assertEqual(cfg.telegram.caption_template, "هوای {city}")
            self.assertEqual(cfg.schedule.time, "07:30")
            self.assertEqual(cfg.schedule.timezone, "Asia/Tokyo")

    def test_safe_caption_formatting_blocks_traversal_and_escapes_html(self):
        cfg = AppConfig()
        render_res = {
            "city": "مشهد <script>",
            "region": "خراسان رضوی",
            "date": "2026-12-28",
            "calendar": {"weekday": "دوشنبه", "day": "۷", "month": "دی", "year": "۱۴۰۵"},
            "weather": {"temp_min": 2, "temp_max": 11, "condition": "آفتابی", "humidity_avg": None},
        }
        caption = format_caption(
            "🌦 {city} | {temp_min}°..{temp_max}° | {humidity} | {unknown_var} | {city.__class__} | {day:>999999}",
            render_res,
            cfg,
        )
        self.assertEqual(
            caption,
            "🌦 مشهد <script> | 2°..11° | — | {unknown_var} | {city.__class__} | {day:>999999}",
        )

        html_cfg = AppConfig.model_validate({"telegram": {"parse_mode": "HTML"}})
        escaped = format_caption("<b>{city}</b>", render_res, html_cfg)
        self.assertEqual(escaped, "<b>مشهد &lt;script&gt;</b>")

        long_cap = format_caption("{city}" * 200, render_res, cfg)
        self.assertLessEqual(len(long_cap), 1024)

    def test_schedule_snippets_quote_paths_and_include_tz(self):
        cfg = AppConfig.model_validate({"schedule": {"time": "07:15", "timezone": "Asia/Tehran"}})
        snippets = build_schedule_snippets(cfg, pathlib.Path("/srv/my weather app"))
        self.assertIn("15 7 * * *", snippets["cron"])
        self.assertIn("'/srv/my weather app'", snippets["cron"])
        self.assertIn("TZ=Asia/Tehran", snippets["cron"])
        self.assertIn("OnCalendar=*-*-* 07:15:00 Asia/Tehran", snippets["systemd_timer"])
        self.assertIn('"/srv/my weather app/scripts/run-daily.sh"', snippets["systemd_service"])

    def test_save_env_atomic_0600_and_rejects_newlines(self):
        with tempfile.TemporaryDirectory() as td:
            env_file = pathlib.Path(td) / ".env"
            save_env({"TELEGRAM_BOT_TOKEN": "123456789:AAHxyz1234567890abcdefghijklmnopQRS9"}, env_file)
            mode = stat.S_IMODE(env_file.stat().st_mode)
            self.assertEqual(mode, 0o600)
            self.assertEqual(
                read_env(env_file)["TELEGRAM_BOT_TOKEN"],
                "123456789:AAHxyz1234567890abcdefghijklmnopQRS9",
            )
            with self.assertRaises(ValueError):
                save_env({"TELEGRAM_CHAT_ID": "123\nEVIL=1"}, env_file)
            with self.assertRaises(ValueError):
                save_env({"BAD-KEY": "val"}, env_file)

    def test_load_env_into_os_override(self):
        with tempfile.TemporaryDirectory() as td:
            env_file = pathlib.Path(td) / ".env"
            save_env({"TEST_WP_TOKEN": "new_value"}, env_file)
            with mock.patch.dict(os.environ, {"TEST_WP_TOKEN": "old_value"}, clear=False):
                load_env_into_os(env_file, override=False)
                self.assertEqual(os.environ["TEST_WP_TOKEN"], "old_value")
                load_env_into_os(env_file, override=True)
                self.assertEqual(os.environ["TEST_WP_TOKEN"], "new_value")

    def test_mask_token_edge_cases(self):
        masked = mask_token("123456789:AAHxyz1234567890abcdefghijklmnopQRS9")
        self.assertTrue(masked.startswith("123456789:**************"))
        self.assertTrue(masked.endswith("QRS9"))
        self.assertNotIn("AAHxyz", masked)
        self.assertEqual(mask_token(""), "")
        self.assertEqual(mask_token("short"), "*****")
        self.assertEqual(mask_token("123:abc"), "123:**************")

    def test_telegram_call_validates_method_and_token(self):
        bad_method = tg_call("../getMe", token="123456789:AAHxyz1234567890abcdefghijklmnopQRS9")
        self.assertFalse(bad_method["ok"])
        bad_tok = tg_call("getMe", token="123:bad/token?x=1")
        self.assertFalse(bad_tok["ok"])
        self.assertEqual(bad_tok["error_code"], 400)

    def test_safe_output_file_rejects_non_image_and_symlinks(self):
        with tempfile.TemporaryDirectory() as td:
            out_dir = pathlib.Path(td) / "output"
            out_dir.mkdir()
            (out_dir / "cron.log").write_text("log", encoding="utf-8")
            outside = pathlib.Path(td) / "secret.png"
            outside.write_bytes(b"png")
            link = out_dir / "link.png"
            link.symlink_to(outside)

            with mock.patch.object(poster_service, "OUTPUT_DIR", out_dir):
                for bad in ("cron.log", ".gitkeep", "../secret.png", "a\\b.png", "x\x00y.png", "link.png"):
                    with self.subTest(bad=bad):
                        with self.assertRaises(ServiceError):
                            poster_service.safe_output_file(bad)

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

    def test_template_has_escape_helper_and_no_popular_cities(self):
        tpl = (ROOT_DIR / "web" / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertIn("function escapeHtml(", tpl)
        self.assertIn('rel="noopener noreferrer"', tpl)
        self.assertNotIn("popularCities", tpl)
        self.assertNotIn("POPULAR_CITIES", (ROOT_DIR / "src" / "config_manager.py").read_text(encoding="utf-8"))

    @unittest.skipUnless(HAS_TESTCLIENT, "httpx2 not installed (install requirements-dev.txt)")
    def test_fastapi_endpoints_isolated(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = pathlib.Path(td)
            cfg_path = td_path / "config.json"
            env_path = td_path / ".env"
            out_dir = td_path / "output"
            out_dir.mkdir()
            (out_dir / "sample.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'></svg>", encoding="utf-8")

            with (
                mock.patch("src.config_manager.CONFIG_PATH", cfg_path),
                mock.patch("src.config_manager.ENV_PATH", env_path),
                mock.patch("src.config_manager.OUTPUT_DIR", out_dir),
                mock.patch.object(poster_service, "OUTPUT_DIR", out_dir),
                mock.patch.dict(os.environ, {}, clear=False),
            ):
                client = TestClient(app)

                res = client.get("/")
                self.assertEqual(res.status_code, 200)
                self.assertIn("پوستر هواشناسی", res.text)

                # CSRF Origin check
                csrf = client.post(
                    "/api/telegram/test",
                    json={"bot_token": ""},
                    headers={"Origin": "https://evil.example"},
                )
                self.assertEqual(csrf.status_code, 403)

                # Invalid token rejected on /api/telegram/test
                bad_tok = client.post("/api/telegram/test", json={"bot_token": "123:bad/path"})
                self.assertEqual(bad_tok.status_code, 422)

                # Update config refreshes os.environ immediately
                tok = "123456789:AAHxyz1234567890abcdefghijklmnopQRS9"
                upd = client.post(
                    "/api/config",
                    json={"config": AppConfig().model_dump(), "bot_token": tok, "chat_id": "-100123456"},
                )
                self.assertEqual(upd.status_code, 200)
                self.assertEqual(os.environ.get("TELEGRAM_BOT_TOKEN"), tok)
                self.assertEqual(os.environ.get("TELEGRAM_CHAT_ID"), "-100123456")

                # SVG served with sandbox CSP + nosniff + attachment
                svg_res = client.get("/api/output/sample.svg")
                self.assertEqual(svg_res.status_code, 200)
                self.assertEqual(svg_res.headers.get("content-security-policy"), "sandbox")
                self.assertEqual(svg_res.headers.get("x-content-type-options"), "nosniff")
                self.assertIn("attachment", svg_res.headers.get("content-disposition", ""))

                # Traversal blocked
                bad = client.get("/api/output/..%2Fconfig.example.json")
                self.assertIn(bad.status_code, (400, 404))


if __name__ == "__main__":
    unittest.main()
