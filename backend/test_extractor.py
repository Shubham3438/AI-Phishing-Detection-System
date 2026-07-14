"""
Test script for URLFeatureExtractor

Run this to verify the feature extractor works correctly.
"""

import sys
import logging
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.features.extractor import URLFeatureExtractor

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


def test_feature_extractor():
    """Test the feature extractor with sample URLs."""
    extractor = URLFeatureExtractor()

    # Test cases with expected behaviors
    test_cases = [
        {
            "url": "https://www.google.com",
            "expected": {
                "is_https": 1.0,
                "has_www": 1.0,
                "suspicious_tld": 0.0,
                "num_at_symbols": 0.0,
            },
        },
        {
            "url": "http://malicious-site.tk/login/verify?account=true",
            "expected": {
                "is_https": 0.0,
                "suspicious_tld": 1.0,
                "has_sensitive_words": 1.0,
                "num_question_marks": 1.0,
            },
        },
        {
            "url": "http://192.168.1.1:8080/admin",
            "expected": {
                "has_ip_address": 1.0,
                "num_at_symbols": 0.0,
            },
        },
        {
            "url": "https://bit.ly/abc123",
            "expected": {
                "is_shortened": 1.0,
                "url_length": 20.0,
            },
        },
    ]

    print("=" * 80)
    print("TESTING URLFeatureExtractor")
    print("=" * 80)

    all_passed = True

    for i, test_case in enumerate(test_cases, 1):
        url = test_case["url"]
        expected = test_case["expected"]

        print(f"\nTest Case {i}: {url}")
        print("-" * 80)

        try:
            features = extractor.extract(url)

            # Check all features were extracted
            assert len(features) == len(
                extractor.feature_names
            ), f"Expected {len(extractor.feature_names)} features, got {len(features)}"

            print(f"✓ Extracted {len(features)} features")

            # Check expected values
            for feature_name, expected_value in expected.items():
                actual_value = features[feature_name]
                assert (
                    actual_value == expected_value
                ), f"Feature {feature_name}: expected {expected_value}, got {actual_value}"
                print(f"  ✓ {feature_name} = {actual_value} (expected {expected_value})")

            # Show key indicators
            print(f"\n  Key Indicators:")
            print(f"    URL Length: {features['url_length']:.0f}")
            print(f"    Entropy: {features['url_entropy']:.2f}")
            print(f"    Domain Age (days): {features['domain_age_days']:.0f}")
            print(f"    Brand Similarity: {features['brand_similarity_score']:.2f}")

            print(f"\n✓ Test Case {i} PASSED")

        except Exception as e:
            print(f"\n✗ Test Case {i} FAILED: {str(e)}")
            logger.exception(f"Test case {i} failed:")
            all_passed = False

    print("\n" + "=" * 80)

    if all_passed:
        print("✓ ALL TESTS PASSED!")
        print("=" * 80)
        print("\nFeature Extractor is working correctly.")
        print(f"Total features: {len(extractor.feature_names)}")
        print("\nFeature names:")
        for i, name in enumerate(extractor.feature_names, 1):
            print(f"  {i:2d}. {name}")
        return 0
    else:
        print("✗ SOME TESTS FAILED")
        print("=" * 80)
        return 1


if __name__ == "__main__":
    sys.exit(test_feature_extractor())
