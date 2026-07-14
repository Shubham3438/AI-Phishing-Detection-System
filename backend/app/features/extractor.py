"""
URL Feature Extractor for Phishing Detection

Extracts 25+ engineered features from URLs for machine learning model input.
Includes lexical, domain, path, query, and brand impersonation features.
"""

import re
import math
import ssl
import socket
import logging
from typing import Dict, Optional, Tuple, List
from urllib.parse import urlparse, parse_qs
from datetime import datetime, timedelta

import pandas as pd
from rapidfuzz import fuzz

try:
    import whois
    WHOIS_AVAILABLE = True
except ImportError:
    WHOIS_AVAILABLE = False
    whois = None

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False
    requests = None

logger = logging.getLogger(__name__)

# Top 20 brands for similarity checking
BRAND_LIST = [
    "google",
    "facebook",
    "amazon",
    "apple",
    "microsoft",
    "paypal",
    "netflix",
    "instagram",
    "twitter",
    "linkedin",
    "dropbox",
    "adobe",
    "yahoo",
    "ebay",
    "walmart",
    "chase",
    "wellsfargo",
    "bankofamerica",
    "citibank",
    "irs",
]

# Suspicious TLDs commonly used in phishing
SUSPICIOUS_TLDS = {
    ".tk",
    ".ml",
    ".cf",
    ".ga",
    ".gq",
    ".xyz",
    ".top",
    ".win",
    ".buzz",
    ".download",
    ".stream",
    ".webcam",
}

# Common shortened URL services
SHORTENED_DOMAINS = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "goo.gl",
    "ow.ly",
    "is.gd",
    "buff.ly",
    "adf.ly",
    "short.link",
}

# Sensitive words that often appear in phishing URLs
SENSITIVE_WORDS = {
    "login",
    "signin",
    "account",
    "secure",
    "update",
    "verify",
    "confirm",
    "password",
    "bank",
    "paypal",
    "ebay",
    "amazon",
    "apple",
    "microsoft",
    "google",
    "facebook",
}

# Known safe domains used for whitelist and reputation override
WHITELISTED_DOMAINS = {
    "google.com",
    "facebook.com",
    "amazon.com",
    "apple.com",
    "microsoft.com",
    "paypal.com",
    "netflix.com",
    "instagram.com",
    "twitter.com",
    "linkedin.com",
    "dropbox.com",
    "adobe.com",
    "yahoo.com",
    "ebay.com",
    "walmart.com",
    "chase.com",
    "wellsfargo.com",
    "bankofamerica.com",
    "citibank.com",
    "irs.gov",
    "github.com",
    "wikipedia.org",
    "reddit.com",
    "stackoverflow.com",
    "medium.com",
}


