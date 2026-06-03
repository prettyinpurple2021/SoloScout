# System Architecture (Y2K Neo-Brutalist Style)

This document details the system architecture and data pipelines of the **SoloScout Autonomous Market Intelligence Engine**. SoloScout is designed to eliminate "Manual Research Fatigue" and solve the "Building in the Dark" problem by converting unstructured public community discussions into structured, high-intent product insights.

---

## 1. Core Cognitive Pipeline Flow (ADK 2.0 Graph Workflow)

Instead of a basic chatbot prompt, SoloScout uses a robust, modular **3-Node Sequential Graph Pipeline** to process data streams with token-efficient filters:

```text
               +--------------------------------------+
               |         PUBLIC FORUMS / DATA         |
               | (r/solopreneur, r/freelance, etc.)   |
               +------------------+-------------------+
                                  |
                                  | Ingest (HTTP GET JSON API)
                                  v
               +--------------------------------------+
               |           THE SCOUT AGENT            | [Node 1] (Gemini 3.5 Flash)
               |  * Gathers raw community posts       | Uses DuckDuckGo search +
               |  * Extracts body text / titles       | BeautifulSoup Web Scraper
               +------------------+-------------------+
                                  |
                                  | Compiles Candidate Signal List
                                  v
               +--------------------------------------+
               |         THE NOISE CLASSIFIER         | [Node 2] (Gemini 3.5 Flash)
               |  * Token-efficient filter            | Discards general venting, memes,
               |  * Keeps only high-intent "Gold"     | self-promotion, and success theater
               +------------------+-------------------+
                                  |
                                  | Delivers "Gold" Signal List
                                  v
               +--------------------------------------+
               |       THE SIGNAL CLASSIFIER          | [Node 3] (Gemini 3.5 Flash)
               |  * Categorizes into Friction / Wall  | Emits strictly validated JSON
               |  * Assigns pain scores (1 to 10)     | conforming to SignalListModel
               +------------------+-------------------+
                                  |
                                  | Structured SQL Database Write
                                  v
               +--------------------------------------+
               |          SQLITE / POSTGRES           | (Shared Research Database)
               |      (scout_sources, scouted_signals)|
               +--------------------------------------+
```

### Node Specifications

1. **The Scout Agent (Node 1):**
   * **Engine:** Powered by `gemini-3.5-flash` (or custom scaffolding client).
   * **Ecosystem Tools:** Integrates `trends_search` (DuckDuckGo search query handler) and `web_scraper` (BeautifulSoup web scraper).
   * **Execution:** Searches monitored communities (e.g. Subreddit JSON feeds) and parses thread text, compiling raw candidate posts.
2. **The Noise Classifier Agent (Node 2):**
   * **Engine:** Powered by `gemini-3.5-flash`.
   * **Execution:** Acts as a strict system filter. It discards general venting, self-promotion, success theater, hiring posts, jokes, and memes. It passes forward only "Gold" signals where a user describes a concrete, repeatable bottleneck.
3. **The Signal Classifier (Node 3):**
   * **Engine:** Powered by `gemini-3.5-flash`.
   * **Execution:** Inspects gold signals, determines their category (`Workflow Friction` or `How-To Wall`), assigns an urgency score from `1` (low) to `10` (high), extracts the source permalink, and generates an action-oriented recommendation as an `action_item`. Output is strictly validated as a Pydantic `SignalListModel` JSON payload.

---

## 2. Data Classification Matrix

To keep the insights highly actionable, the system segments all captured signals into two Y2K Neo-Brutalist categories:

* **🟠 Workflow Friction (Signal Orange `#FF5C00`):**
  * *Definition:* Process-based inefficiencies, clunky manual workarounds, repetitive tasks, or complex tool integration gaps.
  * *Product Path:* Serves as a direct blueprint for building new software utilities or automated integrations in the **SoloSuccess AI** suite.
* **🔵 The How-To Wall (Electric Cyan `#00F0FF`):**
  * *Definition:* Knowledge barriers, steep learning curves, lack of simple guides, or confusing developer documentation.
  * *Product Path:* Serves as a direct blueprint for developing micro-courses and tutorial guides for the **SoloSuccess Academy**.

---

## 3. Database Schema Specification

SoloScout uses a structured SQLite (local) / PostgreSQL (production-compatible) database layer to record data sources and insights.

