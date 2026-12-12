# A-JENT Hybrid Agent Architecture

This implementation layers the existing Flask dashboard, session authentication, resume parser, job discovery, and explainable matcher behind a controlled hybrid-agent API.

## Runtime flow

1. The authenticated user opens the dashboard AI assistant.
2. The browser sends a CSRF-protected request to `POST /api/ai/chat`.
3. The API derives `user_id` from the existing Flask session; clients cannot select another user.
4. `TaskPlanner` classifies the request as discovery, resume, matching, explanation, or general chat.
5. `AgentRouter` applies the specialist route and calls the configured OpenAI-compatible hosted Llama 3.3 endpoint.
6. The answer and route metadata are returned. Conversation persistence is best-effort in MongoDB.

## Layers

- Presentation: existing Flask dashboard plus the AI chat widget and existing preference controls.
- Application: `/api/ai/*` blueprint, session identity, CSRF middleware, and request validation.
- Hybrid intelligence: task planner, agent router, and discovery/resume/matching/explanation specialist routes.
- Domain services: existing A-JENT job source, resume parsing, candidate profiling, explainable matching, and notifications remain the system of record. AI chat does not bypass those service boundaries.
- Data: existing MongoDB/JSON persistence; optional Redis, ChromaDB, and S3-compatible object storage adapters.
- Infrastructure: hosted Llama 3.3 API and optional Celery worker entry point.

## API contracts

### `GET /api/ai/health`
Returns architecture/model/runtime metadata, configured status, available agent names, and optional adapter health. No credentials are returned.

### `POST /api/ai/chat`
Requires an authenticated Flask session and CSRF token.

Request: `{ "message": "Find entry-level Python roles" }`

Success: `{ "success": true, "agent": "discovery", "answer": "...", "plan": { "task": "discover", "agent": "discovery", "requires_confirmation": true }, "llm_configured": true }`

Errors: `401 authentication_required`, `400 message_required_or_too_long`, `500 agent_execution_failed`.

### `GET/PUT /api/ai/preferences`
Authenticated. Currently enforces the architecture decisions `operation_mode=command` and `autonomy=controlled`; unsupported modes return 400.

## Configuration

Set `LLAMA_API_BASE_URL` to the provider's OpenAI-compatible API base URL (or full `/chat/completions` endpoint), `LLAMA_API_KEY`, and optionally `LLAMA_MODEL` (default `llama-3.3-70b-versatile`). Never commit provider credentials.

Optional infrastructure: `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`, `CHROMA_PERSIST_DIR`, `S3_BUCKET`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`. Existing `MONGODB_URI` enables best-effort conversation persistence.

Install optional adapters with `pip install -r requirements-architecture.txt`.

## Safety and deployment notes

- Existing Flask session authentication and CSRF protection guard the chat endpoints.
- No browser-supplied user ID is trusted.
- No job application, email, or notification is sent by the chat route.
- Agent output is advisory; any future write/action tool must add explicit user confirmation and an audit record.
- Use HTTPS, a strong `SECRET_KEY`, a shared Redis rate-limit backend, and secret-manager-backed API credentials in production.
- Redis, ChromaDB, and object storage are optional adapters; they are not silently assumed to be running.
