"""
Dataset Builder for Phishing Detection

Downloads and combines:
1. PhishTank verified phishing URLs (free, no API key)
2. Alexa top 1M legitimate domains
3. Creates balanced, deduplicated dataset
"""

import os
import logging
import pandas as pd
import requests
import zipfile
import tempfile
import time
from io import StringIO
from typing import Tuple, Optional
from pathlib import Path
from urllib.parse import urljoin

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Data source URLs
PHISHTANK_URL = "http://data.phishtank.com/data/online-valid.csv"
ALEXA_URL = "https://s3.amazonaws.com/alexa-static/top-1m.csv.zip"

# Output path
DATASET_OUTPUT = Path(__file__).parent.parent / "dataset.csv"

# Curated additional legitimate domains for dataset enrichment
ADDITIONAL_LEGITIMATE_DOMAINS = [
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
    "https://www.chase.com",
    "https://www.wellsfargo.com",
    "https://www.bankofamerica.com",
    "https://www.citibank.com",
    "https://www.irs.gov",
    "https://www.github.com",
    "https://www.wikipedia.org",
    "https://www.reddit.com",
    "https://www.stackoverflow.com",
    "https://www.medium.com",
    "https://www.gov.uk",
    "https://www.nasa.gov",
    "https://www.whitehouse.gov",
    "https://www.apple.com",
    "https://www.ibm.com",
    "https://www.salesforce.com",
    "https://www.oracle.com",
    "https://www.intuit.com",
    "https://www.uber.com",
    "https://www.spotify.com",
    "https://www.adidas.com",
    "https://www.nike.com",
    "https://www.cnn.com",
    "https://www.bbc.com",
    "https://www.nytimes.com",
]


