# 🛡️ AEGIS: Adaptive Evaluation & Guarded Intelligence System
### A 7-Layer Hybrid Machine Learning & Multi-Modal Framework for Real-Time Phishing Defense and Explainable Threat Assessment

![Project Status](https://img.shields.io/badge/Status-v2.1%207--Layer%20Operational-brightgreen)
![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-ASGI%20Backend-009688.svg)
![Chrome Extension](https://img.shields.io/badge/Chrome%20Extension-Manifest%20V3-yellow.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-red.svg)

---

## 📌 Overview
**AEGIS** is a proactive, real-time, explainable cybersecurity defense platform built as a Chrome Extension (Manifest V3), asynchronous FastAPI backend, and Streamlit Threat Intelligence Dashboard.

Traditional browser defenses rely heavily on centralized blocklists that can lag **24–48 hours** behind disposable zero-day phishing domains, or fail completely against **QR code phishing ("Quishing")** and **visual favicon cloning**. AEGIS solves this by uniting a **2-Level Out-of-Fold Stacking Ensemble (`HistGradientBoosting + Random Forest + MLP + Multi-View Host/Path/Word TF-IDF` across 38 lexical features)** with **Context-Gated Brand Impersonation & Cloud Hosting Awareness (`pages.dev`, `github.io`, `vercel.app`, `netlify.app`)**, **live RDAP domain age, SSL/TLS inspection, redirect tracing, and Computer Vision favicon hashing (`dHash`)**—all backed by an **active pre-click Quarantine Shield** inside Chrome.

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
             [ FastAPI Microservice (v2.1) ]
              ├── Layer 1: Structural & Entropy Extractor (38 Lexical/Positional Features)
              ├── Layer 2: Global Sovereign Authority, Asymmetric Tranco Top-1M Rep & Brand Hunter
              ├── Layer 3: 2-Level OOF Stacking Ensemble (HGB + RF + MLP + Platform-Neutral TF-IDF)
              ├── Layer 4: Per-URL Counterfactual Feature & N-Gram Explainability (XAI)
              ├── Layer 5: Live RDAP / WHOIS Domain Registration Age Lookup (Tiered 1y / 3y / 5y+)
              ├── Layer 6: Live SSL / TLS Certificate Chain & Enterprise CA Audit
              ├── Layer 7: Multi-Hop Redirect Unfurler, HTML/Static PDF Check & CV Favicon dHash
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

Trained and evaluated on **27,539 deduplicated real-world URLs** (`15,357` legitimate + `12,182` phishing, balanced across cloud hosting and `.org`/query-parameterized portals) curated from HuggingFace `pirocheto/phishing-url` (`11,429`), `faizann24` (`7,966` + `2,100` cloud legit + `500` `.org`/query portals), **Tranco Top 1M** (`2,798`), **PhiUSIIL** phishing (`2,196`), live **OpenPhish** feeds (`300`), and **GitHub** cloud-hosted legit URLs (`250`) (`80/20` stratified split: `22,031` train / `5,508` held-out test; `0.1348 ms/URL` feature extraction).

| Model | Test Accuracy | Precision | Recall | F1-Score | Test ROC-AUC | 5-Fold CV AUC | Inference (ms/URL) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Logistic Regression (38 Lexical) | 77.67% | 80.09% | 65.89% | 72.30% | 0.8549 | 0.8534 | 0.0005 ms |
| Neural Network MLP (38 Lexical) | 87.98% | 86.23% | 86.66% | 86.45% | 0.9512 | 0.9450 | 0.0012 ms |
| Random Forest (38 Lexical) | 88.96% | 87.89% | 87.03% | 87.46% | 0.9581 | 0.9531 | 0.0530 ms |
| HistGradientBoosting (38 Lexical) | 89.27% | 88.65% | 86.86% | 87.75% | 0.9610 | 0.9549 | 0.0066 ms |
| Multi-View TF-IDF (Host+Path+Word) | 92.45% | 92.87% | 89.82% | 91.32% | 0.9790 | 0.9756 | 0.1485 ms |
| **AEGIS 2-Level Stacking Ensemble** | **94.99%** | **93.80%** | **94.95%** | **94.37%** | **0.9877** | **0.9844** | **0.2046 ms** |

- **Held-Out Confusion Matrix (`5,508` Test URLs):** Pure ML Stacking Ensemble `[[2919, 153], [123, 2313]]` (`0.44` calibrated threshold); End-to-End Fast Pipeline (with Layer 2 Sovereign Authority + Asymmetric Tranco Reputation at `< 42` Safe) achieves **`95.04%` accuracy (`94.38%` precision / `94.42%` recall, `[[2935, 137], [136, 2300]]`)**.
- **Top Predictive Lexical Features (Permutation Importance):** `count_slash`, `path_length`, `longest_token_len`, `digit_ratio`, `count_dots`, `has_www`, `suspicious_word_count`, and `has_https`.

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
