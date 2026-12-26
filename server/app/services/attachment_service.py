"""Uploaded files: stored in GridFS, described in the `attachments` collection.

GridFS can't take part in transactions, so a file is written before its record and
deleted after it. A failure then leaves at worst an unused file, which cleanup() removes.
"""

import io
import secrets
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from gridfs import GridFS
from pypdf import PdfReader

from app.core.errors import NotFoundError, UnsupportedFileError
from app.database.connection import db
from app.entities import attachment
from app.entities.attachment import Attachment

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_FILES_PER_MESSAGE = 5

# What is sent to the model with each prompt, newest files first
MAX_CONTEXT_CHARS = 40_000  # text from all files together, roughly 10k tokens
MAX_CONTEXT_IMAGES = 5
MAX_STORED_CHARS = 200_000

UNSENT_LIFETIME = timedelta(hours=24)

_files = GridFS(db, collection=attachment.FILES)


def _extract(data: bytes) -> tuple[str, str]:
    """Return (kind, text), deciding by content rather than by file name."""
    if data.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
        return "image", ""
    if data.startswith(b"%PDF-"):
        try:
            parts, length = [], 0
            for page in PdfReader(io.BytesIO(data)).pages:
                parts.append(page.extract_text() or "")
                length += len(parts[-1])
                if length >= MAX_STORED_CHARS:
                    break
        except Exception:
            raise UnsupportedFileError("This PDF could not be read (it may be damaged or password-protected)")
        text = "\n".join(parts).strip()
        if not text:
            raise UnsupportedFileError("This PDF has no text. Scanned PDFs aren't supported yet")
        return "pdf", text
    try:
        text = data.decode("utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
    except UnicodeDecodeError:
        text = "\0"
    if "\0" in text:
        raise UnsupportedFileError("Only text files, PDFs, PNG and JPEG images are supported")
    return "text", text


def create(user_id: ObjectId, name: str, data: bytes) -> Attachment:
    """Store an upload that hasn't been sent yet."""
    kind, text = _extract(data)
    cleanup()
    name = " ".join("".join(c for c in name if c.isprintable()).split())[:120] or "file"
    item = Attachment(
        userId=user_id,
        fileId=_files.put(data, filename=name),
        name=name,
        kind=kind,
        size=len(data),
        extractedText=text[:MAX_STORED_CHARS],
        createdAt=datetime.now(timezone.utc),
    )
    item.id = db[attachment.COLLECTION].insert_one(item.model_dump(by_alias=True, exclude={"id"})).inserted_id
    return item


def get_unsent(user_id: ObjectId, ids: list[ObjectId]) -> list[Attachment]:
    query = {"_id": {"$in": ids}, "userId": user_id, "chatSessionId": None}
    found = [Attachment(**d) for d in db[attachment.COLLECTION].find(query).sort("_id", 1)]
    if len(found) != len(set(ids)):
        raise NotFoundError("An attached file no longer exists. Remove it and attach it again")
    return found


def link(user_id, ids, session_id, chat_index, session=None) -> None:
    """Mark unsent files as sent with a message. Pass `session` to join a transaction."""
    if ids:
        db[attachment.COLLECTION].update_many(
            {"_id": {"$in": ids}, "userId": user_id, "chatSessionId": None},
            {"$set": {"chatSessionId": session_id, "chatIndex": chat_index}},
            session=session,
        )


def list_of_session(session_id: ObjectId) -> list[Attachment]:
    return [
        Attachment(**d)
        for d in db[attachment.COLLECTION].find({"chatSessionId": session_id}).sort([("chatIndex", 1), ("_id", 1)])
    ]


def context_shares(items: list[Attachment]) -> dict[ObjectId, int | None]:
    """Decide what fits in the model's context. `items` is oldest first.

    Returns, per file id: the number of characters of text to send (0 for an image that
    is sent), or None if the file is left out.
    """
    chars, images = MAX_CONTEXT_CHARS, MAX_CONTEXT_IMAGES
    shares: dict[ObjectId, int | None] = {}
    for item in reversed(items):
        if item.kind == "image":
            shares[item.id] = 0 if images else None
            images = max(0, images - 1)
        else:
            take = min(len(item.extractedText), chars)
            shares[item.id] = take if take or not item.extractedText else None
            chars -= take
    return shares


def message_parts(items: list[Attachment], shares: dict) -> tuple[str, list[bytes]]:
    """The text to add to a user message, and the images to send with it."""
    blocks, images = [], []
    for item in items:
        share = shares.get(item.id)
        if share is None:
            continue
        if item.kind == "image":
            images.append(_files.get(item.fileId).read())
            blocks.append(f'Attached image: "{item.name}"')
        else:
            tag = f"FILE-{secrets.token_hex(8)}"
            cut = " (only the beginning is shown)" if share < len(item.extractedText) else ""
            blocks.append(f'Attached file "{item.name}"{cut}:\n{tag}\n{item.extractedText[:share]}\n{tag}')
    return "\n\n".join(blocks), images


def delete_records(query: dict, session=None) -> list[ObjectId]:
    """Delete matching records and return their file ids, to be passed to delete_files()."""
    found = list(db[attachment.COLLECTION].find(query, {"fileId": 1}, session=session))
    if found:
        db[attachment.COLLECTION].delete_many({"_id": {"$in": [d["_id"] for d in found]}}, session=session)
    return [d["fileId"] for d in found]


def delete_files(file_ids: list[ObjectId]) -> None:
    for file_id in file_ids:
        _files.delete(file_id)


def delete(user_id: ObjectId, attachment_id: ObjectId) -> None:
    """Permanently delete one file."""
    file_ids = delete_records({"_id": attachment_id, "userId": user_id})
    if not file_ids:
        raise NotFoundError("File not found")
    delete_files(file_ids)


def cleanup() -> None:
    """Remove uploads never sent, and files left without a record."""
    cutoff = datetime.now(timezone.utc) - UNSENT_LIFETIME
    delete_files(delete_records({"chatSessionId": None, "createdAt": {"$lt": cutoff}}))
    used = db[attachment.COLLECTION].distinct("fileId")
    delete_files([f._id for f in _files.find({"_id": {"$nin": used}, "uploadDate": {"$lt": cutoff}})])