class URLFeatureExtractor:
    """
    Extracts comprehensive features from URLs for phishing detection.

    Features extracted:
    - Lexical: length, character counts, entropy, ratios
    - Domain: length, age, HTTPS, TLD, www, shortened URLs
    - Path/Query: component counts, sensitive keywords
    - Brand: similarity to top brands
    """

    def __init__(self):
        """Initialize the feature extractor."""
        self.feature_names: List[str] = []
        self._initialize_feature_names()

    def _initialize_feature_names(self) -> None:
        """Initialize and store the list of feature names in order."""
        self.feature_names = [
            # Lexical features
            "url_length",
            "num_dots",
            "num_hyphens",
            "num_underscores",
            "num_slashes",
            "num_at_symbols",
            "num_question_marks",
            "num_equals",
            "num_ampersands",
            "has_ip_address",
            "url_entropy",
            "digit_ratio",
            "uppercase_ratio",
            # Domain features
            "domain_length",
            "subdomain_count",
            "is_https",
            "suspicious_tld",
            "has_www",
            "domain_age_days",
            "domain_age_unknown",
            "is_shortened",
            "has_valid_ssl",
            "issuer_reputable_ssl",
            "is_whitelisted",
            # Path/Query features
            "path_length",
            "num_path_components",
            "has_sensitive_words",
            "query_length",
            "num_query_params",
            # Brand impersonation
            "brand_similarity_score",
            "domain_similarity_score",
        ]

    def extract(self, url: str) -> Dict[str, float]:
        """
        Extract all features from a URL.

        Args:
            url: The URL string to analyze

        Returns:
            Dictionary with feature names as keys and feature values as values

        Raises:
            ValueError: If URL is invalid or cannot be parsed
        """
        try:
            # Normalize URL
            url_clean = self._normalize_url(url)
            parsed = self._parse_url(url_clean)
            domain = parsed.netloc.lower().replace("www.", "") if parsed else ""

            features = {}

            # Lexical features
            features.update(self._extract_lexical_features(url_clean))

            # Domain features
            features.update(self._extract_domain_features(url_clean))

            # Path/Query features
            features.update(self._extract_path_query_features(url_clean))

            # Brand similarity
            features.update(self._extract_brand_features(url_clean))

            # Add whitelist metadata for safe override
            features["is_whitelisted"] = float(self._is_whitelisted_domain(domain))

            return features

        except Exception as e:
            logger.error(f"Error extracting features from URL {url}: {str(e)}")
            raise ValueError(f"Invalid URL or extraction error: {str(e)}")

    def to_dataframe(self, features: Dict[str, float]) -> pd.DataFrame:
        """
        Convert extracted features to a pandas DataFrame row.

        Args:
            features: Dictionary of features from extract()

        Returns:
            DataFrame with one row containing all features in correct order
        """
        # Ensure features are in the correct order matching feature_names
        ordered_features = {name: features.get(name, 0) for name in self.feature_names}
        return pd.DataFrame([ordered_features])

    # ==================== LEXICAL FEATURES ====================

    def _extract_lexical_features(self, url: str) -> Dict[str, float]:
        """Extract lexical features from URL string."""
        return {
            "url_length": float(len(url)),
            "num_dots": float(url.count(".")),
            "num_hyphens": float(url.count("-")),
            "num_underscores": float(url.count("_")),
            "num_slashes": float(url.count("/")),
            "num_at_symbols": float(url.count("@")),
            "num_question_marks": float(url.count("?")),
            "num_equals": float(url.count("=")),
            "num_ampersands": float(url.count("&")),
            "has_ip_address": float(self._has_ip_address(url)),
            "url_entropy": float(self._calculate_entropy(url)),
            "digit_ratio": float(self._calculate_digit_ratio(url)),
            "uppercase_ratio": float(self._calculate_uppercase_ratio(url)),
        }

    def _has_ip_address(self, url: str) -> bool:
        """Check if URL contains an IPv4 address."""
        ip_pattern = r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}"
        return bool(re.search(ip_pattern, url))

    def _calculate_entropy(self, text: str) -> float:
        """Calculate Shannon entropy of text (randomness measure)."""
        if not text:
            return 0.0

        entropy = 0.0
        text_len = len(text)

        for char in set(text):
            freq = text.count(char) / text_len
            entropy -= freq * math.log2(freq)

        return entropy

    def _calculate_digit_ratio(self, url: str) -> float:
        """Calculate ratio of digits to total URL length."""
        if not url:
            return 0.0
        digit_count = sum(1 for c in url if c.isdigit())
        return digit_count / len(url)

    def _calculate_uppercase_ratio(self, url: str) -> float:
        """Calculate ratio of uppercase letters to total URL length."""
        if not url:
            return 0.0
        upper_count = sum(1 for c in url if c.isupper())
        return upper_count / len(url)

    # ==================== DOMAIN FEATURES ====================

    def _extract_domain_features(self, url: str) -> Dict[str, float]:
        """Extract domain-related features."""
        parsed = self._parse_url(url)

        if not parsed:
            return {
                "domain_length": 0.0,
                "subdomain_count": 0.0,
                "is_https": 0.0,
                "suspicious_tld": 0.0,
                "has_www": 0.0,
                "domain_age_days": -1.0,
                "is_shortened": 0.0,
            }

        netloc = parsed.netloc.lower()
        scheme = parsed.scheme.lower()

        ssl_features = self._get_ssl_features(netloc)

        return {
            "domain_length": float(len(netloc)),
            "subdomain_count": float(netloc.count(".")),
            "is_https": float(scheme == "https"),
            "suspicious_tld": float(self._is_suspicious_tld(netloc)),
            "has_www": float(netloc.startswith("www")),
            "domain_age_days": float(max(self._get_domain_age(netloc), 0)),
            "domain_age_unknown": float(self._get_domain_age(netloc) < 0),
            "is_shortened": float(self._is_shortened_url(netloc)),
            **ssl_features,
        }

    def _is_whitelisted_domain(self, domain: str) -> bool:
        """Check whether the requested domain is on the trusted whitelist."""
        if not domain:
            return False
        domain = domain.lower().replace("www.", "")
        return any(domain == safe or domain.endswith(f".{safe}") for safe in WHITELISTED_DOMAINS)

    def _parse_url(self, url: str) -> Optional[object]:
        """Safely parse URL and return parsed object."""
        try:
            parsed = urlparse(url)
            if not parsed.netloc:
                # Try adding https:// if no scheme
                parsed = urlparse(f"https://{url}")
            return parsed if parsed.netloc else None
        except Exception as e:
            logger.warning(f"Failed to parse URL {url}: {str(e)}")
            return None

    def _normalize_url(self, url: str) -> str:
        """Normalize URL by adding scheme if missing."""
        url = url.strip()
        if not url.startswith(("http://", "https://")):
            url = f"https://{url}"
        return url

    def _is_suspicious_tld(self, netloc: str) -> bool:
        """Check if domain uses a suspicious TLD."""
        for tld in SUSPICIOUS_TLDS:
            if netloc.endswith(tld):
                return True
        return False

    def _is_shortened_url(self, netloc: str) -> bool:
        """Check if domain is a known URL shortener."""
        netloc_clean = netloc.replace("www.", "")
        return netloc_clean in SHORTENED_DOMAINS

    def _get_domain_age(self, domain: str) -> int:
        """
        Get domain age in days using WHOIS lookup.

        Returns:
            Number of days since registration, or -1 if lookup fails or WHOIS unavailable
        """
        if not WHOIS_AVAILABLE:
            return -1

        try:
            # Remove www. prefix if present
            domain_clean = domain.replace("www.", "")

            # Query WHOIS
            w = whois.whois(domain_clean)

            if not w or not w.creation_date:
                return -1

            # Handle creation_date being either a date or list of dates
            creation_date = (
                w.creation_date[0]
                if isinstance(w.creation_date, list)
                else w.creation_date
            )

            if not isinstance(creation_date, datetime):
                return -1

            # Calculate age in days
            age = (datetime.now() - creation_date).days
            return max(0, age)  # Return 0 if age is negative

        except Exception as e:
            logger.debug(f"WHOIS lookup failed for {domain}: {str(e)}")
            return -1

    # ==================== PATH/QUERY FEATURES ====================

    def _extract_path_query_features(self, url: str) -> Dict[str, float]:
        """Extract path and query string features."""
        parsed = self._parse_url(url)

        if not parsed:
            return {
                "path_length": 0.0,
                "num_path_components": 0.0,
                "has_sensitive_words": 0.0,
                "query_length": 0.0,
                "num_query_params": 0.0,
            }

        path = parsed.path.lower()
        query = parsed.query.lower()
        full_path = f"{path}?{query}" if query else path

        return {
            "path_length": float(len(path)),
            "num_path_components": float(path.count("/")),
            "has_sensitive_words": float(self._has_sensitive_words(full_path)),
            "query_length": float(len(query)),
            "num_query_params": float(query.count("=")),
        }

    def _get_ssl_features(self, domain: str) -> Dict[str, float]:
        """Extract SSL certificate-related features."""
        valid_ssl = 0.0
        issuer_reputable = 0.0

        if not REQUESTS_AVAILABLE:
            return {
                "has_valid_ssl": valid_ssl,
                "issuer_reputable_ssl": issuer_reputable,
            }

        try:
            hostname = domain.replace("www.", "")
            context = ssl.create_default_context()
            with socket.create_connection((hostname, 443), timeout=5) as sock:
                with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                    cert = ssock.getpeercert()
                    if cert:
                        valid_ssl = 1.0
                        issuer = cert.get("issuer", ())
                        issuer_names = [t[0][1].lower() for t in issuer if len(t) and len(t[0]) > 1]
                        reputable_issuers = [
                            "let's encrypt",
                            "letsencrypt",
                            "digicert",
                            "entrust",
                            "globalsign",
                            "sectigo",
                            "comodoca",
                            "comodo",
                            "google trust services",
                            "cloudflare",
                            "amazon",
                            "verisign",
                            "symantec",
                        ]
                        issuer_reputable = 1.0 if any(name in ";".join(issuer_names) for name in reputable_issuers) else 0.0
        except Exception:
            valid_ssl = 0.0
            issuer_reputable = 0.0

        return {
            "has_valid_ssl": valid_ssl,
            "issuer_reputable_ssl": issuer_reputable,
        }

    def _has_sensitive_words(self, text: str) -> bool:
        """Check if text contains sensitive phishing-related keywords."""
        text_lower = text.lower()
        return any(word in text_lower for word in SENSITIVE_WORDS)

    # ==================== BRAND IMPERSONATION ====================

    def _extract_brand_features(self, url: str) -> Dict[str, float]:
        """Extract brand similarity and domain closeness features."""
        parsed = self._parse_url(url)

        if not parsed or not parsed.netloc:
            return {
                "brand_similarity_score": 0.0,
                "domain_similarity_score": 0.0,
            }

        domain = parsed.netloc.lower().replace("www.", "")
        max_similarity = 0.0

        for brand in BRAND_LIST:
            similarity = fuzz.token_set_ratio(domain, brand) / 100.0
            max_similarity = max(max_similarity, similarity)

        domain_similarity = self._calculate_domain_similarity(domain)

        return {
            "brand_similarity_score": float(max_similarity),
            "domain_similarity_score": float(domain_similarity),
        }

    def _calculate_domain_similarity(self, domain: str) -> float:
        """Compute character-level similarity to known legitimate brands/domains."""
        if not domain:
            return 0.0

        best_score = 0.0
        for brand in BRAND_LIST:
            best_score = max(best_score, fuzz.ratio(domain, brand) / 100.0)

        return best_score


