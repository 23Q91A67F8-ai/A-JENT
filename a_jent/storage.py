"""Compatibility facade for infrastructure health and conversation persistence."""
from __future__ import annotations

import os
from datetime import datetime, timezone


def health() -> dict:
    result = {"mongodb": "disabled"}
    uri = os.getenv("MONGODB_URI")
    if uri:
        try:
            from pymongo import MongoClient
            client = MongoClient(uri, serverSelectionTimeoutMS=1500)
            client.admin.command("ping")
            result["mongodb"] = "ready"
        except Exception:
            result["mongodb"] = "unavailable"
    from a_jent.infrastructure import service_health
    result.update(service_health())
    return result


def save_conversation(user_id: str, message: str, answer: str) -> None:
    uri = os.getenv("MONGODB_URI")
    if not uri:
        return
    try:
        from pymongo import MongoClient
        database = MongoClient(uri, serverSelectionTimeoutMS=1500).get_database()
        database.agent_conversations.insert_one({
            "user_id": user_id,
            "message": message,
            "answer": answer,
            "created_at": datetime.now(timezone.utc),
        })
    except Exception:
        # Chat remains usable if optional conversation persistence is offline.
        return
