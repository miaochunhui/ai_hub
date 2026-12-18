"""Application configuration loader."""

import configparser
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "settings.ini"


def load_settings(path=None):
    """Load settings and return nested dicts with typed values."""
    path = Path(path) if path is not None else CONFIG_PATH
    parser = configparser.ConfigParser()
    parser.read(path)
    return {
        "server": {
            "host": parser.get("server", "host"),
            "port": parser.getint("server", "port"),
            "debug": parser.getboolean("server", "debug"),
        },
        "database": {
            "url": parser.get("database", "url"),
            "pool_size": parser.getint("database", "pool_size"),
        },
    }
