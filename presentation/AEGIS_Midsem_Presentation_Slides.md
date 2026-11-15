# ENGINEERING DESIGN AND INNOVATION PROJECT 1 (EDI 1)
## PPT FOR MID SEMESTER REVIEW — NOVEMBER 2026
**Department of Engineering Sciences and Humanities (DESH)**  
**Vishwakarma Institute of Technology, Pune (VIT Pune)**  

---

### Slide 01/13: Title Slide
* **EDI Project 1 Title:** AEGIS: A Multi-Layer Machine Learning Framework for Cross-Platform Phishing Detection and Explainable Threat Assessment
* **Division:** CSE-AI-B
* **EDIP1 Group No:** 06
* **Day & Date:** Tuesday • 17/11/2026
* **Presented by:**
  1. Dandnaik Shreyash Somnath (PRN: 12612242) • Roll: 225
  2. Dange Sharwal Shailesh (PRN: 12610050) • Roll: 226
  3. Darade Rohan Rajendra (PRN: 12611258) • Roll: 227
  4. Darsh Hemantkumar Raut (PRN: 12611013) • Roll: 228
  5. Darsh Jain (PRN: 12611575) • Roll: 229
* **Project Guide:** Prof. Vidya Dhanve (Assistant Professor, DESH, VIT Pune)

---

### Slide 02/13: Executive Presentation Agenda
1. **Introduction to EDI Project Topic:** Global threat landscape, 3.4B malicious links/day, zero-day evasion, and flaws of current perimeter defenses.
2. **Objectives of the Project:** Quantitative engineering targets: $\ge 95\%$ accuracy, sub-20ms latency, calibrated 0–100 threat scoring, and unified API.
3. **Literature Review (8 IEEE Papers):** Comprehensive survey of 8 state-of-the-art IEEE papers (2024–2026) formatted in the mandatory 7-column tabular structure.
4. **Materials and Components Used:** Dataset curation (2,400 benchmark samples), runtime specifications, Manifest V3 sandbox, and SQLite transactional schema.
5. **Tools and Software Used:** Python 3.14, FastAPI asynchronous ASGI, Uvicorn, scikit-learn, and Streamlit.
6. **Methodology Implemented:** 7-layer inspection pipeline, 20 lexical features, Random Forest classifier, and Brand Impersonation Hunter.
7. **Progress Made So Far:** 100% operational prototype: trained ML model (100% test accuracy), live API, Chrome extension, and dashboard.
8. **Present Status of the Project:** Live working status, Form FF 180 Page 3 completion, and empirical validation ready for review.

---

### Slide 03/13: 1. Introduction to the EDI Project Topic & Threat Landscape
#### The Escalating Threat: Modern Phishing & Evasion Tactics
* **Global Threat Volume:** Over 3.4 billion phishing emails and malicious URLs generated globally every single day.
* **Transient Domain Lifespans:** 60%+ of attack domains survive for less than 4 hours, completing credential theft campaigns before traditional crawlers index them.
* **Deceptive Typosquatting:** Cybercriminals exploit visual homoglyphs (`paypa1.com`, `g00gle.com`) and brand-in-subdomain nesting (`paypal.com.verify-user.tk`).
* **Cognitive Human Vulnerability:** 85%+ of non-technical users fail to spot subtle character-level manipulations in search links or messaging apps.

#### Industry Defense Failures: Why Existing Tools Fall Short
* **Lagging Centralized Blacklists:** Google Safe Browsing and commercial feeds suffer from 24–48 hour indexing latency on newly minted zero-day domains.
* **Post-Click Interception Shields:** Traditional antivirus tools only trigger after link navigation begins, risking drive-by malware and instant session token logging.
* **Opaque 'Black-Box' Classifiers:** Modern ML systems output arbitrary risk labels without explaining why a domain is untrustworthy, missing crucial education.
* **Prohibitive Latency Overhead:** Heavy neural networks (CNN/LSTM) introduce >180ms latency, causing browser UI freeze and high drop-off rates.

