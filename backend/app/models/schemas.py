"""
Pydantic models for request/response validation.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any

from pydantic import BaseModel, HttpUrl, Field


class FeatureImpact(BaseModel):
    """SHAP feature importance for a single feature."""

    feature: str = Field(..., description="Feature name")
    value: float = Field(..., description="Feature value in the URL")
    impact: float = Field(..., description="SHAP impact value (0.0-1.0)")
    direction: str = Field(
        ..., description="Direction of impact: 'phishing', 'legitimate', or 'neutral'"
    )


class ScanRequest(BaseModel):
    """Request model for URL scanning."""

    url: str = Field(..., description="URL to scan")


class BulkScanRequest(BaseModel):
    """Request model for bulk URL scanning."""

    urls: List[str] = Field(
        ..., description="List of URLs to scan (max 50)", max_items=50
    )


class ScanResponse(BaseModel):
    """Response model for URL scan result."""

    url: str = Field(..., description="The URL that was scanned")
    risk_score: int = Field(
        ..., description="Risk score from 0-100 (higher = more phishing risk)"
    )
    verdict: str = Field(
        ..., description="Classification verdict: 'safe', 'suspicious', or 'phishing'"
    )
    confidence: float = Field(
        ..., description="Model confidence in the prediction (0.0-1.0)"
    )
    top_features: List[FeatureImpact] = Field(
        ..., description="Top 5 SHAP features influencing the decision"
    )
    scan_id: str = Field(..., description="Unique scan identifier (UUID)")
    scanned_at: datetime = Field(..., description="Timestamp of when scan was performed")
    processing_time_ms: float = Field(
        ..., description="Time taken to process the scan in milliseconds"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "url": "https://example.com",
                "risk_score": 87,
                "verdict": "phishing",
                "confidence": 0.94,
                "top_features": [
                    {
                        "feature": "has_sensitive_words",
                        "value": 1.0,
                        "impact": 0.32,
                        "direction": "phishing",
                    },
                    {
                        "feature": "suspicious_tld",
                        "value": 1.0,
                        "impact": 0.28,
                        "direction": "phishing",
                    },
                ],
                "scan_id": "550e8400-e29b-41d4-a716-446655440000",
                "scanned_at": "2024-01-15T10:30:00Z",
                "processing_time_ms": 45.2,
            }
        }


class BulkScanResponse(BaseModel):
    """Response model for bulk scan results."""

    results: List[ScanResponse] = Field(..., description="List of scan results")
    total_processed: int = Field(..., description="Total URLs processed")
    phishing_count: int = Field(..., description="Number of phishing URLs detected")
    safe_count: int = Field(..., description="Number of safe URLs detected")
    suspicious_count: int = Field(..., description="Number of suspicious URLs detected")
    processing_time_ms: float = Field(
        ..., description="Total time to process all URLs in milliseconds"
    )


class ScanHistoryItem(BaseModel):
    """Response model for history items."""

    scan_id: str = Field(..., description="Unique scan identifier")
    url: str = Field(..., description="The scanned URL")
    risk_score: int = Field(..., description="Risk score 0-100")
    verdict: str = Field(..., description="Verdict: safe/suspicious/phishing")
    scanned_at: datetime = Field(..., description="When the scan was performed")


class PaginatedHistory(BaseModel):
    """Response model for paginated history results."""

    items: List[ScanHistoryItem] = Field(..., description="Paginated scan results")
    total: int = Field(..., description="Total number of scans in database")
    limit: int = Field(..., description="Number of items per page")
    offset: int = Field(..., description="Pagination offset")
    has_more: bool = Field(
        ..., description="Whether more results are available"
    )


class MetricsResponse(BaseModel):
    """Response model for model metrics."""

    accuracy: float = Field(..., description="Model accuracy on test set")
    precision: float = Field(..., description="Model precision")
    recall: float = Field(..., description="Model recall")
    f1_score: float = Field(..., description="F1 score")
    auc_roc: float = Field(..., description="AUC-ROC score")
    confusion_matrix: Dict[str, int] = Field(
        ..., description="Confusion matrix with TP, TN, FP, FN"
    )


class HealthResponse(BaseModel):
    """Response model for health check endpoint."""

    status: str = Field(..., description="Service status: 'healthy' or 'degraded'")
    model_loaded: bool = Field(..., description="Whether ML model is loaded")
    database_connected: bool = Field(..., description="Whether database is connected")
    version: str = Field(..., description="API version")
    timestamp: datetime = Field(..., description="Current server timestamp")
