from fastapi import APIRouter, HTTPException, Response

from app.llm.search import fetcher
from app.services import image_service

router = APIRouter(tags=["image"])


@router.get("/image")
def image(url: str, sig: str):
    """Return an image this server approved earlier (see services/image_service.py)."""
    if not image_service.verify(url, sig):
        raise HTTPException(403, "Image not approved")
    try:
        kind, body = fetcher.fetch_image(url)
    except Exception:
        raise HTTPException(502, "Image could not be loaded")
    return Response(
        body,
        media_type=kind,
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=86400"},
    )
