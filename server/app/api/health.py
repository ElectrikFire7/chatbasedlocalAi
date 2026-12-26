from fastapi import APIRouter

from app.database.connection import client

router = APIRouter()


@router.get("/health")
def health():
    try:
        client.admin.command("ping")
        mongo = "ok"
    except Exception:
        mongo = "down"
    return {"status": "ok", "mongo": mongo}
