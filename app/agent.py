import json
from pydantic import BaseModel, Field
from google.cloud.adk import Agent, BaseAgent, PauseNode, Gemini

# ==============================================================================
# PHASE 1: DATA SCHEMA DEFINITION (STRICT JSON COMPLIANCE)
# ==============================================================================
class SignalModel(BaseModel):
    title: str = Field(description="A 5-word summary of the problem.")
    category: str = Field(description="Must be exactly: 'Workflow Friction' or 'How-To Wall'.")
    summary: str = Field(description="A brief description of the signal.")
    pain_score: int = Field(description="An integer from 1 to 10 representing urgency.")
    action_item: str = Field(description="One sentence on what SoloSuccess should build to solve this.")

class SignalListModel(BaseModel):
    signals: list[SignalModel]

# ==============================================================================
# PHASE 2: MCP SENSES CONFIGURATION (THE HUNTING GROUNDS)
# ==============================================================================
# Import real tool implementations from mcp_tools module
from app.mcp_tools import trends_search, web_scraper

# ==============================================================================
# PHASE 3: THE 3-NODE SEQUENTIAL GRAPH PIPELINE
# ==============================================================================

# Node 1: The Scout Agent (Ingestion)
scout_agent = Agent(
    name="scout",
    model=Gemini(model="gemini-1.5-flash"),
    tools=[trends_search, web_scraper],
    instructions="""Act as the SoloScout Active Scout. Use the trends_search and web_scraper tools to hunt through the digital wilderness. You are looking for raw user frustrations, manual workarounds, and knowledge gaps."""
)

# Node 2: The Noise Classifier (Adversarial Filter)
noise_classifier = Agent(
    name="noise_classifier",
    model=Gemini(model="gemini-1.5-flash"),
    instructions="""You are the Noise Canceller. Analyze the raw signals from the Scout.
    IF post contains 'Self-Promotion' or external links THEN Discard.
    IF post is a 'Success Story' or 'Hiring Thread' THEN Discard.
    IF sentiment is purely 'Venting' without a specific problem THEN Discard.
    Pass ONLY the actionable 'Gold' signals forward."""
)

# Node 3: The Tactical Bucketer (Classification & Routing)
class BucketerNode(BaseAgent):
    name = "bucketer"
    
    def execute(self, state: dict) -> dict:
        # Enforcing our rigid data classification matrix directly in Python
        raw_signals = state.get("gold_signals", [])
        structured_output = []
        
        for text in raw_signals:
            # Rule A: Workflow Friction
            if any(keyword in text.lower() for keyword in ["manual", "time-consuming", "app for", "spreadsheet"]):
                category = "Workflow Friction" # Associated with Signal Orange #FF5C00
                
            # Rule B: How-To Wall
            elif any(keyword in text.lower() for keyword in ["how do i", "tutorial", "eli5", "where do i start"]):
                category = "How-To Wall" # Associated with Electric Cyan #00F0FF
            
            else:
                continue # Skip if it doesn't match our strict matrix
                
            # Formatting as our rigid Pydantic JSON payload
            structured_output.append({
                "title": "Generated 5-word summary", 
                "category": category,
                "summary": "Summarized version of the identified pain point.",
                "pain_score": 8, # Dynamic calculation via LLM scoring would execute here
                "action_item": "Specific SoloSuccess feature recommendation."
            })
            
        return {"validated_signals": structured_output}

bucketer_node = BucketerNode()

# Node 4: Human-In-The-Loop Governance (Safety)
# Pauses workflow and waits for the founder to explicitly click 'Acquire Target' in the HUD.
hitl_pause = PauseNode(name="hitl_approval_gate")

# ==============================================================================
# PHASE 4: THE ROOT COORDINATOR (GRAPH ORCHESTRATION)
# ==============================================================================
root_agent = Agent(
    name="soloscout",
    sub_agents=[scout_agent, noise_classifier, bucketer_node, hitl_pause],
    instructions="""Execute the pipeline sequentially: 
    1. Delegate to the 'scout' to find raw signals.
    2. Delegate to the 'noise_classifier' to filter out the 90% fluff.
    3. Delegate to the 'bucketer' to assign tactical tags and output the final JSON summary.
    4. Delegate to the 'hitl_approval_gate' to pause for founder authorization."""
)