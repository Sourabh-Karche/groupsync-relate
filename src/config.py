import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = str(BASE_DIR / "data" / "groupsync.rl")
RELATE_DB_PATH = os.getenv("RELATE_DB_PATH", DEFAULT_DB_PATH)
