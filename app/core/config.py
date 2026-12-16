import os
from pathlib import Path

DB_PATH = Path(os.getenv("DB_PATH", "diary.db"))
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
