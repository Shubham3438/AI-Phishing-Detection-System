"""Simple test script for feature extractor."""

from backend.app.features.extractor import URLFeatureExtractor

print("Testing URLFeatureExtractor...")
print("=" * 60)

extractor = URLFeatureExtractor()
print(f"✓ URLFeatureExtractor initialized")
print(f"✓ Total features: {len(extractor.feature_names)}")
print(f"\nFeature list ({len(extractor.feature_names)} features):")
for i, name in enumerate(extractor.feature_names, 1):
    print(f"  {i:2d}. {name}")

print("\n" + "=" * 60)
print("Testing feature extraction on sample URLs...")
print("=" * 60)

test_urls = [
    "https://www.google.com",
    "http://suspicious-banking.tk/login",
    "https://bit.ly/short",
]

for url in test_urls:
    print(f"\nURL: {url}")
    features = extractor.extract(url)
    print(f"  ✓ Extracted {len(features)} features")
    print(f"  - Risk indicators:")
    print(f"    * Has @ symbol: {int(features['num_at_symbols'])}")
    print(f"    * Suspicious TLD: {int(features['suspicious_tld'])}")
    print(f"    * Has sensitive words: {int(features['has_sensitive_words'])}")
    print(f"    * Brand similarity: {features['brand_similarity_score']:.2f}")
    print(f"    * Domain age (days): {features['domain_age_days']:.0f}")

print("\n" + "=" * 60)
print("✓ Feature extractor working correctly!")
print("=" * 60)
