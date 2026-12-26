from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.core.errors import NotFoundError
from app.services import chat_service, chat_session_service, qr_pair_service

router = APIRouter(prefix="/chat", tags=["chat"])


class PromptRequest(BaseModel):
    userId: str
    chatSessionId: str | None = None  # omit/null for the first prompt of a new chat
    prompt: str = Field(min_length=1)
    attachmentIds: list[str] = Field(default=[], max_length=5)


class PromptResponse(BaseModel):
    chatSessionId: str
    chatIndex: int
    reply: str


def _oid(value: str, name: str) -> ObjectId:
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        raise HTTPException(422, f"Invalid {name}")


@router.post("/prompt", response_model=PromptResponse)
def prompt(body: PromptRequest):
    user_id = _oid(body.userId, "userId")
    session_id = _oid(body.chatSessionId, "chatSessionId") if body.chatSessionId else None
    try:
        files = [_oid(i, "attachmentId") for i in body.attachmentIds]
        return chat_service.handle_prompt(user_id, session_id, body.prompt, files)
    except NotFoundError as e:
        raise HTTPException(404, str(e))
    except ConnectionError:
        raise HTTPException(503, "LLM server is unavailable")


class SessionSummary(BaseModel):
    chatSessionId: str
    name: str
    qrCount: int


class Message(BaseModel):
    chatIndex: int
    query: str
    reply: str


@router.get("/sessions", response_model=list[SessionSummary])
def list_sessions(userId: str):
    sessions = chat_session_service.list_sessions(_oid(userId, "userId"))
    return [
        SessionSummary(chatSessionId=str(s.id), name=s.name, qrCount=s.qrCount)
        for s in sessions
    ]


@router.get("/sessions/{chat_session_id}/messages", response_model=list[Message])
def session_messages(chat_session_id: str, userId: str):
    user_id = _oid(userId, "userId")
    session_id = _oid(chat_session_id, "chatSessionId")
    try:
        session = chat_session_service.get_session(session_id)
    except NotFoundError as e:
        raise HTTPException(404, str(e))
    if session.userId != user_id:
        raise HTTPException(404, "Chat session not found")
    return [
        Message(chatIndex=p.chatIndex, query=p.query, reply=p.reply)
        for p in qr_pair_service.list_qr_pairs(session_id)
    ]


@router.delete("/sessions/{chat_session_id}", status_code=200, tags=["chat"])
def delete_chat_session(chat_session_id: str):
    """Delete a single chat session by ID."""
    session_id = _oid(chat_session_id, "chatSessionId")
    try:
        chat_session_service.delete_session(session_id)
    except NotFoundError as e:
        raise HTTPException(404, str(e))

    return {"deleted": True}
