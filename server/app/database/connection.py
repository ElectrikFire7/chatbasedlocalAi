from pymongo import MongoClient

from app.core.config import MONGO_DB, MONGO_URI

client = MongoClient(MONGO_URI)
db = client[MONGO_DB]
