"""Feature extraction module for phishing detection."""

from .extractor import (
    URLFeatureExtractor,
    batch_extract_features,
)

__all__ = ["URLFeatureExtractor", "batch_extract_features"]