def batch_extract_features(
    urls: List[str], show_progress: bool = False
) -> Tuple[List[Dict[str, float]], List[Optional[str]]]:
    """
    Extract features from multiple URLs.

    Args:
        urls: List of URL strings
        show_progress: Whether to show progress bar (requires tqdm)

    Returns:
        Tuple of (list of feature dicts, list of errors for each URL or None if successful)
    """
    extractor = URLFeatureExtractor()
    features_list = []
    errors = []

    iterator = urls
    if show_progress:
        try:
            from tqdm import tqdm

            iterator = tqdm(urls, desc="Extracting features")
        except ImportError:
            logger.warning("tqdm not available, proceeding without progress bar")

    for url in iterator:
        try:
            features = extractor.extract(url)
            features_list.append(features)
            errors.append(None)
        except Exception as e:
            features_list.append({name: 0.0 for name in extractor.feature_names})
            errors.append(str(e))
            logger.warning(f"Failed to extract features for URL {url}: {str(e)}")

    return features_list, errors


if __name__ == "__main__":
    # Example usage
    logging.basicConfig(level=logging.INFO)

    extractor = URLFeatureExtractor()

    # Test URLs
    test_urls = [
        "https://www.google.com",
        "http://suspicious-banking-site.tk/login/verify",
        "https://bit.ly/short",
        "http://192.168.1.1/admin",
    ]

    print("Testing URLFeatureExtractor\n")
    for url in test_urls:
        print(f"URL: {url}")
        try:
            features = extractor.extract(url)
            print(f"Features extracted: {len(features)}")
            print(f"Risk indicators:")
            print(f"  - Has @ symbol: {int(features['num_at_symbols'])}")
            print(f"  - Suspicious TLD: {int(features['suspicious_tld'])}")
            print(f"  - Has sensitive words: {int(features['has_sensitive_words'])}")
            print(f"  - Brand similarity: {features['brand_similarity_score']:.2f}")
            print()
        except Exception as e:
            print(f"Error: {str(e)}\n")
