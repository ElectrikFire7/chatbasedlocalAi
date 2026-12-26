from datetime import datetime

from bson import ObjectId
from pydantic import BaseModel, ConfigDict, Field

COLLECTION = "attachments"
FILES = "attachmentFiles"  # GridFS bucket holding the uploaded bytes


class Attachment(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True, populate_by_name=True)

    id: ObjectId | None = Field(default=None, alias="_id")
    userId: ObjectId
    chatSessionId: ObjectId | None = None  # empty until the file is sent with a message
    chatIndex: int | None = None
    fileId: ObjectId
    name: str
    kind: str  # "text", "pdf" or "image"
    size: int
    extractedText: str = ""
    createdAt: datetime
