import logging
import os
import json
from contextlib import asynccontextmanager
from typing import Dict, Any, List, Optional
import joblib
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl
import uvicorn
import shap
import redis.asyncio as redis

# Import your advanced feature extractor from the backend
from backend.app.features.extractor import URLFeatureExtractor

# ---------------------------------------------------------
# 1. Enterprise-Grade Logging & Schema Definitions
# ---------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

WHITELISTED_DOMAINS = {
    "google.com",
    "facebook.com",
    "amazon.com",
    "apple.com",
    "microsoft.com",
    "paypal.com",
    "netflix.com",
    "instagram.com",
    "twitter.com",
    "linkedin.com",
    "dropbox.com",
    "adobe.com",
    "yahoo.com",
    "ebay.com",
    "walmart.com",
    "chase.com",
    "wellsfargo.com",
    "bankofamerica.com",
    "citibank.com",
    "irs.gov",
    "github.com",
    "wikipedia.org",
    "reddit.com",
    "stackoverflow.com",
    "medium.com",
}

class ScanRequest(BaseModel):
    url: HttpUrl  # Pydantic strictly validates that this is a properly formed URL

class XAIExplanation(BaseModel):
    feature: str
    contribution: float

class ScanResponse(BaseModel):
    url: str
    verdict: str
    risk_score: float
    confidence: float
    features_extracted: int
    risk_indicators: Dict[str, float]
    xai_top_phishing_factors: List[XAIExplanation] = []
    xai_top_safe_factors: List[XAIExplanation] = []
    cached: bool = False

# ---------------------------------------------------------
# 2. Application Lifespan (Startup / Shutdown management)
# ---------------------------------------------------------
ml_models = {}
extractor = None
redis_client = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global extractor, redis_client
    logger.info("Initializing Advanced Phishing Detector API...")
    try:
        # 1. Initialize Redis Cache (Graceful degradation if Redis is not running)
        redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
        try:
            await redis_client.ping()
            logger.info("✅ Connected to Redis cache successfully.")
        except Exception as e:
            logger.warning(f"⚠️ Redis unavailable. Caching disabled. Details: {e}")
            redis_client = None

        # 2. Load ML Model
        # Prefer the trained backend feature model, then legacy fallback
        candidate_paths = [
            os.path.join("backend", "models", "model.pkl"),
            os.path.join("backend", "models", "random_forest.pkl"),
            "phishing_model.pkl",
        ]
        model_path = next((p for p in candidate_paths if os.path.exists(p)), None)
        if not model_path:
            raise FileNotFoundError("No ML model found. Please train the backend model first.")

        classifier = joblib.load(model_path)
        ml_models['classifier'] = classifier
        
        # 3. Initialize Explainable AI (SHAP TreeExplainer)
        try:
            ml_models['explainer'] = shap.TreeExplainer(classifier)
            logger.info("✅ SHAP TreeExplainer initialized for Explainable AI.")
        except Exception as e:
            logger.warning(f"⚠️ Failed to initialize SHAP explainer: {e}")

        # 4. Initialize Feature Extractor
        extractor = URLFeatureExtractor()
        logger.info(f"✅ Successfully loaded ML model from {model_path} and initialized Feature Extractor.")
    except Exception as e:
        logger.error(f"Failed to load ML models or extractor: {e}")
        logger.warning("Please ensure your model is trained and saved properly.")
    yield
    ml_models.clear()
    if redis_client:
        await redis_client.close()
    logger.info("Cleaned up ML models and shutting down.")

# ---------------------------------------------------------
# 3. API Setup & Middleware
# ---------------------------------------------------------
app = FastAPI(
    title="Advanced Phishing Detection API",
    description="Placement-ready Enterprise API for detecting malicious URLs using Machine Learning.",
    version="2.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------
# 4. API Endpoints
# ---------------------------------------------------------
@app.get("/health", tags=["System"])
async def health_check():
    """Health check endpoint to ensure API and ML model are running."""
    return {"status": "healthy", "model_loaded": "classifier" in ml_models}

@app.post("/api/scan", response_model=ScanResponse, tags=["Security"])
async def scan_url(request: ScanRequest):
    """Scans a single URL using the advanced feature extraction pipeline."""
    if "classifier" not in ml_models:
        raise HTTPException(status_code=503, detail="ML Model is currently unavailable.")

    target_url = str(request.url)
    
    # --- REDIS CACHE CHECK (SPEED OPTIMIZATION) ---
    if redis_client:
        try:
            cached_data = await redis_client.get(target_url)
            if cached_data:
                logger.info(f"⚡ Cache hit for URL: {target_url}")
                parsed_result = json.loads(cached_data)
                parsed_result["cached"] = True
                return ScanResponse(**parsed_result)
        except Exception as e:
            logger.error(f"Redis get error: {e}")
            
    model = ml_models["classifier"]
    explainer = ml_models.get("explainer")

    try:
        # 1. Advanced Feature Extraction
        features = extractor.extract(target_url)
        features_df = extractor.to_dataframe(features)

        # 2. Model Inference
        prediction = int(model.predict(features_df)[0])
        probabilities = model.predict_proba(features_df)[0]
        
        phishing_prob = float(probabilities[1])
        risk_score = round(phishing_prob * 100, 2)
        verdict = "Phishing Website Detected" if prediction == 1 else "Safe Website"

        # 3. Explainable AI (XAI) using SHAP
        top_phishing_factors = []
        top_safe_factors = []
        
        if explainer is not None:
            shap_values = explainer.shap_values(features_df)
            
            # Depending on sklearn/shap versions, this might be a list or 3D array
            if isinstance(shap_values, list):
                vals = shap_values[1][0]  # Phishing class (1), first instance (0)
            elif len(shap_values.shape) == 3:
                vals = shap_values[0, :, 1]
            else:
                vals = shap_values[0]
                
            feature_names = features_df.columns.tolist()
            contributions = list(zip(feature_names, vals))
            
            # Sort by absolute magnitude to find most impactful features
            contributions.sort(key=lambda x: abs(x[1]), reverse=True)
            
            for feature, contrib in contributions:
                if contrib > 0 and len(top_phishing_factors) < 3:
                    top_phishing_factors.append(XAIExplanation(feature=feature, contribution=round(float(contrib), 4)))
                elif contrib < 0 and len(top_safe_factors) < 3:
                    top_safe_factors.append(XAIExplanation(feature=feature, contribution=round(float(contrib), 4)))

        # Legacy fallback risk indicators
        suspicious_indicators = {
            k: v for k, v in features.items() 
            if v > 0 and k in ["num_at_symbols", "suspicious_tld", "has_sensitive_words", "has_ip_address", "is_shortened"]
        }

        response_data = ScanResponse(
            url=target_url,
            verdict=verdict,
            risk_score=risk_score,
            confidence=phishing_prob,
            features_extracted=len(features),
            risk_indicators=suspicious_indicators,
            xai_top_phishing_factors=top_phishing_factors,
            xai_top_safe_factors=top_safe_factors,
            cached=False
        )
        
        # --- REDIS CACHE SET (STORE FOR 24 HOURS) ---
        if redis_client:
            try:
                await redis_client.setex(target_url, 86400, response_data.model_dump_json())
            except Exception as e:
                logger.error(f"Redis set error: {e}")

        return response_data

    except Exception as e:
        logger.error(f"Error processing URL {target_url}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

if __name__ == '__main__':
    # Run using Uvicorn (ASGI) for high performance
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)