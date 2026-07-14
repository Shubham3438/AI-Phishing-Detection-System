import os
import pickle
import json
import logging
from pathlib import Path
from typing import Dict, Tuple, List, Any
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)
MODEL_DIR = Path(__file__).parent.parent.parent / "models"

class PhishingPredictor:
    def __init__(self, threshold: float = 0.5, whitelist_override: bool = True):
        self.model_loaded = False
        self.model = None
        self.scaler = None
        self.explainer = None
        self.feature_names = None
        self.metrics = None
        self.threshold = threshold
        self.whitelist_override = whitelist_override
        self._load_models()

    def _load_models(self):
        try:
            if (MODEL_DIR / "model.pkl").exists():
                with open(MODEL_DIR / "model.pkl", "rb") as f:
                    self.model = pickle.load(f)
            if (MODEL_DIR / "scaler.pkl").exists():
                with open(MODEL_DIR / "scaler.pkl", "rb") as f:
                    self.scaler = pickle.load(f)
            if (MODEL_DIR / "shap_explainer.pkl").exists():
                with open(MODEL_DIR / "shap_explainer.pkl", "rb") as f:
                    self.explainer = pickle.load(f)
            if (MODEL_DIR / "feature_names.json").exists():
                with open(MODEL_DIR / "feature_names.json", "r") as f:
                    self.feature_names = json.load(f)
            if (MODEL_DIR / "metrics.json").exists():
                with open(MODEL_DIR / "metrics.json", "r") as f:
                    self.metrics = json.load(f)

            if self.model and self.feature_names:
                self.model_loaded = True
                logger.info("ML models loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load models: {str(e)}")

    def predict_single(self, features: Dict[str, float]) -> Tuple[int, float, List[Dict[str, Any]]]:
        if not self.model_loaded:
            raise ValueError("Model not loaded. Ensure train.py has run.")

        ordered_features = {name: features.get(name, 0.0) for name in self.feature_names}
        df = pd.DataFrame([ordered_features])
        X = self.scaler.transform(df) if self.scaler else df.values

        prob = float(self.model.predict_proba(X)[0][1])
        prediction = int(prob >= self.threshold)

        # Whitelist override: if model is about to flag and domain is trusted, force safe
        if self.whitelist_override and features.get("is_whitelisted", 0.0) == 1.0:
            prediction = 0
            prob = min(prob, 0.49)

        explanations = []
        if self.explainer:
            try:
                shap_values = self.explainer.shap_values(X)
                sv = shap_values[1][0] if isinstance(shap_values, list) else shap_values[0]
                for i, name in enumerate(self.feature_names):
                    explanations.append({
                        "feature": name,
                        "value": float(df.iloc[0, i]),
                        "shap_value": float(sv[i])
                    })
                explanations.sort(key=lambda x: abs(x["shap_value"]), reverse=True)
            except Exception as e:
                logger.error(f"SHAP failed: {str(e)}")

        return prediction, prob, explanations
    
    def get_metrics(self) -> Dict[str, float]:
        """Get model performance metrics."""
        if self.metrics:
            return self.metrics
        return {
            "accuracy": 0,
            "precision": 0,
            "recall": 0,
            "f1": 0,
            "auc_roc": 0
        }

predictor_instance = None
def get_predictor(threshold: float = 0.5, whitelist_override: bool = True):
    global predictor_instance
    if predictor_instance is None:
        predictor_instance = PhishingPredictor(threshold=threshold, whitelist_override=whitelist_override)
    return predictor_instance