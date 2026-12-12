"""Optional adapters for MongoDB, Redis, ChromaDB, and object storage."""
from __future__ import annotations
import os
from datetime import datetime, timezone

def health() -> dict:
    result = {"mongodb": "disabled", "redis": "disabled", "chromadb": "disabled", "object_storage": "disabled"}
    mongo_uri = os.getenv("MONGODB_URI")
    if mongo_uri:
        try:
            from pymongo import MongoClient
            client = MongoClient(mongo_uri, serverSelectionTimeoutMS=1500)
            client.admin.command("ping")
            result["mongodb"] = "ready"
        except Exception:
            result["mongodb"] = "unavailable"
    redis_url = os.getenv("REDIS_URL")
    if redis_url:
        try:
            import redis
            redis.Redis.from_url(redis_url, socket_connect_timeout=1).ping()
            result["redis"] = "ready"
        except Exception:
            result["redis"] = "unavailable"
    chroma_path = os.getenv("CHROMA_PERSIST_DIR")
    if chroma_path:
        try:
            import chromadb
            chromadb.PersistentClient(path=chroma_path)
            result["chromadb"] = "ready"
        except Exception:
            result["chromadb"] = "unavailable"
    if os.getenv("S3_BUCKET") and os.getenv("AWS_ACCESS_KEY_ID"):
        result["object_storage"] = "configured"
    return result

def save_conversation(user_id: str, message: str, answer: str) -> None:
    uri = os.getenv("MONGODB_URI")
    if not uri:
        return
    try:
        from pymongo import MongoClient
        db = MongoClient(uri, serverSelectionTimeoutMS=1500).get_database()
        db.agent_conversations.insert_one({
            "user_id": user_id, "message": message, "answer": answer,
            "created_at": datetime.now(timezone.utc),
        })
    except Exception:
        # Chat must remain available if optional persistence is offline.
        return
