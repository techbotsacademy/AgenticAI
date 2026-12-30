
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATABASE_DIR = BASE_DIR / "database"
DATABASE_PATH = DATABASE_DIR / "grocery.db"

APP_NAME = "Grocery Shopping Agent"
APP_VERSION = "1.0.0"

HOST = "127.0.0.1"
PORT = 8001

UNIT_CONVERSIONS = {
    "kg": ("weight", 1000),
    "g": ("weight", 1),
    "litre": ("volume", 1000),
    "l": ("volume", 1000),
    "ml": ("volume", 1),
    "pieces": ("count", 1),
    "piece": ("count", 1)
}
