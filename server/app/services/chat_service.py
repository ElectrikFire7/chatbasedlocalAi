from bson import ObjectId

from app.core.errors import NotFoundError
from app.llm.agent import Agent
from app.services import chat_session_service, qr_pair_service, user_service

SYSTEM_PROMPT = "You are a helpful assistant."
MAX_HISTORY_PAIRS = 20  # most recent exchanges sent to the model as context


def _session_name(prompt: str) -> str:
    name = " ".join(prompt.split())
    return name if len(name) <= 40 else name[:37].rstrip() + "..."


def handle_prompt(user_id: ObjectId, session_id: ObjectId | None, prompt: str) -> dict:
    """Answer a prompt within a chat session.

    If `session_id` is None this is the user's first prompt of a new chat, so a
    session is created. The model is called *before* anything is written, so a
    failed model call leaves no empty session or half-saved pair behind.
    """
    user_service.get_user(user_id)  # 404 early if the user does not exist
    if session_id is None:
        system_prompt, history = SYSTEM_PROMPT, []
    else:
        session = chat_session_service.get_session(session_id)
        if session.userId != user_id:
            raise NotFoundError("Chat session not found")
        system_prompt = SYSTEM_PROMPT
        if session.compressedContext:
            system_prompt += f"\n\nSummary of earlier conversation:\n{session.compressedContext}"
        pairs = qr_pair_service.list_qr_pairs(session_id)[-MAX_HISTORY_PAIRS:]
        history = []
        for p in pairs:
            history.append({"role": "user", "content": p.query})
            history.append({"role": "assistant", "content": p.reply})

    reply = Agent(system_prompt=system_prompt, history=history).run(prompt)

    if session_id is None:
        session_id = chat_session_service.create_session(user_id, name=_session_name(prompt)).id
    pair = qr_pair_service.add_qr_pair(session_id, prompt, reply)
    return {"chatSessionId": str(session_id), "chatIndex": pair.chatIndex, "reply": reply}


