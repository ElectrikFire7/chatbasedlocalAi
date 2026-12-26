from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from app.api.chat import _oid
from app.core.errors import NotFoundError, UnsupportedFileError
from app.services import attachment_service, chat_session_service, user_service
from app.services.chat_service import MAX_HISTORY_PAIRS

router = APIRouter(prefix="/chat/attachments", tags=["attachments"])


class AttachmentResponse(BaseModel):
    attachmentId: str
    name: str
    kind: str
    size: int
    context: str = "unsent"  # "full", "partial" or "out" once sent


def _response(item, context: str = "unsent") -> AttachmentResponse:
    return AttachmentResponse(
        attachmentId=str(item.id), name=item.name, kind=item.kind, size=item.size, context=context
    )


@router.post("", response_model=AttachmentResponse, status_code=201)
def upload(userId: str = Form(), file: UploadFile = File()):
    user_id = _oid(userId, "userId")
    try:
        user_service.get_user(user_id)
    except NotFoundError as e:
        raise HTTPException(404, str(e))
    data = file.file.read(attachment_service.MAX_FILE_BYTES + 1)
    if len(data) > attachment_service.MAX_FILE_BYTES:
        raise HTTPException(413, "Files can be at most 10 MB")
    try:
        return _response(attachment_service.create(user_id, file.filename or "file", data))
    except UnsupportedFileError as e:
        raise HTTPException(415, str(e))


@router.get("", response_model=list[AttachmentResponse])
def list_attachments(userId: str, chatSessionId: str):
    """The files of a chat, and how much of each the model will see next."""
    user_id, session_id = _oid(userId, "userId"), _oid(chatSessionId, "chatSessionId")
    try:
        session = chat_session_service.get_session(session_id)
    except NotFoundError as e:
        raise HTTPException(404, str(e))
    if session.userId != user_id:
        raise HTTPException(404, "Chat session not found")

    items = attachment_service.list_of_session(session_id)
    recent = [a for a in items if a.chatIndex > session.qrCount - MAX_HISTORY_PAIRS]
    shares = attachment_service.context_shares(recent)

    def state(item) -> str:
        share = shares.get(item.id)
        if share is None:
            return "out"
        return "partial" if share < len(item.extractedText) else "full"

    return [_response(a, state(a)) for a in items]


@router.delete("/{attachment_id}")
def delete_attachment(attachment_id: str, userId: str):
    try:
        attachment_service.delete(_oid(userId, "userId"), _oid(attachment_id, "attachmentId"))
    except NotFoundError as e:
        raise HTTPException(404, str(e))
    return {"deleted": True}
