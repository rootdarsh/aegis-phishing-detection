"""
AEGIS Deep Network Intelligence Layers (Layers 5, 6, and 7)
- Layer 5: RDAP / WHOIS Domain Age & Registrar Analysis
- Layer 6: Live SSL/TLS Certificate Chain & Issuer Validation
- Layer 7: HTTP Redirect Chain Unfurler & Landing Page Inspector

All network checks execute concurrently with strict timeouts and in-memory TTL
caching so live inspection completes reliably without hanging client requests.
"""

import ipaddress
import re
import socket
import ssl
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import requests

from feature_extractor import IP_PATTERN, extract_registrable_parts
from vision_favicon import inspect_favicon_visual_clone

_CACHE: dict[str, tuple[float, dict]] = {}
_CACHE_TTL_SECONDS = 300.0
_CACHE_MAX_SIZE = 512

USER_AGENT = "AEGIS-Security-Scanner/2.0 (+https://github.com/rootdarsh/aegis-phishing-detection)"


def _is_non_routable_host(host: str) -> bool:
    """Skip private, loopback, or invalid targets for external RDAP/TLS/HTTP probes."""
    clean = host.lower().split(":")[0].strip("[]")
    if not clean or clean in {"localhost"}:
        return True
    try:
        ip_obj = ipaddress.ip_address(clean)
        return ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_reserved or ip_obj.is_link_local
    except ValueError:
        return False


def _cache_get(key: str) -> dict | None:
    entry = _CACHE.get(key)
    if not entry:
        return None
    ts, data = entry
    if time.time() - ts > _CACHE_TTL_SECONDS:
        _CACHE.pop(key, None)
        return None
    return data


def _cache_set(key: str, data: dict) -> None:
    if len(_CACHE) >= _CACHE_MAX_SIZE:
        # Evict oldest entry cleanly
        oldest_key = min(_CACHE, key=lambda k: _CACHE[k][0])
        _CACHE.pop(oldest_key, None)
    _CACHE[key] = (time.time(), data)


def inspect_domain_rdap(domain: str) -> dict:
    """
    Layer 5: Queries public RDAP bootstrap (rdap.org) to determine domain age
    and registrar details. Newly registered domains (<30d) carry high phishing risk.
    """
    registrable, _, _, _, is_shared_cloud = extract_registrable_parts(domain)
    if not registrable or IP_PATTERN.match(domain) or _is_non_routable_host(domain):
        return {
            "layer": "Layer 5: RDAP/WHOIS Domain Age",
            "status": "skipped",
            "reason": "Raw IP or non-routable host; RDAP domain lookup not applicable.",
            "risk_delta": 0,
        }
    if is_shared_cloud:
        return {
            "layer": "Layer 5: RDAP/WHOIS Domain Age",
            "registrable_domain": registrable,
            "status": "shared_cloud_host",
            "domain_age_days": None,
            "created_date": None,
            "registrar": "Multi-Tenant Cloud Platform",
            "risk_delta": 0,
            "signals": [
                f"Layer 5 (RDAP): Hosted on multi-tenant platform ({registrable}); parent domain age is not treated as site trust."
            ],
        }

    cached = _cache_get(f"rdap:{registrable}")
    if cached is not None:
        return cached

    result = {
        "layer": "Layer 5: RDAP/WHOIS Domain Age",
        "registrable_domain": registrable,
        "status": "unavailable",
        "domain_age_days": None,
        "created_date": None,
        "registrar": None,
        "risk_delta": 0,
        "signals": [],
    }

    try:
        resp = requests.get(
            f"https://rdap.org/domain/{registrable}",
            timeout=2.5,
            headers={"Accept": "application/rdap+json", "User-Agent": USER_AGENT},
        )
        if resp.status_code == 200:
            payload = resp.json()
            result["status"] = "ok"

            # Extract registration timestamp from RDAP events
            for ev in payload.get("events", []):
                if ev.get("eventAction") == "registration" and ev.get("eventDate"):
                    raw_date = ev["eventDate"].replace("Z", "+00:00")
                    try:
                        created_dt = datetime.fromisoformat(raw_date)
                        if created_dt.tzinfo is None:
                            created_dt = created_dt.replace(tzinfo=timezone.utc)
                        age_days = max(0, (datetime.now(timezone.utc) - created_dt).days)
                        result["created_date"] = created_dt.strftime("%Y-%m-%d")
                        result["domain_age_days"] = age_days
                    except ValueError:
                        pass
                    break

            # Extract registrar name from entities vCard
            for ent in payload.get("entities", []):
                if "registrar" in ent.get("roles", []):
                    vcard = ent.get("vcardArray", [])
                    if isinstance(vcard, list) and len(vcard) > 1:
                        for item in vcard[1]:
                            if isinstance(item, list) and len(item) >= 4 and item[0] == "fn":
                                result["registrar"] = str(item[3])
                                break
                    if result["registrar"]:
                        break

            age = result["domain_age_days"]
            if age is not None:
                years = round(age / 365.25, 1)
                if age < 30:
                    result["risk_delta"] = 25
                    result["signals"].append(
                        f"Layer 5 (RDAP): Newly registered domain ({age} days old) — frequent indicator of disposable phishing infrastructure."
                    )
                elif age < 180:
                    result["risk_delta"] = 10
                    result["signals"].append(
                        f"Layer 5 (RDAP): Relatively young domain ({age} days old)."
                    )
                elif age >= 1825:
                    reg_str = (result.get("registrar") or "").lower()
                    is_corp_reg = any(
                        cr in reg_str for cr in ("markmonitor", "csc corporate", "safenames", "brandshelter", "nom-iq")
                    )
                    result["enterprise_registrar"] = is_corp_reg
                    result["risk_delta"] = -28 if is_corp_reg else -22
                    reg_note = f" via {result['registrar']}" if is_corp_reg else ""
                    result["signals"].append(
                        f"Layer 5 (RDAP): Long-established domain registration age ({years} years, registered {result['created_date']}{reg_note})."
                    )
                elif age >= 1095:
                    result["risk_delta"] = -14
                    result["signals"].append(
                        f"Layer 5 (RDAP): Established multi-year domain age ({years} years, registered {result['created_date']})."
                    )
                elif age >= 365:
                    result["risk_delta"] = -8
                    result["signals"].append(
                        f"Layer 5 (RDAP): Established domain registration age ({years} years, registered {result['created_date']})."
                    )
        else:
            result["status"] = f"http_{resp.status_code}"
    except Exception as e:
        result["status"] = "timeout_or_error"
        result["error"] = type(e).__name__

    _cache_set(f"rdap:{registrable}", result)
    return result


