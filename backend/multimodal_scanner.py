"""
AEGIS Multi-Modal Threat Scanner:
1. "Quishing" (QR Code Phishing) Decoder & Annotator via OpenCV
2. Email / WhatsApp / SMS Bait & Link-Spoofing Analyzer
"""

import base64
import re
import urllib.parse

import cv2
import numpy as np

from feature_extractor import extract_registrable_parts

URGENCY_PATTERNS = [
    (r"\b(immediately|urgent|within\s+24\s*hours?|expires?\s+today|act\s+now|final\s+warning)\b", "High-pressure time urgency"),
    (r"\b(account\s+(?:suspended|blocked|locked|disabled|compromised)|unauthorized\s+login)\b", "Account suspension fear lure"),
    (r"\b(kyc|pan\s+card|aadhaar|verify\s+(?:your\s+)?(?:identity|account|wallet)|update\s+billing)\b", "Credential / KYC verification lure"),
    (r"\b(claim\s+(?:your\s+)?(?:reward|prize|bonus|refund)|lottery|winner|otp|cvv)\b", "Financial reward / OTP harvesting lure"),
]


def _try_decode_qr(img: np.ndarray) -> tuple[list[str], list[np.ndarray]]:
    """Run OpenCV QRCodeDetector across raw, grayscale, and thresholded variants."""
    detector = cv2.QRCodeDetector()
    candidates = [img]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    candidates.append(gray)
    _, otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    candidates.append(otsu)

    for variant in candidates:
        try:
            ok, decoded_info, points, _ = detector.detectAndDecodeMulti(variant)
            if ok and decoded_info:
                texts = [t.strip() for t in decoded_info if t and t.strip()]
                pts_list = list(points) if points is not None else []
                if texts:
                    return texts, pts_list
        except Exception:
            pass
        try:
            val, pts, _ = detector.detectAndDecode(variant)
            if val and val.strip():
                pts_list = [pts[0]] if pts is not None and len(pts) > 0 else []
                return [val.strip()], pts_list
        except Exception:
            pass

    return [], []


