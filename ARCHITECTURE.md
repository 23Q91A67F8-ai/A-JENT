# A-JENT Six-Layer Hybrid Architecture

This document describes the architecture as implemented and distinguishes
active workflows from optional deployment components.

## Six-layer design

| Layer | Components | Implementation and interface |
|---|---|---|
| 1. Presentation | Flask dashboard, AI chat, preferences | dashboard/; dashboard/ai-chat.js calls the AI API and renders a confirmation action for discovery. |
| 2. Application | Flask API, session identity, CSRF, validation | dashboard/app.py registers a_jent.architecture_api; state-changing routes use Flask-WTF CSRF and session identity. |
| 3. Hybrid Agent Intelligence | Llama 3.3, task planner, agent router | a_jent/agent_runtime.py routes requests. /api/ai/chat receives bounded user-scoped summaries; Llama explains and plans but does not calculate scores or perform side effects. |
| 4. Domain Services | Job sources, resume parser, matching, filtering, normalization, deduplication, notifications | Confirmed discovery delegates to the existing /api/start-search implementation and job_search_agent.run_search_for_user, which owns source fetching, resume-based scoring, persistence, and configured notifications. |
| 5. Data | User resumes/profiles, seen/saved/applied jobs, MongoDB/JSON | db.py is the persistence boundary. The AI context builder reads only the signed-in user's profile and seen-job records and forwards a limited summary, never credentials or the full user document. |
| 6. Infrastructure | Flask runtime, hosted Llama, optional workers/adapters | a_jent/llm_client.py calls the configured OpenAI-compatible Llama endpoint. Thread-based background search is the current dashboard execution path; Celery, Redis, ChromaDB, and S3 remain optional and are not required by this workflow. |

## Integrated request workflows

### A. AI-assisted job discovery

1. The user submits a natural-language request in the dashboard chat.
2. TaskPlanner classifies it as discovery. The chat response remains advisory and does not start work.
3. The dashboard displays a confirmation action. No discovery side effect occurs until the user clicks it.
4. The browser sends POST /api/ai/discover with { "confirm": true } and the session CSRF token.
5. The endpoint validates the session and confirmation, then delegates to the existing authenticated /api/start-search view.
6. /api/start-search verifies that the user has a primary resume, enforces one active search per user, and uses its existing synchronous or background execution setting.
7. job_search_agent.run_search_for_user executes the existing domain pipeline. Job acquisition, normalization, ranking/matching, deduplication, persistence, and configured notification delivery remain Python-owned. The interactive dashboard path explicitly disables automatic applications.
8. The dashboard reports that the search started; /api/search-status reports whether it is still running.

### B. Context-aware AI chat

1. The authenticated /api/ai/chat route obtains the user ID only from the Flask session.
2. _build_agent_context reads that user's primary resume summary, profile preferences, and up to five highest-scoring seen jobs.
3. Only the allowlisted resume_summary, profile_summary, jobs, and match_results fields are sent to AgentRouter; raw resume text, passwords, tokens, session IDs, and arbitrary user fields are excluded.
4. Llama 3.3 generates explanations from supplied evidence. Python remains authoritative for numeric scores and workflow execution.

## API contracts

### GET /api/ai/health
Returns model configuration, service health, available agents, and the discovery workflow route. Never returns provider credentials.

### POST /api/ai/chat
Requires an authenticated Flask session and valid CSRF token.

Request:
```json
{ "message": "Find entry-level Python jobs" }
```

Returns agent, answer, deterministic plan, llm_configured, and the names of context fields attached. Discovery responses are advisory and require a separate confirmation call.

### POST /api/ai/discover
Requires an authenticated session, valid CSRF token, and explicit confirmation.

Request:
```json
{ "confirm": true }
```

Delegates to the existing search workflow. Configured job-match notifications may be sent; automatic application submission is explicitly disabled for this interactive path. Returns the established start-search response. Errors include 401 authentication_required, 400 confirmation_required, 400 when no usable resume exists, 409 when the user's search is already running, and 503 workflow_unavailable if the search route is not registered.

### GET/PUT /api/ai/preferences
Authenticated. Supported values remain operation_mode=command and autonomy=controlled.

## Configuration and optional infrastructure

Set LLAMA_API_BASE_URL, LLAMA_API_KEY, and optionally LLAMA_MODEL
(default llama-3.3-70b-versatile). Keep credentials in environment
variables or a secret manager, never in source control.

Redis, Celery, ChromaDB, and S3-compatible object storage are optional adapters.
They are not represented as active dependencies of the integrated discovery
workflow until deployed and health-checked.

## Safety boundaries

- Command operation mode and controlled autonomy are the supported settings.
- Discovery requires a separate explicit user confirmation.
- Interactive dashboard searches explicitly disable auto-apply, even if the global auto-apply setting is enabled; applying to jobs remains a separate user-controlled workflow.
- Existing session authentication, per-user concurrency guard, resume validation, and CSRF middleware remain authoritative.
- Only allowlisted summaries for the authenticated user are sent to hosted Llama; no raw resume text, credentials, or session identifiers are sent.
- TF-IDF/cosine and explainable matching scores are calculated by Python, never invented or overwritten by Llama.
- The chat endpoint does not submit applications or modify profile data.
