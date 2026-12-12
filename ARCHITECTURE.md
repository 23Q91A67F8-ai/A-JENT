# A-JENT Six-Layer Hybrid Architecture

This document describes the architecture as implemented today and distinguishes
optional deployment components from services that are actually connected.

## Six-layer design

| Layer | Components | Current implementation |
|---|---|---|
| 1. Presentation | Flask dashboard, AI Agent view, user preferences | Existing dashboard in `dashboard/`; AI chat API is available at `/api/ai/chat`. |
| 2. Application | Flask routes, session identity, CSRF, validation | Existing `dashboard/app.py` registers `a_jent.architecture_api`; the global Flask-WTF CSRF middleware protects state-changing requests. |
| 3. Hybrid Agent Intelligence | Llama 3.3 orchestrator, deterministic task planner, specialist routing | `a_jent/agent_runtime.py` routes discovery, resume, matching, explanation, and general chat. The chat path is advisory and does not execute job-search side effects. |
| 4. Domain Services | Source acquisition, resume extraction, TF-IDF ranking, normalization, filtering, deduplication, notifications | Existing modules remain authoritative: `job_sources`, `resume_parser`, `job_matcher`, `job_normalizer`, `job_filter`, `db`, and `notifications`. They are not replaced by the LLM. |
| 5. Data | MongoDB and JSON fallback; optional Redis, ChromaDB, object storage | MongoDB/JSON are the existing persistence path. Redis, ChromaDB, and S3-compatible storage are optional adapters and must be configured separately. |
| 6. Infrastructure | Cloud Llama 3.3 API, Flask runtime, optional Celery workers, monitoring | Hosted Llama is accessed through the OpenAI-compatible client in `a_jent/llm_client.py`. Celery and external observability are optional, not prerequisites for local execution. |

## Request and execution flow

1. A signed-in user interacts with the Flask dashboard.
2. The browser calls the Flask application API. Session identity is read from
   the server-side session; a client-supplied user ID is not trusted.
3. `TaskPlanner` selects a specialist route deterministically.
4. `AgentRouter` builds a bounded prompt and calls the configured hosted
   Llama 3.3 endpoint when credentials are present.
5. The LLM may interpret and explain; it cannot invent listings, resume facts,
   match scores, or completed actions.
6. Existing Python domain services continue to own job acquisition, parsing,
   normalization, TF-IDF/cosine scoring, filters, deduplication, persistence,
   and notification delivery.
7. Conversation persistence is best-effort; chat remains available when the
   optional database connection is unavailable.

## Implemented API contracts

### `GET /api/ai/health`

Returns model configuration, agent names, and optional adapter health. It
never returns provider credentials.

### `POST /api/ai/chat`

Requires an authenticated Flask session and a valid CSRF token.

Request:

```json
{ "message": "Explain how A-JENT matches jobs to my resume" }
```

Success includes `agent`, `answer`, the deterministic `plan`, and whether
Llama is configured. The planner marks discovery requests as requiring
confirmation; chat itself remains advisory and does not fetch listings.

Errors: `401 authentication_required`, `400 message_required_or_too_long`,
`500 agent_execution_failed`.

### `GET/PUT /api/ai/preferences`

Authenticated. The current supported values are
`operation_mode=command` and `autonomy=controlled`. Other values return
`400 unsupported_preference`.

## Configuration

Set `LLAMA_API_BASE_URL`, `LLAMA_API_KEY`, and optionally `LLAMA_MODEL`
(default `llama-3.3-70b-versatile`). Keep credentials in environment
variables or a secret manager, never in source control.

Optional adapters:

- `REDIS_URL` for shared cache/rate-limit infrastructure.
- `CELERY_BROKER_URL` and `CELERY_RESULT_BACKEND` for background workers.
- `CHROMA_PERSIST_DIR` for a future vector-retrieval integration.
- `S3_BUCKET` and AWS credentials for object storage.

These integrations are not required by the current local application and
should not be described as active until deployed and health-checked.

## Safety boundaries

- Command operation mode and controlled autonomy are the supported settings.
- Chat is advisory-only. It does not submit applications, send notifications,
  or modify profiles.
- Existing session authentication and CSRF protection remain in force.
- Only allowlisted domain summaries may be passed into the hosted model;
  session identifiers, credentials, and arbitrary request context are excluded.
- TF-IDF/cosine scores are computed by Python and are never generated or
  overwritten by Llama.
- Any future action endpoint must require explicit confirmation, enforce
  authorization, validate inputs, and write an audit record.
