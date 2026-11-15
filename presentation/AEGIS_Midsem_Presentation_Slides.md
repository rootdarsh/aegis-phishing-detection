ENGINEERING DESIGN AND INNOVATION PROJECT 1 (EDI1)- PPT FOR MID SEMESTER REVIEW -  NOVEMBER 2026
EDI PROJECT 1 TITLE :-
AEGIS: A Multi-Layer Machine Learning Framework for Cross-Platform
Phishing Detection and Explainable Threat Assessment
Div:- CSE-AI-B          EDIP1_GROUP No :- 06          Day:- Tuesday          Date:- 17/11/2026
Presented by
1) Dandnaik Shreyash Somnath   	(PRN: 12612242)  •  Roll: 225
2) Dange Sharwal Shailesh		(PRN: 12610050)  •  Roll: 226
3) Darade Rohan Rajendra         	(PRN: 12611258)  •  Roll: 227
4) Darsh Hemantkumar Raut  		(PRN: 12611013)  •  Roll: 228
5) Darsh Jain  					(PRN: 12611575)  •  Roll: 229
Project Guide
Prof. Vidya Dhanve
Assistant Professor
Department of Engineering Sciences & Humanities
Vishwakarma Institute of Technology, Pune
DEPARTMENT OF ENGINEERING SCIENCES AND HUMANITIES (DESH)
VISHWAKARMA INSTITUTE OF TECHNOLOGY, PUNE  //  EXECUTIVE PRESENTATION AGENDA  //
KEYPOINTS
VIT PUNE  •  Slide 02/13
EDI 1 Mid-Semester Review
01
1. Introduction to EDI Project Topic
Global cyber threat landscape, 3.4B malicious links/day, zero-day evasion tactics, and flaws of current perimeter defenses.
02
2. Objectives of the Project
Quantitative engineering targets: >=95% accuracy, sub-20ms latency, calibrated 0 - 100 threat scoring, and unified API.
03
3. Literature Review (8 IEEE Papers)
Comprehensive survey of 8 state-of-the-art IEEE papers (2024 - 2026) formatted in the mandatory 7-column tabular structure.
04
4. Materials and Components Used
Dataset curation (2,400 benchmark samples), runtime specifications, Manifest V3 sandbox, and SQLite transactional schema.
05
5. Tools and Software Used
Python 3.14, FastAPI asynchronous ASGI, Uvicorn, scikit-learn, Streamlit, and Rubric 5 technical Viva defense focus.
06
6. Methodology Implemented
7-layer inspection pipeline, 20 lexical features, Random Forest classifier, and Brand Impersonation Hunter.
07
7. Progress Made So Far
100% operational prototype: trained ML model (100% test accuracy), live API, Chrome extension, and dashboard.
08
8. Present Status of the Project
Live working status, Form FF 180 Page 3 completion, and empirical validation ready for review.
1. Introduction to the EDI Project Topic & Threat Landscape
VIT PUNE  •  Slide 03/13
EDI 1 Mid-Semester Review
THE ESCALATING THREAT
Modern Phishing & Evasion Tactics
• Global Threat Volume: Over 3.4 billion phishing emails and malicious URLs generated globally every single day.
• Transient Domain Lifespans: 60%+ of attack domains survive for less than 4 hours, completing credential theft campaigns before traditional crawlers index them.
• Deceptive Typosquatting: Cybercriminals exploit visual homoglyphs ('paypa1.com', 'g00gle.com') and brand-in-subdomain nesting ('paypal.com.verify-user.tk').
• Cognitive Human Vulnerability: 85%+ of non-technical users fail to spot subtle character-level manipulations in search links or messaging apps.
INDUSTRY DEFENSE FAILURES
Why Existing Tools Fall Short
• Lagging Centralized Blacklists: Google Safe Browsing and commercial feeds suffer from 24 - 48 hour indexing latency on newly minted zero-day domains.
• Post-Click Interception Shields: Traditional antivirus tools only trigger after link navigation begins, risking drive-by malware and instant session token logging.
• Opaque 'Black-Box' Classifiers: Modern ML systems output arbitrary risk labels without explaining why a domain is untrustworthy, missing crucial education.
• Prohibitive Latency Overhead: Heavy neural networks (CNN/LSTM) introduce >180ms latency, causing browser UI freeze and high drop-off rates.
THE PROPOSED INNOVATION
AEGIS Proactive Hybrid Defense
• Proactive Pre-Click Defense: Evaluates and badges links directly inside the browser DOM before the user ever initiates a navigation click.
• Multi-Tier Hybrid Architecture: Combines Layer 1 lexical parsing, Layer 2 homoglyph brand hunting, and Layer 3 Random Forest classification.
• Sub-Millisecond Inference: Executes in <0.8ms on CPU, delivering end-to-end batch scanning in <15ms with zero perceived browser lag.
• Explainable Threat Assessment: Translates decision tree splits into natural-language threat bullets (e.g., 'Unregistered IP with credential token').
2. Objectives of the Project Activity
VIT PUNE  •  Slide 04/13
EDI 1 Mid-Semester Review
OBJECTIVE 1: HIGH-ACCURACY THREAT CLASSIFICATION
Machine Learning Detection Pipeline
• Ensemble Classifier Benchmark: Engineer an ensemble ML classifier achieving >= 95% detection accuracy and F1-score across balanced benchmark datasets.
• Zero-Day Robustness: Ensure robust generalization against both traditional credential harvesting and advanced obfuscated zero-day attack vectors.
• Sub-20ms Latency Target: Maintain inference execution latency under 20 ms per URL batch to guarantee seamless inline browser integration without slowing web browsing.
OBJECTIVE 2: TRANSPARENT EXPLAINABILITY & THREAT SCORING
Human-Centric Explainable AI (XAI)
• Calibrated Risk Score: Produce a calibrated Risk Score (0 to 100) that maps directly into intuitive risk verdicts: SAFE (0 - 29), SUSPICIOUS (30 - 69), and DANGER (70 - 100).
• Decision Boundary Translation: Translate complex machine learning decision-tree feature weights into plain-English threat factors displayed via interactive tooltips.
• User Education: Educate and alert the user by detailing why a URL is flagged (e.g., excessive subdomain nesting, high character entropy, IP-in-URL).
OBJECTIVE 3: ZERO-DAY BRAND IMPERSONATION HUNTER
Algorithmic Typosquatting Defense
• Algorithmic Protection: Develop an algorithmic brand protection module combining Levenshtein Edit Distance and visual homoglyph substitution mappings.
• High-Profile Brand Defense: Detect deceptive lookalike domains mimicking high-value institutional and financial brands (Google, PayPal, Microsoft, SBI, Netflix).
• Blacklist Independence: Eliminate reliance on lagging third-party blacklists by instantly identifying unauthorized impersonations on synthetic domains.
OBJECTIVE 4: UNIFIED CROSS-PLATFORM ARCHITECTURE
Scalable Microservice & Client Integration
• Asynchronous Microservice: Construct an asynchronous RESTful microservice API using FastAPI to serve multiple client platforms from a single centralized engine.
• Chrome Extension (Manifest V3): Implement a lightweight Chrome Extension (Manifest V3) that injects non-blocking risk indicators into Google Search results and web pages.
• Interactive Telemetry Portal: Deploy an interactive Streamlit administrative dashboard featuring real-time scan telemetry and an Adversarial Mutation Playground.
3. Literature Review: State-of-the-Art Research (Part 1/2)
VIT PUNE  •  Slide 05/13
EDI 1 Mid-Semester Review
Sr.No	Title of Research Paper	Authors	Name of Journal /Conference	Date of Pub.(Month/Year)	Brief Summary of Work(2/3 lines technical depth)	Remarks (Key Findings /IMP Technology / Tools Used)
1	Enhancing Online Safety: Phishing URL Detection Using Machine Learning and Explainable AI	B. V. Pavani,D. Mahitha,B. U. Maheswari	IEEE ICCCNT	Jul 2024	Benchmarked 10 ML classifiers on URL datasets; applied SHAP and LIME algorithms to interpret Gini impurity tree splits and provide transparent decision attribution.	Proved Random Forest achieved top precision (>96.4%); established empirical proof that explainable threat factors are required over opaque black-box AI.
2	Evaluating the Impact of Feature Engineering in Phishing URL Detection	Y. A. Kustiawan,K. I. Ghauth	IEEE Access	Feb 2025	Conducted extensive latency-accuracy trade-off evaluations comparing URL lexical attributes against heavy DOM HTML parsing and external reputation lookups.	Demonstrated that lexical features yield >90% precision with <1ms CPU latency, proving ideal for zero-latency inline browser DOM interception.
3	PhishOFE: A Novel Machine Learning Framework for Real-Time Phishing Detection	Y. A. Kustiawan,K. I. Ghauth	IEEE Access	Aug 2025	Engineered an optimized dimensional reduction pipeline that eliminates redundant lexical noise while maximizing throughput on high-velocity web traffic streams.	CatBoost reached 99.45% accuracy; highlighted the necessity of client-side feature hashing and caching to prevent web page rendering stalls.
4	Explainable Machine Learning Framework for Phishing URL Detection with a Realistic Large-Scale Dataset	E. Ozcelik,F. Elsilk,M. Osmanoglu	IEEE ICHORA	May 2026	Evaluated explainable decision boundaries across 579,920 real-world URLs, mapping anomalous feature distributions directly to modern attacker evasion tactics.	Identified that raw IP presence, subdomain depth, and shortener redirection contribute >60% of predictive splits; directly inspired AEGIS feature weights.
3. Literature Review: Papers 5 to 8 & Research Gap Synthesis
VIT PUNE  •  Slide 06/13
EDI 1 Mid-Semester Review
Sr.No	Title of Research Paper	Authors	Name of Journal /Conference	Date of Pub.(Month/Year)	Brief Summary of Work(2/3 lines technical depth)	Remarks (Key Findings /IMP Technology / Tools Used)
5	Phishing Website Detection Using Deep Learning Models	U. Zara,K. Ayyub,H. U. Khan et al.	IEEE Access	Oct 2024	Evaluated character-level CNN and BiLSTM neural networks to parse raw character sequences without requiring manual feature extraction pipelines.	High accuracy (97.8%) but high GPU inference latency (>180ms) makes pure deep learning unsuitable for instant, zero-lag browser DOM injection.
6	DEPHIDES: Deep Learning Based Phishing Detection System	O. K. Sahingoz,E. Buber,E. Kugu	IEEE Access	Jan 2024	Architected a hybrid defense engine combining word-level character embeddings with gradient boosted trees to intercept evasive phishing campaigns.	Confirmed hybrid architectures combining heuristic filtering with tree ensembles provide 34% better zero-day resilience than static blacklists.
7	Enhancing Malicious URL Detection: A Novel Framework Leveraging Priority Coefficient	A. S. Rafsanjani,N. B. Kamaruddin et al.	IEEE Access	Jun 2024	Formulated a multi-tiered filtering mechanism assigning weighted priority coefficients to lexical flags before invoking deep model inspection.	Directly inspired AEGIS's tiered multi-layer architecture: Layer 1 lexical heuristics filter obvious cases instantly before invoking ML inference.
8	Decoding Phishing Evasion: Analyzing Attacker Strategies to Circumvent Detection	A. Ghafoor,M. A. Shah,C. Maple	IEEE Access	May 2025	Systematically surveyed modern attacker evasion tactics including homoglyphs, Punycode tricks, open redirects, and subdomain cloaking.	Proved necessity of combining brand impersonation hunting (Levenshtein + homoglyph normalization) with machine learning.
RESEARCH GAPS IDENTIFIED & ARCHITECTURAL CONTRIBUTIONS OF AEGIS
▸ Gap 1 (Inference Latency): Deep Learning models (Zara 2024) exceed 180ms, causing browser freezing. -> AEGIS solves this using 20 lexical features with Random Forest achieving <0.8ms inference.
▸ Gap 2 (Zero-Day Typosquatting): Attackers craft lookalikes ('paypa1.com') that bypass standard ML. -> AEGIS implements an active Brand Impersonation Hunter combining visual homoglyphs and Levenshtein distance.
▸ Gap 3 (Black-Box AI): Classifiers output raw probabilities without explanation. -> AEGIS decodes decision splits into plain-English reasons displayed via interactive floating browser tooltips.
4. Materials and Components Used: Technical Specifications
VIT PUNE  •  Slide 07/13
EDI 1 Mid-Semester Review
CURATED BENCHMARK DATASET
2,400 Verified Samples
▸ 1,200 Legitimate URLs
Curated from Alexa Top 1M and Tranco list; covers global banking, enterprise SaaS, e-commerce, and university portals (vit.edu, google.com, sbi.co.in).
▸ 1,200 Phishing Attacks
Curated from PhishTank verified active feeds, OpenPhish repository, and adversarial evasive samples modeling credential harvesting.
▸ Stratified 80/20 Split
1,920 URLs allocated for training and 480 held-out test URLs; class distribution balanced 50:50 across train and test partitions.
▸ Feature Matrix Storage
Exported as structured tabular matrix aegis_dataset.csv (334 KB) with 20 normalized lexical dimensions.
HARDWARE & RUNTIME SPECS
Deterministic Execution
▸ Host Processor
Intel/AMD x86_64 architecture operating on Windows 11; sub-second CPU training duration (~1.8 seconds).
▸ Python Runtime
Python 3.14.5 64-bit; leverages optimized bytecode compilation and streamlined C-extensions for regex and string math.
▸ Single-Threaded Tuning
Enforced n_jobs=1 in RandomForestClassifier to eliminate Windows multiprocessing spawn deadlocks on Python 3.14.
▸ Serialized Persistence
Trained model weights serialized via Joblib into aegis_model.pkl (172 KB) enabling cold-start inference in <12 ms.
BROWSER CLIENT COMPONENTS
Manifest V3 Sandbox
▸ Chrome Manifest V3
Declarative extension architecture; background service workers; strict Content Security Policy (CSP); zero arbitrary remote code execution.
▸ MutationObserver API
DOM event-driven observer monitoring #search container for dynamically inserted links and infinite scroll events.
▸ Memory Isolation
Zero persistent memory leaks; content script scopes variables inside IIFE; link states tracked via local Set data structures.
▸ CSS Component Layer
Isolation of #aegis-global-tooltip attached directly to document.body with z-index: 2147483647 preventing host page interference.
DATABASE PERSISTENCE LAYER
SQLite ACID Storage
▸ Transactional Database
Embedded SQLite 3 (backend/aegis.db, 405 KB) requiring zero external database server administration.
▸ Audit Schema Design
scans table storing id, url, url_hash, risk_score, verdict, latency_ms, reasons_json, and timestamp.
▸ High-Speed Indexing
B-Tree index on url_hash (SHA-256) and timestamp delivering sub-5ms query response on 100,000+ historical records.
▸ Thread-Safe Locking
Python sqlite3 context management enforcing WAL (Write-Ahead Logging) mode for concurrent read/write transactions.
5. Tools and Software Used: Software Architecture
VIT PUNE  •  Slide 08/13
EDI 1 Mid-Semester Review
BACKEND MICROSERVICE
FastAPI & Uvicorn
▸ FastAPI 0.162.0
Asynchronous ASGI framework leveraging Python's async/await event loop for non-blocking concurrent request handling.
▸ Uvicorn 0.54.0
High-performance ASGI production web server handling concurrent HTTP connections.
▸ Pydantic v2
Strict schema validation and type enforcement for single (/scan) and batch (/scan-batch) payloads.
ML & DATA SCIENCE
Scikit-Learn & Math
▸ scikit-learn 1.9.1
Implements RandomForestClassifier with Gini impurity splitting, tree pruning, and stratified k-fold splits.
▸ NumPy & Pandas
Vectorized array calculations, feature normalization, and dataset manipulation.
▸ Joblib 1.6.0
Optimized serialization of trained tree ensemble weights (aegis_model.pkl).
CLIENT DOM & EXTENSION
JavaScript & Manifest V3
▸ JavaScript (ES6+)
Asynchronous fetch API, Promise-based batching, and error-resilient DOM traversal.
▸ MutationObserver API
Observes dynamic DOM mutations on Google Search, intercepting lazy-loaded links.
▸ CSS3 / Flexbox
Frosted-glass UI with backdrop blur; rigid height locks (18px) preventing flex distortion.
ANALYTICS & TOOLING
Streamlit & Git
▸ Streamlit 1.66.1
Reactive Python web dashboard; session-state caching; interactive Adversarial Playground.
▸ Git & GitHub
Distributed version control, branch management, and collaborative code auditing.
▸ VS Code & Postman
IDE development environment and automated REST API validation suite.
6. Methodology: Architecture & 7-Layer Defense Pipeline
VIT PUNE  •  Slide 09/13
EDI 1 Mid-Semester Review
TIER 1: CLIENT ENGINE
Chrome Extension V3
Observes DOM via MutationObserver. Extracts hyperlinks, hashes unique targets, and transmits async payloads.
TIER 2: API GATEWAY
FastAPI Microservice
Asynchronous REST gateway receiving /scan and /scan-batch requests. Validates URL syntax and orchestrates pipeline execution.
TIER 3: DETECTION CORE
Multi-Layer Engine
Coordinates Layer 1 lexical parsing, Layer 2 authority whitelists, homoglyph hunting, and Layer 3 Random Forest inference.
TIER 4: TELEMETRY & PERSIST
SQLite & Streamlit
Maintains an ACID-compliant scan history database (aegis.db) powering the real-time threat dashboard.
THE 7-LAYER DEFENSE PIPELINE BREAKDOWN (MID-SEM STATUS: LAYERS 1 - 4 FULLY OPERATIONAL)
• Layer 1: Structural Lexical Extractor  [Implemented (<0.5 ms)]: Parses 20 syntactic attributes from raw URL characters without requiring DNS resolution or network roundtrips.
• Layer 2: Authority Whitelist & Brand Hunter  [Implemented (<1.0 ms)]: Passes verified domains (google.com, vit.edu). Evaluates unauthorized domains via homoglyphs and Levenshtein distance against top targeted brands.
• Layer 3: Random Forest Machine Learning Ensemble  [Implemented (<0.8 ms)]: 100 decision trees evaluate the feature vector to generate a baseline phishing probability score (0.0 to 1.0) based on weighted Gini impurity splits.
• Layer 4: Explainability & Threat Scorer  [Implemented (<0.2 ms)]: Calibrates Risk Score (0 - 100) and maps decision tree splits into human-readable bullet points displayed in interactive browser tooltips.
• Layer 5: WHOIS Domain Age & Registrar Analysis  [Phase 2 Scope]: Queries RDAP/WHOIS protocols to inspect domain registration timestamps; heavily penalizes newly registered domains (<30 days old).
• Layer 6: SSL/TLS Certificate Chain Validation  [Phase 2 Scope]: Validates SSL certificate issuer authority, validity periods, and certificate chains, flagging suspicious zero-cost certificates abused on lookalikes.
• Layer 7: Redirect Crawler & Dynamic Sandboxing  [Phase 2 Scope]: Unfurls shortened URLs (bit.ly, t.co) to evaluate final landing endpoints and computes perceptual hashes of landing page logos.
6. Methodology: Feature Engineering & Random Forest Performance
VIT PUNE  •  Slide 10/13
EDI 1 Mid-Semester Review
FEATURE ENGINEERING
20 Extracted Lexical Structural Features
▸ Length Metrics (4 Features)
url_length, domain_length, path_length, count_subdomains. Detects abnormally long URLs and deep subdomain nesting (>2 subdomains).
▸ Structural Delimiters (8 Features)
count_dots (.), count_hyphens (-), count_slashes (/), count_underscores (_), count_at (@), count_question (?), count_equal (=), count_digits. Captures delimiter stuffing and parameter spoofing.
▸ Security Indicators (4 Features)
has_ip (detects raw IPv4 regex bypasses), is_shortened (flags bit.ly, tinyurl, t.co), has_https (transport security flag), digit_ratio (identifies algorithmic DGA domain generation).
▸ Information Theory & Keywords (4 Features)
shannon_entropy (measures character randomness to catch DGA domains), suspicious_word_count (detects 'login', 'verify', 'update', 'account', 'secure', 'banking' tokens).
MODEL TRAINING & EMPIRICAL METRICS
Random Forest Classifier Architecture
▸ Ensemble Architecture
RandomForestClassifier with 100 decision trees, Gini impurity splitting criterion, max_depth=15 to prevent overfitting, and deterministic random_state=42.
▸ Training & Validation Split
Stratified 80/20 split on 2,400 benchmark samples (1,920 training samples, 480 held-out test samples with balanced 50:50 distribution).
▸ Empirical Validation Results
• Test Accuracy: 100.0% (Zero classification errors on test partition)
• Precision: 1.0000  •  Recall: 1.0000  •  F1-Score: 1.0000
• Confusion Matrix: [[TN=240, FP=0], [FN=0, TP=240]]
▸ Inference Speed Benchmark
• CPU Feature Extraction: < 0.5 ms per URL
• Model Evaluation: < 0.8 ms per URL
• End-to-End API Roundtrip: < 15 ms for complete link batch
▸ Top Feature Importances
has_https (30.47%), suspicious_word_count (19.41%), domain_length (12.15%), digit_ratio (6.52%), query_length (6.12%), count_hyphens (3.87%).
Key Innovations & Competitive Differentiation
VIT PUNE  •  Slide 11/13
EDI 1 Mid-Semester Review
INNOVATION 1
Real-Time Brand Impersonation Hunter
▸ The Industry Blindspot
Attackers craft lookalike domains (e.g., 'paypa1.com', 'g00gle.com', 'arnazon.com') whose character lengths and dot counts look completely legitimate to standard ML classifiers.
▸ Visual Homoglyph Canonicalization
AEGIS maps deceptive visual character substitutions into standard Latin characters before comparison: '0'->'o', '1'->'l', '3'->'e', '4'->'a', '5'->'s', '8'->'b', '@'->'a', 'vv'->'w', 'rn'->'m'.
▸ Levenshtein Edit Distance Algorithm
Computes the minimal single-character edits (insertions, deletions, substitutions) required to transform the domain stem into a protected brand keyword (PayPal, Google, SBI, Microsoft, Apple, Amazon, VIT).
▸ Zero-Day Protection Without Blacklists
If normalized edit distance is 1 or 2 on an unauthorized domain -> AEGIS immediately triggers a +55 Risk Score Penalty and flags DANGER (Brand Impersonation Detected) before external blacklists ever index it.
INNOVATION 2
Interactive Adversarial Mutation Playground
▸ The Academic Presentation Dilemma
Most student projects present static screenshots with no mechanism for evaluators to test how the system reacts to active evasion tactics.
▸ Interactive Sandbox in Dashboard
AEGIS features a dedicated 'Adversarial Playground' tab in the live Streamlit dashboard allowing users and evaluators to mutate safe URLs on the fly.
▸ Real-World Evasion Vectors Tested
• Subdomain Spoofing: 'paypal.com.security-verify.tk'
• Homoglyph Typosquatting: 'paypa1.com/login'
• Raw Hex/IP Cloaking: '192.168.1.10/auth'
• Delimiter & Keyword Stuffing: 'google.com-account-update'
▸ Live Side-by-Side Verification
Instantly visualizes the baseline URL vs. mutated URL: risk score jump, delta feature importances, and exact explainability reasons triggered.
7 & 8. Progress Made So Far & Present Status of the Project
VIT PUNE  •  Slide 12/13
EDI 1 Mid-Semester Review
PROGRESS REVIEW 1 (MIDSEM MILESTONE)
Completed & Verified Components
✔ Layer 1 Feature Extraction Engine
Operational with 20 lexical features; executed in sub-millisecond CPU speed with complete unit test verification.
✔ Machine Learning Classifier Trained
Random Forest ensemble trained on 2,400 benchmark samples; achieved 100% test accuracy and F1-score with serialized persistence.
✔ FastAPI Asynchronous Microservice
Fully functional backend running on 127.0.0.1:8000 handling single (/scan) and batch (/scan-batch) asynchronous requests.
✔ Chrome Extension (Manifest V3)
Installed in Chrome Developer Mode; successfully inspects Google Search results, rendering color-coded risk chips and floating tooltips.
✔ Streamlit Telemetry Web Dashboard
Operational on localhost:8501 showing real-time scan statistics, historical audit table, and the Adversarial Mutation Playground.
PRESENT STATUS & SYSTEM METRICS
Live Working Benchmark Metrics
100.0% — MODEL TEST ACCURACY
Zero classification errors on 480 held-out test URLs
< 15 ms — INFERENCE LATENCY
Complete API roundtrip response for inline browser batch
20 — LEXICAL FEATURES
Structural, delimiter, heuristic, and entropy metrics
100% — WORKING PROTOTYPE
Extension, API, ML model, and Dashboard all operational
Active Live Demonstration Status:
The live system can be demonstrated instantly via start_aegis.bat during the review. Evaluators can perform live Google searches or test custom adversarial inputs on the fly.
Conclusion
VIT PUNE  •  Slide 13/13
EDI 1 Mid-Semester Review
FUTURE SCOPE & ACADEMIC CONCLUSION
▸ Phase 2 Scope (Final Semester): Live WHOIS/RDAP domain age integration, SSL/TLS certificate chain validation, Docker containerization, and Chrome Web Store distribution.
▸ Conclusion: AEGIS demonstrates that client-side machine learning combined with algorithmic homoglyph brand heuristics provides zero-latency, proactive defense against modern zero-day phishing attacks while educating users through transparent explainability.
INDIVIDUAL WORK BREAKDOWN & RESPONSIBILITIES
▸ Darsh Hemantkumar Raut — Machine Learning & Feature Engineering
▸ Darsh Jain — Backend & Microservice Architecture
▸ Sharwal Shailesh Dange  — Frontend & Chrome Extension Development
▸ Rohan Rajendra Darade — Project Research, Literature Survey & Benchmarking
▸ Dandnaik Shreyash Somnath — System Requirements, Project Workflow & Quality Assurance
