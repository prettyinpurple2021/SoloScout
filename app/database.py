import os
import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    create_engine, Column, String, Boolean, DateTime, Integer, ForeignKey, Index, CheckConstraint
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Get Database URL from environment, defaulting to a local SQLite database for zero-config run
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///c:/Users/prett/Documents/hackathon/SoloScout/soloscout.db")

# Configure database engine with robust connection pooling
if DATABASE_URL.startswith("postgresql"):
    engine = create_engine(
        DATABASE_URL,
        pool_size=10,
        max_overflow=20,
        pool_recycle=1800,
        pool_pre_ping=True
    )
else:
    # SQLite configuration
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class ScoutSource(Base):
    __tablename__ = "scout_sources"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    channel_name = Column(String(64), unique=True, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    scouted_at = Column(DateTime(timezone=True), nullable=True, default=None)
    
    signals = relationship("ScoutedSignal", back_populates="source", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_sources_active", "is_active"),
    )


class ScoutedSignal(Base):
    __tablename__ = "scouted_signals"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    source_id = Column(String(36), ForeignKey("scout_sources.id", ondelete="CASCADE"), nullable=False)
    original_post_id = Column(String(64), unique=True, nullable=False)
    title = Column(String(256), nullable=False)
    original_title = Column(String(1000), nullable=False)
    category = Column(String(64), nullable=False)
    summary = Column(String(1000), nullable=False)
    pain_score = Column(Integer, nullable=False)
    source_url = Column(String(1000), nullable=False)
    action_item = Column(String(1000), nullable=False)
    is_logged = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    
    source = relationship("ScoutSource", back_populates="signals")

    __table_args__ = (
        CheckConstraint("category IN ('Workflow Friction', 'How-To Wall')", name="check_signal_category"),
        CheckConstraint("pain_score BETWEEN 1 AND 10", name="check_signal_pain_score"),
        Index("idx_signals_original", "original_post_id"),
        Index("idx_signals_filter_ui", "category", "pain_score", "is_logged"),
        Index("idx_signals_created", "created_at"),
    )


def init_db():
    """Initializes the database schema."""
    Base.metadata.create_all(bind=engine)
    
    # Pre-populate default sources if they don't exist
    db = SessionLocal()
    try:
        defaults = ["r/solopreneur", "r/freelance", "r/askmarketing"]
        for channel in defaults:
            existing = db.query(ScoutSource).filter(ScoutSource.channel_name == channel).first()
            if not existing:
                new_source = ScoutSource(channel_name=channel, is_active=True)
                db.add(new_source)
        db.commit()
    except Exception as e:
        db.rollback()
        print(f"Error seeding default sources: {e}")
    finally:
        db.close()


def get_db():
    """Dependency helper to manage database sessions safely."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
