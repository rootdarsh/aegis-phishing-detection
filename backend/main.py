import os
import re
import sys
import time
import urllib.parse

import joblib
import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from database import get_recent_scans, get_stats, init_db, log_scan, log_scans_batch  # noqa: E402
from feature_extractor import (  # noqa: E402
    FEATURE_NAMES,
    detect_brand_impersonation,
    extract_features_from_url,
    extract_registrable_parts,
    get_domain_reputation_rank,
    get_heuristic_reasons,
    is_trusted_authority,
    reload_tranco_ranks,
)
from lookalike_radar import scan_lookalike_radar  # noqa: E402
from ml_model import HybridPhishingEnsemble  # noqa: F401, E402
from multimodal_scanner import analyze_message_bait, scan_qr_image_bytes  # noqa: E402
from network_layers import run_deep_network_layers  # noqa: E402

app = FastAPI(
    title="AEGIS Phishing Detection API",
    description="7-Layer Machine Learning & Network Threat Intelligence Framework",
    version="2.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MODEL_PATH = os.path.join(CURRENT_DIR, "model", "aegis_model.pkl")
METRICS_PATH = os.path.join(CURRENT_DIR, "model", "metrics.json")
clf_model = None
_model_mtime = 0.0


@app.on_event("startup")
def startup_event():
    init_db()
    load_model()


def load_model():
    global clf_model, _model_mtime
    if os.path.exists(MODEL_PATH):
        try:
            mtime = os.path.getmtime(MODEL_PATH)
            if clf_model is None or mtime != _model_mtime:
                reload_tranco_ranks()
                clf_model = joblib.load(MODEL_PATH)
                _model_mtime = mtime
                print("[AEGIS API] Successfully loaded Hybrid ML model.")
        except Exception as e:
            print(f"[AEGIS API] Failed to load model: {e}")
    else:
        print("[AEGIS API] Model artifact not found. Using heuristic scoring fallback.")


class ScanRequest(BaseModel):
    url: str
    source: str = "chrome_extension"
    deep: bool = True


class BatchScanRequest(BaseModel):
    urls: list[str]
    source: str = "chrome_extension"
    deep: bool = False


class MessageScanRequest(BaseModel):
    text: str
    deep: bool = True


class RadarRequest(BaseModel):
    domain: str


def _score_ml_single(url: str, features: dict) -> tuple[float, float | None, float | None]:
    """Run ML inference (supports HybridPhishingEnsemble or standard sklearn classifier)."""
    feature_vector = np.array([[features[name] for name in FEATURE_NAMES]], dtype=np.float64)
    if isinstance(clf_model, HybridPhishingEnsemble):
        p_comb, p_lex, p_ng = clf_model.predict_proba_components([url], feature_vector)
        return float(p_comb[0]), float(p_lex[0]), float(p_ng[0])
    if clf_model is not None:
        p = float(clf_model.predict_proba(feature_vector)[0][1])
        return p, p, None
    # Heuristic fallback if model artifact is missing
    heuristic = (
        features.get("has_ip", 0) * 45
        + features.get("is_shortened", 0) * 35
        + features.get("count_at", 0) * 30
        + min(features.get("suspicious_word_count", 0) * 20, 40)
        + (15 if not features.get("has_https") else 0)
    ) / 100.0
    return min(max(heuristic, 0.05), 0.98), None, None


def _classify_score(risk_score: int) -> tuple[str, str, str]:
    if risk_score >= 65:
        return "Dangerous", "#e53e3e", "DANGER"
    if risk_score >= 42:
        return "Suspicious", "#dd6b20", "CAUTION"
    return "Safe", "#38a169", "SAFE"


def analyze_url(url: str, deep: bool = False) -> dict:
    t0 = time.perf_counter()
    load_model()

    url_clean = str(url).strip()
    parsed = urllib.parse.urlparse(url_clean if "://" in url_clean else "http://" + url_clean)
    domain = parsed.netloc.split(":")[0].lower()

    # Layer 1: Lexical Extraction
    features = extract_features_from_url(url_clean)
    reasons = get_heuristic_reasons(features, url_clean)

    # Layer 2: Authority Whitelist & Brand Impersonation Hunter
    trusted = is_trusted_authority(domain)
    impersonation = {"is_impersonation": False} if trusted else detect_brand_impersonation(domain, url_clean)

    # Layer 3: ML Ensemble Inference
    if trusted:
        ml_prob, lex_prob, ng_prob = 0.05, 0.05, 0.05
        risk_score = 5
    else:
        ml_prob, lex_prob, ng_prob = _score_ml_single(url_clean, features)
        risk_score = int(round(ml_prob * 100))

        # Distinguish same-domain OAuth/callback params from cross-domain open-redirect lures
        has_external_redirect_param = False
        if features.get("http_in_path_or_query", 0) == 1:
            base_reg = extract_registrable_parts(domain)[0]
            embedded_urls = re.findall(r"https?://([^/\s&#?]+)", (parsed.path or "") + "?" + (parsed.query or ""), re.I)
            if not embedded_urls or any(extract_registrable_parts(h.split(":")[0])[0] != base_reg for h in embedded_urls):
                has_external_redirect_param = True

        # Layer 2B: Asymmetric Tranco Reputation Trust Credit (never penalizes unranked/cloud sites)
        base_reputation_safe = (
            not impersonation.get("is_impersonation")
            and features.get("is_shared_cloud", 0) == 0
            and features.get("is_shortened", 0) == 0
            and features.get("has_ip", 0) == 0
            and features.get("has_punycode", 0) == 0
            and not has_external_redirect_param
            and features.get("suspicious_ext", 0) == 0
        )
        if base_reputation_safe:
            rank = get_domain_reputation_rank(domain)
            if rank is not None:
                if features.get("suspicious_word_count", 0) == 0:
                    is_corp_ok = (rank <= 100_000 and features.get("count_subdomains", 0) <= 1) or features.get("brand_in_domain", 0) == 0
                    if is_corp_ok:
                        is_corp_sib = (
                            rank <= 100_000
                            and features.get("brand_in_domain", 0) == 1
                            and features.get("count_subdomains", 0) <= 1
                            and features.get("has_https", 0) == 1
                        )
                        rep_credit = 60 if is_corp_sib else (32 if rank <= 100_000 else (24 if rank <= 500_000 else 22))
                        risk_score = max(1, risk_score - rep_credit)
                        reasons.insert(
                            0,
                            f"Layer 2 Reputation: Established Tranco Top-1M domain (#{rank:,}) with clean structural & credential signals.",
                        )
                elif (
                    rank <= 25_000
                    and features.get("count_subdomains", 0) <= 1
                    and features.get("has_https", 0) == 1
                    and features.get("brand_in_domain", 0) == 0
                    and features.get("brand_in_path", 0) == 0
                    and (parsed.path or "/").count("/") <= 4
                ):
                    risk_score = min(risk_score, 25)
                    reasons.insert(
                        0,
                        f"Layer 2 Reputation: Established Tranco Top-25k first-party HTTPS portal (#{rank:,}).",
                    )

    if impersonation.get("is_impersonation"):
        if impersonation.get("high_confidence", True):
            risk_score = max(risk_score, 88)
        else:
            risk_score = min(99, risk_score + impersonation.get("penalty", 20))
        reasons.insert(
            0,
            f"BRAND IMPERSONATION: {impersonation['technique']} targeting '{impersonation['spoofed_brand']}' (genuine: {impersonation['official_domain']}).",
        )

    # Layer 4: Local Explainability (for deep/single scans)
    feature_attributions = []
    ngram_attributions = []
    if deep and not trusted and isinstance(clf_model, HybridPhishingEnsemble):
        feature_attributions = clf_model.explain_local_features(features, top_k=5)
        ngram_attributions = clf_model.explain_suspicious_ngrams(url_clean, top_k=4)

    # Layers 5-7: Deep Network Intelligence (RDAP Age, Live TLS, Redirect Unfurling)
    network_layers = None
    if deep:
        network_layers = run_deep_network_layers(url_clean)
        net_delta = network_layers.get("total_risk_delta", 0)
        net_signals = network_layers.get("signals", [])

        # Re-evaluate final landing URL if Layer 7 followed a cross-domain redirect
        redir_info = network_layers.get("layer7_redirect", {})
        final_url = redir_info.get("final_url", url_clean)
        if redir_info.get("cross_domain_redirect") and final_url != url_clean:
            final_parsed = urllib.parse.urlparse(final_url)
            final_domain = final_parsed.netloc.split(":")[0].lower()
            if not is_trusted_authority(final_domain):
                final_feats = extract_features_from_url(final_url)
                final_imp = detect_brand_impersonation(final_domain, final_url)
                f_prob, _, _ = _score_ml_single(final_url, final_feats)
                final_score = int(round(f_prob * 100))
                if final_imp.get("is_impersonation"):
                    if final_imp.get("high_confidence", True):
                        final_score = max(final_score, 88)
                    else:
                        final_score = min(99, final_score + final_imp.get("penalty", 20))
                    reasons.insert(
                        0,
                        f"REDIRECT TARGET SPOOFING: Final landing host '{final_domain}' impersonates '{final_imp['spoofed_brand']}'.",
                    )
                risk_score = max(risk_score, final_score)

        # Keep trusted domains safe unless they perform malicious external redirects
        ssl_info = network_layers.get("layer6_ssl", {})
        subject_org = (ssl_info.get("subject_org") or "").strip()
        if trusted and not redir_info.get("cross_domain_redirect"):
            risk_score = max(1, min(15, risk_score + min(0, net_delta)))
        else:
            # Cryptographic OV/EV proof: valid cert legally issued to target organization overrides brand-token false alarms
            if (
                ssl_info.get("valid_tls")
                and subject_org
                and not redir_info.get("cross_domain_redirect")
                and not redir_info.get("external_form_action")
            ):
                spoof_brand = (impersonation.get("spoofed_brand") or "").lower()
                org_match = bool(spoof_brand and spoof_brand in subject_org.lower())
                if org_match or (features.get("brand_in_domain", 0) == 1 and any(b in subject_org.lower() for b in ("paypal", "google", "microsoft", "apple", "amazon", "netflix", "linkedin", "github", "meta", "facebook"))):
                    impersonation = {"is_impersonation": False, "verified_org_owner": subject_org}
                    reasons = [r for r in reasons if not r.startswith("BRAND IMPERSONATION:")]
                    reasons.insert(
                        0,
                        f"Layer 6 (OV/EV TLS Proof): Valid CA certificate legally issued to '{subject_org}' confirms authentic domain ownership.",
                    )
                    risk_score = min(risk_score, 35)
            risk_score = max(1, min(99, risk_score + net_delta))

        reasons.extend(net_signals)

    verdict, color, badge_text = _classify_score(risk_score)
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    return {
        "url": url_clean,
        "risk_score": risk_score,
        "verdict": verdict,
        "badge_text": badge_text,
        "color": color,
        "scan_mode": "full_7_layer" if deep else "fast_4_layer",
        "latency_ms": latency_ms,
        "impersonation": impersonation,
        "model_scores": {
            "hybrid_probability": round(ml_prob, 4),
            "lexical_gbdt_probability": round(lex_prob, 4) if lex_prob is not None else None,
            "char_ngram_probability": round(ng_prob, 4) if ng_prob is not None else None,
        },
        "reasons": reasons,
        "feature_attributions": feature_attributions,
        "ngram_attributions": ngram_attributions,
        "network_layers": network_layers,
        "features": features,
    }


@app.get("/")
def root():
    return {
        "status": "online",
        "service": "AEGIS Phishing Detection API",
        "version": "2.1.0",
        "model_loaded": clf_model is not None,
        "model_type": type(clf_model).__name__ if clf_model is not None else "Fallback",
        "endpoints": [
            "/scan", "/scan-batch", "/scan-qr", "/scan-message",
            "/hunt-lookalikes", "/history", "/stats", "/metrics"
        ],
    }


@app.get("/metrics")
def model_metrics():
    if os.path.exists(METRICS_PATH):
        import json
        with open(METRICS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"error": "metrics.json not found"}


@app.post("/scan")
def scan_single(req: ScanRequest):
    if not req.url:
        raise HTTPException(status_code=400, detail="URL cannot be empty")

    result = analyze_url(req.url, deep=req.deep)

    try:
        log_scan(
            url=result["url"],
            risk_score=result["risk_score"],
            verdict=result["verdict"],
            reasons=result["reasons"],
            features=result["features"],
            source=req.source,
        )
    except Exception as e:
        print(f"[AEGIS DB Error] {e}")

    return result


@app.post("/scan-batch")
def scan_batch(req: BatchScanRequest):
    results = []
    target_urls = req.urls[:40]
    for url in target_urls:
        if not url or not url.startswith(("http://", "https://")):
            continue
        res = analyze_url(url, deep=req.deep)
        results.append(res)

    try:
        log_scans_batch(results, source=req.source)
    except Exception as e:
        print(f"[AEGIS Batch DB Error] {e}")

    return {"results": results, "count": len(results)}


@app.get("/history")
def history(limit: int = 50):
    return {"scans": get_recent_scans(limit)}


@app.get("/stats")
def stats():
    return get_stats()


@app.post("/scan-qr")
async def scan_qr(file: UploadFile = File(...)):
    """Decode QR code image via OpenCV and evaluate embedded URLs through all 7 layers."""
    image_bytes = await file.read()
    res = scan_qr_image_bytes(image_bytes, analyze_url)
    if res.get("qr_detected"):
        for item in res.get("items", []):
            a = item.get("analysis", {})
            if a.get("url") and item.get("is_url"):
                try:
                    log_scan(
                        url=a["url"],
                        risk_score=a["risk_score"],
                        verdict=a["verdict"],
                        reasons=a.get("reasons", []),
                        features=a.get("features", {}),
                        source="quishing_qr_scanner",
                    )
                except Exception:
                    pass
    return res


@app.post("/scan-message")
def scan_message(req: MessageScanRequest):
    """Inspect SMS/WhatsApp/Email text for urgency cues, spoofed anchors, and risky URLs."""
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Message text cannot be empty")
    res = analyze_message_bait(req.text, analyze_url, deep=req.deep)
    for r in res.get("url_reports", []):
        try:
            log_scan(
                url=r["url"],
                risk_score=r["risk_score"],
                verdict=r["verdict"],
                reasons=r.get("reasons", []),
                features=r.get("features", {}),
                source="message_bait_analyzer",
            )
        except Exception:
            pass
    return res


@app.post("/hunt-lookalikes")
def hunt_lookalikes(req: RadarRequest):
    """Generate homoglyph/typosquat variants and probe live DNS & TLS registrations."""
    if not req.domain.strip():
        raise HTTPException(status_code=400, detail="Domain cannot be empty")
    return scan_lookalike_radar(req.domain.strip(), analyze_url)
