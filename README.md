# 🛡️ AEGIS: Adaptive Evaluation & Guarded Intelligence System
### A 7-Layer Hybrid Machine Learning & Multi-Modal Framework for Real-Time Phishing Defense and Explainable Threat Assessment

![Project Status](https://img.shields.io/badge/Status-v2.0%207--Layer%20Operational-brightgreen)
![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-ASGI%20Backend-009688.svg)
![Chrome Extension](https://img.shields.io/badge/Chrome%20Extension-Manifest%20V3-yellow.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-red.svg)

---

## 📌 Overview
**AEGIS** is a proactive, real-time, explainable cybersecurity defense platform built as a Chrome Extension (Manifest V3), asynchronous FastAPI backend, and Streamlit Threat Intelligence Dashboard.

Traditional browser defenses rely heavily on centralized blocklists that can lag **24–48 hours** behind disposable zero-day phishing domains, or fail completely against **QR code phishing ("Quishing")** and **visual favicon cloning**. AEGIS solves this by uniting a **Dual-Branch Hybrid ML Engine (28 lexical features + character n-grams)** with **live RDAP domain age, SSL/TLS inspection, redirect tracing, and Computer Vision favicon hashing (`dHash`)**—all backed by an **active pre-click Quarantine Shield** inside Chrome.

---

## 🏗️ 7-Layer Multi-Modal Architecture

```
[ Google Search / Webpage / QR Image / Email Snippet ]
                          │
                          ▼
         [ Chrome Extension (Manifest V3) ]
         • Fast Inline DOM Badging (POST /scan-batch, deep=False)
         • Active Click Quarantine Modal + Live 7-Layer Audit (POST /scan, deep=True)
                          │
                          ▼
             [ FastAPI Microservice (v2.0) ]
              ├── Layer 1: Structural & Entropy Extractor (28 Lexical Features)
              ├── Layer 2: Authority Whitelist & Brand Impersonation Hunter (Homoglyphs + Edit Dist)
              ├── Layer 3: Hybrid ML Fusion (HistGradientBoosting + Char 2-5 N-Gram TF-IDF)
              ├── Layer 4: Per-URL Counterfactual Feature & N-Gram Explainability (XAI)
              ├── Layer 5: Live RDAP / WHOIS Domain Registration Age Lookup
              ├── Layer 6: Live SSL / TLS Certificate Chain & Issuer Audit
              ├── Layer 7: Multi-Hop Redirect Unfurler, HTML Form Check & CV Favicon dHash
              ├── + Multi-Modal: OpenCV QR "Quishing" Decoder & Bait Message Analyzer
              └── + Threat Intel: Concurrent Lookalike Domain DNS Radar
                          │
                          ▼
            [ SQLite WAL Telemetry (aegis.db) ] ──▶ [ Streamlit 6-Tab Portal ]
```

---

## ✨ Key Innovations & Capabilities

1. **Active Pre-Click Quarantine Interstitial (Chrome Extension)**
   - Intercepts clicks on `DANGER` links before Chrome navigates away.
   - Runs a live 7-layer audit while quarantined and provides a one-click **"Visit Official Domain"** safety redirect when brand impersonation is detected.
2. **Computer Vision Brand-Clone Detector (`dHash`)**
   - Computes 64-bit perceptual difference hashes (`Pillow`) on site favicons and checks Hamming distance against enterprise brand icon signatures to catch fake portals using clean-looking URLs.
3. **"Quishing" (QR Code Phishing) & Bait Message Scanner**
   - **OpenCV QR Decoder:** Extracts hidden URLs from uploaded QR screenshots, draws verdict-colored bounding polygons, and runs full 7-layer inspection.
   - **Email/SMS/HTML Bait Analyzer:** Flags urgency/KYC manipulation cues and detects deceptive `<a href="evil.xyz">https://official-bank.com</a>` anchor mismatches.
4. **Proactive Lookalike Domain DNS Radar**
   - Generates homoglyph, transposition, abusive-TLD, and combo-squatting variants for any brand domain and probes live DNS A-records & TLS issuers concurrently to expose active typosquatting infrastructure.
5. **Adversarial Attack & Mutation Playground**
   - Interactive dashboard tab for live side-by-side evasion stress testing.

---

## 🔬 Real-World Dataset & Empirical Model Benchmarks

Trained and evaluated on **12,029 deduplicated real-world URLs** (`6,015` legitimate + `6,014` phishing) curated from the HuggingFace `pirocheto/phishing-url` benchmark, live **OpenPhish** threat feeds, and **Tranco Top 1M** HTTPS domains (`80/20` stratified split: `9,623` train / `2,406` held-out test).

| Model | Test Accuracy | Precision | Recall | F1-Score | Test ROC-AUC | 5-Fold CV AUC | Inference (ms/URL) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Logistic Regression (28 Lexical) | 81.13% | 85.63% | 74.81% | 79.86% | 0.8931 | 0.8811 | 0.0004 ms |
| Extra Trees (28 Lexical) | 86.62% | 91.28% | 80.96% | 85.81% | 0.9460 | 0.9455 | 0.0396 ms |
| HistGradientBoosting (28 Lexical) | 87.45% | — | — | 87.16% | 0.9499 | 0.9482 | 0.0065 ms |
| Random Forest (28 Lexical) | 87.74% | — | — | 87.41% | 0.9482 | 0.9470 | 0.0363 ms |
| **AEGIS Hybrid (HGB + Char N-Gram)** | **93.89%** | **94.90%** | **92.77%** | **93.82%** | **0.9812** | **0.9808** | **0.1429 ms** |

- **Top Predictive Lexical Features (Permutation Importance):** `count_slash`, `count_subdomains`, `path_length`, `longest_token_len`, `domain_length`, `domain_entropy` (Shannon entropy), `count_digits`, and `suspicious_word_count`.

---

## 🚀 Quick Start Guide

### 1. Prerequisites
- Python 3.10+
- Google Chrome Browser

### 2. Installation
Clone the repository and install dependencies:
```bash
git clone https://github.com/rootdarsh/aegis-phishing-detection.git
cd aegis-phishing-detection
pip install -r requirements.txt
```

### 3. Re-Train or Refresh Dataset (Optional)
```bash
python backend/model/train.py           # Benchmark & train on curated raw_urls.csv
python backend/model/train.py --refresh # Re-fetch latest OpenPhish + Tranco feeds
```

### 4. Launch Backend & Dashboard
On Windows, simply double click:
```cmd
start_aegis.bat
```
Or start them individually:
```bash
# Terminal 1: FastAPI Backend
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload

# Terminal 2: Streamlit Dashboard
cd dashboard
python -m streamlit run app.py
```
- **Backend API Docs:** `http://127.0.0.1:8000/docs`
- **Telemetry Dashboard:** `http://localhost:8501`

### 5. Load Chrome Extension
1. Open Google Chrome and navigate to `chrome://extensions/`
2. Enable **Developer mode** (toggle in the top-right corner).
3. Click **"Load unpacked"** and select the `extension/` folder from this repository.
4. Perform any Google Search or inspect any webpage—links are badged in real time and `DANGER` clicks are protected by the active Quarantine Shield.
