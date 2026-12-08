import gzip
import math
import os
import re
import urllib.parse
from collections import Counter

# Core phishing indicator tokens (checked via word boundaries)
SUSPICIOUS_KEYWORDS = [
    r"\blogin\b", r"\bverify\b", r"\bupdate\b", r"\bbank\b",
    r"\baccount\b", r"\bsignin\b", r"\bconfirm\b", r"\bpassword\b",
    r"\bwallet\b", r"\bfree-bonus\b", r"\bclaim-reward\b", r"\bbilling\b",
    r"\bauthenticate\b", r"\bwebscr\b", r"\bcmd\b", r"\bdispatch\b",
    r"\bsecure\b", r"\brecover\b", r"\bsuspended\b", r"\bkyc\b",
    r"\bshipping\b", r"\bpayroll\b", r"\binvoice\b",
]

CREDENTIAL_TOKENS = {
    "login", "signin", "verify", "verification", "update", "confirm",
    "password", "passwd", "auth", "authenticate", "wallet", "recover",
    "suspended", "kyc", "billing", "security", "webscr", "credential", "otp",
}

SUSPICIOUS_TLDS = {
    "tk", "ml", "ga", "cf", "gq", "xyz", "top", "club", "online",
    "site", "work", "icu", "buzz", "rest", "cyou", "cfd", "sbs", "sy",
    "cam", "click", "link", "live", "support", "cc",
}

MULTI_PART_TLDS = {
    "co.in", "edu.in", "ac.in", "gov.in", "net.in", "org.in",
    "co.uk", "org.uk", "ac.uk", "gov.uk",
    "com.au", "net.au", "org.au", "edu.au",
    "co.jp", "ne.jp", "or.jp", "com.br", "com.mx", "com.sg",
}

# Multi-tenant developer, free website builder, DDNS & storage suffixes (Public Suffix behavior)
CLOUD_HOSTING_SUFFIXES = {
    "pages.dev", "github.io", "vercel.app", "netlify.app",
    "herokuapp.com", "onrender.com", "firebaseapp.com", "web.app",
    "appspot.com", "azurewebsites.net", "replit.app", "workers.dev",
    "glitch.me", "blogspot.com", "blogspot.be", "blogspot.in",
    "blogspot.co.uk", "blogspot.de", "blogspot.fr", "wordpress.com",
    "tumblr.com", "s3.amazonaws.com", "amazonaws.com",
    "000webhostapp.com", "weeblysite.com", "weebly.com", "wixsite.com",
    "godaddysites.com", "square.site", "codesandbox.io", "repl.co",
    "duckdns.org", "serveusers.com", "dynamic-dns.net", "ddns.net",
    "sytes.net", "no-ip.com", "hopto.org", "zapto.org", "ddnsking.com",
    "ocry.com", "mixh.jp", "regruhosting.ru", "tmf.org.ru",
    "pantheonsite.io", "webcindario.com", "yolasite.com", "myfreesites.net",
    "my-free.website", "sites.google.com", "storage.googleapis.com",
    "storage.cloud.google.com", "docs.google.com", "drive.google.com",
    "forms.gle", "ipfs.io", "dweb.link", "sharepoint.com", "googleapis.com",
    "1drv.ms", "onedrive.live.com", "123formbuilder.com", "webservis.ru", "app.link",
}

SHORTENER_DOMAINS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd",
    "buff.ly", "adf.ly", "tiny.cc", "lnkd.in", "cutt.ly", "rb.gy", "shorturl.at",
}

# High-trust authoritative domains (AEGIS Layer 2 Whitelist)
TRUSTED_DOMAINS = {
    "google.com", "google.co.in", "youtube.com", "wikipedia.org", "github.com",
    "microsoft.com", "apple.com", "amazon.com", "amazon.in", "linkedin.com",
    "vit.edu", "stackoverflow.com", "reddit.com", "twitter.com", "x.com",
    "netflix.com", "spotify.com", "medium.com", "cloudflare.com", "python.org",
    "paypal.com", "facebook.com", "instagram.com", "binance.com", "sbi.co.in",
    "onlinesbi.sbi", "hdfcbank.com", "icicibank.com", "arxiv.org", "ieee.org",
    "huggingface.co", "kaggle.com", "coursera.org", "mit.edu", "stanford.edu",
    "steamcommunity.com",
}