```text
       +-----------------------+              +-----------------------+
       |     scout_sources     |              |    scouted_signals    |
       +-----------------------+              +-----------------------+
       | PK | id (UUID)        |              | PK | id (UUID)        |
       |    | channel_name     |<---+         | FK | source_id (UUID) |
       |    | is_active        |    |         |    | original_post_id |
       |    | scouted_at       |    +--------o|    | title            |
       +-----------------------+              |    | original_title   |
                                              |    | category         |
                                              |    | summary          |
                                              |    | pain_score       |
                                              |    | source_url       |
                                              |    | action_item      |
                                              |    | is_logged        |
                                              |    | created_at       |
                                              +-----------------------+
```

### Table 1: `scout_sources`
Tracks configured ingestion feeds and the last time they were processed.
```sql
CREATE TABLE scout_sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    channel_name VARCHAR(64) UNIQUE NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    scouted_at TIMESTAMP WITH TIME ZONE DEFAULT NULL
);

CREATE INDEX idx_sources_active ON scout_sources(is_active);
```

### Table 2: `scouted_signals`
Stores the validated, structured opportunity insights parsed by the Signal Classifier node.
```sql
CREATE TABLE scouted_signals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id UUID NOT NULL REFERENCES scout_sources(id) ON DELETE CASCADE,
    original_post_id VARCHAR(64) UNIQUE NOT NULL,
    title VARCHAR(256) NOT NULL,
    original_title TEXT NOT NULL,
    category VARCHAR(64) NOT NULL CHECK (category IN ('Workflow Friction', 'How-To Wall')),
    summary TEXT NOT NULL,
    pain_score INT NOT NULL CHECK (pain_score BETWEEN 1 AND 10),
    source_url TEXT NOT NULL,
    action_item TEXT NOT NULL,
    is_logged BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_signals_original ON scouted_signals(original_post_id);
CREATE INDEX idx_signals_filtering ON scouted_signals(category, pain_score);
```

---

## 4. HUD Information Architecture (IA)

The frontend Command Dashboard is built around the **Y2K Neo-Brutalist / Techy** aesthetic. It prioritizes information density and zero-blur, high-contrast layouts.

```text
+-----------------------------------------------------------------------------------+
| [SYSTEM: ACTIVE]            [LATENCY: 42ms]           [DB: OK]      [SCAN: 18:00] | <- Top Status Bar
+-----------------------------------------------------------------------------------+
| Channel Toggles: [x] r/solopreneur   [x] r/freelance   [ ] r/askmarketing         | <- Source Selector
+-----------------------------------------------------------------------------------+
|  [ START NEW SCAN ]                  [ MANUAL HUD REFRESH ]                       | <- Control Deck
+-----------------------------------------------------------------------------------+
| Filters: [ ALL SIGNALS ]         [🟠 WORKFLOW FRICTION]      [🔵 HOW-TO WALLS]    | <- Filter System
+-----------------------------------------------------------------------------------+
|                                                                                   |
|  +-----------------------------------+     +-----------------------------------+  |
|  | [🟠 WORKFLOW FRICTION] [PAIN: 9/10]|     | [🔵 HOW-TO WALL]    [PAIN: 8/10]  |  |
|  | Title: Clunky Invoice Processing  |     | Title: OAuth In NextJS is Hard    |  |
|  |                                   |     |                                   |  |
|  | Summary: Freelancers spend hours  |     | Summary: Junior web developers    |  |
|  | manually drafting PDF invoices.  |     | struggle with configuring Auth.   |  |
|  |                                   |     |                                   |  |
|  | Action: Build automated invoice   |     | Action: Create a step-by-step     |  |
|  | generation hook in SoloSuccess.   |     | NextJS authentication guide.      |  |
|  |                                   |     |                                   |  |
|  | [Source Link]      [ SAVE TO LOG ]|     | [Source Link]      [ SAVE TO LOG ]|  |
|  +-----------------------------------+     +-----------------------------------+  | <- Card Grid
|                                                                                   |
+-----------------------------------------------------------------------------------+
```

### Visual Specifications (Y2K Neo-Brutalist Design Tokens)
* **Base Canvas Color:** Matte Black (`#0B0B0B`)
* **Workflow Friction Highlight:** Signal Orange (`#FF5C00`) — used for card borders, category tags, and high-priority alarms.
* **How-To Wall Highlight:** Electric Cyan (`#00F0FF`) — used for card borders, category tags, active scan lines, and status indicators.
* **Structural Borders:** 1.5px to 2px solid neon lines with flat, hard-offset box shadows (no blur) to emphasize clean grid spacing.
