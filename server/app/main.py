from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import attachments, auth, chat, health, image
from app.core.config import WEBUI_DIST
from app.database.connection import client
from app.database.indexes import create_indexes
from app.services import attachment_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    client.admin.command("ping")
    create_indexes()
    attachment_service.cleanup()
    yield
    client.close()


app = FastAPI(title="qdev-server", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(image.router)
app.include_router(attachments.router)

# --- Serve the built web UI (webui/dist) from the same origin as the API ---
_API_PREFIXES = ("auth/", "chat/", "health")

if (WEBUI_DIST / "index.html").is_file():
    app.mount("/assets", StaticFiles(directory=WEBUI_DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def web_ui(path: str):
        if path.startswith(_API_PREFIXES):
            raise HTTPException(404)
        file = (WEBUI_DIST / path).resolve()
        if path and file.is_file() and file.is_relative_to(WEBUI_DIST.resolve()):
            return FileResponse(file)
        return FileResponse(WEBUI_DIST / "index.html")  # SPA fallback
