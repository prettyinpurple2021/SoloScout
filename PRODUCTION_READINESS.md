# SoloScout — Production Readiness Tracker

This is a living document tracking every issue identified in the production readiness review.
Update the status badge for each item as work progresses.

**Status Legend:**
- `[ ]` — To Do
- `[~]` — In Progress
- `[x]` — Done

---

## 🔴 Critical Blockers
*Must be resolved before any production deployment.*

- [ ] **#1 — Hardcoded Local Windows Path in `database.py`**
  - **File:** `app/database.py` line 15
  - **Problem:** The SQLite fallback path is `sqlite:///c:/Users/prett/Documents/hackathon/SoloScout/soloscout.db`. This is a developer's local Windows machine path and will crash immediately on any container or Cloud Run environment.
  - **Fix:** Change the default to a relative path — `sqlite:///./soloscout.db` — or remove the fallback entirely to force the `DATABASE_URL` env var in production.

- [ ] **#2 — No Authentication on Any API Endpoint**
  - **File:** `app/main.py` — `verify_session_cookie()` function
  - **Problem:** The session verification always returns a token even when none is provided (`return session_token or "dev-secure-session-token"`). Every write endpoint (`POST /scan/start`, `PATCH /signals/{id}/log`) is completely open to the public internet.
  - **Fix:** Implement real authentication. At minimum, check for a configurable API key secret injected via environment variable. For production, enforce token validation and return `HTTP 401` on failure.

- [ ] **#3 — CORS Wildcard (`allow_origins=["*"]`)**
  - **File:** `app/main.py` — `CORSMiddleware` configuration
  - **Problem:** Wildcard CORS is a security risk in production and will block credentialed requests due to browser policies.
  - **Fix:** Set `allow_origins` to a specific list of allowed domains (e.g., the Cloud Run service URL) via an environment variable. Example: `allow_origins=[os.getenv("ALLOWED_ORIGIN", "http://localhost:8000")]`.

- [ ] **#4 — No `Dockerfile` or Container Configuration**
  - **File:** Missing from repository root
  - **Problem:** The deployment docs reference Google Cloud Run, but there is no `Dockerfile`, `cloudbuild.yaml`, or `service.yaml`. The app cannot be containerized or deployed.
  - **Fix:** Add a `Dockerfile` (Python 3.11 slim base, uvicorn entrypoint), a `.dockerignore`, and optionally a `cloudbuild.yaml` for GCP CI/CD.

- [ ] **#5 — `soloscout.db` SQLite File Is Committed to the Repo**
  - **File:** `soloscout.db` at repository root; `.gitignore`
  - **Problem:** The database file is checked into version control. Test data and locally captured signals will be committed. The `.gitignore` excludes `db.sqlite3` but not `soloscout.db`.
  - **Fix:** Add `soloscout.db` to `.gitignore` and remove the committed file from git history (`git rm --cached soloscout.db`).

---

## 🟡 High Priority
*Should be resolved before production — these will cause runtime failures or data integrity issues.*

- [ ] **#6 — `SYSTEM_STATUS` Global Variable is Not Thread-Safe**
  - **File:** `app/scheduler.py` — globals `SYSTEM_STATUS` and `LAST_SCAN_TIME`
  - **Problem:** These globals are mutated by the background scheduler thread AND the FastAPI request thread simultaneously. Under concurrent requests this is a race condition.
  - **Fix:** Protect mutations with a `threading.Lock()`, or migrate state storage to Redis/the database.

- [ ] **#7 — `python-dotenv` Missing from `requirements.txt`**
  - **File:** `requirements.txt`
  - **Problem:** `app/database.py` calls `from dotenv import load_dotenv` and `load_dotenv()`, but `python-dotenv` is not listed as a dependency. This will crash on a fresh install.
  - **Fix:** Add `python-dotenv>=1.0.0` to `requirements.txt`.

- [ ] **#8 — `BucketerNode.execute()` Is Dead Code**
  - **File:** `app/agent.py` — `BucketerNode` class; `app/scheduler.py` — `run_cognitive_pipeline()`
  - **Problem:** The Python keyword-match bucketer logic in `BucketerNode.execute()` is never called in the actual pipeline. Signal classification happens entirely through the LLM prompt in `run_cognitive_pipeline()`. The bucketer is a no-op.
  - **Fix:** Either wire the bucketer into the pipeline as designed (post-LLM categorization pass), or remove it and document that classification is LLM-driven.

- [ ] **#9 — ADK `InMemorySessionService` Memory Leak**
  - **File:** `app/scheduler.py` — `run_cognitive_pipeline()` and session service setup
  - **Problem:** A new session (`session_{post_id}`) is created per post but never explicitly deleted. With 60-minute scan cycles processing hundreds of posts, `InMemorySessionService` will grow without bound.
  - **Fix:** Delete or expire sessions after each post is processed, or switch to a persistent session service backed by Redis/database.

