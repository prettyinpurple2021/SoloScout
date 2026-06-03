import os
import time
import logging
import json
from datetime import datetime, timezone
import requests
from sqlalchemy.orm import Session

from google.adk import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from app.database import SessionLocal, ScoutSource, ScoutedSignal
from app.cache import is_duplicate, register_post
from app.agent import root_agent, SignalListModel

logger = logging.getLogger("soloscout.scheduler")
logging.basicConfig(level=logging.INFO)

# Global status indicator for HUD
SYSTEM_STATUS = "ACTIVE"  # Can be ACTIVE, PROCESSING, NODE PAUSED, or ERROR
LAST_SCAN_TIME = None

# Create a global ADK Runner with an in-memory session service
session_service = InMemorySessionService()
adk_runner = Runner(agent=root_agent, app_name="soloscout", session_service=session_service)


def clean_llm_json(text: str) -> str:
    """Strips markdown code blocks from the generated LLM response."""
    cleaned = text.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    elif cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    return cleaned.strip()


def fetch_subreddit_posts(subreddit: str) -> list[dict]:
    """Fetches up to 10 recent posts from a public subreddit JSON feed with exponential backoff on HTTP 429."""
    url = f"https://www.reddit.com/{subreddit}/new.json?limit=10"
    headers = {
        "User-Agent": "SoloScout/1.0.0 (by /u/SoloSuccess) Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    }
    
    backoffs = [5.0, 10.0, 20.0, 40.0]
    global SYSTEM_STATUS
    
    for attempt, delay in enumerate(backoffs):
        try:
            logger.info(f"Fetching posts from {subreddit} (attempt {attempt + 1})...")
            r = requests.get(url, headers=headers, timeout=10)
            
            if r.status_code == 200:
                SYSTEM_STATUS = "ACTIVE"
                data = r.json()
                children = data.get("data", {}).get("children", [])
                logger.info(f"Successfully retrieved {len(children)} posts from {subreddit}.")
                return children
            
            elif r.status_code in [429, 403]:
                logger.warning(f"HTTP {r.status_code} detected on {subreddit}. Attempting exponential backoff in {delay}s...")
                SYSTEM_STATUS = "NODE PAUSED"
                time.sleep(delay)
            else:
                logger.error(f"Failed to fetch {subreddit}. HTTP {r.status_code}")
                SYSTEM_STATUS = "ERROR"
                break
                
        except Exception as e:
            logger.error(f"Error fetching {subreddit}: {e}")
            SYSTEM_STATUS = "ERROR"
            time.sleep(delay)
            
    logger.error(f"Ingestion throttled or blocked for {subreddit}. Pausing node.")
    SYSTEM_STATUS = "NODE PAUSED"
    return []


def run_cognitive_pipeline(post_id: str, title: str, selftext: str, author: str, permalink: str, created_utc: float) -> list[dict]:
    """Passes a single post through the ADK 2.0 Graph Workflow to identify opportunities."""
    url = f"https://www.reddit.com{permalink}" if permalink.startswith("/") else permalink
    timestamp_iso = datetime.fromtimestamp(created_utc, tz=timezone.utc).isoformat()
    
    # Prompt compiling raw Reddit thread details
    prompt = f"""Analyze this public forum thread for real-world user frustrations:
Post ID: {post_id}
Title: {title}
Author: {author}
URL: {url}
Body Text:
{selftext}
"""
    try:
        # Build types.Content and run the ADK pipeline
        message = types.Content(parts=[types.Part.from_text(text=prompt)], role="user")
        
        # We run the runner with a unique session ID per post to prevent cross-contamination
        events = adk_runner.run(user_id="soloscout_worker", session_id=f"session_{post_id}", new_message=message)
        
        full_content = ""
        for event in events:
            if event.content:
                full_content += event.content
                
        if not full_content.strip():
            logger.info(f"Post {post_id} was classified as noise or generated empty output.")
            return []
            
        clean_json = clean_llm_json(full_content)
        parsed = json.loads(clean_json)
        
        # Pydantic validation
        validated = SignalListModel.model_validate(parsed)
        signals = []
        for sig in validated.signals:
            # Enforce constraints and add back metadata
            signals.append({
                "original_post_id": post_id,
                "title": sig.title[:255] if sig.title else "Niche Opportunity",
                "original_title": title,
                "category": sig.category if sig.category in ["Workflow Friction", "How-To Wall"] else "Workflow Friction",
                "summary": sig.summary,
                "pain_score": max(1, min(10, sig.pain_score)),
                "source_url": url,
                "action_item": sig.action_item,
                "timestamp": timestamp_iso
            })
        return signals
        
    except Exception as e:
        logger.error(f"Error running cognitive pipeline for post {post_id}: {e}")
        return []


def run_ingestion_pipeline(db: Session, target_sources: list[str] = None) -> int:
    """Queries active sources, processes posts, deduplicates, rate limits, and saves signals to DB."""
    global SYSTEM_STATUS, LAST_SCAN_TIME
    SYSTEM_STATUS = "PROCESSING"
    
    # Retrieve sources from database
    query = db.query(ScoutSource).filter(ScoutSource.is_active == True)
    if target_sources:
        query = query.filter(ScoutSource.channel_name.in_(target_sources))
    active_sources = query.all()
    
    if not active_sources:
        logger.info("No active sources to process.")
        SYSTEM_STATUS = "ACTIVE"
        return 0
        
    total_new_signals = 0
    
    for source in active_sources:
        posts = fetch_subreddit_posts(source.channel_name)
        if not posts:
            continue
            
        # Filter non-duplicates
        non_duplicates = []
        for p in posts:
            p_data = p.get("data", {})
            post_id = f"t3_{p_data.get('id')}"
            if not is_duplicate(post_id, db):
                non_duplicates.append(p_data)
                
        logger.info(f"Found {len(non_duplicates)} unique, non-duplicate posts out of {len(posts)} retrieved for {source.channel_name}.")
        
        processed_count = 0
        for post in non_duplicates:
            post_id = f"t3_{post.get('id')}"
            title = post.get("title", "")
            selftext = post.get("selftext", "")
            author = post.get("author", "anonymous")
            permalink = post.get("permalink", "")
            created_utc = post.get("created_utc", time.time())
            
            # Execute live pipeline
            signals = run_cognitive_pipeline(
                post_id=post_id,
                title=title,
                selftext=selftext,
                author=author,
                permalink=permalink,
                created_utc=created_utc
            )
            
            # Save gold signals to DB
            for sig in signals:
                new_signal = ScoutedSignal(
                    source_id=source.id,
                    original_post_id=sig["original_post_id"],
                    title=sig["title"],
                    original_title=sig["original_title"],
                    category=sig["category"],
                    summary=sig["summary"],
                    pain_score=sig["pain_score"],
                    source_url=sig["source_url"],
                    action_item=sig["action_item"],
                    is_logged=False
                )
                db.add(new_signal)
                total_new_signals += 1
                logger.info(f"Logged Gold Opportunity Signal: {sig['title']} (Pain Score: {sig['pain_score']})")
                
            # Register in sliding window cache
            register_post(post_id, db)
            db.commit()
            
            # The Waiter Rate-Limiter
            processed_count += 1
            if processed_count % 3 == 0 and processed_count < len(non_duplicates):
                logger.info("The Waiter: Pausing 5.0 seconds after processing 3 records to prevent downstream strain.")
                time.sleep(5.0)
                
        # Update source scanned at timestamp
        source.scouted_at = datetime.now(timezone.utc)
        db.commit()
        
    LAST_SCAN_TIME = datetime.now(timezone.utc).isoformat()
    SYSTEM_STATUS = "ACTIVE"
    return total_new_signals


def run_continuous_scheduler():
    """Background loop that runs the ingestion pipeline every 60 minutes."""
    logger.info("Starting continuous background scheduler (interval: 60 minutes)...")
    while True:
        db = SessionLocal()
        try:
            logger.info("Initiating scheduled ingestion pipeline run...")
            run_ingestion_pipeline(db)
        except Exception as e:
            logger.error(f"Scheduler exception occurred: {e}")
        finally:
            db.close()
            
        # Sleep for 60 minutes
        logger.info("Sleeping for 60 minutes...")
        time.sleep(3600)