class DatasetBuilder:
    """Build phishing detection dataset from public sources."""

    def __init__(self, output_path: Optional[Path] = None):
        """
        Initialize dataset builder.

        Args:
            output_path: Where to save the final dataset.csv
        """
        self.output_path = output_path or DATASET_OUTPUT
        self.phishing_urls = []
        self.legitimate_urls = []

    def download_phishing_urls(self, max_urls: Optional[int] = None) -> int:
        """
        Download verified phishing URLs from PhishTank with retry logic.

        PhishTank has rate limiting, so we retry with exponential backoff.

        Args:
            max_urls: Limit number of URLs (None = all)

        Returns:
            Number of phishing URLs downloaded

        Raises:
            Exception: If download fails after retries
        """
        logger.info(f"Downloading PhishTank data from {PHISHTANK_URL}...")
        
        max_retries = 3
        retry_delay = 2  # seconds
        
        for attempt in range(max_retries):
            try:
                headers = {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                }
                response = requests.get(PHISHTANK_URL, timeout=30, headers=headers)
                
                if response.status_code == 429:
                    # Rate limited - wait before retrying
                    wait_time = retry_delay * (2 ** attempt)
                    logger.warning(
                        f"Rate limited by PhishTank (attempt {attempt + 1}/{max_retries}). "
                        f"Waiting {wait_time}s before retry..."
                    )
                    time.sleep(wait_time)
                    continue
                
                response.raise_for_status()

                # Parse CSV
                df = pd.read_csv(StringIO(response.text))

                # PhishTank columns: url, submission_time, verified, verification_time, phish_detail_page, etc.
                urls = df["url"].dropna().unique().tolist()

                if max_urls:
                    urls = urls[:max_urls]

                self.phishing_urls = urls
                logger.info(f"✓ Downloaded {len(urls)} unique phishing URLs from PhishTank")
                return len(urls)

            except requests.exceptions.RequestException as e:
                if attempt < max_retries - 1:
                    wait_time = retry_delay * (2 ** attempt)
                    logger.warning(
                        f"Download failed (attempt {attempt + 1}/{max_retries}): {str(e)}. "
                        f"Retrying in {wait_time}s..."
                    )
                    time.sleep(wait_time)
                else:
                    logger.error(f"Failed to download PhishTank after {max_retries} attempts: {str(e)}")
                    raise

    def download_legitimate_urls(
        self,
        max_urls: int = 10000,
        validate_safe_browsing: bool = False,
        safe_browsing_key: Optional[str] = None,
    ) -> int:
        """
        Download top legitimate domains from Alexa Top 1M.

        Args:
            max_urls: Number of top domains to use (default 10K)
            validate_safe_browsing: Whether to verify each URL with Google Safe Browsing
            safe_browsing_key: API key for Google Safe Browsing

        Returns:
            Number of legitimate URLs downloaded
        """
        logger.info(f"Downloading Alexa Top 1M from {ALEXA_URL}...")

        if validate_safe_browsing and not safe_browsing_key:
            logger.warning("Safe Browsing validation requested but no API key provided. Skipping reputation validation.")
            validate_safe_browsing = False

        try:
            # Download zip
            response = requests.get(ALEXA_URL, timeout=60)
            response.raise_for_status()

            # Extract and read CSV
            with tempfile.TemporaryDirectory() as tmpdir:
                zip_path = os.path.join(tmpdir, "alexa.zip")
                with open(zip_path, "wb") as f:
                    f.write(response.content)

                with zipfile.ZipFile(zip_path, "r") as zf:
                    csv_candidates = [name for name in zf.namelist() if name.lower().endswith(".csv")]
                    if not csv_candidates:
                        raise ValueError("No CSV file found inside Alexa zip archive")
                    csv_file = csv_candidates[0]
                    with zf.open(csv_file) as f:
                        raw = f.read().decode("utf-8", errors="ignore")

                lines = [line.strip() for line in raw.splitlines() if line.strip()]
                valid_lines = []
                for line in lines:
                    parts = line.split(",", 1)
                    if len(parts) != 2:
                        continue
                    rank, domain = parts[0].strip(), parts[1].strip()
                    if rank.isdigit() and domain:
                        valid_lines.append(f"{rank},{domain}")

                if not valid_lines:
                    raise ValueError("Alexa CSV contained no valid rank/domain lines")

                df = pd.read_csv(
                    StringIO("\n".join(valid_lines)),
                    header=None,
                    names=["rank", "domain"],
                    dtype=str,
                )

            # Normalize rank and filter malformed rows
            df = df.dropna(subset=["rank", "domain"]).copy()
            df["rank"] = pd.to_numeric(df["rank"], errors="coerce")
            df = df[df["rank"].notna()].copy()
            df["rank"] = df["rank"].astype(int)

            # Take top N domains and convert to URLs
            domains = df["domain"].head(max_urls).tolist()
            urls = [f"https://{domain}" for domain in domains]

            # Add curated additional legitimate domains
            urls.extend(ADDITIONAL_LEGITIMATE_DOMAINS)
            urls = list(dict.fromkeys(urls))

            if validate_safe_browsing:
                safe_urls = []
                logger.info("Validating legitimate URLs with Google Safe Browsing...")
                for url in urls:
                    if self._is_safe_browsing_safe(url, safe_browsing_key):
                        safe_urls.append(url)
                    else:
                        logger.debug(f"Excluded by Safe Browsing: {url}")
                urls = safe_urls
                logger.info(f"✓ {len(urls)} Alexa + curated domains validated as safe")
            else:
                logger.info(f"✓ Downloaded {len(urls)} legitimate domains from Alexa and curated list")

            self.legitimate_urls = urls
            return len(urls)

        except Exception as e:
            logger.error(f"Failed to download Alexa data: {str(e)}")
            raise

    def _is_safe_browsing_safe(self, url: str, api_key: str) -> bool:
        """
        Validate a URL with Google Safe Browsing API.

        Args:
            url: URL to check
            api_key: Google Safe Browsing API key

        Returns:
            True if the URL is safe, False if it is flagged.
        """
        if not api_key:
            return True

        endpoint = "https://safebrowsing.googleapis.com/v4/threatMatches:find"
        payload = {
            "client": {
                "clientId": "phishing-detector",
                "clientVersion": "1.0",
            },
            "threatInfo": {
                "threatTypes": [
                    "MALWARE",
                    "SOCIAL_ENGINEERING",
                    "UNWANTED_SOFTWARE",
                    "POTENTIALLY_HARMFUL_APPLICATION",
                ],
                "platformTypes": ["ANY_PLATFORM"],
                "threatEntryTypes": ["URL"],
                "threatEntries": [{"url": url}],
            },
        }

        try:
            response = requests.post(
                f"{endpoint}?key={api_key}",
                json=payload,
                timeout=15,
                headers={"Content-Type": "application/json"},
            )
            response.raise_for_status()
            data = response.json()
            return not bool(data.get("matches"))
        except requests.exceptions.RequestException as e:
            logger.warning(f"Safe Browsing request failed for {url}: {e}")
            return True
        except Exception as e:
            logger.warning(f"Safe Browsing validation failed for {url}: {e}")
            return True

    def build_dataset(self) -> Tuple[pd.DataFrame, dict]:
        """
        Combine phishing and legitimate URLs into balanced dataset.

        Returns:
            Tuple of (DataFrame with url and label columns, stats dict)
        """
        if not self.phishing_urls or not self.legitimate_urls:
            raise ValueError(
                "Must call download_phishing_urls() and download_legitimate_urls() first"
            )

        logger.info("Building dataset...")

        # Create dataframes
        df_phishing = pd.DataFrame(
            {"url": self.phishing_urls, "label": 1}
        )  # 1 = phishing
        df_legitimate = pd.DataFrame(
            {"url": self.legitimate_urls, "label": 0}
        )  # 0 = legitimate

        # Combine
        df_combined = pd.concat([df_phishing, df_legitimate], ignore_index=True)

        # Remove duplicates
        initial_count = len(df_combined)
        df_combined = df_combined.drop_duplicates(subset=["url"], keep="first")
        duplicates_removed = initial_count - len(df_combined)

        logger.info(f"✓ Removed {duplicates_removed} duplicate URLs")

        # Shuffle
        df_combined = df_combined.sample(frac=1, random_state=42).reset_index(drop=True)

        # Calculate stats
        phishing_count = (df_combined["label"] == 1).sum()
        legitimate_count = (df_combined["label"] == 0).sum()
        total_count = len(df_combined)

        stats = {
            "total_urls": total_count,
            "phishing_urls": phishing_count,
            "legitimate_urls": legitimate_count,
            "phishing_percentage": (phishing_count / total_count * 100),
            "legitimate_percentage": (legitimate_count / total_count * 100),
            "duplicates_removed": duplicates_removed,
        }

        logger.info(f"\n{'='*60}")
        logger.info(f"Dataset Summary:")
        logger.info(f"{'='*60}")
        logger.info(f"Total URLs: {total_count:,}")
        logger.info(
            f"  - Phishing: {phishing_count:,} ({stats['phishing_percentage']:.1f}%)"
        )
        logger.info(
            f"  - Legitimate: {legitimate_count:,} ({stats['legitimate_percentage']:.1f}%)"
        )
        logger.info(f"Duplicates removed: {duplicates_removed:,}")
        logger.info(f"{'='*60}\n")

        return df_combined, stats

    def save_dataset(self, df: pd.DataFrame) -> Path:
        """
        Save dataset to CSV file.

        Args:
            df: DataFrame to save

        Returns:
            Path where dataset was saved
        """
        # Create parent directory if needed
        self.output_path.parent.mkdir(parents=True, exist_ok=True)

        df.to_csv(self.output_path, index=False)
        logger.info(f"✓ Dataset saved to: {self.output_path}")
        logger.info(f"  File size: {self.output_path.stat().st_size / 1024 / 1024:.2f} MB")

        return self.output_path

    def build_and_save(
        self,
        max_phishing: Optional[int] = None,
        validate_safe_browsing: bool = False,
        safe_browsing_key: Optional[str] = None,
    ) -> Tuple[Path, dict]:
        """
        Execute complete pipeline: download -> build -> save.

        Args:
            max_phishing: Limit phishing URLs (for testing)
            validate_safe_browsing: Whether to verify legitimate URLs with Google Safe Browsing
            safe_browsing_key: API key for Google Safe Browsing

        Returns:
            Tuple of (output path, stats dict)
        """
        logger.info("Starting dataset build pipeline...\n")

        # Download data
        self.download_phishing_urls(max_urls=max_phishing)
        self.download_legitimate_urls(
            max_urls=10000,
            validate_safe_browsing=validate_safe_browsing,
            safe_browsing_key=safe_browsing_key,
        )

        # Build dataset
        df, stats = self.build_dataset()

        # Save
        output_path = self.save_dataset(df)

        return output_path, stats

    @staticmethod
    def load_dataset(path: Path) -> pd.DataFrame:
        """
        Load dataset from CSV.

        Args:
            path: Path to dataset CSV

        Returns:
            Loaded DataFrame
        """
        df = pd.read_csv(path)
        logger.info(f"Loaded dataset with {len(df)} URLs from {path}")
        return df

    def load_phishing_urls_from_csv(self, csv_path: Path) -> int:
        """
        Load phishing URLs from a local CSV file.

        Expected CSV format: must have a 'url' column

        Args:
            csv_path: Path to CSV file with phishing URLs

        Returns:
            Number of URLs loaded
        """
        try:
            df = pd.read_csv(csv_path)
            if "url" not in df.columns:
                raise ValueError("CSV must have a 'url' column")
            
            urls = df["url"].dropna().unique().tolist()
            self.phishing_urls = urls
            logger.info(f"✓ Loaded {len(urls)} phishing URLs from {csv_path}")
            return len(urls)
        except Exception as e:
            logger.error(f"Failed to load phishing URLs from {csv_path}: {str(e)}")
            raise

    def load_legitimate_urls_from_csv(self, csv_path: Path) -> int:
        """
        Load legitimate URLs from a local CSV file.

        Expected CSV format: must have a 'url' or 'domain' column

        Args:
            csv_path: Path to CSV file with legitimate URLs/domains

        Returns:
            Number of URLs loaded
        """
        try:
            df = pd.read_csv(csv_path)
            
            # Try 'url' column first, then 'domain'
            if "url" in df.columns:
                urls = df["url"].dropna().unique().tolist()
            elif "domain" in df.columns:
                domains = df["domain"].dropna().unique().tolist()
                urls = [f"https://{d}" for d in domains]
            else:
                raise ValueError("CSV must have 'url' or 'domain' column")
            
            self.legitimate_urls = urls
            logger.info(f"✓ Loaded {len(urls)} legitimate URLs from {csv_path}")
            return len(urls)
        except Exception as e:
            logger.error(f"Failed to load legitimate URLs from {csv_path}: {str(e)}")
            raise


