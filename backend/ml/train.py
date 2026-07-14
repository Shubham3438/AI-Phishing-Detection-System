"""
Training Pipeline for Phishing Detection

Trains ensemble ML models with SHAP explainability on engineered features.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

import logging
import json
import pickle
from typing import Tuple, Dict, Any

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
    classification_report,
)

try:
    from xgboost import XGBClassifier
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False
    XGBClassifier = None

try:
    import shap
    SHAP_AVAILABLE = True
except ImportError:
    SHAP_AVAILABLE = False
    shap = None

from tqdm import tqdm

logger = logging.getLogger(__name__)

# Output paths
MODEL_DIR = Path(__file__).parent.parent / "models"
MODEL_OUTPUT = MODEL_DIR / "model.pkl"
EXPLAINER_OUTPUT = MODEL_DIR / "shap_explainer.pkl"
SCALER_OUTPUT = MODEL_DIR / "scaler.pkl"
FEATURE_NAMES_OUTPUT = MODEL_DIR / "feature_names.json"
METRICS_OUTPUT = MODEL_DIR / "metrics.json"


class PhishingModelTrainer:
    """Train and evaluate phishing detection models."""

    def __init__(self, random_state: int = 42):
        """
        Initialize trainer.

        Args:
            random_state: Random seed for reproducibility
        """
        self.random_state = random_state
        self.X_train = None
        self.X_test = None
        self.y_train = None
        self.y_test = None
        self.feature_names = None
        self.scaler = None
        self.model = None
        self.xgb_model = None
        self.explainer = None
        self.metrics = {}

    def load_and_prepare_data(
        self, dataset_path: Path, test_size: float = 0.2
    ) -> Tuple[int, int]:
        """
        Load dataset and prepare train/test split.

        Args:
            dataset_path: Path to dataset CSV
            test_size: Test set fraction

        Returns:
            Tuple of (train_size, test_size)
        """
        logger.info(f"Loading dataset from {dataset_path}...")
        df = pd.read_csv(dataset_path)

        X = df.drop("label", axis=1)
        y = df["label"]

        self.feature_names = X.columns.tolist()
        logger.info(f"✓ Loaded {len(X)} samples with {len(self.feature_names)} features")

        # Train/test split
        self.X_train, self.X_test, self.y_train, self.y_test = train_test_split(
            X, y, test_size=test_size, random_state=self.random_state, stratify=y
        )

        logger.info(
            f"✓ Train/test split: {len(self.X_train)} train, {len(self.X_test)} test"
        )
        logger.info(
            f"  - Train phishing: {(self.y_train == 1).sum()} "
            f"({(self.y_train == 1).sum() / len(self.y_train) * 100:.1f}%)"
        )
        logger.info(
            f"  - Test phishing: {(self.y_test == 1).sum()} "
            f"({(self.y_test == 1).sum() / len(self.y_test) * 100:.1f}%)"
        )

        return len(self.X_train), len(self.X_test)

    def scale_features(self) -> None:
        """Standardize features using StandardScaler."""
        logger.info("Scaling features...")
        self.scaler = StandardScaler()
        self.X_train = self.scaler.fit_transform(self.X_train)
        self.X_test = self.scaler.transform(self.X_test)
        logger.info("✓ Features scaled")

    def train_models(self) -> None:
        """
        Train ensemble models:
        - XGBClassifier
        - RandomForestClassifier  
        - VotingClassifier (combination)
        """
        logger.info("\n" + "=" * 60)
        logger.info("Training models...")
        logger.info("=" * 60)

        # XGBoost model
        if XGBOOST_AVAILABLE:
            logger.info("\nTraining XGBClassifier...")
            self.xgb_model = XGBClassifier(
                n_estimators=200,
                max_depth=6,
                learning_rate=0.1,
                random_state=self.random_state,
                use_label_encoder=False,
                eval_metric="logloss",
                verbose=0,
            )
            self.xgb_model.fit(self.X_train, self.y_train)
            logger.info("✓ XGBClassifier trained")
        else:
            logger.warning("XGBoost not available, skipping XGBClassifier")

        # RandomForest model
        logger.info("Training RandomForestClassifier...")
        rf_model = RandomForestClassifier(
            n_estimators=200,
            max_depth=10,
            random_state=self.random_state,
            n_jobs=-1,
            class_weight='balanced',
        )
        rf_model.fit(self.X_train, self.y_train)
        logger.info("✓ RandomForestClassifier trained")

        # Voting Classifier (ensemble)
        logger.info("Training VotingClassifier (ensemble)...")
        if XGBOOST_AVAILABLE and self.xgb_model:
            estimators = [
                ("xgb", self.xgb_model),
                ("rf", rf_model),
            ]
        else:
            estimators = [("rf", rf_model)]

        self.model = VotingClassifier(estimators=estimators, voting="soft")
        self.model.fit(self.X_train, self.y_train)
        logger.info(f"✓ VotingClassifier trained with {len(estimators)} estimators")

    def evaluate_model(self) -> Dict[str, Any]:
        """
        Evaluate model on test set.

        Returns:
            Dictionary with all metrics
        """
        logger.info("\n" + "=" * 60)
        logger.info("Evaluating model...")
        logger.info("=" * 60)

        y_pred_proba = self.model.predict_proba(self.X_test)[:, 1]
        y_pred = (y_pred_proba >= getattr(self, 'threshold', 0.5)).astype(int)

        # Metrics
        accuracy = accuracy_score(self.y_test, y_pred)
        precision = precision_score(self.y_test, y_pred, zero_division=0)
        recall = recall_score(self.y_test, y_pred, zero_division=0)
        f1 = f1_score(self.y_test, y_pred, zero_division=0)
        auc_roc = roc_auc_score(self.y_test, y_pred_proba)

        # Confusion matrix
        tn, fp, fn, tp = confusion_matrix(self.y_test, y_pred).ravel()

        self.metrics = {
            "threshold": float(getattr(self, 'threshold', 0.5)),
            "accuracy": float(accuracy),
            "precision": float(precision),
            "recall": float(recall),
            "f1_score": float(f1),
            "auc_roc": float(auc_roc),
            "confusion_matrix": {
                "true_negatives": int(tn),
                "false_positives": int(fp),
                "false_negatives": int(fn),
                "true_positives": int(tp),
            },
            "test_samples": int(len(self.y_test)),
            "phishing_in_test": int((self.y_test == 1).sum()),
            "legitimate_in_test": int((self.y_test == 0).sum()),
        }

        # Log metrics
        logger.info(f"\nMetrics:")
        logger.info(f"  Threshold: {getattr(self, 'threshold', 0.5):.2f}")
        logger.info(f"  Accuracy:  {accuracy:.4f}")
        logger.info(f"  Precision: {precision:.4f}")
        logger.info(f"  Recall:    {recall:.4f}")
        logger.info(f"  F1-Score:  {f1:.4f}")
        logger.info(f"  AUC-ROC:   {auc_roc:.4f}")

        logger.info(f"\nConfusion Matrix:")
        logger.info(f"  True Negatives:  {tn}")
        logger.info(f"  False Positives: {fp}")
        logger.info(f"  False Negatives: {fn}")
        logger.info(f"  True Positives:  {tp}")

        return self.metrics

    def train_explainer(self) -> None:
        """
        Train SHAP explainer for model interpretability.

        Creates TreeExplainer for XGBoost model.
        """
        if not SHAP_AVAILABLE:
            logger.warning("SHAP not available, skipping explainer training")
            return

        if not self.xgb_model:
            logger.warning("XGBoost model not trained, skipping explainer")
            return

        logger.info("\nTraining SHAP explainer...")

        try:
            # Use TreeExplainer for XGBoost
            self.explainer = shap.TreeExplainer(self.xgb_model)
            logger.info("✓ SHAP TreeExplainer trained on XGBoost model")
        except Exception as e:
            logger.error(f"Failed to train SHAP explainer: {str(e)}")

    def save_artifacts(self) -> Tuple[Path, Path, Path, Path]:
        """
        Save model, explainer, and metadata.

        Returns:
            Tuple of (model_path, explainer_path, features_path, metrics_path)
        """
        MODEL_DIR.mkdir(parents=True, exist_ok=True)

        logger.info("\n" + "=" * 60)
        logger.info("Saving model artifacts...")
        logger.info("=" * 60)

        # Save model
        with open(MODEL_OUTPUT, "wb") as f:
            pickle.dump(self.model, f)
        logger.info(f"✓ Model saved: {MODEL_OUTPUT}")

        # Save scaler
        if self.scaler:
            with open(SCALER_OUTPUT, "wb") as f:
                pickle.dump(self.scaler, f)
            logger.info(f"✓ Scaler saved: {SCALER_OUTPUT}")

        # Save SHAP explainer
        if self.explainer:
            with open(EXPLAINER_OUTPUT, "wb") as f:
                pickle.dump(self.explainer, f)
            logger.info(f"✓ SHAP Explainer saved: {EXPLAINER_OUTPUT}")

        # Save feature names
        with open(FEATURE_NAMES_OUTPUT, "w") as f:
            json.dump(self.feature_names, f, indent=2)
        logger.info(f"✓ Feature names saved: {FEATURE_NAMES_OUTPUT}")

        # Save metrics
        with open(METRICS_OUTPUT, "w") as f:
            json.dump(self.metrics, f, indent=2)
        logger.info(f"✓ Metrics saved: {METRICS_OUTPUT}")

        logger.info("=" * 60)

        return MODEL_OUTPUT, EXPLAINER_OUTPUT, FEATURE_NAMES_OUTPUT, METRICS_OUTPUT

    def train_pipeline(self, dataset_path: Path) -> Dict[str, Any]:
        """
        Execute complete training pipeline.

        Args:
            dataset_path: Path to feature-extracted dataset

        Returns:
            Dictionary with final metrics
        """
        logger.info("\n" + "=" * 70)
        logger.info("PHISHING DETECTION MODEL TRAINING PIPELINE")
        logger.info("=" * 70 + "\n")

        # Load data
        self.load_and_prepare_data(dataset_path)

        # Scale features
        self.scale_features()

        # Train models
        self.train_models()

        # Evaluate
        self.evaluate_model()

        # SHAP explainer
        self.train_explainer()

        # Save
        self.save_artifacts()

        return self.metrics


def extract_features_pipeline(
    dataset_path: Path, output_path: Path
) -> Path:
    """
    Extract features from raw dataset using URLFeatureExtractor.

    Args:
        dataset_path: Path to raw dataset with URLs
        output_path: Where to save feature-extracted dataset

    Returns:
        Path to feature-extracted dataset
    """
    from backend.app.features.extractor import batch_extract_features

    logger.info("\n" + "=" * 70)
    logger.info("FEATURE EXTRACTION PIPELINE")
    logger.info("=" * 70 + "\n")

    # Load dataset
    logger.info(f"Loading URLs from {dataset_path}...")
    df = pd.read_csv(dataset_path)

    if "label" not in df.columns:
        raise ValueError("Dataset must have 'label' column")

    urls = df["url"].tolist()
    labels = df["label"].tolist()

    logger.info(f"✓ Loaded {len(urls)} URLs")

    # Extract features
    logger.info(f"\nExtracting features from {len(urls)} URLs...")
    features_list, errors = batch_extract_features(urls, show_progress=True)

    # Handle errors
    error_count = sum(1 for e in errors if e is not None)
    if error_count > 0:
        logger.warning(f"⚠ {error_count} URLs failed to extract features")
        logger.warning("Using zero-filled features for failed URLs")

    # Create feature dataframe
    logger.info("Creating feature dataframe...")
    df_features = pd.DataFrame(features_list)
    df_features["label"] = labels

    # Save
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df_features.to_csv(output_path, index=False)

    logger.info(f"✓ Features extracted and saved to {output_path}")
    logger.info(f"  - Shape: {df_features.shape}")
    logger.info(f"  - Columns: {df_features.shape[1]} features + label")

    return output_path


def main():
    """Main entry point."""
    import argparse

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    parser = argparse.ArgumentParser(description="Train phishing detection model")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path(__file__).parent.parent.parent / "dataset.csv",
        help="Path to dataset CSV",
    )
    parser.add_argument(
        "--skip-feature-extraction",
        action="store_true",
        help="Skip feature extraction (use pre-extracted features)",
    )

    args = parser.parse_args()

    try:
        # Feature extraction
        if args.skip_feature_extraction:
            features_path = args.dataset
            logger.info("Skipping feature extraction")
        else:
            features_path = args.dataset.parent / "features_extracted.csv"
            extract_features_pipeline(args.dataset, features_path)

        # Train model
        trainer = PhishingModelTrainer()
        metrics = trainer.train_pipeline(features_path)

        logger.info("\n✓ Training complete!")
        return 0

    except Exception as e:
        logger.error(f"Training failed: {str(e)}", exc_info=True)
        return 1


if __name__ == "__main__":
    import sys

    sys.exit(main())
