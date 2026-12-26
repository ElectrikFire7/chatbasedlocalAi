from pymongo import ASCENDING

from app.database.connection import db
from app.entities import chat_session, qr_pair, user


def create_indexes() -> None:
    db[user.COLLECTION].create_index("emailId", unique=True)
    db[chat_session.COLLECTION].create_index("userId")
    db[qr_pair.COLLECTION].create_index(
        [("chatSessionId", ASCENDING), ("chatIndex", ASCENDING)], unique=True
    )
