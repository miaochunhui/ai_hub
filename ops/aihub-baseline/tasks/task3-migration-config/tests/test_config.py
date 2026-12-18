import unittest

from app.config import CONFIG_PATH, load_settings


class ConfigTests(unittest.TestCase):
    def test_values(self):
        cfg = load_settings()
        self.assertEqual(cfg["server"]["host"], "127.0.0.1")
        self.assertEqual(cfg["server"]["port"], 8080)
        self.assertIs(cfg["server"]["debug"], False)
        self.assertEqual(cfg["database"]["url"], "postgresql://localhost/app")
        self.assertEqual(cfg["database"]["pool_size"], 5)

    def test_types(self):
        cfg = load_settings()
        self.assertIsInstance(cfg["server"]["port"], int)
        self.assertIsInstance(cfg["server"]["debug"], bool)
        self.assertIsInstance(cfg["database"]["pool_size"], int)


if __name__ == "__main__":
    unittest.main()
