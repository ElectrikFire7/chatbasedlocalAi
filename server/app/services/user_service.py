from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.core.errors import EmailAlreadyExistsError, NotFoundError
from app.database.connection import client, db
from app.entities import user
from app.entities.user import User
from app.services import attachment_service, chat_session_service

_hasher = PasswordHasher()


def _normalize_email(email_id: str) -> str:
    return email_id.strip().lower()


def create_user(username: str, email_id: str, password: str) -> User:
    new_user = User(
        username=username.strip(),
        emailId=_normalize_email(email_id),
        passwordHash=_hasher.hash(password),
    )
    try:
        result = db[user.COLLECTION].insert_one(
            new_user.model_dump(by_alias=True, exclude={"id"})
        )
    except DuplicateKeyError:
        raise EmailAlreadyExistsError(new_user.emailId) from None
    new_user.id = result.inserted_id
    return new_user


def get_user(user_id: ObjectId) -> User:
    doc = db[user.COLLECTION].find_one({"_id": user_id})
    if doc is None:
        raise NotFoundError("User not found")
    return User(**doc)


def get_user_by_email(email_id: str) -> User:
    doc = db[user.COLLECTION].find_one({"emailId": _normalize_email(email_id)})
    if doc is None:
        raise NotFoundError("User not found")
    return User(**doc)


def verify_password(u: User, password: str) -> bool:
    try:
        return _hasher.verify(u.passwordHash, password)
    except VerifyMismatchError:
        return False


def delete_user(user_id: ObjectId) -> None:
    """Delete a user, their chat sessions and all QR pairs atomically."""

    def txn(s):
        result = db[user.COLLECTION].delete_one({"_id": user_id}, session=s)
        if result.deleted_count == 0:
            raise NotFoundError("User not found")
        chat_session_service.delete_sessions_of_user(user_id, session=s)
        return attachment_service.delete_records({"userId": user_id}, session=s)

    with client.start_session() as s:
        file_ids = s.with_transaction(txn)
    attachment_service.delete_files(file_ids)
