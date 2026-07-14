"""Test the complete training pipeline."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from backend.ml.train import PhishingModelTrainer, extract_features_pipeline
from backend.create_sample_datasets import create_sample_datasets

print("=" * 70)
print("TESTING STEP 3: TRAINING PIPELINE")
print("=" * 70)

try:
    # Step 1: Create sample dataset if needed
    print("\nStep 1: Preparing sample dataset...")
    
    # Create sample datasets (this will create backend/backend/data - we'll find it)
    _, _, sample_dataset = create_sample_datasets()
    
    print(f"✓ Using sample dataset: {sample_dataset}")
    
    # Step 2: Extract features from URLs
    print("\nStep 2: Extracting features from URLs...")
    features_dataset = sample_dataset.parent / "features_extracted.csv"
    extract_features_pipeline(sample_dataset, features_dataset)
    print(f"✓ Features extracted: {features_dataset}")
    
    # Step 3: Train model
    print("\nStep 3: Training models...")
    trainer = PhishingModelTrainer()
    metrics = trainer.train_pipeline(features_dataset)
    
    # Step 4: Display results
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
        for f in models_dir.glob("*"):
            size_kb = f.stat().st_size / 1024
            print(f"  • {f.name:<30} {size_kb:>8.1f} KB")
    
    print("\n" + "=" * 70)
    print("✓ TRAINING PIPELINE TEST PASSED!")
    print("=" * 70)
    print("\n📋 Next Steps:")
    print("  • Models are saved and ready for deployment")
    print("  • Run Step 4 to build the FastAPI backend")
    print("  • API will use these models for real-time predictions")
    
except Exception as e:
    print(f"\n✗ TEST FAILED: {str(e)}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