# Strict High-Risk Financial / Identity Targets
HIGH_RISK_BRANDS = {
    "paypal": "paypal.com",
    "google": "google.com",
    "microsoft": "microsoft.com",
    "apple": "apple.com",
    "amazon": "amazon.com",
    "netflix": "netflix.com",
    "instagram": "instagram.com",
    "facebook": "facebook.com",
    "linkedin": "linkedin.com",
    "binance": "binance.com",
    "cashapp": "cash.app",
    "roblox": "roblox.com",
    "chase": "chase.com",
    "wellsfargo": "wellsfargo.com",
    "sbi": "sbi.co.in",
    "hdfc": "hdfcbank.com",
    "icici": "icicibank.com",
    "github": "github.com",
}

# Community / Academic / Non-Financial Entities (require credential intent to flag)
COMMUNITY_BRANDS = {
    "vit": "vit.edu",
}

TARGET_BRANDS = {**HIGH_RISK_BRANDS, **COMMUNITY_BRANDS}

SUSPICIOUS_EXTENSIONS = (
    ".exe", ".zip", ".scr", ".bat", ".cmd", ".msi", ".vbs",
    ".ps1", ".apk", ".iso", ".rar", ".dll", ".jar", ".7z",
)

IP_PATTERN = re.compile(
    r"^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$"
)

FEATURE_NAMES = [
    "url_length",
    "domain_length",
    "sld_length",
    "path_length",
    "query_length",
    "count_subdomains",
    "longest_token_len",
    "sld_word_count",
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
    "max_char_repeat",
    "vowel_ratio_sld",
    "url_entropy",
    "domain_entropy",
    "has_https",
    "has_www",
    "https_token_in_domain",
    "http_in_path_or_query",
    "has_ip",
    "has_punycode",
    "is_shortened",
    "has_double_slash_in_path",
    "has_port",
    "suspicious_word_count",
    "suspicious_tld",
    "is_shared_cloud",
    "brand_in_domain",
    "brand_in_path",
    "suspicious_ext",
]

_TRANCO_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model", "tranco_top1m.txt.gz")
_TRANCO_RANKS: dict[str, int] | None = None


def reload_tranco_ranks() -> dict[str, int]:
    """Load or reload local Tranco Top 1M reputation lookup table into memory."""
    global _TRANCO_RANKS
    ranks: dict[str, int] = {}
    if os.path.exists(_TRANCO_PATH):
        try:
            with gzip.open(_TRANCO_PATH, "rt", encoding="utf-8") as f:
                for idx, line in enumerate(f, 1):
                    dom = line.strip()
                    if dom:
                        ranks[dom] = idx
        except Exception:
            ranks = {}
    _TRANCO_RANKS = ranks
    return ranks


def get_domain_reputation_rank(domain: str) -> int | None:
    """Return Tranco Top 1M rank (1..1,000,000) for standalone non-cloud, non-shortener domains."""
    clean = domain.lower().split(":")[0].strip(".")
    if not clean or IP_PATTERN.match(clean):
        return None
    registrable, _, _, _, is_shared_cloud = extract_registrable_parts(clean)
    if is_shared_cloud or clean in SHORTENER_DOMAINS or registrable in SHORTENER_DOMAINS:
        return None
    ranks = _TRANCO_RANKS if _TRANCO_RANKS is not None else reload_tranco_ranks()
    return ranks.get(registrable)


def shannon_entropy(text: str) -> float:
    """Compute Shannon character entropy (bits per character) for randomness detection."""
    if not text:
        return 0.0
    length = len(text)
    counts = Counter(text)
    entropy = -sum((c / length) * math.log2(c / length) for c in counts.values())
    return round(entropy, 4)


def extract_registrable_parts(domain: str) -> tuple[str, str, str, int, int]:
    """
    Split domain into:
      (registrable_domain, sld_label, tld_suffix, subdomain_count, is_shared_cloud)
    Correctly handles both multi-part ccTLDs (.co.in, .co.uk) and multi-tenant
    developer/cloud hosting suffixes (.pages.dev, .github.io, .vercel.app, etc.).
    """
    clean = domain.lower().split(":")[0].strip(".")
    parts = [p for p in clean.split(".") if p]
    if len(parts) < 2:
        return clean, clean, "", 0, 0

    last_two = ".".join(parts[-2:])
    last_three = ".".join(parts[-3:]) if len(parts) >= 3 else ""

    if clean in CLOUD_HOSTING_SUFFIXES:
        return clean, parts[0], clean, 0, 1

    if last_three in CLOUD_HOSTING_SUFFIXES and len(parts) >= 4:
        tld = last_three
        sld = parts[-4]
        registrable = ".".join(parts[-4:])
        sub_count = max(0, len(parts) - 4)
        return registrable, sld, tld, sub_count, 1

    if last_two in CLOUD_HOSTING_SUFFIXES and len(parts) >= 3:
        tld = last_two
        sld = parts[-3]
        registrable = ".".join(parts[-3:])
        sub_count = max(0, len(parts) - 3)
        return registrable, sld, tld, sub_count, 1

    if last_two in MULTI_PART_TLDS and len(parts) >= 3:
        tld = last_two
        sld = parts[-3]
        registrable = ".".join(parts[-3:])
        sub_count = max(0, len(parts) - 3)
        return registrable, sld, tld, sub_count, 0

    tld = parts[-1]
    sld = parts[-2]
    registrable = ".".join(parts[-2:])
    sub_count = max(0, len(parts) - 2)
    return registrable, sld, tld, sub_count, 0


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
        "8": "b", "@": "a", "vv": "w", "rn": "m", "cl": "d",
    }
    t = text.lower()
    for k, v in substitutions.items():
        t = t.replace(k, v)
    return t


