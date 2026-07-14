"""Test dataset builder with sample data."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from backend.ml.dataset_builder import DatasetBuilder
from backend.create_sample_datasets import create_sample_datasets

print("="*70)
print("TESTING DATASET BUILDER (Using sample data)")
print("="*70)

try:
    # Step 0: Create sample datasets
    print("\nStep 0: Creating sample datasets...")
    phishing_csv, legitimate_csv, _ = create_sample_datasets()
    
    # Test with sample URLs
    builder = DatasetBuilder(output_path=Path("backend/data/test_dataset.csv"))
    
    print("\nStep 1: Loading sample phishing URLs...")
    phishing_count = builder.load_phishing_urls_from_csv(phishing_csv)
    print(f"✓ Loaded {phishing_count} phishing URLs")
    
    print("\nStep 2: Loading sample legitimate URLs...")
    legitimate_count = builder.load_legitimate_urls_from_csv(legitimate_csv)
    print(f"✓ Loaded {legitimate_count} legitimate URLs")
    
    print("\nStep 3: Building combined dataset...")
    df, stats = builder.build_dataset()
    print(f"✓ Dataset created with {stats['total_urls']:,} URLs")
    print(f"  - Phishing: {stats['phishing_urls']} ({stats['phishing_percentage']:.1f}%)")
    print(f"  - Legitimate: {stats['legitimate_urls']} ({stats['legitimate_percentage']:.1f}%)")
    
    print("\nStep 4: Saving dataset...")
    output_path = builder.save_dataset(df)
    print(f"✓ Dataset saved to {output_path}")
    
    # Verify the dataset
    print("\nStep 5: Verifying dataset...")
    loaded_df = DatasetBuilder.load_dataset(output_path)
    print(f"✓ Verified: {len(loaded_df)} URLs with columns {list(loaded_df.columns)}")
    print(f"✓ Label distribution:\n{loaded_df['label'].value_counts()}")
    
    print("\n" + "="*70)
    print("✓ DATASET BUILDER TEST PASSED!")
    print("="*70)
    print("\n📋 IMPORTANT NOTES:")
    print("="*70)
    print("\n1. For PRODUCTION use with REAL data:")
    print("   • PhishTank: http://data.phishtank.com/data/online-valid.csv")
    print("     (Note: Has rate limiting, use retry logic built in)")
    print("   • Alexa: https://s3.amazonaws.com/alexa-static/top-1m.csv.zip")
    print("\n2. Alternative data sources:")
    print("   • UCI Phishing Dataset: https://archive.ics.uci.edu/")
    print("   • OpenPhish: https://www.openphish.com/phishing_feeds.html")
    print("   • URLhaus: https://urlhaus.abuse.ch/")
    print("\n3. To use custom data:")
    print("   builder.load_phishing_urls_from_csv('path/to/phishing.csv')")
    print("   builder.load_legitimate_urls_from_csv('path/to/legitimate.csv')")
    print("\n4. Full command-line usage:")
    print("   python -m backend.ml.dataset_builder [--max-phishing N] [--output PATH]")
    print("\n" + "="*70)
    
except Exception as e:
    print(f"\n✗ TEST FAILED: {str(e)}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
