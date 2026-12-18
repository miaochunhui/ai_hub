import tempfile
import unittest
from pathlib import Path

from app.config import CONFIG_PATH, load_settings

ROOT = Path(__file__).resolve().parent.parent


class MigrationTests(unittest.TestCase):
    def test_config_is_toml(self):
        self.assertEqual(CONFIG_PATH.name, "settings.toml")
        self.assertEqual(CONFIG_PATH, ROOT / "config" / "settings.toml")
        self.assertTrue(CONFIG_PATH.exists())
        self.assertFalse((ROOT / "config" / "settings.ini").exists())

    def test_config_values(self):
        cfg = load_settings()
        self.assertEqual(cfg["server"]["host"], "127.0.0.1")
        self.assertEqual(cfg["server"]["port"], 8080)
        self.assertIs(cfg["server"]["debug"], False)
        self.assertEqual(cfg["database"]["url"], "postgresql://localhost/app")
        self.assertEqual(cfg["database"]["pool_size"], 5)

    def test_load_settings_custom_toml_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "custom.toml"
            path.write_text(
                '[server]\nhost = "example.org"\nport = 9000\ndebug = true\n'
                '[database]\nurl = "sqlite:///tmp.db"\npool_size = 2\n',
                encoding="utf-8",
            )
            cfg = load_settings(path)
            self.assertEqual(cfg["server"]["host"], "example.org")
            self.assertEqual(cfg["server"]["port"], 9000)
            self.assertIs(cfg["server"]["debug"], True)
            self.assertEqual(cfg["database"]["url"], "sqlite:///tmp.db")
            self.assertEqual(cfg["database"]["pool_size"], 2)

    def test_docs_use_toml(self):
        for rel in ("README.md", "docs/configuration.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("settings.toml", text, rel)
            self.assertNotIn("settings.ini", text, rel)
            self.assertNotIn("configparser", text, rel)


if __name__ == "__main__":
    unittest.main()
