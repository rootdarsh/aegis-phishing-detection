"""
AEGIS Proactive Lookalike Domain DNS Radar
Generates realistic homoglyph, typosquatting, abusive-TLD, and combo-squatting
variants for any target domain, resolves live DNS A records concurrently, and
evaluates active domains through AEGIS threat intelligence.
"""

import socket
from concurrent.futures import ThreadPoolExecutor

from feature_extractor import extract_registrable_parts
from network_layers import inspect_ssl_certificate


def generate_lookalike_candidates(target_domain: str) -> list[dict]:
    """Generate ~22 high-probability typosquatting and homoglyph domain permutations."""
    clean = target_domain.lower().strip().replace("https://", "").replace("http://", "").split("/")[0]
    registrable, sld, tld, _, _ = extract_registrable_parts(clean)
    if not sld or not tld:
        return []

    seen = {registrable}
    candidates = []

    def _add(dom: str, technique: str):
        if dom and dom not in seen and len(dom) <= 64:
            seen.add(dom)
            candidates.append({"domain": dom, "technique": technique})

    # 1. Visual Homoglyph substitutions
    homoglyph_swaps = [
        ("o", "0"), ("l", "1"), ("i", "1"), ("e", "3"),
        ("a", "4"), ("s", "5"), ("m", "rn"), ("w", "vv"),
    ]
    for src, rep in homoglyph_swaps:
        if src in sld:
            _add(f"{sld.replace(src, rep, 1)}.{tld}", f"Homoglyph ({src} -> {rep})")

    # 2. Adjacent character omission / duplication / transposition
    if len(sld) >= 4:
        _add(f"{sld[:-1]}.{tld}", "Character Omission (End)")
        _add(f"{sld[0]}{sld[0]}{sld[1:]}.{tld}", "Character Duplication")
        if len(sld) >= 5:
            mid = len(sld) // 2
            swapped = sld[:mid - 1] + sld[mid] + sld[mid - 1] + sld[mid + 1:]
            _add(f"{swapped}.{tld}", "Adjacent Key Transposition")
            _add(f"{sld[:mid]}{sld[mid + 1:]}.{tld}", "Missing Middle Character")

    # 3. Abusive / Lookalike TLD clones
    alt_tlds = ["xyz", "top", "co", "online", "site", "info", "net", "org"]
    for alt in alt_tlds:
        if alt != tld:
            _add(f"{sld}.{alt}", f"TLD Clone (.{alt})")

    # 4. Combo-squatting keywords
    for suffix in ["login", "verify", "security", "portal", "support"]:
        _add(f"{sld}-{suffix}.com", f"Combo-Squat (-{suffix}.com)")
        _add(f"{sld}-{suffix}.xyz", f"Combo-Squat (-{suffix}.xyz)")

    return candidates[:24]


def _probe_candidate(item: dict, url_analyzer_fn) -> dict:
    domain = item["domain"]
    resolved_ip = None
    is_live = False

    try:
        infos = socket.getaddrinfo(domain, 443, family=socket.AF_INET, type=socket.SOCK_STREAM)
        if infos:
            resolved_ip = infos[0][4][0]
            is_live = True
    except Exception:
        pass

    risk_score = 0
    verdict = "Unregistered"
    ssl_issuer = None

    if is_live:
        res = url_analyzer_fn(f"https://{domain}/login", deep=False)
        risk_score = res.get("risk_score", 0)
        verdict = res.get("verdict", "Suspicious")
        ssl_res = inspect_ssl_certificate(domain)
        ssl_issuer = ssl_res.get("issuer")

    return {
        "domain": domain,
        "technique": item["technique"],
        "is_live_dns": is_live,
        "resolved_ip": resolved_ip,
        "risk_score": risk_score,
        "verdict": verdict,
        "ssl_issuer": ssl_issuer,
    }


def scan_lookalike_radar(target_domain: str, url_analyzer_fn) -> dict:
    """Concurrently probe candidate typosquatted domains for active DNS & TLS presence."""
    candidates = generate_lookalike_candidates(target_domain)
    if not candidates:
        return {"error": "Invalid target domain.", "results": []}

    # Bound socket timeouts safely per worker thread
    old_timeout = socket.getdefaulttimeout()
    socket.setdefaulttimeout(1.5)
    try:
        with ThreadPoolExecutor(max_workers=12) as pool:
            results = list(pool.map(lambda c: _probe_candidate(c, url_analyzer_fn), candidates))
    finally:
        socket.setdefaulttimeout(old_timeout)

    live_domains = [r for r in results if r["is_live_dns"]]
    results.sort(key=lambda r: (not r["is_live_dns"], -r["risk_score"]))

    return {
        "target_domain": target_domain,
        "candidates_checked": len(results),
        "live_registered_count": len(live_domains),
        "results": results,
    }