def _has_credential_context(url_str: str, host_tokens: set[str]) -> bool:
    path_query_tokens = set(re.split(r"[^a-z0-9]+", url_str.lower()))
    all_tokens = host_tokens | path_query_tokens
    return bool(all_tokens & CREDENTIAL_TOKENS)


def detect_brand_impersonation(domain: str, url: str) -> dict:
    """
    Context-Aware Brand Impersonation & Typosquatting Hunter.
    - Separates hosting suffixes (.github.io, .pages.dev) before inspecting brand tokens
      so `student-portal.github.io` does not trigger `Spoofing GitHub`.
    - Requires credential intent before flagging community/college mentions such as
      `vit-tt.pages.dev`.
    """
    domain = domain.lower().split(":")[0].strip(".")
    if not domain or IP_PATTERN.match(domain):
        return {"is_impersonation": False}

    for _, official in TARGET_BRANDS.items():
        if domain == official or domain.endswith("." + official):
            return {"is_impersonation": False}

    _, core_label, tld_suffix, sub_count, is_shared_cloud = extract_registrable_parts(domain)

    # Strip hosting/TLD suffix when tokenizing host so `.github.io` never triggers `"github"`
    host_prefix = domain[: -(len(tld_suffix) + 1)] if tld_suffix and domain.endswith("." + tld_suffix) else domain
    normalized_core = normalize_homoglyphs(core_label)
    normalized_prefix = normalize_homoglyphs(host_prefix)
    domain_tokens = set(re.split(r"[^a-z0-9]+", normalized_prefix)) - {""}
    raw_tokens = set(re.split(r"[^a-z0-9]+", host_prefix)) - {""}

    parsed = urllib.parse.urlparse(url if "://" in url else "http://" + url)
    path_query = (parsed.path or "") + " " + (parsed.query or "")
    path_tokens = set(re.split(r"[^a-z0-9]+", path_query.lower())) - {""}
    credential_ctx = _has_credential_context(url, domain_tokens)

    tranco_rank = get_domain_reputation_rank(domain)
    is_established_pub = tranco_rank is not None and tranco_rank <= 1_000_000
    editorial_prefixes = ("/blog/", "/news/", "/article/", "/articles/", "/wiki/", "/docs/", "/help/", "/faq/", "/about/", "/story/", "/press/", "/tag/", "/category/")
    is_editorial_path = any(seg in (parsed.path or "").lower() for seg in editorial_prefixes)

    # First check high-confidence structural brand spoofing across HIGH_RISK_BRANDS
    for brand, official in HIGH_RISK_BRANDS.items():
        if normalized_core == brand and core_label != brand:
            return {
                "is_impersonation": True,
                "high_confidence": True,
                "spoofed_brand": brand.capitalize(),
                "official_domain": official,
                "technique": "Visual Homoglyph Substitution",
                "penalty": 55,
            }

        is_popular_regional_official = (
            not is_shared_cloud
            and core_label == brand
            and tranco_rank is not None
            and tranco_rank <= 50_000
            and sub_count <= 1
            and not credential_ctx
        )
        if not is_shared_cloud and core_label == brand and not (domain == official or domain.endswith("." + official)) and not is_popular_regional_official:
            return {
                "is_impersonation": True,
                "high_confidence": True,
                "spoofed_brand": brand.capitalize(),
                "official_domain": official,
                "technique": "Unofficial Domain / TLD Spoofing",
                "penalty": 50,
            }

        # Require length-proportional edit distance so short SLD/words (e.g. pypl, share, apply) don't false-fire
        dist = levenshtein_distance(normalized_core, brand)
        strict_typo = (
            (len(brand) >= 6 and dist == 1)
            or (len(brand) >= 8 and dist == 2)
            or (len(brand) == 5 and dist == 1 and not (is_established_pub and not credential_ctx))
            or (len(brand) in (5, 6, 7) and dist == 2 and credential_ctx and not is_established_pub)
        )
        if strict_typo and abs(len(normalized_core) - len(brand)) <= 2:
            return {
                "is_impersonation": True,
                "high_confidence": True,
                "spoofed_brand": brand.capitalize(),
                "official_domain": official,
                "technique": f"Visual Typosquatting (Edit Distance: {dist})",
                "penalty": 55,
            }

        is_tranco_corporate_sibling = (
            not is_shared_cloud
            and tranco_rank is not None
            and tranco_rank <= 100_000
            and sub_count <= 1
            and not credential_ctx
            and brand in normalize_homoglyphs(core_label)
        )
        # Brand token inside hostname on non-official domain
        if (brand in domain_tokens or (len(brand) >= 5 and brand in normalized_prefix)) and not is_tranco_corporate_sibling:
            if brand in domain_tokens or brand in raw_tokens or normalized_core != core_label:
                # On shared cloud hosting (pages.dev / github.io), require credential context or token combo
                if not is_shared_cloud or credential_ctx:
                    return {
                        "is_impersonation": True,
                        "high_confidence": True,
                        "spoofed_brand": brand.capitalize(),
                        "official_domain": official,
                        "technique": "Unauthorized Brand Token in Hostname",
                        "penalty": 50,
                    }

        # Brand token spoofed inside URL path on unrelated domain (exempt non-credential editorial/Tranco mentions)
        if brand in path_tokens and not is_shared_cloud and (credential_ctx or (not is_established_pub and not is_editorial_path)):
            return {
                "is_impersonation": True,
                "high_confidence": credential_ctx,
                "spoofed_brand": brand.capitalize(),
                "official_domain": official,
                "technique": "Target Brand Token Embedded in URL Path",
                "penalty": 35 if credential_ctx else 20,
            }

    # Community/college brands: only alert if homoglyph spoofing or credential context exists
    for brand, official in COMMUNITY_BRANDS.items():
        if normalized_core == brand and core_label != brand:
            return {
                "is_impersonation": True,
                "high_confidence": True,
                "spoofed_brand": brand.upper(),
                "official_domain": official,
                "technique": "Visual Homoglyph Substitution",
                "penalty": 50,
            }
        if brand in domain_tokens and credential_ctx:
            return {
                "is_impersonation": True,
                "high_confidence": True,
                "spoofed_brand": brand.upper(),
                "official_domain": official,
                "technique": "Institutional Brand + Credential Context",
                "penalty": 45,
            }

    return {"is_impersonation": False}


