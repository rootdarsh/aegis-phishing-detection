import math
import re
import urllib.parse
from collections import Counter

# Core phishing indicator tokens (checked via word boundaries)
SUSPICIOUS_KEYWORDS = [
    r"\blogin\b", r"\bverify\b", r"\bupdate\b", r"\bbank\b",
    r"\baccount\b", r"\bsignin\b", r"\bconfirm\b", r"\bpassword\b",
    r"\bwallet\b", r"\bfree-bonus\b", r"\bclaim-reward\b", r"\bbilling\b",
    r"\bauthenticate\b", r"\bwebscr\b", r"\bcmd\b", r"\bdispatch\b",
    r"\bsecure\b", r"\brecover\b", r"\bsuspended\b", r"\bkyc\b"
]

SUSPICIOUS_TLDS = {
    "tk", "ml", "ga", "cf", "gq", "xyz", "top", "club", "online",
    "site", "work", "icu", "buzz", "rest", "cyou", "cfd", "sbs", "sy",
    "cam", "click", "link", "live", "support"
}

MULTI_PART_TLDS = {
    "co.in", "edu.in", "ac.in", "gov.in", "net.in", "org.in",
    "co.uk", "org.uk", "ac.uk", "gov.uk",
    "com.au", "net.au", "org.au", "edu.au",
    "co.jp", "ne.jp", "or.jp", "com.br", "com.mx", "com.sg"
}

SHORTENER_DOMAINS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd",
    "buff.ly", "adf.ly", "tiny.cc", "lnkd.in", "cutt.ly", "rb.gy", "shorturl.at"
}

# High-trust authoritative domains (AEGIS Layer 2 Whitelist)
TRUSTED_DOMAINS = {
    "google.com", "google.co.in", "youtube.com", "wikipedia.org", "github.com",
    "microsoft.com", "apple.com", "amazon.com", "amazon.in", "linkedin.com",
    "vit.edu", "stackoverflow.com", "reddit.com", "twitter.com", "x.com",
    "netflix.com", "spotify.com", "medium.com", "cloudflare.com", "python.org",
    "paypal.com", "facebook.com", "instagram.com", "binance.com", "sbi.co.in",
    "onlinesbi.sbi", "hdfcbank.com", "icicibank.com", "arxiv.org", "ieee.org",
    "huggingface.co", "kaggle.com", "coursera.org", "mit.edu", "stanford.edu"
}

# Targeted Brands for Active Impersonation & Typosquatting Hunter
TARGET_BRANDS = {
    "paypal": "paypal.com",
    "google": "google.com",
    "microsoft": "microsoft.com",
    "apple": "apple.com",
    "amazon": "amazon.com",
    "netflix": "netflix.com",
    "instagram": "instagram.com",
    "facebook": "facebook.com",
    "binance": "binance.com",
    "cashapp": "cash.app",
    "roblox": "roblox.com",
    "chase": "chase.com",
    "wellsfargo": "wellsfargo.com",
    "vit": "vit.edu",
    "sbi": "sbi.co.in",
    "hdfc": "hdfcbank.com",
    "icici": "icicibank.com",
    "github": "github.com"
}

IP_PATTERN = re.compile(
    r"^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$"
)

FEATURE_NAMES = [
    "url_length",
    "domain_length",
    "path_length",
    "query_length",
    "count_subdomains",
    "longest_token_len",
    "count_dots",
    "count_hyphens",
    "domain_hyphens",
    "count_at",
    "count_question",
    "count_percent",
    "count_equal",
    "count_slash",
    "count_digits",
    "digit_ratio",
    "host_digit_ratio",
    "has_https",
    "https_token_in_domain",
    "has_ip",
    "has_punycode",
    "is_shortened",
    "has_double_slash_in_path",
    "has_port",
    "url_entropy",
    "domain_entropy",
    "suspicious_word_count",
    "suspicious_tld",
]


def shannon_entropy(text: str) -> float:
    """Compute Shannon character entropy (bits per character) for randomness/DGA detection."""
    if not text:
        return 0.0
    length = len(text)
    counts = Counter(text)
    entropy = -sum((c / length) * math.log2(c / length) for c in counts.values())
    return round(entropy, 4)


def extract_registrable_parts(domain: str) -> tuple[str, str, str, int]:
    """
    Split domain into (registrable_domain, sld_label, tld_suffix, subdomain_count).
    Handles common two-part public suffixes such as .co.in, .edu.in, .co.uk.
    """
    clean = domain.lower().split(":")[0].strip(".")
    parts = [p for p in clean.split(".") if p]
    if len(parts) < 2:
        return clean, clean, "", 0

    last_two = ".".join(parts[-2:])
    if last_two in MULTI_PART_TLDS and len(parts) >= 3:
        tld = last_two
        sld = parts[-3]
        registrable = ".".join(parts[-3:])
        sub_count = max(0, len(parts) - 3)
    else:
        tld = parts[-1]
        sld = parts[-2]
        registrable = ".".join(parts[-2:])
        sub_count = max(0, len(parts) - 2)

    return registrable, sld, tld, sub_count


