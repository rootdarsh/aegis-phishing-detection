"""
AEGIS Layer 7 Computer Vision Module: Favicon Perceptual Hashing (dHash)
Computes 64-bit difference hashes (dHash) of fetched website favicons and
compares Hamming distance against genuine enterprise brand icons to catch
visual brand-cloning phishing kits hosted on arbitrary clean-looking domains.
"""

import io
import json
import os
import re
import urllib.parse

import numpy as np
import requests
from PIL import Image

HASH_BANK_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "model",
    "brand_favicon_hashes.json",
)
USER_AGENT = "AEGIS-Security-Scanner/2.0 (+https://github.com/rootdarsh/aegis-phishing-detection)"

_BRAND_HASH_BANK: dict | None = None


def _load_hash_bank() -> dict:
    global _BRAND_HASH_BANK
    if _BRAND_HASH_BANK is not None:
        return _BRAND_HASH_BANK
    if os.path.exists(HASH_BANK_PATH):
        try:
            with open(HASH_BANK_PATH, "r", encoding="utf-8") as f:
                _BRAND_HASH_BANK = json.load(f)
                return _BRAND_HASH_BANK
        except Exception:
            pass
    _BRAND_HASH_BANK = {}
    return _BRAND_HASH_BANK


def compute_dhash_from_bytes(img_bytes: bytes) -> str | None:
    """Compute a 64-bit (16-hex-char) perceptual difference hash from image bytes."""
    if not img_bytes or len(img_bytes) < 32:
        return None
    try:
        im = Image.open(io.BytesIO(img_bytes))
        if im.mode in ("P", "PA", "RGBA", "LA"):
            # Composite transparent icons on a clean white background before grayscale
            rgba = im.convert("RGBA")
            bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
            im = Image.alpha_composite(bg, rgba)
        gray = im.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
        arr = np.asarray(gray, dtype=np.int16)
        diff = arr[:, :-1] > arr[:, 1:]
        bits = "".join("1" if b else "0" for b in diff.flatten())
        return hex(int(bits, 2))[2:].zfill(16)
    except Exception:
        return None


def hamming_distance_hex(hex1: str, hex2: str) -> int:
    """Bit-level Hamming distance between two 16-hex-char (64-bit) dHashes."""
    if not hex1 or not hex2 or len(hex1) != len(hex2):
        return 64
    xor_val = int(hex1, 16) ^ int(hex2, 16)
    return xor_val.bit_count()


def extract_favicon_url(base_url: str, html_snippet: str = "") -> str:
    """Resolve <link rel='icon'> from HTML or fall back to /favicon.ico."""
    if html_snippet:
        icon_match = re.search(
            r'<link[^>]+rel=["\'][^"\']*\bicon\b[^"\']*["\'][^>]+href=["\']([^"\']+)["\']',
            html_snippet,
            re.IGNORECASE,
        )
        if not icon_match:
            icon_match = re.search(
                r'<link[^>]+href=["\']([^"\']+)["\'][^>]+rel=["\'][^"\']*\bicon\b[^"\']*["\']',
                html_snippet,
                re.IGNORECASE,
            )
        if icon_match:
            return urllib.parse.urljoin(base_url, icon_match.group(1).strip())
    parsed = urllib.parse.urlparse(base_url)
    return f"{parsed.scheme}://{parsed.netloc}/favicon.ico"


def inspect_favicon_visual_clone(final_url: str, html_snippet: str = "", max_hamming: int = 10) -> dict:
    """
    Fetch the page favicon and check whether its perceptual dHash closely
    matches a protected brand icon while hosted on an unauthorized domain.
    """
    bank = _load_hash_bank()
    parsed = urllib.parse.urlparse(final_url)
    host = parsed.netloc.split(":")[0].lower()

    result = {
        "checked": False,
        "favicon_url": extract_favicon_url(final_url, html_snippet),
        "favicon_dhash": None,
        "is_visual_clone": False,
        "matched_brand": None,
        "official_domain": None,
        "hamming_distance": None,
        "risk_delta": 0,
        "signals": [],
    }

    if not bank or not host:
        return result

    try:
        resp = requests.get(
            result["favicon_url"],
            timeout=2.0,
            headers={"User-Agent": USER_AGENT},
            stream=True,
        )
        if resp.status_code != 200:
            resp.close()
            return result
        raw = resp.raw.read(262144, decode_content=True)
        resp.close()

        dhash = compute_dhash_from_bytes(raw)
        if not dhash:
            return result

        result["checked"] = True
        result["favicon_dhash"] = dhash

        best_brand = None
        best_official = None
        best_dist = 64

        for brand, meta in bank.items():
            dist = hamming_distance_hex(dhash, meta.get("dhash", ""))
            if dist < best_dist:
                best_dist = dist
                best_brand = brand
                best_official = meta.get("official_domain", "")

        result["hamming_distance"] = best_dist
        if best_brand and best_dist <= max_hamming:
            is_official = host == best_official or host.endswith("." + best_official)
            result["matched_brand"] = best_brand.capitalize()
            result["official_domain"] = best_official
            if not is_official:
                result["is_visual_clone"] = True
                result["risk_delta"] = 35
                result["signals"].append(
                    f"Layer 7 (Computer Vision dHash): Site renders '{best_brand.capitalize()}' favicon "
                    f"(64-bit Hamming distance {best_dist}/64) on unauthorized domain '{host}'."
                )
    except Exception:
        pass

    return result