def _max_char_repeat(text: str) -> int:
    best = 0
    cur = 0
    prev = ""
    for ch in text:
        if ch.isalnum() and ch == prev:
            cur += 1
        elif ch.isalnum():
            cur = 1
        else:
            cur = 0
        prev = ch
        if cur > best:
            best = cur
    return best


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
    registrable, sld, tld, count_subdomains, is_shared_cloud = extract_registrable_parts(domain)
    if has_ip:
        count_subdomains = 0
        tld = ""
        sld = domain
        is_shared_cloud = 0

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
    has_www = 1 if domain.startswith("www.") else 0
    https_token_in_domain = 1 if "https" in domain else 0
    path_query_lower = (path + "?" + query).lower()
    http_in_path_or_query = 1 if ("http://" in path_query_lower or "https://" in path_query_lower) else 0

    is_shortened = 1 if domain in SHORTENER_DOMAINS else 0
    lower_url = url_str.lower()
    suspicious_word_count = sum(
        1 for kw_pattern in SUSPICIOUS_KEYWORDS if re.search(kw_pattern, lower_url)
    )

    has_punycode = 1 if "xn--" in domain else 0
    path_len = len(path)
    query_len = len(query)
    has_double_slash = 1 if "//" in path else 0

    camel_normalized = re.sub(r"(?<=[a-z])(?=[A-Z][a-z])", " ", url_str)
    tokens = [t for t in re.split(r"[^a-zA-Z0-9]+", camel_normalized) if t]
    longest_token_len = max((len(t) for t in tokens), default=0)
    sld_words = [t for t in re.split(r"[^a-zA-Z0-9]+", sld) if t]

    url_entropy = shannon_entropy(url_str)
    # Measure domain entropy strictly on the app/SLD label (avoids inflating cloud suffixes)
    domain_entropy = shannon_entropy(sld)
    suspicious_tld = 1 if tld in SUSPICIOUS_TLDS else 0

    sld_alpha = [c for c in sld.lower() if c.isalpha()]
    vowel_ratio_sld = round(sum(1 for c in sld_alpha if c in "aeiou") / max(len(sld_alpha), 1), 4)
    max_repeat = _max_char_repeat(domain)

    # Positional brand signals (without false-triggering on the official brand itself)
    host_prefix = domain[: -(len(tld) + 1)] if tld and domain.endswith("." + tld) else domain
    host_tokens = set(re.split(r"[^a-z0-9]+", normalize_homoglyphs(host_prefix))) - {""}
    path_tokens = set(re.split(r"[^a-z0-9]+", (path + " " + query).lower())) - {""}

    is_official_brand_host = any(
        domain == official or domain.endswith("." + official)
        for official in HIGH_RISK_BRANDS.values()
    )
    brand_in_domain = (
        0 if is_official_brand_host else (1 if (host_tokens & set(HIGH_RISK_BRANDS.keys())) else 0)
    )
    brand_in_path = (
        0 if is_official_brand_host else (1 if (path_tokens & set(HIGH_RISK_BRANDS.keys())) else 0)
    )
    suspicious_ext = 1 if path.lower().endswith(SUSPICIOUS_EXTENSIONS) else 0

    return {
        "url_length": len(url_str),
        "domain_length": len(domain),
        "sld_length": len(sld),
        "path_length": path_len,
        "query_length": query_len,
        "count_subdomains": count_subdomains,
        "longest_token_len": longest_token_len,
        "sld_word_count": len(sld_words),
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
        "max_char_repeat": max_repeat,
        "vowel_ratio_sld": vowel_ratio_sld,
        "url_entropy": url_entropy,
        "domain_entropy": domain_entropy,
        "has_https": has_https,
        "has_www": has_www,
        "https_token_in_domain": https_token_in_domain,
        "http_in_path_or_query": http_in_path_or_query,
        "has_ip": has_ip,
        "has_punycode": has_punycode,
        "is_shortened": is_shortened,
        "has_double_slash_in_path": has_double_slash,
        "has_port": has_port,
        "suspicious_word_count": suspicious_word_count,
        "suspicious_tld": suspicious_tld,
        "is_shared_cloud": is_shared_cloud,
        "brand_in_domain": brand_in_domain,
        "brand_in_path": brand_in_path,
        "suspicious_ext": suspicious_ext,
    }


