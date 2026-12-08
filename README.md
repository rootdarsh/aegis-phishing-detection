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
              ├── Layer 5: Live RDAP / WHOIS Domain Age & Enterprise Registrar Lookup (Tiered 1y / 3y / 5y+)
              ├── Layer 6: Live SSL / TLS Certificate Chain, Enterprise CA & OV/EV Org Proof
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

Trained and evaluated on **27,975 deduplicated real-world URLs** (`15,797` legitimate + `12,178` phishing, balanced across cloud hosting, `.org`/query portals, and editorial brand mentions) curated from HuggingFace `pirocheto/phishing-url` (`11,429`), `faizann24` (`7,954` + `2,350` cloud legit + `500` `.org`/query + `196` brand articles), **Tranco Top 1M** (`2,800`), **PhiUSIIL** phishing (`2,196`), live **OpenPhish** feeds (`300`), and **GitHub** cloud-hosted legit URLs (`250`) (`80/20` stratified split: `22,380` train / `5,595` held-out test; `0.1378 ms/URL` feature extraction).

| Model | Test Accuracy | Precision | Recall | F1-Score | Test ROC-AUC | 5-Fold CV AUC | Inference (ms/URL) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Logistic Regression (38 Lexical) | 78.18% | 80.15% | 66.30% | 72.57% | 0.8591 | 0.8577 | 0.0004 ms |
| Neural Network MLP (38 Lexical) | 89.04% | 89.00% | 85.39% | 87.16% | 0.9555 | 0.9480 | 0.0015 ms |
| Random Forest (38 Lexical) | 89.10% | 87.98% | 86.82% | 87.40% | 0.9592 | 0.9535 | 0.0515 ms |
| HistGradientBoosting (38 Lexical) | 89.62% | 88.66% | 87.32% | 87.98% | 0.9622 | 0.9566 | 0.0058 ms |
| Multi-View TF-IDF (Host+Path+Word) | 92.10% | 92.21% | 89.41% | 90.79% | 0.9782 | 0.9764 | 0.1335 ms |
| **AEGIS 2-Level Stacking Ensemble** | **94.94%** | **95.02%** | **93.27%** | **94.14%** | **0.9870** | **0.9851** | **0.1872 ms** |

- **Held-Out Confusion Matrix (`5,595` Test URLs):** Pure ML Stacking Ensemble `[[3040, 119], [164, 2272]]` (`0.53` calibrated threshold); End-to-End Fast Pipeline (`L1–L4 + Sovereign, OV/EV & Asymmetric Tranco Rep` at `< 42` Safe) achieves **`94.37%` accuracy (`93.13%` precision / `94.01%` recall, `[[2990, 169], [146, 2290]]`)**.
- **Top Predictive Lexical Features (Permutation Importance):** `path_length`, `count_slash`, `longest_token_len`, `count_dots`, `has_www`, `digit_ratio`, `suspicious_word_count`, and `url_entropy`.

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
