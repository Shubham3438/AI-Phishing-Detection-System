"""Fast test for Step 3 training pipeline with pre-extracted features."""

import sys
from pathlib import Path
import pandas as pd
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from backend.ml.train import PhishingModelTrainer
from backend.app.features.extractor import URLFeatureExtractor

print("=" * 70)
print("TESTING STEP 3: TRAINING PIPELINE (Fast Mode)")
print("=" * 70)

try:
    # Step 1: Create sample feature dataset (simulate feature extraction)
    print("\nStep 1: Creating sample feature dataset...")
    
    # Get actual feature names from extractor
    extractor = URLFeatureExtractor()
    feature_names = extractor.feature_names
    n_features = len(feature_names)
    
    # Generate synthetic features for testing
    np.random.seed(42)
    n_samples = 40
    
    # Create features with ACTUAL descriptive names
    X = pd.DataFrame(
        np.random.randn(n_samples, n_features),
        columns=feature_names
    )
    
    # Create labels (20 phishing, 20 legitimate)
    y = pd.Series([1] * 20 + [0] * 20)
    
    # Combine
    df = pd.concat([X, y.rename("label")], axis=1)
    
    # Save
    features_path = Path("backend/data/features_test.csv")
    features_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(features_path, index=False)
    
    print(f"✓ Created sample feature dataset: {features_path}")
    print(f"  - Shape: {df.shape}")
    print(f"  - Phishing: {(y == 1).sum()}, Legitimate: {(y == 0).sum()}")
    
    # Step 2: Train model
    print("\nStep 2: Training ensemble model...")
    trainer = PhishingModelTrainer()
    metrics = trainer.train_pipeline(features_path)
    
    # Step 3: Display results
    print("\n" + "=" * 70)
    print("TRAINING RESULTS")
    print("=" * 70)
    print(f"\nModel Performance Metrics:")
    print(f"  • Accuracy:  {metrics['accuracy']:.4f}")
    print(f"  • Precision: {metrics['precision']:.4f}")
    print(f"  • Recall:    {metrics['recall']:.4f}")
    print(f"  • F1-Score:  {metrics['f1_score']:.4f}")
    print(f"  • AUC-ROC:   {metrics['auc_roc']:.4f}")
    
    print(f"\nConfusion Matrix:")
    cm = metrics['confusion_matrix']
    print(f"  • True Negatives:  {cm['true_negatives']}")
    print(f"  • False Positives: {cm['false_positives']}")
    print(f"  • False Negatives: {cm['false_negatives']}")
    print(f"  • True Positives:  {cm['true_positives']}")
    
    print(f"\nTest Set Composition:")
    print(f"  • Total samples:     {metrics['test_samples']}")
    print(f"  • Phishing samples:  {metrics['phishing_in_test']}")
    print(f"  • Legitimate samples: {metrics['legitimate_in_test']}")
    
    # Check model files
    print("\n" + "=" * 70)
    print("MODEL ARTIFACTS")
    print("=" * 70)
    
    models_dir = Path("backend/models")
    if models_dir.exists():
        print(f"\nArtifacts saved in: {models_dir}")
        for f in sorted(models_dir.glob("*")):
            size_kb = f.stat().st_size / 1024
            print(f"  ✓ {f.name:<30} {size_kb:>8.1f} KB")
    
    print("\n" + "=" * 70)
    print("✓ TRAINING PIPELINE TEST PASSED!")
    print("=" * 70)
    print("\n✅ Step 3 COMPLETE - Models trained and saved successfully!")
    print("\n📋 NEXT: Build FastAPI backend (Step 4)")
    print("   The backend will use these models for real-time predictions")
    
except Exception as e:
    print(f"\n✗ TEST FAILED: {str(e)}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
