"""
FastAPI application for phishing detection service.
Provides REST API endpoints for URL scanning, history, and metrics.
"""

import logging
import os
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, Depends, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker, Session
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from backend.app.features.extractor import URLFeatureExtractor
from backend.app.models.predictor import get_predictor
from backend.app.models.schemas import (
    ScanRequest,
    BulkScanRequest,
    ScanResponse,
    BulkScanResponse,
    ScanHistoryItem,
    PaginatedHistory,
    MetricsResponse,
    HealthResponse,
    FeatureImpact,
)
from backend.app.database.models import Base, ScanHistory

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL", "sqlite:///./phishing_detector.db"
)
API_VERSION = "1.0.0"
API_TITLE = "Phishing Shield"

# Initialize database
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create tables
Base.metadata.create_all(bind=engine)

# Feature extractor
feature_extractor = URLFeatureExtractor()

# Rate limiter
limiter = Limiter(key_func=get_remote_address)


def get_db():
    """Dependency to get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def risk_score_to_verdict(risk_score: int) -> str:
    """Convert risk score to verdict."""
    if risk_score < 30:
        return "safe"
    elif risk_score < 70:
        return "suspicious"
    else:
        return "phishing"


async def lifespan(app: FastAPI):
    """Startup and shutdown logic."""
    logger.info("Starting Phishing Shield API")
    logger.info(f"Database URL: {DATABASE_URL}")
    
    # Load predictor on startup
    predictor = get_predictor(threshold=0.55, whitelist_override=True)
    if not predictor.model_loaded:
        logger.warning("Model not loaded - predictions will fail")
    
    yield
    
    logger.info("Shutting down Phishing Shield API")


# Create app
app = FastAPI(
    title=API_TITLE,
    description="Production-grade phishing detection REST API",
    version=API_VERSION,
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add rate limiter to app
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, lambda request, exc: HTTPException(status_code=429, detail="Rate limit exceeded"))


@app.get("/", tags=["Health"])
@limiter.limit("100/minute")
async def root(request: Request):
    """Root endpoint."""
    return {
        "message": "Welcome to Phishing Shield",
        "version": API_VERSION,
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"], response_model=HealthResponse)
@limiter.limit("100/minute")
async def health_check(request: Request, db: Session = Depends(get_db)):
    """Check API health status."""
    predictor = get_predictor()
    
    # Check database
    try:
        db.query(func.count(ScanHistory.id)).scalar()
        db_connected = True
    except Exception as e:
        logger.error(f"Database connection failed: {str(e)}")
        db_connected = False
    
    status = "healthy" if predictor.model_loaded and db_connected else "degraded"
    
    return HealthResponse(
        status=status,
        model_loaded=predictor.model_loaded,
        database_connected=db_connected,
        version=API_VERSION,
        timestamp=datetime.utcnow(),
    )


@app.post("/api/scan", tags=["Scanning"], response_model=ScanResponse)
@limiter.limit("20/minute")
async def scan_url(
    request: Request,
    scan_request: ScanRequest,
    db: Session = Depends(get_db),
) -> ScanResponse:
    """
    Scan a single URL for phishing risk.

    - **url**: URL to scan (required)

    Returns risk score (0-100), verdict, confidence, and top features.
    """
    start_time = time.time()
    scan_id = str(uuid.uuid4())
    url = scan_request.url

    try:
        logger.info(f"Scanning URL: {url}")
        
        # Extract features
        features_dict = await run_in_threadpool(feature_extractor.extract, url)
        
        # Get predictor
        predictor = get_predictor()
        if not predictor.model_loaded:
            raise HTTPException(status_code=503, detail="Model not loaded")
        
        # Predict
        prediction, prob_phishing, explanations = await run_in_threadpool(predictor.predict_single, features_dict)
        
        # Calculate risk score (0-100)
        risk_score = int(prob_phishing * 100)
        verdict = risk_score_to_verdict(risk_score)
        
        # Format SHAP explanations
        top_features = []
        total_impact = sum(abs(e.get("shap_value", 0)) for e in explanations)
        
        for explanation in explanations[:5]:
            # Determine direction based on SHAP value
            shap_val = explanation.get("shap_value", 0)
            if shap_val > 0:
                direction = "phishing"
            elif shap_val < 0:
                direction = "legitimate"
            else:
                direction = "neutral"
            
            # Normalize impact to 0-1
            impact = abs(shap_val) / total_impact if total_impact > 0 else 0
            
            top_features.append(
                FeatureImpact(
                    feature=explanation["feature"],
                    value=explanation["value"],
                    impact=impact,
                    direction=direction,
                )
            )
        
        processing_time_ms = (time.time() - start_time) * 1000
        
        # Create response
        response = ScanResponse(
            url=url,
            risk_score=risk_score,
            verdict=verdict,
            confidence=prob_phishing,
            top_features=top_features,
            scan_id=scan_id,
            scanned_at=datetime.utcnow(),
            processing_time_ms=processing_time_ms,
        )
        
        # Store in database
        try:
            scan_record = ScanHistory(
                scan_id=scan_id,
                url=url,
                risk_score=risk_score,
                verdict=verdict,
                confidence=prob_phishing,
                is_phishing=(prediction == 1),
                top_features=[f.dict() for f in top_features],
                all_features=features_dict,
                model_version=API_VERSION,
                processing_time_ms=processing_time_ms,
            )
            db.add(scan_record)
            db.commit()
            logger.info(f"Scan stored with ID: {scan_id}")
        except Exception as e:
            logger.error(f"Failed to store scan in database: {str(e)}")
            db.rollback()
        
        logger.info(f"Scan complete - Risk: {risk_score}, Verdict: {verdict}")
        return response
        
    except ValueError as e:
        logger.error(f"Invalid URL: {str(e)}")
        raise HTTPException(status_code=400, detail=f"Invalid URL: {str(e)}")
    except Exception as e:
        logger.error(f"Scan failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Scan failed: {str(e)}")


@app.post("/api/bulk-scan", tags=["Scanning"], response_model=BulkScanResponse)
@limiter.limit("10/minute")
async def bulk_scan(
    request: Request,
    bulk_request: BulkScanRequest,
    db: Session = Depends(get_db),
) -> BulkScanResponse:
    """
    Scan multiple URLs in batch (max 50).

    Returns array of scan results with aggregated statistics.
    """
    start_time = time.time()
    urls = bulk_request.urls
    
    if len(urls) > 50:
        raise HTTPException(status_code=400, detail="Maximum 50 URLs per request")
    
    logger.info(f"Bulk scanning {len(urls)} URLs")
    
    results = []
    phishing_count = 0
    safe_count = 0
    suspicious_count = 0
    
    # Scan each URL
    for url in urls:
        try:
            scan_response = await scan_url(
                request,
                db=db,
            )
            results.append(scan_response)
            
            # Count by verdict
            if scan_response.verdict == "phishing":
                phishing_count += 1
            elif scan_response.verdict == "safe":
                safe_count += 1
            else:
                suspicious_count += 1
                
        except HTTPException:
            # Continue with next URL on individual scan failure
            continue
        except Exception as e:
            logger.error(f"Error scanning URL {url}: {str(e)}")
            continue
    
    processing_time_ms = (time.time() - start_time) * 1000
    
    return BulkScanResponse(
        results=results,
        total_processed=len(results),
        phishing_count=phishing_count,
        safe_count=safe_count,
        suspicious_count=suspicious_count,
        processing_time_ms=processing_time_ms,
    )


@app.get("/api/history", tags=["History"], response_model=PaginatedHistory)
@limiter.limit("50/minute")
async def get_history(
    request: Request,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> PaginatedHistory:
    """
    Get paginated scan history.

    - **limit**: Number of items per page (default: 20, max: 100)
    - **offset**: Pagination offset (default: 0)
    """
    try:
        # Get total count
        total = db.query(func.count(ScanHistory.id)).scalar()
        
        # Get paginated results
        scans = (
            db.query(ScanHistory)
            .order_by(ScanHistory.scanned_at.desc())
            .limit(limit)
            .offset(offset)
            .all()
        )
        
        items = [
            ScanHistoryItem(
                scan_id=scan.scan_id,
                url=scan.url,
                risk_score=scan.risk_score,
                verdict=scan.verdict,
                scanned_at=scan.scanned_at,
            )
            for scan in scans
        ]
        
        has_more = (offset + limit) < total
        
        return PaginatedHistory(
            items=items,
            total=total,
            limit=limit,
            offset=offset,
            has_more=has_more,
        )
        
    except Exception as e:
        logger.error(f"Failed to retrieve history: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve history")


@app.get("/api/metrics", tags=["Metrics"], response_model=MetricsResponse)
@limiter.limit("50/minute")
async def get_metrics(request: Request) -> MetricsResponse:
    """
    Get model performance metrics on training set.

    Returns accuracy, precision, recall, F1, and AUC-ROC scores.
    """
    predictor = get_predictor()
    metrics = predictor.get_metrics()
    
    if not metrics:
        raise HTTPException(status_code=503, detail="Metrics not available")
    
    return MetricsResponse(
        accuracy=metrics.get("accuracy", 0),
        precision=metrics.get("precision", 0),
        recall=metrics.get("recall", 0),
        f1_score=metrics.get("f1_score", 0),
        auc_roc=metrics.get("auc_roc", 0),
        confusion_matrix=metrics.get("confusion_matrix", {}),
    )


@app.get("/api/stats", tags=["Statistics"])
@limiter.limit("50/minute")
async def get_stats(request: Request, db: Session = Depends(get_db)):
    """Get scan statistics."""
    try:
        total_scans = db.query(func.count(ScanHistory.id)).scalar()
        phishing_detected = db.query(func.count(ScanHistory.id)).filter(
            ScanHistory.verdict == "phishing"
        ).scalar()
        avg_risk_score = db.query(func.avg(ScanHistory.risk_score)).scalar()
        
        return {
            "total_scans": total_scans or 0,
            "phishing_detected": phishing_detected or 0,
            "phishing_percentage": (
                (phishing_detected / total_scans * 100) if total_scans else 0
            ),
            "average_risk_score": round(avg_risk_score or 0, 2),
        }
    except Exception as e:
        logger.error(f"Failed to get stats: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get stats")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
    )