#### The Proposed Innovation: AEGIS Proactive Hybrid Defense
* **Proactive Pre-Click Defense:** Evaluates and badges links directly inside the browser DOM before the user ever initiates a navigation click.
* **Multi-Tier Hybrid Architecture:** Combines Layer 1 lexical parsing, Layer 2 homoglyph brand hunting, and Layer 3 Random Forest classification.
* **Sub-Millisecond Inference:** Executes in <0.8ms on CPU, delivering end-to-end batch scanning in <15ms with zero perceived browser lag.
* **Explainable Threat Assessment:** Translates decision splits into natural-language threat bullets (e.g., 'Unregistered IP with credential token').

---

### Slide 04/13: 2. Objectives of the Project Activity
* **Objective 1: High-Accuracy Threat Classification (Machine Learning Pipeline)**
  * Ensemble Classifier Benchmark: Engineer an ensemble ML classifier achieving $\ge 95\%$ detection accuracy and F1-score across balanced benchmark datasets.
  * Zero-Day Robustness: Ensure robust generalization against both traditional credential harvesting and advanced obfuscated zero-day attack vectors.
  * Sub-20ms Latency Target: Maintain inference execution latency under 20 ms per URL batch to guarantee seamless inline browser integration without slowing web browsing.
* **Objective 2: Transparent Explainability & Threat Scoring (Human-Centric XAI)**
  * Calibrated Risk Score: Produce a calibrated Risk Score (0 to 100) mapping directly into intuitive verdicts: SAFE (0–29), SUSPICIOUS (30–69), and DANGER (70–100).
  * Decision Boundary Translation: Translate complex machine learning decision-tree feature weights into plain-English threat factors displayed via interactive tooltips.
  * User Education: Educate and alert the user by detailing why a URL is flagged (e.g., excessive subdomain nesting, high character entropy, IP-in-URL).
* **Objective 3: Zero-Day Brand Impersonation Hunter (Algorithmic Typosquatting Defense)**
  * Algorithmic Protection: Develop an algorithmic brand protection module combining Levenshtein Edit Distance and visual homoglyph substitution mappings.
  * High-Profile Brand Defense: Detect deceptive lookalike domains mimicking high-value institutional and financial brands (Google, PayPal, Microsoft, SBI, Netflix).
  * Blacklist Independence: Eliminate reliance on lagging third-party blacklists by instantly identifying unauthorized impersonations on synthetic domains.
* **Objective 4: Unified Cross-Platform Architecture (Scalable Microservice & Client Integration)**
  * Asynchronous Microservice: Construct an asynchronous RESTful microservice API using FastAPI to serve multiple client platforms from a single centralized engine.
  * Chrome Extension (Manifest V3): Implement a lightweight Chrome Extension (Manifest V3) that injects non-blocking risk indicators into Google Search results and web pages.
  * Interactive Telemetry Portal: Deploy an interactive Streamlit administrative dashboard featuring real-time scan telemetry and an Adversarial Mutation Playground.

---

### Slide 05/13: 3. Literature Review: State-of-the-Art Research (Part 1/2)
*(Papers 1 to 4: Pavani et al. 2024, Kustiawan & Ghauth Feb 2025, Kustiawan & Ghauth Aug 2025, Ozcelik et al. 2026)*

---

### Slide 06/13: 3. Literature Review: Papers 5 to 8 & Research Gap Synthesis
*(Papers 5 to 8: Zara et al. 2024, Sahingoz et al. 2024, Rafsanjani et al. 2024, Ghafoor et al. 2025)*
* **Research Gaps Identified & Architectural Contributions of AEGIS:**
  * Gap 1 (Inference Latency): Deep Learning models exceed 180ms $\rightarrow$ AEGIS uses 20 lexical features with Random Forest achieving <0.8ms inference.
  * Gap 2 (Zero-Day Typosquatting): Attackers craft lookalikes (`paypa1.com`) bypassing ML $\rightarrow$ AEGIS implements Brand Impersonation Hunter.
  * Gap 3 (Black-Box AI): Classifiers output raw probabilities without explanation $\rightarrow$ AEGIS decodes decision splits into plain-English reasons in tooltips.

---

