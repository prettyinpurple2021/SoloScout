# Implementation Plan: Fix ADK Pipeline Inconsistencies

## Objective
Fix runtime errors and inconsistencies in the SoloScout ADK Graph Workflow by aligning data models, model versions, and tool implementations.

## Key Files & Context
- `app/agent.py`: Contains the core agent definitions and data schema.
- `app/mcp_tools.py`: Contains the actual implementations of the tools.
- `app/scheduler.py`: Calls the agent and expects specific data structures.

## Implementation Steps
1. **Update LLM Model Versions:**
   - In `app/agent.py`, change the model in `scout_agent` and `noise_classifier` from `gemini-3.5-flash` to `gemini-1.5-flash` as specified in the project documentation.
2. **Fix Data Schema (`SignalModel`):**
   - In `app/agent.py`, add a `summary` field to the `SignalModel` class to match the database schema and scheduler expectations: `summary: str = Field(description="A brief description of the signal.")`
3. **Link Tool Implementations:**
   - In `app/agent.py`, remove the dummy `trends_search` and `web_scraper` functions.
   - Import the actual tool implementations from `app.mcp_tools`: `from app.mcp_tools import trends_search, web_scraper`
4. **Update BucketerNode Output:**
   - In `app/agent.py`, update the `structured_output` dictionary in `BucketerNode.execute` to include a `summary` field.

## Verification & Testing
- Run `uv run pytest tests/unit` to ensure no syntax or basic logic errors exist.
- Trigger a manual scan via the API (`POST /api/v1/scout/scan/start`) and verify in the logs that the pipeline completes without `AttributeError` or `ValueError` related to the data schema or missing tools.