def scan_qr_image_bytes(image_bytes: bytes, url_analyzer_fn) -> dict:
    """
    Decode QR codes from raw image bytes using OpenCV, annotate bounding polygons
    by threat verdict, and analyze every embedded URL via the 7-layer pipeline.
    """
    arr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return {"qr_detected": False, "error": "Invalid or unsupported image file.", "items": []}

    decoded_texts, polygons = _try_decode_qr(img)
    if not decoded_texts:
        return {
            "qr_detected": False,
            "error": "No readable QR code found in the uploaded image.",
            "items": [],
        }

    annotated = img.copy()
    items = []
    highest_risk = 0
    overall_verdict = "Safe"

    for idx, payload in enumerate(decoded_texts):
        is_url = bool(re.match(r"^(https?://|[a-zA-Z0-9-]+\.[a-zA-Z]{2,})", payload, re.IGNORECASE))
        target_url = payload if payload.lower().startswith(("http://", "https://")) else f"http://{payload}"

        if is_url:
            scan_res = url_analyzer_fn(target_url, deep=True)
        else:
            scan_res = {
                "url": payload,
                "risk_score": 10,
                "verdict": "Safe",
                "reasons": ["Decoded QR payload is plain text (non-URL)."],
                "scan_mode": "text_payload",
            }

        risk = int(scan_res.get("risk_score", 0))
        verdict = scan_res.get("verdict", "Safe")
        if risk >= highest_risk:
            highest_risk = risk
            overall_verdict = verdict

        # BGR bounding box color matching risk level
        box_color = (57, 161, 56)  # Green
        if verdict == "Dangerous":
            box_color = (48, 48, 229)  # Red
        elif verdict == "Suspicious":
            box_color = (32, 107, 221)  # Orange

        if idx < len(polygons) and polygons[idx] is not None:
            pts = np.int32(polygons[idx]).reshape((-1, 1, 2))
            cv2.polylines(annotated, [pts], isClosed=True, color=box_color, thickness=4)
            x, y = int(pts[0][0][0]), max(22, int(pts[0][0][1]) - 8)
            cv2.putText(
                annotated,
                f"AEGIS: {verdict.upper()} ({risk}/100)",
                (x, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                box_color,
                2,
                cv2.LINE_AA,
            )

        items.append({
            "decoded_payload": payload,
            "is_url": is_url,
            "analysis": scan_res,
        })

    ok_enc, png_buf = cv2.imencode(".png", annotated)
    annotated_b64 = base64.b64encode(png_buf.tobytes()).decode("ascii") if ok_enc else None

    return {
        "qr_detected": True,
        "count": len(items),
        "highest_risk_score": highest_risk,
        "overall_verdict": overall_verdict,
        "annotated_image_b64": annotated_b64,
        "items": items,
    }


def analyze_message_bait(text: str, url_analyzer_fn, deep: bool = True) -> dict:
    """
    Inspect SMS, WhatsApp, or Email body (including HTML snippets) for:
    1) Social-engineering urgency / KYC / reward manipulation cues
    2) Deceptive HTML anchor mismatches (<a href='evil.top'>https://sbi.co.in</a>)
    3) Full AEGIS 7-layer threat checks on every embedded URL
    """
    content = (text or "").strip()
    if not content:
        return {"error": "Message text cannot be empty."}

    social_cues = []
    social_penalty = 0
    for pattern, label in URGENCY_PATTERNS:
        matches = re.findall(pattern, content, flags=re.IGNORECASE)
        if matches:
            social_penalty += 12
            sample = matches[0] if isinstance(matches[0], str) else matches[0][0]
            social_cues.append(f"{label} ('{sample}')")

    # Detect HTML <a href="...">visible</a> anchor spoofing
    anchor_spoofs = []
    extracted_urls = []
    for href, visible in re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', content, flags=re.IGNORECASE | re.DOTALL):
        href_clean = href.strip()
        vis_clean = re.sub(r"<[^>]+>", "", visible).strip()
        extracted_urls.append(href_clean)

        vis_url_match = re.search(r"(?:https?://)?([a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+)", vis_clean)
        if vis_url_match and href_clean.lower().startswith(("http://", "https://")):
            vis_host = vis_url_match.group(1).lower()
            href_host = urllib.parse.urlparse(href_clean).netloc.split(":")[0].lower()
            vis_reg, _, _, _ = extract_registrable_parts(vis_host)
            href_reg, _, _, _ = extract_registrable_parts(href_host)
            if vis_reg and href_reg and vis_reg != href_reg:
                social_penalty += 30
                anchor_spoofs.append({
                    "displayed_text": vis_clean[:60],
                    "actual_href": href_clean,
                    "displayed_domain": vis_reg,
                    "actual_domain": href_reg,
                })

    # Extract plain URLs from text
    raw_urls = re.findall(r"https?://[^\s<>\"'\)\]]+", content, flags=re.IGNORECASE)
    extracted_urls.extend(raw_urls)

    # Also match bare suspicious domain URLs (e.g. paypa1-login.top/verify)
    bare_matches = re.findall(
        r"\b([a-zA-Z0-9-]{3,}\.(?:xyz|top|tk|ml|ga|cf|gq|site|online|club|work|com|in|org|net|edu)(?:/[^\s<>\"']*)?)",
        content,
        flags=re.IGNORECASE,
    )
    existing_lower = " ".join(extracted_urls).lower()
    for b in bare_matches:
        if b.lower() not in existing_lower:
            extracted_urls.append("http://" + b)

    # Deduplicate preserving order
    unique_urls = list(dict.fromkeys(u.rstrip(".,;!?") for u in extracted_urls if u.startswith(("http://", "https://"))))

    url_reports = [url_analyzer_fn(u, deep=deep) for u in unique_urls[:8]]
    max_url_risk = max((r.get("risk_score", 0) for r in url_reports), default=0)

    combined_score = min(99, max(max_url_risk, social_penalty) + (min(25, social_penalty) if max_url_risk >= 35 else 0))
    if anchor_spoofs:
        combined_score = max(combined_score, 85)

    verdict = "Safe"
    if combined_score >= 65:
        verdict = "Dangerous"
    elif combined_score >= 35:
        verdict = "Suspicious"

    return {
        "overall_risk_score": int(combined_score),
        "verdict": verdict,
        "social_engineering_cues": social_cues,
        "anchor_spoofing_detected": anchor_spoofs,
        "urls_extracted": unique_urls,
        "url_reports": url_reports,
    }