def main():
    """Main entry point for dataset builder."""
    import argparse

    parser = argparse.ArgumentParser(description="Build phishing detection dataset")
    parser.add_argument(
        "--max-phishing",
        type=int,
        default=None,
        help="Limit number of phishing URLs (for testing)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DATASET_OUTPUT,
        help="Output dataset path",
    )
    parser.add_argument(
        "--validate-safe-browsing",
        action="store_true",
        help="Validate legitimate URLs using Google Safe Browsing API",
    )
    parser.add_argument(
        "--safe-browsing-key",
        type=str,
        default=os.getenv("SAFE_BROWSING_API_KEY"),
        help="Google Safe Browsing API key (or set SAFE_BROWSING_API_KEY env var)",
    )

    args = parser.parse_args()

    try:
        builder = DatasetBuilder(output_path=args.output)
        output_path, stats = builder.build_and_save(
            max_phishing=args.max_phishing,
            validate_safe_browsing=args.validate_safe_browsing,
            safe_browsing_key=args.safe_browsing_key,
        )

        logger.info(f"\n✓ Dataset build complete!")
        logger.info(f"Output: {output_path}")

        return 0

    except Exception as e:
        logger.error(f"Dataset build failed: {str(e)}", exc_info=True)
        return 1


if __name__ == "__main__":
    import sys

    sys.exit(main())