_SOVEREIGN_AUTH_RE = re.compile(
    r"(?:\.(?:gov|gob|edu|ac|mil|nic|res)\.[a-z]{2}|\.k12\.[a-z]{2}\.us|\.(?:edu|gov|mil))$"
)


def is_trusted_authority(domain: str) -> bool:
    """Check if domain is an established trusted authority or restricted sovereign/academic domain."""
    domain = domain.lower().split(":")[0].strip(".")
    _, _, _, _, is_shared_cloud = extract_registrable_parts(domain)
    if is_shared_cloud:
        return False
    for td in TRUSTED_DOMAINS:
        if domain == td or domain.endswith("." + td):
            return True
    if _SOVEREIGN_AUTH_RE.search(domain):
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
    if features.get("brand_in_path"):
        reasons.append("Target brand name embedded inside URL path on an unrelated host.")
    if features.get("suspicious_tld"):
        reasons.append("Hosted on a high-abuse / low-cost TLD commonly leveraged in disposable phishing kits.")
    if features.get("count_subdomains", 0) >= 3:
        reasons.append(f"Abnormally deep subdomain nesting ({features['count_subdomains']} subdomains).")
    if features.get("domain_hyphens", 0) >= 2 and features.get("suspicious_word_count", 0) >= 1:
        reasons.append(f"Multiple hyphens ({features['domain_hyphens']}) paired with sensitive keywords in hostname.")
    if features.get("suspicious_word_count", 0) >= 2:
        reasons.append("High concentration of credential/authentication keywords in URL.")
    if features.get("has_double_slash_in_path"):
        reasons.append("Double slash '//' detected inside URI path (open redirect evasion).")
    if features.get("domain_entropy", 0) >= 4.1:
        reasons.append(f"Elevated SLD Shannon entropy ({features['domain_entropy']} bits/char) suggesting randomized DGA hosting.")
    if not features.get("has_https"):
        reasons.append("Lacks HTTPS transport layer encryption (cleartext HTTP).")
    if features.get("url_length", 0) > 85:
        reasons.append(f"Anomalous URL length ({features['url_length']} characters).")

    if not reasons:
        reasons.append("Structural lexical features align with standard web URL patterns.")
    return reasons
