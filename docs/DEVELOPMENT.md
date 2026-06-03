# Local Development Guide (Y2K Techy Style)

This document provides step-by-step instructions to set up the local development environment for **SoloScout**, initialize the database, execute scans, run tests, and configure the Gemini API.

---

## 1. Prerequisites & Environment Setup

SoloScout requires **Python 3.10+** and **pip** package manager. 

Follow these steps to bootstrap your local environment:

### Step 1: Create a Virtual Environment
In your terminal, navigate to the project directory and spin up a virtual environment:
```powershell
python -m venv venv
```

### Step 2: Activate the Virtual Environment
* **On Windows (PowerShell):**
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
* **On macOS/Linux:**
  ```bash
  source venv/bin/activate
  ```

### Step 3: Install Project Dependencies
Install the required packages (FastAPI, SQLite tools, SQLAlchemy, Google ADK 2.0, Uvicorn, and testing dependencies):
```powershell
pip install fastapi uvicorn sqlalchemy pydantic requests beautifulsoup4 google-adk google-genai pytest
```

---

## 2. Environment Configurations (`.env`)

Create or update the configuration file at `app/.env`. It supports the following variables:

```ini
# Toggle between Google Vertex AI and Google AI Studio Developer API
# 0 = Use Google AI Studio (API Key)
# 1 = Use Vertex AI (Application Default Credentials / gcloud active project)
GOOGLE_GENAI_USE_VERTEXAI=0

# Your Google AI Studio API Key (or fake key for local mock testing)
GOOGLE_API_KEY=AIzaSy_your_studio_key_here
```

---

## 3. Database Initialization

SoloScout uses a local SQLite database (`soloscout.db`) for development, which automatically maps to PostgreSQL-style models via SQLAlchemy.

* **Auto-Initialization:** The database schemas are automatically generated on startup when the FastAPI microservice initializes.
* **Seed Data:** The system automatically seeds the `scout_sources` table with three active communities:
  * `r/solopreneur`
  * `r/freelance`
  * `r/askmarketing`

---

## 4. Running the Development Server

Start the Uvicorn ASGI server with hot reloading enabled to spin up the local Command Dashboard API:

```powershell
uvicorn app.main:app --reload
```

* **API Documentation:** Once active, visit `http://localhost:8000/docs` to access interactive Swagger API documentation.
* **Frontend Web HUD:** Open `http://localhost:8000/` in your browser to view the Y2K Neo-Brutalist HUD dashboard.

---

## 5. Mock vs. Production Gemini Model Swap

During initial development or high-speed iteration, you may use a mock setup to avoid hitting external rate limits. 

To swap between mock testing and live production Gemini clients:

1. **Verify your Google Cloud active project:**
   Make sure you have authenticated your gcloud CLI under your active business account (`founder@solosuccesss.com`):
   ```powershell
   gcloud config set project startup-hackathon-project
   gcloud config set account founder@solosuccesss.com
   ```
2. **Switching in Code (`app/agent.py`):**
   Open `app/agent.py` and inspect your agent instances. They are configured to request the `"gemini-3.5-flash"` engine:
   ```python
   scout_agent = Agent(
       model="gemini-3.5-flash",
       name="scout_agent",
       # ...
   )
   ```
   * If running locally with AI Studio key, ensure `GOOGLE_GENAI_USE_VERTEXAI=0` in `app/.env` and your `GOOGLE_API_KEY` is loaded.
   * If running with Google Cloud Vertex AI, set `GOOGLE_GENAI_USE_VERTEXAI=1` and ensure Application Default Credentials are authenticated.

---

## 6. Running the Test Suite

SoloScout includes a robust pytest suite targeting core deduplication, API routes, and agent mock integrations.

To execute the unit and integration tests:

```powershell
pytest
```
* Add the `-v` flag for detailed test reports: `pytest -v`
* Add timeout prevention parameters if executing sequential LLM tests: `pytest --timeout=30`
