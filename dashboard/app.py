import base64
import json
import os
import pandas as pd
import requests
import streamlit as st

API_BASE_URL = "http://127.0.0.1:8000"
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
METRICS_LOCAL_PATH = os.path.join(PROJECT_ROOT, "backend", "model", "metrics.json")
DEMO_QR_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo_quishing_qr.png")

st.set_page_config(
    page_title="AEGIS | 7-Layer Multi-Modal Phishing Defense",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #090e17 0%, #0f172a 100%) !important;
        border-right: 1px solid #1e293b !important;
    }
    [data-testid="stSidebar"] * {
        color: #e2e8f0 !important;
    }
    [data-testid="stSidebar"] code {
        background-color: #1e293b !important;
        color: #38bdf8 !important;
        border: 1px solid #334155 !important;
    }
    [data-testid="stSidebar"] hr {
        border-color: #1e293b !important;
    }
    .main-title {
        font-size: 2.1rem;
        font-weight: 700;
        color: #1E3A8A;
        margin-bottom: 0.2rem;
    }
    .sub-title {
        color: #4B5563;
        font-size: 1.02rem;
        margin-bottom: 1.4rem;
    }
</style>
""", unsafe_allow_html=True)


def load_metrics_data() -> dict:
    try:
        r = requests.get(f"{API_BASE_URL}/metrics", timeout=1.5)
        if r.status_code == 200 and "accuracy" in r.json():
            return r.json()
    except Exception:
        pass
    if os.path.exists(METRICS_LOCAL_PATH):
        with open(METRICS_LOCAL_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/shield.png", width=60)
    st.title("AEGIS SHIELD v2")
    st.markdown("**7-Layer Multi-Modal Phishing Defense**")
    st.caption("Hybrid ML + Vision dHash + RDAP/TLS + Quishing")
    st.divider()

    st.markdown("### 🖥️ System Status")
    backend_status = "🔴 Offline"
    model_status = "Standby"
    try:
        r = requests.get(f"{API_BASE_URL}/", timeout=1.5)
        if r.status_code == 200:
            info = r.json()
            backend_status = "🟢 Online (Port 8000)"
            model_status = f"🟢 {info.get('model_type', 'Hybrid ML Active')}"
    except Exception:
        backend_status = "🔴 Server Offline"
        model_status = "⚠️ Fallback Mode"

    st.markdown(f"**Backend API:** `{backend_status}`")
    st.markdown(f"**ML Classifier:** `{model_status}`")
    st.markdown("**Audit Storage:** `🟢 SQLite WAL Mode`")
    st.divider()

    st.markdown("### 🛡️ 7-Layer + Multi-Modal Stack")
    st.markdown("""
    - **L1:** Lexical & Positional (`38 URL features`) + Tranco Rep Check
    - **L2:** Context-Gated Brand Hunter (`Homoglyphs + Edit Dist`)
    - **L3:** 2-Level Stacking ML (`HGB + RF + MLP + Multi-View TF-IDF`)
    - **L4:** Counterfactual XAI (`Per-URL deltas`)
    - **L5:** RDAP / WHOIS Domain Age & Cloud Check
    - **L6:** Live SSL / TLS Certificate Chain Audit
    - **L7:** Redirect Unfurler, DOM Check & **CV Favicon dHash**
    - **+ QR:** OpenCV Quishing & Bait Message Scanner
    - **+ DNS:** Proactive Lookalike Domain Radar
    """)
    st.divider()

    if st.button("🔄 Refresh Telemetry", use_container_width=True):
        st.rerun()

    st.link_button(
        "🐙 Source Code on GitHub",
        "https://github.com/rootdarsh/aegis-phishing-detection",
        use_container_width=True,
    )

st.markdown('<div class="main-title">🛡️ AEGIS 7-Layer Threat Assessment Dashboard</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Hybrid Machine Learning, Computer Vision Favicon Hashing, Quishing Scanner & Live DNS Threat Intelligence</div>', unsafe_allow_html=True)

stats = {"total_scans": 0, "safe_count": 0, "suspicious_count": 0, "dangerous_count": 0}
scans_history = []
try:
    s_res = requests.get(f"{API_BASE_URL}/stats", timeout=2)
    if s_res.status_code == 200:
        stats = s_res.json()
    h_res = requests.get(f"{API_BASE_URL}/history?limit=100", timeout=2)
    if h_res.status_code == 200:
        scans_history = h_res.json().get("scans", [])
except Exception:
    pass

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Scans Processed", stats.get("total_scans", 0))
col2.metric("Safe URLs Verified (🟢)", stats.get("safe_count", 0))
col3.metric("Suspicious Links (🟡)", stats.get("suspicious_count", 0))
col4.metric("Malicious Phishing Blocked (🔴)", stats.get("dangerous_count", 0))

st.divider()

tab_scan, tab_multimodal, tab_radar, tab_playground, tab_history, tab_metrics = st.tabs([
    "🔍 7-Layer URL Inspector",
    "📷 Quishing (QR) & Bait Analyzer",
    "📡 Lookalike Domain Radar",
    "🧪 Adversarial Playground",
    "📋 Telemetry Logs",
    "📊 Real Benchmarks",
])

with tab_scan:
    st.subheader("Interactive 7-Layer Phishing URL Analyzer")
    st.caption("Evaluate any URL across 38 lexical features, 2-level stacking ML, Tranco Top-1M reputation, RDAP age, live SSL/TLS certificates (with OV/EV org proof), HTTP redirects, and favicon computer vision.")

    if "user_url_input" not in st.session_state:
        st.session_state["user_url_input"] = ""
    if "trigger_scan" not in st.session_state:
        st.session_state.trigger_scan = False
    if "last_scan_result" not in st.session_state:
        st.session_state.last_scan_result = None

    def set_preset(new_val):
        st.session_state["user_url_input"] = new_val
        if new_val:
            st.session_state.trigger_scan = True
        else:
            st.session_state.trigger_scan = False
            st.session_state.last_scan_result = None

    st.markdown("**Quick Demo Presets (For Live Review):**")
    p1, p2, p3, p4, p5 = st.columns([1.1, 1.1, 1.1, 1.1, 0.6])
    with p1:
        st.button("🟢 Legitimate (Google)", on_click=set_preset, args=("https://www.google.com/search?q=cybersecurity",), use_container_width=True)
    with p2:
        st.button("🟢 Legitimate (VIT.edu)", on_click=set_preset, args=("https://www.vit.edu/",), use_container_width=True)
    with p3:
        st.button("🟡 Multi-Hop Redirect", on_click=set_preset, args=("https://httpbin.org/redirect/2",), use_container_width=True)
    with p4:
        st.button("🔴 HTTPS Brand Spoof", on_click=set_preset, args=("https://paypa1-security-check.top/signin",), use_container_width=True)
    with p5:
        st.button("🗑️ Clear", on_click=set_preset, args=("",), use_container_width=True)

    url_input = st.text_input(
        "Enter or paste URL to analyze:",
        key="user_url_input",
        placeholder="e.g. https://paypa1-verify-login.top/auth or http://192.0.2.14:8080/signin",
    )

    deep_scan = st.checkbox(
        "🌐 Enable Deep Network & Vision Layers (L5 RDAP Age, L6 SSL/TLS Audit, L7 Redirect Unfurler & Favicon dHash)",
        value=True,
    )

    scan_button = st.button("⚡ Inspect with AEGIS", type="primary", use_container_width=True)
    should_run = scan_button or st.session_state.trigger_scan
    st.session_state.trigger_scan = False

    if should_run and url_input.strip():
        with st.spinner("Running 7-Layer ML, Computer Vision & Network Intelligence..."):
            try:
                resp = requests.post(
                    f"{API_BASE_URL}/scan",
                    json={"url": url_input.strip(), "source": "web_dashboard", "deep": deep_scan},
                    timeout=14,
                )
                if resp.status_code == 200:
                    st.session_state.last_scan_result = resp.json()
                else:
                    st.error(f"Error from API: {resp.text}")
            except Exception as e:
                st.error(f"Failed to connect to AEGIS Backend API: {e}")

    if st.session_state.last_scan_result:
        res = st.session_state.last_scan_result
        risk_score = res["risk_score"]
        verdict = res["verdict"]
        reasons = res.get("reasons", [])
        features = res.get("features", {})
        model_scores = res.get("model_scores", {})
        net_layers = res.get("network_layers") or {}

        st.write("---")
        rc1, rc2 = st.columns([1, 1.8])
        with rc1:
            st.markdown("### Threat Assessment Verdict")
            if verdict == "Dangerous":
                st.error("🚨 **DANGEROUS PHISHING**\n\nHigh likelihood of credential theft or brand spoofing.")
            elif verdict == "Suspicious":
                st.warning("⚠️ **SUSPICIOUS ANOMALIES**\n\nMultiple heuristic or network risk indicators detected.")
            else:
                st.success("✅ **SAFE & VERIFIED**\n\nMatches legitimate structural and network patterns.")

            st.markdown(f"**Threat Risk Score:** `{risk_score} / 100`  •  **Latency:** `{res.get('latency_ms', 0)} ms`")
            st.progress(min(max(risk_score, 0), 100) / 100.0)

            if model_scores.get("hybrid_probability") is not None:
                st.markdown("**ML Stacking Ensemble Breakdown:**")
                st.caption(
                    f"Meta-Stack: `{model_scores['hybrid_probability']:.2%}` | "
                    f"Lexical HGB: `{model_scores.get('lexical_gbdt_probability', 0) or 0:.2%}` | "
                    f"Multi-View NLP: `{model_scores.get('char_ngram_probability', 0) or 0:.2%}`"
                )

        with rc2:
            st.markdown("### Explainable AI Reason Breakdown")
            for r in reasons:
                st.markdown(f"- 📌 **{r}**")

            attr = res.get("feature_attributions") or []
            ngrams = res.get("ngram_attributions") or []
            if attr or ngrams:
                st.markdown("#### 🔬 Per-URL Model Feature Attributions")
                ac1, ac2 = st.columns(2)
                if attr:
                    with ac1:
                        st.caption("Top Lexical Probability Shifts (vs. Legitimate Median)")
                        st.dataframe(pd.DataFrame(attr), use_container_width=True, hide_index=True)
                if ngrams:
                    with ac2:
                        st.caption("Suspicious Character N-Grams Flagged by NLP Branch")
                        st.dataframe(pd.DataFrame(ngrams), use_container_width=True, hide_index=True)

        if net_layers:
            st.markdown("### 🌐 Deep Network & Vision Intelligence (Layers 5, 6 & 7)")
            nc1, nc2, nc3 = st.columns(3)
            l5 = net_layers.get("layer5_rdap", {})
            l6 = net_layers.get("layer6_ssl", {})
            l7 = net_layers.get("layer7_redirect", {})
            vis = l7.get("visual_brand_clone") or {}

            with nc1:
                st.info("**Layer 5: RDAP / WHOIS Age**")
                st.write(f"**Status:** `{l5.get('status', 'n/a')}`")
                st.write(f"**Domain Age:** `{l5.get('domain_age_days', 'N/A')} days`")
                st.write(f"**Created:** `{l5.get('created_date', 'N/A')}`")
                st.write(f"**Registrar:** `{l5.get('registrar', 'N/A')}`")

            with nc2:
                st.info("**Layer 6: Live SSL / TLS Audit**")
                st.write(f"**Trusted Chain:** `{l6.get('valid_tls', False)}`")
                st.write(f"**Issuer CA:** `{l6.get('issuer', 'N/A')}`")
                st.write(f"**OV/EV Org:** `{l6.get('subject_org') or 'DV (Unlisted)'}`")
                st.write(f"**Cert Age:** `{l6.get('cert_age_days', 'N/A')} days`")
                st.write(f"**Days Left:** `{l6.get('days_until_expiry', 'N/A')}`")

            with nc3:
                st.info("**Layer 7: Redirect, DOM & CV dHash**")
                st.write(f"**Redirect Hops:** `{l7.get('hop_count', 0)}` (Cross-domain: `{l7.get('cross_domain_redirect', False)}`)")
                st.write(f"**Password Form:** `{l7.get('has_password_form', False)}`")
                st.write(f"**Favicon dHash:** `{vis.get('favicon_dhash', 'N/A')}`")
                st.write(f"**Visual Clone:** `{vis.get('is_visual_clone', False)}` (Closest: `{vis.get('matched_brand', 'None')}`, dist: `{vis.get('hamming_distance', 'N/A')}`)")

        with st.expander(f"🔬 View All {len(features)} Extracted Lexical Features"):
            feat_df = pd.DataFrame([features]).T.reset_index()
            feat_df.columns = ["Feature Name", "Extracted Value"]
            st.dataframe(feat_df, use_container_width=True, hide_index=True)

with tab_multimodal:
    st.subheader("📷 Multi-Modal Defense: 'Quishing' (QR Code) & Bait Message Analyzer")
    st.caption("Attack vectors frequently hide malicious links inside QR images or urgent SMS/WhatsApp/HTML messages to bypass standard text URL filters.")

    mm_left, mm_right = st.columns(2)

    with mm_left:
        st.markdown("### 1. QR Code Phishing ('Quishing') Scanner")
        uploaded_qr = st.file_uploader("Upload a QR code image (PNG/JPG):", type=["png", "jpg", "jpeg", "webp"])
        use_demo_qr = st.button("🧪 Scan Built-In Demo Quishing QR", use_container_width=True)

        qr_bytes = None
        qr_filename = "qr.png"
        if uploaded_qr is not None:
            qr_bytes = uploaded_qr.getvalue()
            qr_filename = uploaded_qr.name
        elif use_demo_qr and os.path.exists(DEMO_QR_PATH):
            with open(DEMO_QR_PATH, "rb") as f:
                qr_bytes = f.read()
            qr_filename = "demo_quishing_qr.png"

        if qr_bytes is not None:
            with st.spinner("Decoding QR payload via OpenCV & executing 7-Layer scan..."):
                try:
                    qr_res = requests.post(
                        f"{API_BASE_URL}/scan-qr",
                        files={"file": (qr_filename, qr_bytes, "image/png")},
                        timeout=15,
                    ).json()
                    if qr_res.get("qr_detected"):
                        if qr_res.get("annotated_image_b64"):
                            img_bytes = base64.b64decode(qr_res["annotated_image_b64"])
                            st.image(img_bytes, caption="OpenCV Bounding Box & AEGIS Threat Verdict", width=260)
                        for item in qr_res.get("items", []):
                            a = item["analysis"]
                            st.write(f"**Decoded Payload:** `{item['decoded_payload']}`")
                            if a["verdict"] == "Dangerous":
                                st.error(f"🚨 **{a['verdict'].upper()} ({a['risk_score']}/100)**")
                            elif a["verdict"] == "Suspicious":
                                st.warning(f"⚠️ **{a['verdict'].upper()} ({a['risk_score']}/100)**")
                            else:
                                st.success(f"✅ **{a['verdict'].upper()} ({a['risk_score']}/100)**")
                            for r in a.get("reasons", []):
                                st.markdown(f"- {r}")
                    else:
                        st.warning(qr_res.get("error", "No QR code detected."))
                except Exception as e:
                    st.error(f"QR Scan Error: {e}")

    with mm_right:
        st.markdown("### 2. Email / SMS / WhatsApp Bait Analyzer")
        default_bait = (
            "URGENT: Your SBI KYC verification expires within 24 hours and your account will be suspended! "
            'Please verify immediately at <a href="https://sbi-kyc-update-portal.xyz/login">https://www.sbi.co.in</a> to avoid lock.'
        )
        msg_text = st.text_area("Paste suspicious email, SMS, WhatsApp text, or HTML snippet:", value=default_bait, height=150)
        if st.button("🔍 Analyze Message & Embedded Links", type="primary", use_container_width=True):
            with st.spinner("Analyzing social-engineering urgency cues, anchor spoofing & URLs..."):
                try:
                    m_res = requests.post(
                        f"{API_BASE_URL}/scan-message",
                        json={"text": msg_text, "deep": False},
                        timeout=10,
                    ).json()
                    score = m_res.get("overall_risk_score", 0)
                    verdict = m_res.get("verdict", "Safe")
                    if verdict == "Dangerous":
                        st.error(f"🚨 **MALICIOUS BAIT MESSAGE ({score}/100)**")
                    elif verdict == "Suspicious":
                        st.warning(f"⚠️ **SUSPICIOUS MESSAGE ({score}/100)**")
                    else:
                        st.success(f"✅ **LOW RISK MESSAGE ({score}/100)**")

                    if m_res.get("social_engineering_cues"):
                        st.markdown("**Psychological Manipulation Cues:**")
                        for cue in m_res["social_engineering_cues"]:
                            st.markdown(f"- 🧠 {cue}")

                    if m_res.get("anchor_spoofing_detected"):
                        st.markdown("**🎭 HTML Link-Text Mismatch Detected:**")
                        for sp in m_res["anchor_spoofing_detected"]:
                            st.error(
                                f"Displays `{sp['displayed_domain']}` cleanly to the user, "
                                f"but links to `{sp['actual_domain']}`!"
                            )

                    if m_res.get("url_reports"):
                        st.markdown("**Embedded URL Assessments:**")
                        for rep in m_res["url_reports"]:
                            st.write(f"- `{rep['url']}` → **{rep['verdict']}** (`{rep['risk_score']}/100`)")
                except Exception as e:
                    st.error(f"Message scan error: {e}")

with tab_radar:
    st.subheader("📡 Proactive Lookalike Domain DNS Radar")
    st.caption("Hunt active typosquatting infrastructure on the live internet before phishing campaigns even reach your inbox.")

    rad_col1, rad_col2 = st.columns([2.5, 1])
    with rad_col1:
        radar_domain = st.text_input("Enter target brand domain to monitor:", value="paypal.com")
    with rad_col2:
        st.write("")
        st.write("")
        run_radar = st.button("📡 Launch Live DNS Radar", type="primary", use_container_width=True)

    if run_radar and radar_domain.strip():
        with st.spinner(f"Probing homoglyph, TLD-clone & combo-squat variants for {radar_domain.strip()}..."):
            try:
                rad_res = requests.post(
                    f"{API_BASE_URL}/hunt-lookalikes",
                    json={"domain": radar_domain.strip()},
                    timeout=20,
                ).json()
                rm1, rm2 = st.columns(2)
                rm1.metric("Permutations Probed", rad_res.get("candidates_checked", 0))
                rm2.metric("Live Registered Lookalikes Found (Active DNS)", rad_res.get("live_registered_count", 0))

                rad_df = pd.DataFrame(rad_res.get("results", []))
                if not rad_df.empty:
                    st.dataframe(
                        rad_df,
                        use_container_width=True,
                        hide_index=True,
                        column_config={
                            "risk_score": st.column_config.ProgressColumn("Risk Score", format="%d", min_value=0, max_value=100),
                            "is_live_dns": st.column_config.CheckboxColumn("Live DNS?"),
                        },
                    )
            except Exception as e:
                st.error(f"Lookalike Radar error: {e}")

with tab_playground:
    st.subheader("🧪 Adversarial Attack & Mutation Playground")
    st.caption("Simulate real-world evasion tactics cleanly against Layers 1–4 (<15ms fast path).")

    brand_catalog = {
        "PayPal": {"brand": "paypal", "official": "https://www.paypal.com", "typo": "paypa1"},
        "Google": {"brand": "google", "official": "https://accounts.google.com", "typo": "gooogle"},
        "Microsoft": {"brand": "microsoft", "official": "https://login.microsoft.com", "typo": "micros0ft"},
        "Apple": {"brand": "apple", "official": "https://appleid.apple.com", "typo": "app1e"},
        "VIT Pune": {"brand": "vit", "official": "https://www.vit.edu", "typo": "v1t-pune"},
        "State Bank of India": {"brand": "sbi", "official": "https://onlinesbi.sbi", "typo": "sb1-verify"},
        "Amazon": {"brand": "amazon", "official": "https://www.amazon.com", "typo": "arnazon"},
    }

    selected_brand = st.selectbox("1. Select a Genuine Brand to Target:", list(brand_catalog.keys()))
    brand_info = brand_catalog[selected_brand]

    st.markdown("##### 2. Toggle Adversarial Evasion Vectors:")
    mut_col1, mut_col2 = st.columns(2)
    with mut_col1:
        m_typo = st.checkbox("🎭 Visual Typosquatting (Homoglyphs e.g. l → 1, m → rn)", value=True)
        m_subdomain = st.checkbox("🌐 Deceptive Subdomain Nesting (secure-auth.portal...)", value=False)
        m_tld = st.checkbox("🚩 Disposable Phishing TLD (.top instead of .com)", value=True)
    with mut_col2:
        m_ip = st.checkbox("💻 Numeric IP Host Framing (192.0.2.15:8080)", value=False)
        m_path = st.checkbox("🎣 Credential Trap Endpoint (/signin/verify-identity)", value=True)
        m_http = st.checkbox("🔓 Strip Transport Security (HTTPS → HTTP)", value=False)

    scheme = "http://" if m_http else "https://"
    if m_ip:
        host = "192.0.2.15:8080"
    else:
        domain_label = brand_info["typo"] if m_typo else brand_info["brand"]
        tld = ".top" if m_tld else (".edu" if selected_brand == "VIT Pune" else ".com")
        if m_subdomain:
            host = f"secure-auth.portal.{domain_label}-verify{tld}"
        elif m_typo:
            host = f"{domain_label}-security{tld}"
        else:
            host = f"{domain_label}{tld}"

    path = "/signin/verify-identity/session_token" if m_path else ""
    adversarial_url = f"{scheme}{host}{path}"

    st.markdown("##### 3. Synthesized Adversarial Attack URL:")
    st.code(adversarial_url, language="text")

    if st.button("⚡ Test Adversarial Mutation Against AEGIS", type="primary", use_container_width=True):
        with st.spinner("Testing evasion vectors..."):
            try:
                orig_res = requests.post(
                    f"{API_BASE_URL}/scan",
                    json={"url": brand_info["official"], "source": "playground", "deep": False},
                    timeout=3,
                ).json()
                mut_res = requests.post(
                    f"{API_BASE_URL}/scan",
                    json={"url": adversarial_url, "source": "playground", "deep": False},
                    timeout=3,
                ).json()

                cmp1, cmp2 = st.columns(2)
                with cmp1:
                    st.markdown(f"#### 🏛️ Genuine Authority: `{selected_brand}`")
                    st.markdown(f"**URL:** `{brand_info['official']}`")
                    st.success(f"**Verdict:** {orig_res['verdict'].upper()} (Risk: {orig_res['risk_score']}/100)")
                with cmp2:
                    st.markdown("#### 🚨 Mutated Adversarial Link")
                    st.markdown(f"**URL:** `{adversarial_url}`")
                    if mut_res["verdict"] == "Dangerous":
                        st.error(f"**Verdict:** DANGEROUS PHISHING (Risk: {mut_res['risk_score']}/100)")
                    else:
                        st.warning(f"**Verdict:** {mut_res['verdict'].upper()} (Risk: {mut_res['risk_score']}/100)")

                st.write("---")
                st.markdown("#### 🛡️ Triggered Threat Signals:")
                for r in mut_res.get("reasons", []):
                    st.markdown(f"- 📌 **{r}**")
            except Exception as e:
                st.error(f"Backend connection error: {e}")

with tab_history:
    st.subheader("Live Link Scan Logs (Extension + Dashboard + Quishing)")
    if scans_history:
        df_history = pd.DataFrame(scans_history)
        st.dataframe(
            df_history[["id", "url", "risk_score", "verdict", "source", "created_at"]],
            use_container_width=True,
            column_config={
                "risk_score": st.column_config.ProgressColumn("Risk Score", format="%d", min_value=0, max_value=100),
            },
        )
    else:
        st.info("No scans recorded yet. Browse with the Chrome Extension or inspect a URL to populate telemetry.")

with tab_metrics:
    metrics = load_metrics_data()
    if not metrics:
        st.warning("Metrics artifact not found. Run `python backend/model/train.py` first.")
    else:
        ds = metrics.get("dataset", {})
        st.subheader(f"Champion Model: {metrics.get('model_type', 'AEGIS Hybrid Ensemble')}")
        st.caption(
            f"Evaluated on {ds.get('total_samples', 0):,} real-world URLs "
            f"({ds.get('train_samples', 0):,} train / {ds.get('test_samples', 0):,} held-out test) • "
            f"5-Fold CV ROC-AUC: {metrics.get('cv_roc_auc_mean', 0):.4f} ± {metrics.get('cv_roc_auc_std', 0):.4f}"
        )

        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Test Accuracy", f"{metrics.get('accuracy', 0) * 100:.2f}%")
        m2.metric("Precision", f"{metrics.get('precision', 0) * 100:.2f}%")
        m3.metric("Recall", f"{metrics.get('recall', 0) * 100:.2f}%")
        m4.metric("F1-Score", f"{metrics.get('f1_score', 0) * 100:.2f}%")
        m5.metric("ROC-AUC", f"{metrics.get('roc_auc', 0):.4f}")

        st.markdown("#### 🏆 Empirical Model Comparison (Held-Out 20% Test Split)")
        comp = metrics.get("model_comparison", [])
        if comp:
            comp_df = pd.DataFrame(comp)
            display_df = comp_df[[
                "model_name", "accuracy", "precision", "recall", "f1_score",
                "roc_auc", "cv_roc_auc_mean", "inference_ms_per_url"
            ]].copy()
            display_df.columns = [
                "Model", "Accuracy", "Precision", "Recall", "F1-Score",
                "Test ROC-AUC", "5-Fold CV AUC", "Inference (ms/URL)"
            ]
            st.dataframe(display_df, use_container_width=True, hide_index=True)

        c1, c2 = st.columns(2)
        with c1:
            st.markdown("#### 📈 Top 12 Predictive Lexical Features (Permutation Importance)")
            fi = metrics.get("feature_importances", {})
            if fi:
                fi_df = pd.DataFrame(list(fi.items())[:12], columns=["Feature", "Importance"]).set_index("Feature")
                st.bar_chart(fi_df)
        with c2:
            st.markdown("#### 🎯 Confusion Matrix & Dataset Provenance")
            cm = metrics.get("confusion_matrix", [[0, 0], [0, 0]])
            cm_df = pd.DataFrame(
                cm,
                index=["Actual Safe (0)", "Actual Phishing (1)"],
                columns=["Predicted Safe (0)", "Predicted Phishing (1)"],
            )
            st.dataframe(cm_df, use_container_width=True)
            st.write("**Dataset Sources:**", ds.get("sources", {}))
            st.write(
                f"**HTTPS Balance:** Legitimate `{ds.get('https_ratio_legit', 0)*100:.1f}%` HTTPS vs. "
                f"Phishing `{ds.get('https_ratio_phish', 0)*100:.1f}%` HTTPS"
            )

        roc_pts = metrics.get("roc_curve", [])
        if roc_pts:
            st.markdown("#### 📉 Receiver Operating Characteristic (ROC Curve)")
            roc_df = pd.DataFrame(roc_pts).rename(columns={"fpr": "False Positive Rate", "tpr": "True Positive Rate"}).set_index("False Positive Rate")
            st.line_chart(roc_df)
