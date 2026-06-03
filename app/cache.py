import os
import logging
from datetime import datetime, timedelta, timezone
import redis
from app.database import ScoutedSignal

logger = logging.getLogger("soloscout.cache")

# Redis configuration from environment variables
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_DB = int(os.getenv("REDIS_DB", 0))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)

_redis_client = None
_redis_available = True

def get_redis_client():
    global _redis_client, _redis_available
    if not _redis_available:
        return None
    if _redis_client is None:
        try:
            _redis_client = redis.Redis(
                host=REDIS_HOST,
                port=REDIS_PORT,
                db=REDIS_DB,
                password=REDIS_PASSWORD,
                socket_connect_timeout=2.0,
                decode_responses=True
            )
            # Ping to test connection
            _redis_client.ping()
            logger.info("Successfully connected to Redis for deduplication.")
        except Exception as e:
            logger.warning(f"Redis is unreachable: {e}. Falling back to Database index lookup.")
            _redis_client = None
            _redis_available = False
    return _redis_client

def is_duplicate(post_id: str, db) -> bool:
    """Checks if a post ID is a duplicate within a 24-hour sliding window.
    
    Tries Redis first. If Redis is down, falls back to direct query on database.
    """
    key = f"soloscout:post:{post_id}"
    client = get_redis_client()
    
    if client is not None:
        try:
            # Check if key exists
            if client.exists(key):
                logger.debug(f"Duplicate post detected in Redis: {post_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Redis lookup failed, falling back to database: {e}")
            # Do not disable Redis forever, but fall through to database lookup
            
    # Fallback: database query
    try:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
        exists = db.query(ScoutedSignal).filter(
            ScoutedSignal.original_post_id == post_id,
            ScoutedSignal.created_at >= cutoff
        ).first() is not None
        if exists:
            logger.debug(f"Duplicate post detected in Database: {post_id}")
            return True
        return False
    except Exception as e:
        logger.error(f"Database duplicate check failed: {e}")
        # If database check also fails, return False (assume not a duplicate to prevent silencing errors, but log it)
        return False

def register_post(post_id: str, db) -> bool:
    """Registers a processed post in the deduplication layer.
    
    Sets a 24-hour expiration in Redis if available.
    """
    key = f"soloscout:post:{post_id}"
    client = get_redis_client()
    
    if client is not None:
        try:
            # Set key with 24-hour (86400 seconds) expiration
            client.setex(key, 86400, "1")
            return True
        except Exception as e:
            logger.error(f"Failed to write to Redis: {e}")
            
    # If Redis is unavailable, the record is written to database,
    # and future calls to is_duplicate will find it there.
    return True