def levenshtein_distance(s1: str, s2: str) -> int:
    """Calculates Levenshtein edit distance between two strings."""
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)
    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
    return previous_row[-1]


def normalize_homoglyphs(text: str) -> str:
    """Normalizes visual character substitutions (e.g. paypa1 -> paypal, rn -> m)."""
    substitutions = {
        "0": "o", "1": "l", "3": "e", "4": "a", "5": "s",
        "8": "b", "@": "a", "vv": "w", "rn": "m", "cl": "d"
    }
    t = text.lower()
    for k, v in substitutions.items():
        t = t.replace(k, v)
    return t


def detect_brand_impersonation(domain: str, url: str) -> dict:
    """
    Active Brand Impersonation & Typosquatting Hunter.
    Uses token-bounded matching and homoglyph normalization to prevent substring
    false positives (e.g., 'vitamin.com' will never trigger on 'vit').
    """
    domain = domain.lower().split(":")[0].strip(".")
    if not domain or IP_PATTERN.match(domain):
        return {"is_impersonation": False}

    # Check if host itself is the genuine official brand domain
    for brand, official in TARGET_BRANDS.items():
        if domain == official or domain.endswith("." + official):
            return {"is_impersonation": False}

    _, core_label, _, _ = extract_registrable_parts(domain)
    normalized_core = normalize_homoglyphs(core_label)
    normalized_full = normalize_homoglyphs(domain)
    domain_tokens = set(re.split(r"[^a-z0-9]+", normalized_full))
    raw_tokens = set(re.split(r"[^a-z0-9]+", domain))

    for brand, official in TARGET_BRANDS.items():
        # Case A1: Exact visual homoglyph match on SLD (e.g., paypa1.com -> paypal, v1t.com -> vit)
        if normalized_core == brand and core_label != brand:
            return {
                "is_impersonation": True,
                "spoofed_brand": brand.capitalize(),
                "official_domain": official,
                "technique": "Visual Homoglyph Substitution",
                "penalty": 55,
            }

        # Case A2: Unofficial TLD brand clone (e.g., paypal.xyz, roblox.com.sy)
        if core_label == brand and not (domain == official or domain.endswith("." + official)):
            return {
                "is_impersonation": True,
                "spoofed_brand": brand.capitalize(),
                "official_domain": official,
                "technique": "Unofficial Domain / TLD Spoofing",
                "penalty": 50,
            }

        # Case A3: Visual Typosquatting (Levenshtein distance 1-2 on brands with len >= 5,
        # or distance 1 for len == 4, avoiding 3-letter brand over-triggering)
        max_dist = 2 if len(brand) >= 5 else (1 if len(brand) == 4 else 0)
        if max_dist > 0:
            dist = levenshtein_distance(normalized_core, brand)
            if 1 <= dist <= max_dist:
                return {
                    "is_impersonation": True,
                    "spoofed_brand": brand.capitalize(),
                    "official_domain": official,
                    "technique": f"Visual Typosquatting (Edit Distance: {dist})",
                    "penalty": 55,
                }

        # Case B: Exact token-based Brand Squatting in hostname/subdomains
        # e.g., paypal-security.top -> tokens {'paypal', 'security', 'top'}
        # Safe against false positives like 'vitamin.com' -> {'vitamin', 'com'}
        if brand in domain_tokens or (len(brand) >= 5 and brand in normalized_full):
            # Guard against legitimate multi-word brands where raw domain differs cleanly
            if brand in domain_tokens or brand in raw_tokens or normalized_core != core_label:
                return {
                    "is_impersonation": True,
                    "spoofed_brand": brand.capitalize(),
                    "official_domain": official,
                    "technique": "Unauthorized Brand Token in Hostname",
                    "penalty": 50,
                }

    return {"is_impersonation": False}


