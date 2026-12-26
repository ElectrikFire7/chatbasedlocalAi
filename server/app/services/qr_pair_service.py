from bson import ObjectId
from pymongo import ReturnDocument

from app.core.errors import NotFoundError
from app.database.connection import client, db
from app.entities import chat_session, qr_pair
from app.entities.qr_pair import QRPair


def add_qr_pair(session_id: ObjectId, query: str, reply: str) -> QRPair:
    """Increment the session counter and insert the pair in one transaction.

    Both writes commit or roll back together. Concurrent calls on the same
    session conflict on the counter update; with_transaction retries them, so
    chatIndex values are gapless and strictly ordered.
    """

    def txn(s):
        session = db[chat_session.COLLECTION].find_one_and_update(
            {"_id": session_id},
            {"$inc": {"qrCount": 1}},
            return_document=ReturnDocument.AFTER,
            session=s,
        )
        if session is None:
            raise NotFoundError("Chat session not found")
        pair = QRPair(
            chatSessionId=session_id,
            chatIndex=session["qrCount"],
            query=query,
            reply=reply,
        )
        result = db[qr_pair.COLLECTION].insert_one(
            pair.model_dump(by_alias=True, exclude={"id"}), session=s
        )
        pair.id = result.inserted_id
        return pair

    with client.start_session() as s:
        return s.with_transaction(txn)


def list_qr_pairs(session_id: ObjectId) -> list[QRPair]:
    cursor = db[qr_pair.COLLECTION].find({"chatSessionId": session_id}).sort("chatIndex", 1)
    return [QRPair(**d) for d in cursor]