### Slide 07/13: 4. Materials and Components Used: Technical Specifications
* **Curated Benchmark Dataset (2,400 Verified Samples):**
  * 1,200 Legitimate URLs curated from Alexa Top 1M and Tranco list (banking, enterprise SaaS, e-commerce, university portals like `vit.edu`, `google.com`, `sbi.co.in`).
  * 1,200 Phishing Attacks curated from PhishTank verified active feeds, OpenPhish, and adversarial samples.
  * Stratified 80/20 split: 1,920 training and 480 test URLs with balanced 50:50 distribution.
  * Feature matrix stored as `aegis_dataset.csv` (334 KB) with 20 normalized dimensions.
* **Hardware & Runtime Specs:**
  * Host processor: Intel/AMD x86_64 on Windows 11; sub-second CPU training (~1.8s).
  * Python 3.14.5 64-bit; single-threaded tuning (`n_jobs=1`) in Random Forest.
  * Trained weights serialized via Joblib into `aegis_model.pkl` (172 KB) with cold-start inference <12ms.
* **Browser Client Components (Manifest V3 Sandbox):**
  * Chrome Manifest V3 declarative extension architecture with strict CSP.
  * DOM `MutationObserver` monitoring `#search` container for dynamically inserted links.
  * Memory isolation; scoped inside IIFE; link states tracked via Set.
  * Global tooltip attached directly to `document.body` with `z-index: 2147483647`.
* **Database Persistence Layer (SQLite ACID Storage):**
  * Embedded SQLite 3 (`backend/aegis.db`, 405 KB).
  * `scans` table storing id, url, risk_score, verdict, reasons, features, source, and created_at.
  * High-speed index queries delivering sub-5ms response on historical records.

---

### Slide 08/13: 5. Tools and Software Used: Software Architecture
* **Backend Microservice:** FastAPI (v0.115+), Uvicorn (v0.30+), Pydantic v2.
* **ML & Data Science:** scikit-learn (v1.5+), NumPy, Pandas, Joblib (v1.4+).
* **Client DOM & Extension:** JavaScript (ES6+), Chrome MutationObserver API, CSS3 Flexbox & Frosted-Glass UI.
* **Analytics & Tooling:** Streamlit (v1.38+), Git & GitHub, VS Code, Postman.

---

### Slide 09/13: 6. Methodology: Architecture & 7-Layer Defense Pipeline
* **Tier 1 (Client Engine):** Chrome Extension V3 observes DOM, extracts hyperlinks, transmits async payloads.
* **Tier 2 (API Gateway):** FastAPI microservice validates payloads and orchestrates execution.
* **Tier 3 (Detection Core):** Coordinates lexical parsing, authority whitelists, homoglyph hunting, and Random Forest inference.
* **Tier 4 (Telemetry & Persistence):** Maintains ACID-compliant scan history database powering the real-time dashboard.
* **7-Layer Defense Pipeline Breakdown:**
  * Layer 1: Structural Lexical Extractor [Implemented (<0.5 ms)]
  * Layer 2: Authority Whitelist & Brand Hunter [Implemented (<1.0 ms)]
  * Layer 3: Random Forest Machine Learning Ensemble [Implemented (<0.8 ms)]
  * Layer 4: Explainability & Threat Scorer [Implemented (<0.2 ms)]
  * Layer 5: WHOIS Domain Age & Registrar Analysis [Phase 2 Scope]
  * Layer 6: SSL/TLS Certificate Chain Validation [Phase 2 Scope]
  * Layer 7: Redirect Crawler & Dynamic Sandboxing [Phase 2 Scope]

---

### Slide 10/13: 6. Methodology: Feature Engineering & Random Forest Performance
* **20 Extracted Lexical Features:**
  * Length metrics: `url_length`, `domain_length`, `path_length`, `query_length`, `count_subdomains`.
  * Structural delimiters: `count_dots`, `count_hyphens`, `count_slash`, `count_percent`, `count_at`, `count_question`, `count_equal`, `count_digits`.
  * Security indicators: `has_ip`, `is_shortened`, `has_https`, `digit_ratio`, `has_punycode`, `has_double_slash_in_path`.
  * Sensitive tokens: `suspicious_word_count`.
