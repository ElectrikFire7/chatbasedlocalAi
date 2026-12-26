import os

from app.core.config import load_dotenv  # noqa: F401  (ensures .env is loaded)

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5:9b")
OLLAMA_TIMEOUT = float(os.getenv("OLLAMA_TIMEOUT", "120"))
OLLAMA_KEEP_ALIVE = os.getenv("OLLAMA_KEEP_ALIVE", "5m")

# Endpoints on the local Ollama server
OLLAMA_CHAT_URL = f"{OLLAMA_BASE_URL}/api/chat"
OLLAMA_GENERATE_URL = f"{OLLAMA_BASE_URL}/api/generate"
OLLAMA_TAGS_URL = f"{OLLAMA_BASE_URL}/api/tags"

# Default sampling options passed to Ollama
OLLAMA_OPTIONS = {
    "temperature": float(os.getenv("OLLAMA_TEMPERATURE", "0.7")),
    "num_ctx": int(os.getenv("OLLAMA_NUM_CTX", "8192")),
}

# Whether the model should emit its reasoning ("thinking") separately
OLLAMA_THINK = os.getenv("OLLAMA_THINK", "false").lower() == "true"