def inspect_ssl_certificate(domain: str, port: int = 443) -> dict:
    """
    Layer 6: Connects to TLS port 443 to inspect certificate authority issuer,
    chain trust verification, certificate age, and Subject Alternative Names.
    """
    clean_host = domain.lower().split(":")[0]
    if not clean_host or _is_non_routable_host(clean_host):
        return {
            "layer": "Layer 6: SSL/TLS Certificate Validation",
            "status": "skipped",
            "valid_tls": False,
            "risk_delta": 0,
            "signals": [],
        }

    cached = _cache_get(f"ssl:{clean_host}")
    if cached is not None:
        return cached

    result = {
        "layer": "Layer 6: SSL/TLS Certificate Validation",
        "host": clean_host,
        "status": "unavailable",
        "valid_tls": False,
        "issuer": None,
        "subject_org": None,
        "cert_age_days": None,
        "days_until_expiry": None,
        "san_count": 0,
        "risk_delta": 0,
        "signals": [],
    }

    def _parse_cert_details(cert: dict):
        issuer_tuples = cert.get("issuer", ())
        issuer_map = {k: v for part in issuer_tuples for k, v in part}
        result["issuer"] = issuer_map.get("organizationName") or issuer_map.get("commonName")
        subject_tuples = cert.get("subject", ())
        subject_map = {k: v for part in subject_tuples for k, v in part}
        result["subject_org"] = subject_map.get("organizationName")
        result["san_count"] = len(cert.get("subjectAltName", ()))

        not_before = cert.get("notBefore")
        not_after = cert.get("notAfter")
        now = datetime.now(timezone.utc)
        if not_before:
            nb_dt = datetime.strptime(not_before, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
            result["cert_age_days"] = max(0, (now - nb_dt).days)
        if not_after:
            na_dt = datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
            result["days_until_expiry"] = (na_dt - now).days

    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((clean_host, port), timeout=2.0) as sock:
            with ctx.wrap_socket(sock, server_hostname=clean_host) as ssock:
                cert = ssock.getpeercert()
                result["status"] = "ok"
                result["valid_tls"] = True
                if cert:
                    _parse_cert_details(cert)

                cert_age = result["cert_age_days"]
                issuer = result["issuer"] or "Unknown CA"
                subject_org = result.get("subject_org")
                issuer_lower = issuer.lower()
                is_enterprise_ca = any(
                    ca in issuer_lower
                    for ca in ("digicert", "sectigo", "globalsign", "entrust", "geotrust", "thawte", "godaddy", "comodo")
                )
                if cert_age is not None and cert_age < 14:
                    result["risk_delta"] = 8
                    result["signals"].append(
                        f"Layer 6 (TLS): Very recently issued SSL certificate ({cert_age} days old via {issuer})."
                    )
                elif subject_org:
                    result["risk_delta"] = -16
                    result["signals"].append(
                        f"Layer 6 (TLS): CA-verified OV/EV organization '{subject_org}' via {issuer} ({result['san_count']} SAN entries)."
                    )
                elif is_enterprise_ca:
                    result["risk_delta"] = -8
                    result["signals"].append(
                        f"Layer 6 (TLS): Trusted enterprise/commercial CA certificate issued by {issuer} ({result['san_count']} SAN entries)."
                    )
                else:
                    result["signals"].append(
                        f"Layer 6 (TLS): Valid TLS certificate issued by {issuer} ({result['san_count']} SAN entries)."
                    )
    except ssl.SSLCertVerificationError as verify_err:
        result["status"] = "verification_failed"
        result["valid_tls"] = False
        result["risk_delta"] = 22
        result["error"] = str(verify_err)[:120]
        result["signals"].append(
            "Layer 6 (TLS): SSL/TLS certificate chain failed trust or hostname verification (possible self-signed or spoofed cert)."
        )
    except Exception as e:
        result["status"] = "no_tls_or_unreachable"
        result["error"] = type(e).__name__

    _cache_set(f"ssl:{clean_host}", result)
    return result


def inspect_redirects_and_page(url: str, max_hops: int = 5) -> dict:
    """
    Layer 7: Follows HTTP redirect chains safely up to max_hops (useful for unfurling
    URL shorteners like bit.ly/tinyurl) and inspects lightweight HTML form signals.
    """
    url_str = url if url.startswith(("http://", "https://")) else "http://" + url
    parsed = urllib.parse.urlparse(url_str)
    initial_host = parsed.netloc.split(":")[0].lower()

    if not initial_host or _is_non_routable_host(initial_host):
        return {
            "layer": "Layer 7: Redirect Unfurler & Page Sandbox",
            "status": "skipped",
            "final_url": url_str,
            "hop_count": 0,
            "redirect_chain": [],
            "cross_domain_redirect": False,
            "page_title": None,
            "has_password_form": False,
            "external_form_action": False,
            "risk_delta": 0,
            "signals": [],
        }

    cached = _cache_get(f"redir:{url_str}")
    if cached is not None:
        return cached

    result = {
        "layer": "Layer 7: Redirect Unfurler & Page Sandbox",
        "status": "unavailable",
        "final_url": url_str,
        "hop_count": 0,
        "redirect_chain": [],
        "cross_domain_redirect": False,
        "page_title": None,
        "has_password_form": False,
        "external_form_action": False,
        "risk_delta": 0,
        "signals": [],
    }

    current_url = url_str
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    try:
        final_resp = None
        for _ in range(max_hops):
            resp = session.get(current_url, timeout=2.2, allow_redirects=False, stream=True)
            result["redirect_chain"].append({"url": current_url, "status_code": resp.status_code})

            if resp.is_redirect or resp.is_permanent_redirect or (
                300 <= resp.status_code < 400 and "location" in resp.headers
            ):
                loc = resp.headers.get("location", "")
                resp.close()
                if not loc:
                    break
                next_url = urllib.parse.urljoin(current_url, loc)
                next_host = urllib.parse.urlparse(next_url).netloc.split(":")[0].lower()
                if _is_non_routable_host(next_host):
                    result["signals"].append("Layer 7 (Redirect): Attempted redirect into private/internal network host.")
                    result["risk_delta"] += 30
                    break
                current_url = next_url
                result["hop_count"] += 1
            else:
                final_resp = resp
                break

        result["final_url"] = current_url
        final_host = urllib.parse.urlparse(current_url).netloc.split(":")[0].lower()
        init_reg, _, _, _, _ = extract_registrable_parts(initial_host)
        final_reg, _, _, _, _ = extract_registrable_parts(final_host)

        if init_reg != final_reg and result["hop_count"] > 0:
            result["cross_domain_redirect"] = True
            result["risk_delta"] += 10
            result["signals"].append(
                f"Layer 7 (Redirect): Cross-domain redirect over {result['hop_count']} hop(s) landing on '{final_host}'."
            )

        if final_resp is not None:
            result["status"] = "ok"
            content_type = final_resp.headers.get("content-type", "").lower()
            if "text/html" in content_type:
                # Read up to 64 KB safely for lightweight structural inspection
                raw_chunk = final_resp.raw.read(65536, decode_content=True)
                html_text = raw_chunk.decode("utf-8", errors="ignore")

                title_match = re.search(r"<title[^>]*>(.*?)</title>", html_text, re.IGNORECASE | re.DOTALL)
                if title_match:
                    result["page_title"] = re.sub(r"\s+", " ", title_match.group(1)).strip()[:80]

                if re.search(r'<input[^>]+type=["\']?password["\']?', html_text, re.IGNORECASE):
                    result["has_password_form"] = True

                for action_match in re.finditer(r'<form[^>]+action=["\']([^"\']+)["\']', html_text, re.IGNORECASE):
                    action_url = urllib.parse.urljoin(current_url, action_match.group(1))
                    action_host = urllib.parse.urlparse(action_url).netloc.split(":")[0].lower()
                    act_reg, _, _, _, _ = extract_registrable_parts(action_host)
                    if action_host and act_reg != final_reg and result["has_password_form"]:
                        result["external_form_action"] = True
                        result["risk_delta"] += 22
                        result["signals"].append(
                            f"Layer 7 (DOM Sandbox): Credential password form submits to external domain '{action_host}'."
                        )
                        break

                if result["has_password_form"] and not result["external_form_action"]:
                    result["signals"].append(
                        "Layer 7 (DOM Sandbox): Live page contains an active password input form."
                    )
                elif not result["has_password_form"] and 200 <= final_resp.status_code < 300:
                    # Non-credential 2xx informational page reduces false-positive risk (ignore 403/404 WAF/block pages)
                    result["risk_delta"] -= 8
                    result["signals"].append(
                        "Layer 7 (DOM Sandbox): Informational page with no credential/password harvesting form detected."
                    )

                # Layer 7 Computer Vision: Perceptual dHash favicon brand clone check
                vision_res = inspect_favicon_visual_clone(current_url, html_text)
                result["visual_brand_clone"] = vision_res
                if vision_res.get("is_visual_clone"):
                    result["risk_delta"] += vision_res.get("risk_delta", 35)
                    result["signals"].extend(vision_res.get("signals", []))
            elif content_type.startswith(("application/pdf", "image/", "text/css", "font/")):
                result["risk_delta"] -= 8
                result["signals"].append(
                    f"Layer 7 (DOM Sandbox): Static non-HTML document/asset ({content_type.split(';')[0]}) with no interactive credential form."
                )
            final_resp.close()
    except Exception as e:
        result["status"] = "timeout_or_error"
        result["error"] = type(e).__name__

    _cache_set(f"redir:{url_str}", result)
    return result


def run_deep_network_layers(url: str) -> dict:
    """
    Runs Layers 5 (RDAP), 6 (SSL/TLS), and 7 (Redirect Unfurler + HTML inspection)
    concurrently and aggregates structured telemetry + risk delta.
    """
    parsed = urllib.parse.urlparse(url if "://" in url else "http://" + url)
    domain = parsed.netloc.split(":")[0].lower()

    with ThreadPoolExecutor(max_workers=3) as executor:
        fut_rdap = executor.submit(inspect_domain_rdap, domain)
        fut_ssl = executor.submit(inspect_ssl_certificate, domain)
        fut_redir = executor.submit(inspect_redirects_and_page, url)

        rdap_res = fut_rdap.result()
        ssl_res = fut_ssl.result()
        redir_res = fut_redir.result()

    signals = []
    for layer_res in (rdap_res, ssl_res, redir_res):
        signals.extend(layer_res.get("signals", []))

    total_risk_delta = (
        rdap_res.get("risk_delta", 0)
        + ssl_res.get("risk_delta", 0)
        + redir_res.get("risk_delta", 0)
    )

    return {
        "layer5_rdap": rdap_res,
        "layer6_ssl": ssl_res,
        "layer7_redirect": redir_res,
        "total_risk_delta": total_risk_delta,
        "signals": signals,
    }
