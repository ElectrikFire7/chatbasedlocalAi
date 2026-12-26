"""Manual check of the web search tool: python tests/search_test.py (uses server/.env)."""

import sys
from pathlib import Path

from dotenv import load_dotenv

SERVER = Path(__file__).resolve().parents[1] / "server"
load_dotenv(SERVER / ".env")
sys.path.insert(0, str(SERVER))

from app.llm.tools import build_tools  # noqa: E402

tools = build_tools("")
if not tools:
    sys.exit("No search provider is configured (SEARCH_PROVIDERS)")
print(tools["web_search"]("Latest FastAPI documentation"))
