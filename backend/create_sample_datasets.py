"""Generate sample datasets for testing."""

from pathlib import Path
import pandas as pd

# Sample phishing URLs
PHISHING_URLS = [
    "http://secure-login-paypal.xyz",
    "http://bank-verification-alert.tk",
    "http://free-money-offer.ml",
    "http://update-your-password-now.cf",
    "http://account-verify-amazon.ga",
    "http://confirm-apple-id.gq",
    "http://signin-google-account.top",
    "http://paypal-confirm-identity.xyz",
    "http://ebay-verify-account.tk",
    "http://microsoft-security-alert.ml",
    "http://apple-id-update.cf",
    "http://facebook-verify-login.ga",
    "http://netflix-confirm-payment.gq",
    "http://instagram-verify-identity.top",
    "http://twitter-confirm-account.buzz",
    "http://linkedin-security-update.xyz",
    "http://dropbox-verify-login.tk",
    "http://adobe-account-update.ml",
    "http://yahoo-password-reset.cf",
    "http://irs-tax-refund-claim.ga",
]

# Sample legitimate URLs
LEGITIMATE_URLS = [
    "https://www.google.com",
    "https://www.facebook.com",
    "https://www.amazon.com",
    "https://www.apple.com",
    "https://www.microsoft.com",
    "https://www.paypal.com",
    "https://www.netflix.com",
    "https://www.instagram.com",
    "https://www.twitter.com",
    "https://www.linkedin.com",
    "https://www.dropbox.com",
    "https://www.adobe.com",
    "https://www.yahoo.com",
    "https://www.ebay.com",
    "https://www.walmart.com",
    "https://www.github.com",
    "https://www.wikipedia.org",
    "https://www.reddit.com",
    "https://www.stackoverflow.com",
    "https://www.medium.com",
]


def create_sample_datasets():
    """Create sample phishing and legitimate URL datasets."""
    
    base_dir = Path(__file__).parent / "backend" / "data"
    base_dir.mkdir(parents=True, exist_ok=True)
    
    # Create phishing dataset
    df_phishing = pd.DataFrame({
        "url": PHISHING_URLS,
    })
    phishing_path = base_dir / "sample_phishing.csv"
    df_phishing.to_csv(phishing_path, index=False)
    print(f"✓ Created {phishing_path}")
    
    # Create legitimate dataset
    df_legitimate = pd.DataFrame({
        "url": LEGITIMATE_URLS,
    })
    legitimate_path = base_dir / "sample_legitimate.csv"
    df_legitimate.to_csv(legitimate_path, index=False)
    print(f"✓ Created {legitimate_path}")
    
    # Create combined dataset
    df_combined = pd.DataFrame({
        "url": PHISHING_URLS + LEGITIMATE_URLS,
        "label": [1] * len(PHISHING_URLS) + [0] * len(LEGITIMATE_URLS),
    })
    df_combined = df_combined.sample(frac=1, random_state=42).reset_index(drop=True)
    
    combined_path = base_dir / "sample_dataset.csv"
    df_combined.to_csv(combined_path, index=False)
    print(f"✓ Created {combined_path}")
    
    print(f"\nDataset summary:")
    print(f"  Phishing: {len(PHISHING_URLS)} URLs")
    print(f"  Legitimate: {len(LEGITIMATE_URLS)} URLs")
    print(f"  Total: {len(df_combined)} URLs")
    print(f"  Phishing %: {len(PHISHING_URLS) / len(df_combined) * 100:.1f}%")
    
    return phishing_path, legitimate_path, combined_path


if __name__ == "__main__":
    create_sample_datasets()
