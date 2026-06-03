# Coding Agent Guide

## Prerequisites

Install the CLI (one-time):

```bash
uv tool install google-agents-cli
```

---

## Development Phases

### Phase 1: Understand Requirements

Before writing any code, understand the project's requirements, constraints, and success criteria.

### Phase 2: Build and Implement

Implement agent logic in `app/`. Use `agents-cli playground` for interactive testing. Iterate based on user feedback.

### Phase 3: The Evaluation Loop (Main Iteration Phase)

Start with 1-2 eval cases, run `agents-cli eval generate`, then `agents-cli eval grade`, iterate by making changes and rerunning both commands until satisfied. Expect 5-10+ iterations. Once you have a baseline, reach for `agents-cli eval compare` (regression diffs), `agents-cli eval analyze` (cluster failure modes), and `agents-cli eval optimize` (auto-tune prompts). See the **Evaluation Guide** for metrics, dataset schema, LLM-as-judge config, and common gotchas.

### Phase 4: Pre-Deployment Tests

Run `uv run pytest tests/unit tests/integration`. Fix issues until all tests pass.

### Phase 5: Deploy to Dev

**Requires explicit human approval.** Run `agents-cli deploy` only after user confirms. See the **Deployment Guide** for details.

### Phase 6: Production Deployment

Ask the user: Option A (simple single-project) or Option B (full CI/CD pipeline with `agents-cli infra cicd`).

## Development Commands

| Command | Purpose |
| --------- | --------- |
| `agents-cli playground` | Interactive local testing |
| `uv run pytest tests/unit tests/integration` | Run unit and integration tests |
| `agents-cli eval dataset synthesize` | Synthesize multi-turn eval scenarios for your agent |
| `agents-cli eval generate` | Run agent on eval dataset, produce traces |
| `agents-cli eval grade` | Run agent evaluations on the traces |
| `agents-cli eval compare` | Compare two grade-results files (regression check) |
| `agents-cli eval analyze` | Cluster failure modes from grade results |
| `agents-cli eval metric list` | List built-in metrics available in the SDK |
| `agents-cli eval optimize` | Auto-tune agent prompts using eval data |
| `agents-cli lint` | Check code quality |
| `agents-cli infra single-project` | Set up project infrastructure (Terraform) |
| `agents-cli deploy` | Deploy to dev |
| `agents-cli scaffold enhance` | Add deployment target or CI/CD to project |
| `agents-cli scaffold upgrade` | Upgrade project to latest version |

---

## Operational Guidelines for Coding Agents

- **Code preservation**: Only modify code directly targeted by the user's request. Preserve all surrounding code, config values (e.g., `model`), comments, and formatting.
- **NEVER change the model** unless explicitly asked.
- **Model 404 errors**: Fix `GOOGLE_CLOUD_LOCATION` (e.g., `global` instead of `us-east1`), not the model name.
- **ADK tool imports**: Import the tool instance, not the module: `from google.adk.tools.load_web_page import load_web_page`
- **Run Python with `uv`**: `uv run python script.py`. Run `agents-cli install` first.
- **Stop on repeated errors**: If the same error appears 3+ times, fix the root cause instead of retrying.
- **Terraform conflicts** (Error 409): Use `terraform import` instead of retrying creation.

SoloScout Developer Context

## Project Overview

SoloScout is an autonomous Tactical Research Agent designed for the 2026 Google for Startups AI Agents Challenge. Its core mission is to solve "Signal Noise" for solo founders by hunting through the digital wilderness (Reddit, YouTube, niche forums) to identify high-intent market demand.

## Technical Architecture (ADK 2.0 Graph Workflow)

When generating or modifying code for this project, you must utilize the Google Cloud Agent Development Kit (ADK) 2.0 Graph Workflows rather than a simple chatbot prompt. The core pipeline consists of three specific nodes:

1. **The Scout Agent:** An LLM agent (powered by `gemini-1.5-flash`) that uses Model Context Protocol (MCP) tools to hunt for raw user frustrations.
2. **The Noise Classifier Agent:** A specialized node that filters out "junk" (memes, venting, self-promotion) and passes only actionable "Gold" signals to the next node.
3. **The Bucketer Node:** A deterministic Python function node that inspects the signal and assigns tactical tags.

## Data Classification Logic

All validated signals must be bucketed into one of two categories:

- **Signal Orange (Workflow Friction):** Struggles with manual, clunky, or time-consuming tasks (efficiency gaps).
- **Electric Cyan (The How-To Wall):** Knowledge gaps where users find current tutorials or documentation too complex.

## Tooling & External Integrations

The agent relies on MCP servers to act as its "senses". When configuring tools, integrate the following:

- **Trends MCP:** For real-time data from Reddit, YouTube, and X.
- **Firecrawl / Octoparse MCP:** For deep scraping of niche forums and app reviews.
- **Google Search Grounding:** To cross-reference discovered pain points with the live web.

## UI/UX Design System: "Agentic Tacticalism"

Any frontend code generated for the "Command Center" must adhere to the "Liquid Neo-Brutalism" aesthetic.

- **Base:** Matte Black (`#0B0B0B`).
- **Primary:** Electric Cyan (`#00F0FF`) for HUD borders, active scanning lines, and Knowledge Gap tags.
- **Action:** Signal Orange (`#FF5C00`) for alerts, selected targets, and Workflow Friction tags.
- **Styling:** Use high-contrast 1px to 2px borders and hard-offset shadows (no blur).

## Safety Constraints & "Red Line" List

- **Read-Only Scout:** The agent must NEVER post, reply, or interact with human users.

- **Privacy First:** Do not collect or store Personally Identifiable Information (PII).
- **HITL Approval:** Do not trigger irreversible actions without explicit Human-in-the-Loop (HITL) approval via an ADK 2.0 "Pause Node".
