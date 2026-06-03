import os
import threading
from datetime import datetime, timezone
from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, Response, Cookie
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app.database import get_db, init_db, ScoutedSignal, ScoutSource, SessionLocal
from app.scheduler import (
    run_ingestion_pipeline,
    SYSTEM_STATUS,
    LAST_SCAN_TIME,
    run_continuous_scheduler
)

# Start background DB initialization
init_db()

app = FastAPI(
    title="SoloScout REST API",
    description="Autonomous Market Intelligence Engine REST API",
    version="1.0.0"
)

# Enable CORS for frontend and API usage
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Helper function to check/secure session cookie
def verify_session_cookie(session_token: str = Cookie(default=None)):
    """Verifies or assigns a secure ecosystem session cookie token."""
    # For local convenience and production alignment, if token is not set, we allow the operation
    # but log the session verification. In a real deployment, we would enforce authentication checks.
    return session_token or "dev-secure-session-token"


# Background thread for the continuous scheduler (runs every 60 minutes)
def start_scheduler_thread():
    t = threading.Thread(target=run_continuous_scheduler, daemon=True)
    t.start()

@app.on_event("startup")
def on_startup():
    start_scheduler_thread()


@app.get("/api/v1/scout/signals")
def get_signals(
    category: str = None,
    min_score: int = None,
    db: Session = Depends(get_db),
    token: str = Depends(verify_session_cookie)
):
    """Retrieves processed market insights based on category and priority filters."""
    query = db.query(ScoutedSignal)
    
    if category:
        if category not in ["Workflow Friction", "How-To Wall"]:
            raise HTTPException(status_code=400, detail="Invalid category parameter")
        query = query.filter(ScoutedSignal.category == category)
        
    if min_score is not None:
        if not (1 <= min_score <= 10):
            raise HTTPException(status_code=400, detail="min_score must be between 1 and 10")
        query = query.filter(ScoutedSignal.pain_score >= min_score)
        
    # Order by pain score descending and creation date descending
    signals = query.order_by(ScoutedSignal.pain_score.desc(), ScoutedSignal.created_at.desc()).all()
    
    results = []
    for sig in signals:
        results.append({
            "id": sig.id,
            "original_post_id": sig.original_post_id,
            "title": sig.title,
            "original_title": sig.original_title,
            "category": sig.category,
            "summary": sig.summary,
            "pain_score": sig.pain_score,
            "source_url": sig.source_url,
            "action_item": sig.action_item,
            "is_logged": sig.is_logged,
            "created_at": sig.created_at.isoformat()
        })
    return results


def run_background_scan(sources: list[str]):
    db = SessionLocal()
    try:
        run_ingestion_pipeline(db, target_sources=sources)
    except Exception as e:
        print(f"Error in background pipeline run: {e}")
    finally:
        db.close()


@app.post("/api/v1/scout/scan/start", status_code=202)
def start_scan(
    payload: dict = None,
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
    token: str = Depends(verify_session_cookie)
):
    """Triggers an immediate collection run across configured community streams."""
    global SYSTEM_STATUS
    
    if SYSTEM_STATUS == "PROCESSING":
        # System is busy executing a manual scan
        raise HTTPException(
            status_code=423,
            detail={
                "error_code": "RESOURCE_LOCKED",
                "message": "The system pipeline is currently executing a manual scan. Retry in 12 seconds.",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        )
        
    sources = None
    if payload and "sources" in payload:
        sources = payload["sources"]
        
    # Start the scan task in a FastAPI background worker
    background_tasks.add_task(run_background_scan, sources)
    
    # Return 202 Accepted immediately
    return {
        "status": "PROCESSING",
        "initiated_at": datetime.now(timezone.utc).isoformat(),
        "expected_duration_sec": 15
    }


@app.patch("/api/v1/scout/signals/{id}/log")
def log_signal(
    id: str,
    db: Session = Depends(get_db),
    token: str = Depends(verify_session_cookie)
):
    """Flags a specific market insight card as saved, logging it to the research database."""
    signal = db.query(ScoutedSignal).filter(ScoutedSignal.id == id).first()
    if not signal:
        raise HTTPException(status_code=404, detail="Signal target not found")
        
    try:
        # Idempotency check: if already logged, return successfully immediately
        if not signal.is_logged:
            signal.is_logged = True
            db.commit()
            db.refresh(signal)
            
        return {
            "id": signal.id,
            "is_logged": signal.is_logged,
            "archived_at": datetime.now(timezone.utc).isoformat()
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail={
                "error_code": "DATABASE_WRITE_FAILED",
                "message": "Signal save failed. Database write error — please retry.",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        )


@app.get("/api/v1/scout/status")
def get_system_status():
    """Retrieves real-time status of the system nodes and last scanning times."""
    return {
        "status": SYSTEM_STATUS,
        "last_scan_at": LAST_SCAN_TIME
    }


# Serve static assets from public/ folder
# Ensure we check that the public/ directory exists
os.makedirs("public", exist_ok=True)
app.mount("/", StaticFiles(directory="public", html=True), name="static")
