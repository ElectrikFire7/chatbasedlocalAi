from bson import ObjectId
from pydantic import BaseModel, ConfigDict, Field

COLLECTION = "chatSessions"


class ChatSession(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True, populate_by_name=True)

    id: ObjectId | None = Field(default=None, alias="_id")
    userId: ObjectId
    name: str = "New chat"
    compressedContext: str = ""
    qrCount: int = 0

