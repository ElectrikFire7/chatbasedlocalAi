import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB", "qdev")

# Built web UI (`npm run build` in webui/) that the API serves at /
WEBUI_DIST = Path(os.getenv("WEBUI_DIST", Path(__file__).resolve().parents[3] / "webui" / "dist"))
