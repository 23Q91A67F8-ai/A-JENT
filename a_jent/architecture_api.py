"""Flask integration for the A-JENT hybrid-agent architecture."""
from __future__ import annotations
from flask import Blueprint, jsonify, request, session
from a_jent.agent_runtime import router
from a_jent.storage import health as storage_health, save_conversation

bp = Blueprint("architecture_api", __name__, url_prefix="/api/ai")

def _user_id():
    return session.get("user_id")

@bp.get("/health")
def ai_health():
    return jsonify({
        "success": True,
        "architecture": "hybrid",
        "model": "llama3.3",
        "runtime": "cloud",
        "llm_configured": router.client.configured,
        "services": storage_health(),
        "agents": ["discovery", "resume", "matching", "explanation"],
    })

@bp.post("/chat")
def ai_chat():
    user_id = _user_id()
    if not user_id:
        return jsonify({"success": False, "error": "authentication_required"}), 401
    body = request.get_json(silent=True) or {}
    message = str(body.get("message", "")).strip()
    if not message or len(message) > 6000:
        return jsonify({"success": False, "error": "message_required_or_too_long"}), 400
    try:
        result = router.run(message, context={"user_id": user_id})
        save_conversation(user_id, message, result.answer)
        return jsonify({
            "success": True, "agent": result.agent, "answer": result.answer,
            "plan": result.data["plan"], "llm_configured": result.data["llm_configured"],
        })
    except Exception:
        return jsonify({"success": False, "error": "agent_execution_failed"}), 500

@bp.get("/preferences")
def get_preferences():
    if not _user_id():
        return jsonify({"success": False, "error": "authentication_required"}), 401
    return jsonify({"success": True, "preferences": {"autonomy": "controlled", "operation_mode": "command"}})

@bp.put("/preferences")
def put_preferences():
    if not _user_id():
        return jsonify({"success": False, "error": "authentication_required"}), 401
    body = request.get_json(silent=True) or {}
    autonomy = body.get("autonomy", "controlled")
    mode = body.get("operation_mode", "command")
    if autonomy not in ("controlled",) or mode not in ("command",):
        return jsonify({"success": False, "error": "unsupported_preference"}), 400
    return jsonify({"success": True, "preferences": {"autonomy": autonomy, "operation_mode": mode}})

def register_architecture_routes(app):
    app.register_blueprint(bp)
