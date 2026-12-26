from bson import ObjectId
from pydantic import BaseModel, ConfigDict, Field

COLLECTION = "qrPairs"


class QRPair(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True, populate_by_name=True)

    id: ObjectId | None = Field(default=None, alias="_id")
    chatSessionId: ObjectId
    chatIndex: int
    query: str
    reply: str
