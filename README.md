# SoloScout: Techy Insight Engine for the Solo Era

> **STOP BUILDING IN THE DARK.** 🛑
> In the software ecosystem, the single biggest threat to a solo founder is **"Signal Noise."** Most startups fail not because they lack coding skills, but because they allocate capital, development hours, and mental energy to building tools or micro-courses that lack verified, real-world customer demand.
>
> **SoloScout** ends the guesswork. It is a proactive, autonomous **Opportunity Scanning Engine** designed for the **Google for Startups AI Agents Challenge** to scan communities, filter out the internet noise, and capture validated customer demand while you sleep.

---

```text
=============================================================================
   ___      _      ___                        _   
  / __| ___| |___ / __| __ ___  _  _ |_  __ _| |_ 
  \__ \/ _ \ / _ \\__ \/ _/ _ \| || |  |/ _` |  _|
  |___/\___/_\___/|___/\__\___/ \_,_|  |\__,_|\__|
                                                
   >> COGNITIVE MARKET INTELLIGENCE SUITE [v1.0.0-PROD]
=============================================================================
```

---

## 🧠 Technical Pipeline (ADK 2.0 Graph Workflow)

SoloScout moves beyond basic prompt wrappers by leveraging the **Google Agent Development Kit (ADK) 2.0 Graph Workflow** to route raw social threads through three specialized processing nodes:

1. **🕵️ The Scout Node:** An autonomous agent driven by `gemini-3.5-flash` that hunts targeted communities using DuckDuckGo search queries and BeautifulSoup scraping functions.
2. **🔇 The Noise Canceller Node:** A token-efficient filter that discards **90% of online fluff** (memes, jokes, self-promotion, hiring threads, success theater) and isolates only **Gold** opportunity signals.
3. **🗂️ The Classifier Node:** A deterministic categorizer that formats the opportunity, assigns a pain score (`1` to `10`), and outputs a structured Pydantic JSON payload for SQL persistence.

---

## 📡 The Senses: Ecosystem Integrations (MCP)

SoloScout utilizes the standard **Model Context Protocol (MCP)** to interface securely with external data environments:

* **Trends MCP:** Extracts real-time discussions, topics, and community posts from platforms like Reddit, YouTube, and niche forums.
* **Firecrawl / Scraper MCP:** Performs deep text scraping of community threads, stripping headers, footers, and boilerplate navigation assets.
* **Google Search Grounding:** Cross-references validated user frustrations with the live web to check if existing SaaS or competitor products have already addressed the bottleneck.

---

## 🟠🔵 Signal Categorization & Styling

To guide product innovation with high efficiency, captured insights are automatically bucketed into one of two Y2K design matrix streams:

* **🟠 Signal Orange (`#FF5C00`) — Workflow Friction:**
  * *Focus:* Process inefficiencies, repetitive tasks, manual workarounds, and clunky tool integrations.
  * *Target:* Blueprints for building new software utilities or automated features in the **SoloSuccess AI** suite.
* **🔵 Electric Cyan (`#00F0FF`) — The How-To Wall:**
  * *Focus:* Knowledge gaps, steep learning curves, lack of simple guides, and tool onboarding roadblocks.
  * *Target:* Course outlines and tutorial guides for the **SoloSuccess Academy** micro-courses.

---

## 🗂️ Project Workspace Map

The workspace is organized into a clean, modular structure, isolating system code, assets, and documentation:

* [app/](file:///c:/Users/prett/Documents/hackathon/SoloScout/app/) — Core FastAPI backend service, agent definitions, background scheduler, and caching modules.
  * [app/agent.py](file:///c:/Users/prett/Documents/hackathon/SoloScout/app/agent.py) — 3-Node ADK sequential cognitive pipeline definitions.
  * [app/scheduler.py](file:///c:/Users/prett/Documents/hackathon/SoloScout/app/scheduler.py) — Ingestion loop, rate throttler, and cognitive runner.
  * [app/mcp_tools.py](file:///c:/Users/prett/Documents/hackathon/SoloScout/app/mcp_tools.py) — DucksDuckGo search handlers, HTML parses, and search grounding.
* [public/](file:///c:/Users/prett/Documents/hackathon/SoloScout/public/) — Y2K Neo-Brutalist Command Dashboard frontend application.
* [tests/](file:///c:/Users/prett/Documents/hackathon/SoloScout/tests/) — Pytest integration and mock validation suite.
* [docs/](file:///c:/Users/prett/Documents/hackathon/SoloScout/docs/) — Consolidated, high-fidelity system guides:
  * [docs/ARCHITECTURE.md](file:///c:/Users/prett/Documents/hackathon/SoloScout/docs/ARCHITECTURE.md) — System flowcharts, entity-relationship schemas, and HUD architecture.
  * [docs/DEVELOPMENT.md](file:///c:/Users/prett/Documents/hackathon/SoloScout/docs/DEVELOPMENT.md) — Environment variables, local setup, model swaps, and test execution.
  * [docs/DEPLOYMENT.md](file:///c:/Users/prett/Documents/hackathon/SoloScout/docs/DEPLOYMENT.md) — GCP Cloud Run container configurations, cutover checklists, SRE RED dashboards, and incident response runbooks.
* [archive/](file:///c:/Users/prett/Documents/hackathon/SoloScout/archive/) — Original hackathon reference PDF and Word briefs.

---

## ⚡ Quickstart

Get the system up and running locally in less than 2 minutes:

1. **Activate Environment & Install dependencies:**

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install fastapi uvicorn sqlalchemy pydantic requests beautifulsoup4 google-adk google-genai
   ```

2. **Start the Uvicorn dev server:**

   ```powershell
   uvicorn app.main:app --reload
   ```

3. **Launch the HUD:**
   Open `http://localhost:8000/` in your browser.
4. **Run the data pipeline:**
   Click the orange **[RUN DATA PIPELINE]** button on the control deck to fetch and process live signals immediately.
