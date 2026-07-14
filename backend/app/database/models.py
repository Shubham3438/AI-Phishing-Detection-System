from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, JSON
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class ScanHistory(Base):
    """SQLAlchemy model for persisting scan history to SQLite."""
    __tablename__ = "scan_history"
    
    id = Column(Integer, primary_key=True, index=True)
    scan_id = Column(String, unique=True, index=True)
    url = Column(String, index=True)
    risk_score = Column(Integer)
    verdict = Column(String)
    confidence = Column(Float)
    is_phishing = Column(Boolean)
    top_features = Column(JSON)
    all_features = Column(JSON)
    model_version = Column(String)
    processing_time_ms = Column(Float)
    scanned_at = Column(DateTime, default=datetime.utcnow)