def extract_features_from_url(url: str) -> dict:
    url_str = str(url).strip()
    has_scheme = url_str.lower().startswith(("http://", "https://"))
    url_with_scheme = url_str if has_scheme else "http://" + url_str

    try:
        parsed = urllib.parse.urlparse(url_with_scheme)
    except Exception:
        parsed = urllib.parse.urlparse("http://" + url_str)

    netloc = parsed.netloc.lower()
    has_port = 1 if ":" in netloc and not netloc.endswith("]") else 0
    domain = netloc.split(":")[0]
    path = parsed.path or ""
    query = parsed.query or ""

    has_ip = 1 if IP_PATTERN.match(domain) else 0
    _, _, tld, count_subdomains = extract_registrable_parts(domain)
    if has_ip:
        count_subdomains = 0
        tld = ""

    count_dots = url_str.count(".")
    count_hyphens = url_str.count("-")
    domain_hyphens = domain.count("-")
    count_at = url_str.count("@")
    count_question = url_str.count("?")
    count_percent = url_str.count("%")
    count_equal = url_str.count("=")
    count_slash = url_str.count("/")

    digits = sum(c.isdigit() for c in url_str)
    host_digits = sum(c.isdigit() for c in domain)
    url_len = max(len(url_str), 1)
    dom_len = max(len(domain), 1)
    digit_ratio = round(digits / url_len, 4)
    host_digit_ratio = round(host_digits / dom_len, 4)

    has_https = 1 if url_str.lower().startswith("https://") else 0
    https_token_in_domain = 1 if "https" in domain else 0
    is_shortened = 1 if domain in SHORTENER_DOMAINS else 0

    lower_url = url_str.lower()
    suspicious_word_count = sum(
        1 for kw_pattern in SUSPICIOUS_KEYWORDS if re.search(kw_pattern, lower_url)
    )

    has_punycode = 1 if "xn--" in domain else 0
    path_len = len(path)
    query_len = len(query)
    has_double_slash = 1 if "//" in path else 0

    tokens = [t for t in re.split(r"[^a-zA-Z0-9]+", url_str) if t]
    longest_token_len = max((len(t) for t in tokens), default=0)

    url_entropy = shannon_entropy(url_str)
    domain_entropy = shannon_entropy(domain)
    suspicious_tld = 1 if tld in SUSPICIOUS_TLDS else 0

    return {
        "url_length": len(url_str),
        "domain_length": len(domain),
        "path_length": path_len,
        "query_length": query_len,
        "count_subdomains": count_subdomains,
        "longest_token_len": longest_token_len,
        "count_dots": count_dots,
        "count_hyphens": count_hyphens,
        "domain_hyphens": domain_hyphens,
        "count_at": count_at,
        "count_question": count_question,
        "count_percent": count_percent,
        "count_equal": count_equal,
        "count_slash": count_slash,
        "count_digits": digits,
        "digit_ratio": digit_ratio,
        "host_digit_ratio": host_digit_ratio,
        "has_https": has_https,
        "https_token_in_domain": https_token_in_domain,
        "has_ip": has_ip,
        "has_punycode": has_punycode,
        "is_shortened": is_shortened,
        "has_double_slash_in_path": has_double_slash,
        "has_port": has_port,
        "url_entropy": url_entropy,
        "domain_entropy": domain_entropy,
        "suspicious_word_count": suspicious_word_count,
        "suspicious_tld": suspicious_tld,
    }


def is_trusted_authority(domain: str) -> bool:
    """Check if domain is an established trusted authority or educational domain."""
    domain = domain.lower().split(":")[0].strip(".")
    for td in TRUSTED_DOMAINS:
        if domain == td or domain.endswith("." + td):
            return True
    if domain.endswith((".edu", ".gov", ".ac.in", ".edu.in")):
        return True
    return False


def get_heuristic_reasons(features: dict, url: str) -> list[str]:
    reasons = []
    parsed = urllib.parse.urlparse(url if "://" in url else "http://" + url)
    domain = parsed.netloc.split(":")[0]

    if is_trusted_authority(domain):
        reasons.append("Domain is recognized as a verified, high-reputation authoritative host.")
        return reasons

    if features.get("has_ip"):
        reasons.append("URL uses a raw numerical IP address instead of an authenticated domain name.")
    if features.get("is_shortened"):
        reasons.append("URL uses a redirection shortener which hides destination endpoints.")
    if features.get("count_at", 0) > 0:
        reasons.append("Contains '@' symbol frequently abused to mask the true destination host.")
    if features.get("has_punycode"):
        reasons.append("Uses Punycode (xn--) indicating a potential Internationalized Homograph attack.")
    if features.get("https_token_in_domain"):
        reasons.append("Deceptive 'https' token embedded inside hostname to mimic secure transport.")
    if features.get("suspicious_tld"):
        reasons.append("Hosted on a high-abuse / low-cost TLD commonly leveraged in disposable phishing kits.")
    if features.get("count_subdomains", 0) >= 3:
        reasons.append(f"Abnormally deep subdomain nesting ({features['count_subdomains']} subdomains).")
    if features.get("domain_hyphens", 0) >= 2:
        reasons.append(f"Multiple hyphens inside hostname ({features['domain_hyphens']}) suggesting brand/keyword stuffing.")
    if features.get("suspicious_word_count", 0) >= 2:
        reasons.append("High concentration of credential/authentication keywords in URL.")
    if features.get("has_double_slash_in_path"):
        reasons.append("Double slash '//' detected inside URI path (open redirect evasion).")
    if features.get("domain_entropy", 0) >= 3.8:
        reasons.append(f"Elevated hostname Shannon entropy ({features['domain_entropy']} bits/char) suggesting randomized DGA hosting.")
    if not features.get("has_https"):
        reasons.append("Lacks HTTPS transport layer encryption (cleartext HTTP).")
    if features.get("url_length", 0) > 85:
        reasons.append(f"Anomalous URL length ({features['url_length']} characters).")

    if not reasons:
        reasons.append("Structural lexical features align with standard web URL patterns.")
    return reasons
