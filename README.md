# A-Jent

An autonomous job and internship exploration tool that discovers fresh
listings, scores them against a resume, and sends matching opportunities to
your preferred notification channel.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)
![Flask](https://img.shields.io/badge/Dashboard-Flask-000000.svg)
![Matching](https://img.shields.io/badge/Matching-TF--IDF%20%2B%20cosine-2E8B57.svg)

## Executive Summary

A-Jent runs scheduled searches against public job sources and ATS endpoints.
It extracts resume text, calculates local TF-IDF cosine similarity, filters
results by seniority and location, deduplicates previously seen listings, and
delivers new matches through email, Zapier, Telegram, or Discord.

## System Architecture — A-JENT Hybrid AI Job Discovery Platform

The diagram below is the end-to-end architecture. The existing Python job
pipeline remains the deterministic execution layer. Llama 3.3 is the reasoning
layer that plans, routes, interprets, and explains; it does not replace the
TF-IDF/cosine scoring engine.

```mermaid
flowchart TB
  U[User] --> UI[Flask Web Dashboard]
  UI --> AUTH[Flask Session Authentication + CSRF]
  UI --> UPLOAD[Resume Upload PDF / DOCX]
  UI --> PREF[Search Preferences]

  subgraph CLOUD["Cloud Application Runtime"]
    API[Flask API Layer]
    ORCH[Hybrid Agent Orchestrator]
    PLAN[Task Planner + Agent Router]
    LLAMA[Llama 3.3 70B<br/>Reasoning / Natural Language]
    RESUME[Resume Parser<br/>PDF + DOCX]
    SOURCES[Job Source Connectors]
    NORMALIZE[Fetch + Normalize Listings]
    MATCH[TF-IDF Vectorizer<br/>+ Cosine Similarity]
    FILTER[Score + Seniority<br/>+ Location Filters]
    DEDUPE[Seen-Job Check]
    NOTIFY[Notification Dispatcher]
  end

  AUTH --> API
  UPLOAD --> API
  PREF --> API
  API --> ORCH
  ORCH --> PLAN
  PLAN <--> LLAMA
  PLAN --> RESUME
  PLAN --> SOURCES
  PLAN --> MATCH
  RESUME --> MATCH

  subgraph JOBS["Public Job Sources + ATS"]
    REMOTE[RemoteOK / Arbeitnow]
    JOBICY[Jobicy / Himalayas]
    ATS[Greenhouse / Lever APIs]
    OTHER[Other permitted public feeds]
  end

  SOURCES --> REMOTE
  SOURCES --> JOBICY
  SOURCES --> ATS
  SOURCES --> OTHER
  REMOTE --> NORMALIZE
  JOBICY --> NORMALIZE
  ATS --> NORMALIZE
  OTHER --> NORMALIZE
  NORMALIZE --> MATCH
  MATCH --> FILTER
  FILTER --> DEDUPE

  subgraph DATA["Persistence Layer"]
    DB[(MongoDB)]
    LOCAL[(Local JSON State)]
    SEEN[(Seen Jobs / Dedupe Store)]
  end

  AUTH <--> DB
  API <--> DB
  DEDUPE <--> SEEN
  SEEN --> DB
  SEEN -. fallback .-> LOCAL
  FILTER --> DB

  DEDUPE --> NOTIFY
  subgraph CHANNELS["Notification Integrations"]
    EMAIL[Email / Gmail]
    ZAP[Zapier Webhook]
    TG[Telegram Bot]
    DISCORD[Discord Webhook]
  end
  NOTIFY --> EMAIL
  NOTIFY --> ZAP
  NOTIFY --> TG
  NOTIFY --> DISCORD

  DB --> UI
  NOTIFY --> UI
  LLAMA -. plans, explanations, summaries .-> API
```

### Architecture responsibilities

| Layer | Components | Responsibility |
|---|---|---|
| User interface | Flask dashboard, resume upload, preferences | Upload resume, configure search, review matched jobs |
| Security/API | Flask routes, session authentication, CSRF | Authenticate users and validate requests |
| Hybrid AI | Llama 3.3, orchestrator, task planner, agent router | Understand intent, plan tasks, route to specialist capabilities, explain results |
| Resume intelligence | PDF/DOCX parser, text extraction | Convert the uploaded resume into searchable text |
| Job ingestion | Public job-board connectors, Greenhouse/Lever ATS APIs | Fetch job listings from permitted sources |
| Normalization | Listing normalizer | Convert source-specific responses into one common job format |
| Matching | TF-IDF vectorizer, cosine similarity | Calculate deterministic resume-to-job relevance scores |
| Decision filters | Score threshold, seniority, location | Keep only jobs matching configured preferences |
| Deduplication | Seen-job persistence | Prevent repeated processing and notifications |
| Storage | MongoDB, local JSON fallback | Store users, preferences, job records, and seen-job state |
| Notifications | Email, Zapier, Telegram, Discord | Deliver newly matched opportunities |

### End-to-end job matching workflow

1. The user signs in to the Flask dashboard and uploads a PDF or DOCX resume.
2. The resume parser extracts text and prepares it for matching.
3. Job connectors fetch listings from public job sources and supported ATS APIs.
4. The normalizer maps every source response into a common job-listing structure.
5. TF-IDF and cosine similarity calculate the resume-to-job relevance score.
6. The filter stage applies score threshold, seniority, and location preferences.
7. The deduplication stage checks MongoDB or local JSON state for previously seen jobs.
8. New matches are saved and passed to the configured notification channels.
9. The Flask dashboard displays matching jobs and agent activity.

### How Llama 3.3 fits the hybrid architecture

- **Llama 3.3:** interprets natural-language requests, helps plan and route tasks, and generates explanations and summaries.
- **Python services:** perform resume parsing, API fetching, normalization, scoring, filtering, deduplication, persistence, and notifications.
- **TF-IDF + cosine similarity:** remains the deterministic baseline scoring method; Llama does not invent or silently overwrite numeric match scores.
- **Controlled autonomy:** the agent proposes and executes only the permitted application workflows; consequential actions remain behind explicit user control.


## Feature Highlights

- Public-source discovery for remote, internship, entry-level, and junior roles.
- Resume-aware matching without requiring an external AI API key.
- Duplicate suppression so the same listing is not repeatedly delivered.
- Optional company tracking through Greenhouse and Lever endpoints.
- Multiple notification backends with direct Gmail fallback.
- Flask dashboard for reviewing agent activity and persisted job data.

## Why Not LinkedIn / Indeed

Both require a login to see full search results and explicitly forbid
automated scraping in their Terms of Service. There's no keyless,
ToS-compliant way to hit either continuously — this is a hard line, not a
missing feature. If you get official access later (Indeed Publisher API,
LinkedIn Talent Solutions), those use real API keys and slot in as one more
`fetch_*` function each, same pattern as the ones already here.

What's included instead casts a genuinely wide net: RemoteOK, Arbeitnow,
Jobicy, and Himalayas are all general job boards with public JSON APIs.
Greenhouse and Lever are the two most common ATS platforms — thousands of
companies host their real career pages there with a public, unauthenticated
JSON endpoint (not scraping — it's the intended public interface), so you
can track specific companies you care about directly.

## Tech Stack

| Component | Technology | Purpose |
| :--- | :--- | :--- |
| Agent | Python | Scheduling, fetching, scoring, and notifications |
| Matching | scikit-learn TF-IDF and cosine similarity | Resume-to-listing relevance |
| Dashboard | Flask, HTML, CSS, JavaScript | Local monitoring and review |
| Persistence | MongoDB with JSON fallback state | Users, subscriptions, and seen jobs |
| Browser automation | Playwright | Optional source-specific workflows |

## Setup and Run

### Prerequisites

- Python 3.10 or newer
- MongoDB if using the multi-user dashboard persistence path
- A resume file in PDF or DOCX format

### Install dependencies

```bash
cd a-jent
pip install -r requirements.txt
```

### Configure the agent

Drop it in this folder as `resume.pdf` or `resume.docx` (matches the
default `RESUME_PATH`), or point elsewhere:

```bash
export RESUME_PATH="/path/to/resume.pdf"
```

The whole resume text is used for TF-IDF similarity scoring — no need to
hand-pick keywords. If no resume is found, it falls back to a generic
internship/entry-level text profile.

Copy `.env.example` to `.env` and provide only the services you intend to use,
or edit the documented values in `config.yaml`. Credentials and personal data
are intentionally excluded from version control.

### Run one search cycle

```bash
python job_search_agent.py --once
```

### Run continuously

```bash
python job_search_agent.py
```

### Start the dashboard

```bash
python dashboard/app.py
```

Open `http://127.0.0.1:5000` in a browser.

## Optional Configuration

Edit `GREENHOUSE_COMPANY_SLUGS` / `LEVER_COMPANY_SLUGS` at the top of
`job_search_agent.py`. Find a company's slug from their careers URL:
`boards.greenhouse.io/stripe` → `"stripe"`, `jobs.lever.co/netflix` →
`"netflix"`.

### Direct Gmail

### Option A - Direct Gmail (simplest, no Zapier needed for email)

1. Turn on 2-Step Verification on your Google account, if it isn't already:
   https://myaccount.google.com/security
2. Generate an **App Password**: https://myaccount.google.com/apppasswords
   - This is a 16-character password Google generates specifically for
     apps/scripts like this one. It is **not** an API key and **not** your
     real password — it only allows SMTP mail sending, and you can revoke
     it any time from the same page.
3. Set these before running the agent:
   ```bash
   export GMAIL_ADDRESS="you@gmail.com"
   export GMAIL_APP_PASSWORD="xxxxxxxxxxxxxxxx"   # the 16-char app password, no spaces
   export GMAIL_TO_ADDRESS="you@gmail.com"          # optional, defaults to GMAIL_ADDRESS
   ```
4. That's it — the agent will email you directly via Gmail's SMTP server.
   No Zapier step required for this path.

### Option B - Via Zapier (adds Sheets/Slack logging, other automations)

Keep this if you still want the Zap for logging matches to a spreadsheet or
pinging Slack alongside the email — see "Build the Zap" below. If both
Zapier and direct Gmail are configured, Zapier is tried first and direct
Gmail is the automatic fallback if the webhook ever fails.

To force *only* direct Gmail even when a Zapier URL is set:
```bash
export FORCE_DIRECT_GMAIL=true
```

### Zapier

1. zapier.com → **Create Zap**.
2. **Trigger**: "Webhooks by Zapier" → **Catch Hook**. Copy the generated URL.
3. **Action**: **Gmail** (already connected) → **Send Email**.
   - Subject: `New job match: {{title}} at {{company}}`
   - Body: include `{{title}}`, `{{company}}`, `{{url}}`, `{{source}}`,
     `{{match_score}}` — map these once you've sent a test payload through.
4. Turn the Zap **ON**.

Want a running log too? Add a second action: **Google Sheets → Create
Spreadsheet Row** with the same fields. Prefer Slack? Swap Gmail for
**Slack → Send Channel Message**.

### Other notification channels

Telegram and Discord can be enabled with the corresponding values in
`.env.example` and `config.yaml`.

## Run 24/7

- Linux: use `job_agent.service` with systemd.
- Windows: use the Task Scheduler instructions in `schedule_windows.md`.
- Foreground: run `python job_search_agent.py` for a simple long-running loop.

## Tuning

```bash
export ZAPIER_WEBHOOK_URL="https://hooks.zapier.com/hooks/catch/123456/abcdef/"
```

- `SIMILARITY_THRESHOLD` (0–1): raise it for fewer, more precise matches;
  lower it for broader results. Start at the default 0.12 and adjust after
  watching a few cycles.
- `LEVEL_FILTERS`: restricts to internship/entry-level/junior/new-grad
  postings. Set to `[]` to see everything above the similarity bar
  regardless of seniority.
- `CHECK_INTERVAL_HOURS`: how often it checks. Job boards don't update
  faster than hourly, so 1–3 hours is plenty and avoids hammering the free
  APIs.
- `seen_jobs.json`: the dedupe memory. Delete it to force a fresh full
  re-scan and re-notification of everything currently matching.

## Folder Structure

```
a-jent/
├── job_search_agent.py       # Search, score, filter, and notify
├── setup_wizard.py           # Interactive configuration helper
├── db.py                     # Persistence and user/subscription operations
├── config.yaml               # Non-secret application defaults
├── dashboard/                # Flask dashboard and browser assets
├── scrapers/                 # Source-specific scraper modules
├── requirements.txt          # Python dependencies
├── schedule_windows.md       # Windows scheduling instructions
└── job_agent.service         # Linux systemd service definition
```

Runtime data, credentials, resumes, browser profiles, logs, uploads, and user
records are excluded by `.gitignore`.


## Hybrid Llama 3.3 AI architecture

A-JENT adds a controlled hybrid-agent layer on top of its existing Flask job
discovery and resume-matching application. The design keeps deterministic
Python services responsible for application data and side effects, while
hosted Llama 3.3 provides natural-language reasoning and assistance.

### Architecture layers

| Layer | Components | Responsibility |
|---|---|---|
| Presentation | Existing Flask dashboard, AI chat widget | User interaction and chat |
| Application | Flask REST API, session authentication, CSRF | Request validation and access control |
| Agent intelligence | Task planner, orchestrator, agent router | Route requests to the appropriate specialist |
| Specialist agents | Discovery, Resume, Matching, Explanation | Focused job-search and resume assistance |
| Domain services | Existing job sources, resume parser, explainable matcher, notifications | Actual job and resume operations |
| Data and infrastructure | Existing MongoDB/JSON storage; optional Redis, ChromaDB, S3, Celery | Persistence, retrieval and background processing |

### Request flow

1. Sign in through the existing A-JENT dashboard.
2. Open the AI Assistant and send a message.
3. The browser sends the message to `POST /api/ai/chat` with the existing
   session cookie and CSRF token.
4. The API obtains the user identity from the Flask session; it does not accept
   a user ID supplied in the chat request.
5. The task planner selects the Discovery, Resume, Matching, Explanation, or
   general Orchestrator route.
6. When configured, the router sends the prompt to the hosted Llama 3.3
   chat-completions endpoint.
7. The API returns the answer and route metadata. Conversation persistence in
   MongoDB is best-effort.

### API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/ai/health` | Model configuration and optional service health |
| POST | `/api/ai/chat` | Authenticated AI assistant conversation |
| GET | `/api/ai/preferences` | Read controlled-autonomy preferences |
| PUT | `/api/ai/preferences` | Validate command mode and controlled autonomy |

The chat endpoint requires an authenticated session and a valid CSRF token.
Unauthenticated requests receive HTTP 401. Empty or overlong messages receive
HTTP 400.

### Configure Llama 3.3

The hosted model is configured through an OpenAI-compatible API endpoint.
Copy the example environment file and set the provider values:

```env
LLAMA_API_BASE_URL=https://YOUR_PROVIDER/v1
LLAMA_API_KEY=YOUR_SECRET_API_KEY
LLAMA_MODEL=llama-3.3-70b-versatile
LLAMA_TIMEOUT_SECONDS=45
```

Use the exact base URL and model identifier supplied by your inference
provider. Keep the API key private; do not commit real credentials.

Install the base dependencies and optional architecture adapters:

```bash
pip install -r requirements.txt
pip install -r requirements-architecture.txt
```

Optional infrastructure settings:

| Variable | Purpose |
|---|---|
| `MONGODB_URI` | Existing MongoDB connection; also enables best-effort chat history persistence |
| `REDIS_URL` | Optional Redis connection |
| `CELERY_BROKER_URL` | Celery task broker |
| `CELERY_RESULT_BACKEND` | Celery task result backend |
| `CHROMA_PERSIST_DIR` | Optional local ChromaDB persistence directory |
| `S3_BUCKET` | Optional S3-compatible object-storage bucket |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | Object-storage credentials |

### Run and validate

Start the application using the repository's existing Flask startup instructions.
After signing in, open the dashboard AI Assistant. Check service configuration
at `GET /api/ai/health`.

Run the task-planner tests with:

```bash
pytest tests/test_agent_runtime.py
```

### Autonomy and security boundaries

- Operation mode is command-based and autonomy is controlled.
- The assistant is advisory-only: it does not submit job applications or send
  emails or notifications.
- Existing Flask session authentication and CSRF protection are retained.
- Provider secrets are read from environment variables and are not returned by
  the health endpoint.
- Use HTTPS, a strong production Flask `SECRET_KEY`, and managed secret storage.
- Redis, ChromaDB, S3-compatible storage, and Celery are optional integrations;
  configure and deploy them before relying on them in production.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the detailed technical design and
[the pull request](https://github.com/23Q91A67F8-ai/A-JENT/pull/1) for the
implementation changes.