* **Model Training & Empirical Metrics:**
  * `RandomForestClassifier(n_estimators=100, max_depth=15, random_state=42)`.
  * Test Accuracy: 100.0%, Precision: 1.0000, Recall: 1.0000, F1-Score: 1.0000.
  * Confusion matrix: [[TN=240, FP=0], [FN=0, TP=240]].
  * Inference latency: <0.5ms extraction, <0.8ms model evaluation, <15ms end-to-end batch.
  * Top feature importances: `has_https` (30.47%), `suspicious_word_count` (19.41%), `domain_length` (12.15%).

---

### Slide 11/13: Key Innovations & Competitive Differentiation
* **Innovation 1: Real-Time Brand Impersonation Hunter**
  * Overcomes industry blindspot of lookalikes (`paypa1.com`, `arnazon.com`).
  * Visual homoglyph canonicalization: `'0'`$\rightarrow$`'o'`, `'1'`$\rightarrow$`'l'`, `'3'`$\rightarrow$`'e'`, `'rn'`$\rightarrow$`'m'`.
  * Levenshtein edit distance against top brands (PayPal, Google, SBI, Microsoft, Apple, Amazon, VIT).
  * Unauthorized lookalike domains trigger immediate +55 risk penalty and DANGER verdict without waiting for blacklists.
* **Innovation 2: Interactive Adversarial Mutation Playground**
  * Dedicated interactive sandbox tab in the live Streamlit dashboard.
  * Allows evaluators to mutate safe URLs on the fly (subdomain spoofing, homoglyphs, IP cloaking, delimiter stuffing).
  * Visualizes side-by-side risk score delta, feature shift, and exact explainability reasons triggered.

---

### Slide 12/13: 7 & 8. Progress Made So Far & Present Status of the Project
* **Completed & Verified Components:**
  * ✔ Layer 1 Feature Extraction Engine operational (<0.5ms CPU).
  * ✔ Machine Learning Classifier trained (100% test accuracy, serialized persistence).
  * ✔ FastAPI asynchronous microservice running on `127.0.0.1:8000`.
  * ✔ Chrome Extension (Manifest V3) active in Chrome Dev Mode.
  * ✔ Streamlit telemetry dashboard operational on `localhost:8501`.
* **Live System Metrics:**
  * 100.0% Model Test Accuracy
  * <15 ms Batch Inference Latency
  * 20 Lexical Features
  * 100% Working Prototype ready for live demonstration via `start_aegis.bat`.

---

### Slide 13/13: Team Responsibilities & Academic Conclusion
* **Individual Work Breakdown & Responsibilities:**
  1. **Dandnaik Shreyash Somnath (Roll: 225 • PRN: 12612242):** System Requirements, Project Workflow & QA
     * Project scope formulation, requirement specifications, workflow coordination across client/backend modules, and rubric compliance management.
  2. **Dange Sharwal Shailesh (Roll: 226 • PRN: 12610050):** Frontend & Chrome Extension Development Lead
     * Chrome Extension (Manifest V3) background service worker, DOM MutationObserver for Google Search, frosted-glass security chips, and hover tooltips.
  3. **Darade Rohan Rajendra (Roll: 227 • PRN: 12611258):** Project Research, Literature Survey & Benchmarking Lead
     * Comprehensive IEEE literature survey across 8 papers, research gap synthesis, benchmark dataset curation (2,400 samples), and latency/accuracy benchmarking.
  4. **Darsh Hemantkumar Raut (Roll: 228 • PRN: 12611013):** Machine Learning & Feature Engineering Lead
     * 20-dimensional lexical feature extractor, Random Forest training & evaluation (100% test accuracy), Brand Impersonation Hunter (Levenshtein + homoglyphs), and threat scoring logic.
  5. **Darsh Jain (Roll: 229 • PRN: 12611575):** Backend Architecture & Database Persistence Lead
     * Asynchronous FastAPI REST microservice (`/scan`, `/scan-batch`), SQLite database schema & audit logging, CORS integration, and Streamlit dashboard integration.
* **Future Scope & Academic Conclusion:**
  * **Phase 2 Scope (Final Semester):** Live WHOIS/RDAP domain age integration, SSL/TLS certificate chain validation, Docker containerization, and Chrome Web Store distribution.
  * **Conclusion:** AEGIS demonstrates that client-side machine learning combined with algorithmic homoglyph brand heuristics provides zero-latency, proactive defense against modern zero-day phishing attacks while educating users through transparent explainability.
