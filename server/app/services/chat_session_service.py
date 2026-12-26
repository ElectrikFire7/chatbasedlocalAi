from bson import ObjectId
from pymongo import ReturnDocument

from app.core.errors import NotFoundError
from app.database.connection import client, db
from app.entities import chat_session, qr_pair, user
from app.entities.chat_session import ChatSession
from app.services import attachment_service


def create_session(user_id: ObjectId, name: str = "New chat") -> ChatSession:
    if db[user.COLLECTION].count_documents({"_id": user_id}, limit=1) == 0:
        raise NotFoundError("User not found")
    session = ChatSession(userId=user_id, name=name)
    result = db[chat_session.COLLECTION].insert_one(
        session.model_dump(by_alias=True, exclude={"id"})
    )
    session.id = result.inserted_id
    return session


def get_session(session_id: ObjectId) -> ChatSession:
    doc = db[chat_session.COLLECTION].find_one({"_id": session_id})
    if doc is None:
        raise NotFoundError("Chat session not found")
    return ChatSession(**doc)


def list_sessions(user_id: ObjectId) -> list[ChatSession]:
    return [
        ChatSession(**d)
        for d in db[chat_session.COLLECTION].find({"userId": user_id}).sort("_id", -1)
    ]


def update_compressed_context(session_id: ObjectId, compressed_context: str) -> ChatSession:
    doc = db[chat_session.COLLECTION].find_one_and_update(
        {"_id": session_id},
        {"$set": {"compressedContext": compressed_context}},
        return_document=ReturnDocument.AFTER,
    )
    if doc is None:
        raise NotFoundError("Chat session not found")
    return ChatSession(**doc)


def delete_session(session_id: ObjectId) -> None:
    """Delete a session with its QR pairs atomically, then its files."""

    def txn(s):
        result = db[chat_session.COLLECTION].delete_one({"_id": session_id}, session=s)
        if result.deleted_count == 0:
            raise NotFoundError("Chat session not found")
        db[qr_pair.COLLECTION].delete_many({"chatSessionId": session_id}, session=s)
        return attachment_service.delete_records({"chatSessionId": session_id}, session=s)

    with client.start_session() as s:
        file_ids = s.with_transaction(txn)
    attachment_service.delete_files(file_ids)


def delete_sessions_of_user(user_id: ObjectId, session=None) -> None:
    """Delete all sessions (and their QR pairs) of a user. Pass `session` to join a transaction."""
    ids = [
        d["_id"]
        for d in db[chat_session.COLLECTION].find({"userId": user_id}, {"_id": 1}, session=session)
    ]
    if ids:
        db[qr_pair.COLLECTION].delete_many({"chatSessionId": {"$in": ids}}, session=session)
        db[chat_session.COLLECTION].delete_many({"_id": {"$in": ids}}, session=session)