- [ ] **#10 — ADK Event Content Parsing Bug**
  - **File:** `app/scheduler.py` — `run_cognitive_pipeline()`, lines 103–107
  - **Problem:** `event.content` in Google ADK is a `types.Content` object, not a string. The code does `full_content += event.content` which will either raise a `TypeError` or silently produce garbage, causing every pipeline run to return no signals.
  - **Fix:** Extract the text correctly — e.g., `event.content.parts[0].text` — or use the ADK helper `event.text` if available. Validate with a live test run.

- [ ] **#11 — No Health Check Endpoint**
  - **File:** `app/main.py`
  - **Problem:** Cloud Run and all container orchestrators require a health check endpoint (`GET /health` or `GET /healthz`) returning `200 OK`. Without it, the container is considered unhealthy and killed on startup.
  - **Fix:** Add a `GET /health` route that returns `{"status": "ok"}`.

- [ ] **#12 — `/scan/start` Payload Has No Input Validation**
  - **File:** `app/main.py` — `start_scan()` endpoint
  - **Problem:** `payload: dict = None` accepts arbitrary unvalidated JSON. Malformed or malicious payloads could cause unexpected errors or crashes.
  - **Fix:** Define a Pydantic request model (e.g., `class ScanRequest(BaseModel): sources: list[str] = []`) and use it as the endpoint parameter.

---

## 🟡 Medium Priority
*Should be addressed before or shortly after go-live.*

- [ ] **#13 — Inconsistent Model Name Between Code and Docs**
  - **Files:** `app/agent.py` (uses `gemini-1.5-flash`); `docs/ARCHITECTURE.md` and `docs/DEVELOPMENT.md` (reference `gemini-3.5-flash`)
  - **Problem:** The code and documentation reference different Gemini model versions. This causes confusion about which model is actually running.
  - **Fix:** Decide on the canonical model, update all references to match, and move the model name to an environment variable (`GEMINI_MODEL`) for easy swapping.

- [ ] **#14 — XSS Vulnerability in `app.js` Card Rendering**
  - **File:** `public/app.js` — `renderOpportunityCards()` function
  - **Problem:** Signal fields (`title`, `summary`, `action_item`) are injected directly into `card.innerHTML` without HTML escaping. A Reddit post title containing `<script>` tags or inline event handlers will execute in the browser.
  - **Fix:** Use `textContent` for text-only fields, or run values through an HTML escape function before injecting into `innerHTML`.

- [ ] **#15 — No Dependency Lock File / Unpinned Versions**
  - **File:** `requirements.txt`
  - **Problem:** All dependencies use `>=` ranges. This does not guarantee reproducible builds — a dependency update between CI and production deploys could introduce breaking changes.
  - **Fix:** Generate and commit a `requirements.lock` file (`pip freeze > requirements.lock`) or use `uv lock` for a `uv.lock` file. Use the lock file in the `Dockerfile`.

- [ ] **#16 — Unstructured Logging — Not Compatible with Cloud Logging**
  - **File:** `app/scheduler.py` and other modules using `logging.basicConfig()`
  - **Problem:** Plain-text `basicConfig` logs are not parseable by Google Cloud Logging's structured log viewer, making production debugging harder.
  - **Fix:** Add a JSON log formatter or configure `google-cloud-logging` so logs appear as structured entries in Cloud Logging with severity levels, trace IDs, and timestamps.

- [ ] **#17 — Reddit Scraping TOS & Long-Term Reliability Risk**
  - **File:** `app/scheduler.py` — `fetch_subreddit_posts()`
  - **Problem:** The app scrapes Reddit's public `.json` API with a custom `User-Agent`. Reddit's 2023 API policy changes restrict sustained automated scraping. HTTP 403 blocks are handled but the root risk remains.
  - **Fix:** Evaluate migrating to authenticated Reddit API access via PRAW or the official OAuth flow to ensure long-term reliability and TOS compliance.

---

## 🟢 Confirmed Production-Ready

- [x] **Database schema** — UUID PKs, FK with cascade delete, CHECK constraints, composite indexes
- [x] **Deduplication logic** — Redis-first with graceful DB fallback, 24-hour sliding window
- [x] **Rate limiting** — Exponential backoff on HTTP 429/403; batch throttler in ingestion loop
- [x] **Pydantic validation** — All AI output validated via `SignalListModel` before DB write
- [x] **API design** — Clean REST endpoints with proper `202 Accepted` async scan pattern
- [x] **Idempotency** — `PATCH /log` is idempotent; duplicate post detection prevents re-inserts
- [x] **Error handling** — DB rollback on failure, structured error response bodies
- [x] **Frontend UX** — Graceful disconnect handling, client-side filtering under 0.2s
- [x] **Test suite** — Covers ingestion, deduplication, and cognitive pipeline with mocks

---

*Last reviewed: 2026-06-21 — Initial production readiness audit.*
