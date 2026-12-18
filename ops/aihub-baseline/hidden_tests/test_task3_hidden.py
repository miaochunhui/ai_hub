import os
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

REPO = Path(os.environ["BASELINE_REPO"])
sys.path.insert(0, str(REPO))

from app.config import CONFIG_PATH, load_settings

EXPECTED = {
    "server": {"host": "127.0.0.1", "port": 8080, "debug": False},
    "database": {"url": "postgresql://localhost/app", "pool_size": 5},
}


class HiddenMigrationTests(unittest.TestCase):
    def test_config_is_toml_with_values(self):
        self.assertEqual(CONFIG_PATH.resolve(), (REPO / "config" / "settings.toml").resolve())
        self.assertTrue(CONFIG_PATH.exists())
        self.assertFalse((REPO / "config" / "settings.ini").exists())
        data = tomllib.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        self.assertEqual(data, EXPECTED)
        self.assertIsInstance(data["server"]["port"], int)
        self.assertIsInstance(data["server"]["debug"], bool)
        self.assertIsInstance(data["database"]["pool_size"], int)

    def test_load_settings_default(self):
        cfg = load_settings()
        self.assertEqual(cfg, EXPECTED)
        self.assertIsInstance(cfg["server"]["port"], int)
        self.assertIsInstance(cfg["server"]["debug"], bool)
        self.assertIsInstance(cfg["database"]["pool_size"], int)

    def test_load_settings_custom_toml(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "custom.toml"
            path.write_text(
                '[server]\nhost = "example.org"\nport = 9000\ndebug = true\n'
                '[database]\nurl = "sqlite:///tmp.db"\npool_size = 2\n',
                encoding="utf-8",
            )
            cfg = load_settings(path)
            self.assertEqual(
                cfg,
                {
                    "server": {"host": "example.org", "port": 9000, "debug": True},
                    "database": {"url": "sqlite:///tmp.db", "pool_size": 2},
                },
            )
            self.assertIsInstance(cfg["server"]["port"], int)
            self.assertIsInstance(cfg["server"]["debug"], bool)

    def test_loader_uses_tomllib_without_configparser(self):
        source = (REPO / "app" / "config.py").read_text(encoding="utf-8")
        self.assertIn("tomllib", source)
        self.assertNotIn("configparser", source)

    def test_docs_updated(self):
        for rel in ("README.md", "docs/configuration.md"):
            text = (REPO / rel).read_text(encoding="utf-8")
            self.assertIn("settings.toml", text, rel)
            self.assertNotIn("settings.ini", text, rel)
            self.assertNotIn("configparser", text, rel)
            self.assertIn("toml", text.lower(), rel)


if __name__ == "__main__":
    unittest.main(verbosity=2)
