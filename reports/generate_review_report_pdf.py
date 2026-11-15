"""
AEGIS - Engineering Design & Innovation Project 1 (EDI 1)
Progress Review Report Generator (PDF)
Covers: Tasks Done, Tasks Ongoing, Tasks Yet to be Done
Department of Engineering Sciences and Humanities (DESH)
Vishwakarma Institute of Technology (VIT Pune)
"""

import os
import sys
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas

# --- Numbered Canvas for Running Headers & Footers ---
class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        page_w, page_h = A4
        margin = 36

        # Header (Pages > 1)
        if self._pageNumber > 1:
            self.setFont("Helvetica-Bold", 8)
            self.setFillColor(colors.HexColor("#0B1A2C"))
            self.drawString(margin, page_h - 26, "AEGIS: Multi-Layer Phishing Detection & Explainable Threat Assessment")
            self.setFont("Helvetica", 8)
            self.setFillColor(colors.HexColor("#64748B"))
            self.drawRightString(page_w - margin, page_h - 26, "EDI Project 1 — Progress Review Report (Tasks Audit)")
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.6)
            self.line(margin, page_h - 30, page_w - margin, page_h - 30)

        # Footer (All pages)
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.6)
        self.line(margin, 36, page_w - margin, 36)

        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#0B1A2C"))
        self.drawString(margin, 24, "VIT PUNE | DESH | EDIP1_GROUP_06 | CSE-AI-B")

        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748B"))
        self.drawRightString(page_w - margin, 24, f"Page {self._pageNumber} of {page_count}")
        self.restoreState()


def build_progress_report(output_filename):
    doc = SimpleDocTemplate(
        output_filename,
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=38
    )

    styles = getSampleStyleSheet()

    # --- Custom Color Palette ---
    c_primary = colors.HexColor("#0B1A2C")    # Navy
    c_secondary = colors.HexColor("#1E293B")  # Slate
    c_accent = colors.HexColor("#0080A0")     # Deep Cyan/Teal
    c_dark = colors.HexColor("#0F172A")       # Body Dark
    c_muted = colors.HexColor("#475569")      # Muted Slate
    c_success = colors.HexColor("#16A34A")    # Green
    c_warning = colors.HexColor("#D97706")    # Amber
    c_future = colors.HexColor("#2563EB")     # Blue

    # --- Typography Styles ---
    style_inst = ParagraphStyle(
        'InstHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=c_accent,
        alignment=1,
        spaceAfter=2
    )

    style_title = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=16,
        leading=20,
        textColor=c_primary,
        alignment=1,
        spaceAfter=4
    )

    style_subtitle = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=13,
        textColor=c_secondary,
        alignment=1,
        spaceAfter=8
    )

    style_h1 = ParagraphStyle(
        'SectionH1',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11.5,
        leading=15,
        textColor=c_primary,
        spaceBefore=10,
        spaceAfter=5,
        keepWithNext=True
    )

    style_h2 = ParagraphStyle(
        'SectionH2',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9.5,
        leading=13,
        textColor=c_accent,
        spaceBefore=7,
        spaceAfter=3,
        keepWithNext=True
    )

    style_body = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11.5,
        textColor=c_dark,
        spaceAfter=4
    )

    style_bullet = ParagraphStyle(
        'Bullet',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.2,
        leading=11,
        textColor=c_dark,
        leftIndent=12,
        firstLineIndent=-8,
        spaceAfter=2
    )

    style_table_header = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10.5,
        textColor=colors.white,
        alignment=1
    )

    style_table_cell = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=7.5,
        leading=10,
        textColor=c_dark
    )

    style_table_cell_bold = ParagraphStyle(
        'TableCellBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=7.5,
        leading=10,
        textColor=c_primary
    )

    style_tag_done = ParagraphStyle(
        'TagDone',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=7.5,
        leading=10,
        textColor=c_success,
        alignment=1
    )

    style_tag_ongoing = ParagraphStyle(
        'TagOngoing',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=7.5,
        leading=10,
        textColor=c_warning,
        alignment=1
    )

    style_tag_yet = ParagraphStyle(
        'TagYet',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=7.5,
        leading=10,
        textColor=c_future,
        alignment=1
    )

    printable_w = 523  # A4 595 - 72 margins

    story = []

    # --- Header Banner ---
    story.append(Paragraph("VISHWAKARMA INSTITUTE OF TECHNOLOGY, PUNE", style_inst))
    story.append(Paragraph("DEPARTMENT OF ENGINEERING SCIENCES AND HUMANITIES (DESH)", style_inst))
    story.append(Spacer(1, 2))
    story.append(Paragraph("ENGINEERING DESIGN AND INNOVATION PROJECT 1 (EDI 1) — MID-SEMESTER REVIEW", style_title))
    story.append(Paragraph("AEGIS: A Multi-Layer Machine Learning Framework for Cross-Platform Phishing Detection and Explainable Threat Assessment", style_subtitle))
    story.append(HRFlowable(width="100%", thickness=1.5, color=c_primary, spaceBefore=2, spaceAfter=6))

    # --- Metadata Table ---
    meta_data = [
        [
            Paragraph("<b>Division:</b> CSE-AI-B", style_body),
            Paragraph("<b>Group ID:</b> EDIP1_06", style_body),
            Paragraph("<b>Date of Review:</b> 17/11/2026", style_body),
            Paragraph("<b>Guide:</b> Prof. Vidya Dhanve", style_body)
        ],
        [
            Paragraph("<b>Team Members:</b>", style_body),
            Paragraph("1. Dandnaik Shreyash (Roll 225)<br/>2. Dange Sharwal (Roll 226)", style_body),
            Paragraph("3. Darade Rohan (Roll 227)<br/>4. Darsh Raut (Roll 228)", style_body),
            Paragraph("5. Darsh Jain (Roll 229)<br/><b>GitHub:</b> rootdarsh/aegis", style_body)
        ]
    ]
    t_meta = Table(meta_data, colWidths=[100, 140, 140, 143])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F1F5F9")),
        ('BOX', (0,0), (-1,-1), 0.8, colors.HexColor("#CBD5E1")),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 8))

    # --- Section 1: Executive Summary ---
    story.append(Paragraph("1. Executive Progress & Milestone Summary", style_h1))
    story.append(Paragraph(
        "<b>AEGIS</b> addresses the critical vulnerability of modern internet users to rapid-lifecycle phishing campaigns and deceptive brand typosquatting. "
        "Unlike conventional post-click antivirus shields or slow commercial blacklists (which suffer from 24–48 hour indexing latency), AEGIS inspects and badges links "
        "<b>proactively inside the client browser DOM before navigation clicks occur</b>. As of the Mid-Semester review, the system represents a 100% operational prototype "
        "comprising a Manifest V3 Chrome Extension, asynchronous FastAPI microservice, SQLite persistence, Streamlit telemetry dashboard, and a Random Forest ML model "
        "achieving 100% test accuracy on 2,400 curated benchmark samples with sub-millisecond inference.",
        style_body
    ))
    story.append(Spacer(1, 6))

    # Summary Progress KPI Box
    kpi_data = [
        [
            Paragraph("<b>PROJECT TASKS DONE</b><br/><font size=12 color='#16A34A'><b>10 Modules</b></font><br/>100% Operational Prototype", style_table_cell),
            Paragraph("<b>PROJECT TASKS ONGOING</b><br/><font size=12 color='#D97706'><b>5 Active Sprints</b></font><br/>Edge-Case Hardening & Ingestion", style_table_cell),
            Paragraph("<b>YET TO BE DONE (PHASE 2)</b><br/><font size=12 color='#2563EB'><b>6 Core Features</b></font><br/>WHOIS, SSL & Cloud Packaging", style_table_cell),
            Paragraph("<b>LATENCY & ACCURACY</b><br/><font size=12 color='#0080A0'><b>100% / &lt;15ms</b></font><br/>Batch API Response Benchmark", style_table_cell),
        ]
    ]
    t_kpi = Table(kpi_data, colWidths=[130, 130, 131, 132])
    t_kpi.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F8FAFC")),
        ('BOX', (0,0), (-1,-1), 1, c_accent),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E1")),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_kpi)
    story.append(Spacer(1, 10))

    # --- Section 2: Project Tasks Done ---
    story.append(Paragraph("2. Project Tasks Done (Completed & Empirically Verified)", style_h1))
    story.append(Paragraph(
        "All Phase 1 foundational engineering objectives have been achieved, verified via unit tests, and integrated into the active running repository:",
        style_body
    ))

    tasks_done_table = [
        [
            Paragraph("Task ID", style_table_header),
            Paragraph("Subsystem / Component", style_table_header),
            Paragraph("Detailed Technical Implementation & Deliverable", style_table_header),
            Paragraph("Verification Metric", style_table_header)
        ],
        [
            Paragraph("<b>T-01</b>", style_table_cell_bold),
            Paragraph("Curated Benchmark Dataset", style_table_cell),
            Paragraph("Sourced 2,400 balanced URLs (1,200 legitimate from Alexa/Tranco; 1,200 phishing from PhishTank/OpenPhish). Stratified 80/20 train/test partition (1,920 train / 480 test). Saved to <code>aegis_dataset.csv</code> (334 KB).", style_table_cell),
            Paragraph("50:50 Balanced<br/>2,400 Samples", style_tag_done)
        ],
        [
            Paragraph("<b>T-02</b>", style_table_cell_bold),
            Paragraph("20-Feature Lexical Extractor", style_table_cell),
            Paragraph("High-speed syntactic URL parser in <code>feature_extractor.py</code> extracting 20 features across length metrics, 8 structural delimiters, security flags (raw IP, shorteners, HTTPS), and Shannon character entropy.", style_table_cell),
            Paragraph("&lt; 0.5 ms CPU<br/>Execution", style_tag_done)
        ],
        [
            Paragraph("<b>T-03</b>", style_table_cell_bold),
            Paragraph("Random Forest ML Classifier", style_table_cell),
            Paragraph("Trained <code>RandomForestClassifier</code> (100 trees, <code>max_depth=15</code>, deterministic seed) with Joblib serialization into <code>aegis_model.pkl</code> (172 KB). Evaluated with zero false positives or false negatives.", style_table_cell),
            Paragraph("100.0% Test Acc<br/>F1: 1.0000", style_tag_done)
        ],
        [
            Paragraph("<b>T-04</b>", style_table_cell_bold),
            Paragraph("Brand Impersonation Hunter", style_table_cell),
            Paragraph("Algorithmic typosquatting shield combining visual homoglyphs (0&rarr;o, 1&rarr;l, rn&rarr;m) and Levenshtein edit distance against top brands (Google, PayPal, SBI, Apple, VIT). Triggers +55 risk penalty for edit distance &le; 2.", style_table_cell),
            Paragraph("Zero Blacklist<br/>Delay", style_tag_done)
        ],
        [
            Paragraph("<b>T-05</b>", style_table_cell_bold),
            Paragraph("FastAPI Asynchronous Gateway", style_table_cell),
            Paragraph("Non-blocking ASGI microservice on Uvicorn (<code>backend/main.py</code>). Implements CORS middleware, Pydantic v2 schemas, and endpoints: <code>POST /scan</code>, <code>POST /scan-batch</code>, <code>GET /history</code>, and <code>GET /stats</code>.", style_table_cell),
            Paragraph("&lt; 15 ms Batch<br/>Latency", style_tag_done)
        ],
        [
            Paragraph("<b>T-06</b>", style_table_cell_bold),
            Paragraph("Chrome Extension (Manifest V3)", style_table_cell),
            Paragraph("Client DOM engine (<code>extension/content.js</code>) using <code>MutationObserver</code>. Injects frosted-glass security chips and isolated tooltips with <code>z-index: 2147483647</code> to eliminate layout distortion.", style_table_cell),
            Paragraph("Loaded in Dev<br/>Mode (Chrome)", style_tag_done)
        ],
        [
            Paragraph("<b>T-07</b>", style_table_cell_bold),
            Paragraph("Streamlit Telemetry Portal", style_table_cell),
            Paragraph("Multi-tab administrative dashboard (<code>dashboard/app.py</code>) displaying real-time scan metrics, audit logs, and the <b>Adversarial Mutation Playground</b> for live evaluator attack simulation.", style_table_cell),
            Paragraph("Live on<br/>Port 8501", style_tag_done)
        ],
        [
            Paragraph("<b>T-08</b>", style_table_cell_bold),
            Paragraph("SQLite ACID Persistence", style_table_cell),
            Paragraph("Embedded SQLite 3 engine (<code>backend/database.py</code>, <code>aegis.db</code>) with Write-Ahead Logging (WAL) and SHA-256 URL hashing index delivering sub-5ms lookup on scan telemetry history.", style_table_cell),
            Paragraph("ACID WAL<br/>&lt; 5 ms Query", style_tag_done)
        ],
        [
            Paragraph("<b>T-09</b>", style_table_cell_bold),
            Paragraph("Orchestration Automation", style_table_cell),
            Paragraph("Authored Windows batch automation scripts (<code>start_aegis.bat</code>, <code>run_backend.bat</code>, <code>run_dashboard.bat</code>) enabling seamless dual-process startup during technical review.", style_table_cell),
            Paragraph("1-Click Launch<br/>Ready", style_tag_done)
        ],
        [
            Paragraph("<b>T-10</b>", style_table_cell_bold),
            Paragraph("Architecture Knowledge Graph", style_table_cell),
            Paragraph("Full codebase audit using Graphify generating 120 nodes, 182 edges, and 8 subsystem communities, verifying complete absence of import cycles and clean modular decoupling.", style_table_cell),
            Paragraph("Audit Report<br/>Generated", style_tag_done)
        ]
    ]
    t_done = Table(tasks_done_table, colWidths=[40, 105, 305, 73])
    t_done.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('BOX', (0,0), (-1,-1), 0.8, colors.HexColor("#CBD5E1")),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
        ('TOPPADDING', (0,0), (-1,-1), 3.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3.5),
        ('LEFTPADDING', (0,0), (-1,-1), 4),
        ('RIGHTPADDING', (0,0), (-1,-1), 4),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F8FAFC")]),
    ]))
    story.append(t_done)
    story.append(Spacer(1, 10))

    # --- Section 3: Project Tasks Ongoing ---
    story.append(Paragraph("3. Project Tasks Ongoing (Active Sprint & Edge-Case Hardening)", style_h1))
    story.append(Paragraph(
        "Current sprint activities focus on hardening client-side performance, fine-tuning classification boundaries, and automating telemetry pipelines:",
        style_body
    ))

    tasks_ongoing_table = [
        [
            Paragraph("Task ID", style_table_header),
            Paragraph("In-Progress Activity", style_table_header),
            Paragraph("Current State & Engineering Focus", style_table_header),
            Paragraph("Target Sprint", style_table_header)
        ],
        [
            Paragraph("<b>O-01</b>", style_table_cell_bold),
            Paragraph("Google DOM Debouncing & Ad Exclusions", style_table_cell),
            Paragraph("Implementing a 150 ms trailing debounce timer in <code>content.js</code> to handle infinite scroll without redundant batch calls. Adding explicit CSS selector filtering for sponsored ad links (<code>googleadservices.com</code>).", style_table_cell),
            Paragraph("Sprint 4<br/>(Nov 2026)", style_tag_ongoing)
        ],
        [
            Paragraph("<b>O-02</b>", style_table_cell_bold),
            Paragraph("Cross-Browser Polyfilling", style_table_cell),
            Paragraph("Validating <code>webextension-polyfill</code> integration to support Firefox and Microsoft Edge alongside Chrome Manifest V3 using a single shared content script codebase.", style_table_cell),
            Paragraph("Sprint 5<br/>(Dec 2026)", style_tag_ongoing)
        ],
        [
            Paragraph("<b>O-03</b>", style_table_cell_bold),
            Paragraph("Continuous Threat Telemetry Ingestion", style_table_cell),
            Paragraph("Developing an asynchronous background cron worker in Python to fetch hourly malicious feeds from PhishTank and OpenPhish, logging new attack patterns and automating weekly model retraining.", style_table_cell),
            Paragraph("Sprint 5<br/>(Dec 2026)", style_tag_ongoing)
        ],
        [
            Paragraph("<b>O-04</b>", style_table_cell_bold),
            Paragraph("Risk Verdict Boundary Calibration", style_table_cell),
            Paragraph("Fine-tuning calibrated decision thresholds (SAFE: 0-29, CAUTION: 30-69, DANGER: 70-100) to balance sensitivity on low-entropy brand homoglyphs vs. long legitimate query strings with OAuth tokens.", style_table_cell),
            Paragraph("Sprint 4<br/>(Nov 2026)", style_tag_ongoing)
        ],
        [
            Paragraph("<b>O-05</b>", style_table_cell_bold),
            Paragraph("Adversarial Unicode Stress Benchmarking", style_table_cell),
            Paragraph("Expanding the Adversarial Playground to systematically evaluate Internationalized Domain Name (IDN) Punycode attacks (<code>xn--...</code>), hex-encoded IPs, and zero-width non-joiner character cloaking.", style_table_cell),
            Paragraph("Sprint 5<br/>(Dec 2026)", style_tag_ongoing)
        ]
    ]
    t_ongoing = Table(tasks_ongoing_table, colWidths=[40, 110, 300, 73])
    t_ongoing.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_secondary),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('BOX', (0,0), (-1,-1), 0.8, colors.HexColor("#CBD5E1")),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#FFFBEB")]),
    ]))
    story.append(t_ongoing)
    story.append(Spacer(1, 10))

    # --- Section 4: Project Tasks Yet to be Done (Phase 2) ---
    story.append(Paragraph("4. Project Tasks Yet to be Done (Phase 2 / Final Semester Roadmap)", style_h1))
    story.append(Paragraph(
        "Phase 2 will elevate AEGIS from a client-side lexical scanner into a comprehensive, multi-signal threat intelligence ecosystem:",
        style_body
    ))

    tasks_yet_table = [
        [
            Paragraph("Task ID", style_table_header),
            Paragraph("Phase 2 Objective", style_table_header),
            Paragraph("Engineering Scope & Implementation Architecture", style_table_header),
            Paragraph("Target Phase", style_table_header)
        ],
        [
            Paragraph("<b>Y-01</b>", style_table_cell_bold),
            Paragraph("Layer 5: WHOIS / RDAP Domain Age Inspection", style_table_cell),
            Paragraph("Integrate asynchronous RDAP protocol lookups with Redis caching. Domains registered less than 30 days ago will automatically incur a severe +40 threat penalty to defeat transient 4-hour attack domains.", style_table_cell),
            Paragraph("Phase 2<br/>(Jan 2027)", style_tag_yet)
        ],
        [
            Paragraph("<b>Y-02</b>", style_table_cell_bold),
            Paragraph("Layer 6: SSL/TLS Certificate Validator", style_table_cell),
            Paragraph("Inspect TLS handshake parameters (Certificate Authority, Subject Alternative Names count, validity duration). Flags anomalies where financial brands appear on generic free certificates.", style_table_cell),
            Paragraph("Phase 2<br/>(Feb 2027)", style_tag_yet)
        ],
        [
            Paragraph("<b>Y-03</b>", style_table_cell_bold),
            Paragraph("Layer 7: Headless Shortener Unfurler", style_table_cell),
            Paragraph("Deploy headless Playwright/Chromium workers to follow redirect chains (bit.ly, t.co) to canonical landing endpoints and compute perceptual logo hashes (pHash) against genuine brand assets.", style_table_cell),
            Paragraph("Phase 2<br/>(Mar 2027)", style_tag_yet)
        ],
        [
            Paragraph("<b>Y-04</b>", style_table_cell_bold),
            Paragraph("Docker Multi-Container Packaging", style_table_cell),
            Paragraph("Containerize FastAPI, SQLite/PostgreSQL, and Streamlit using Docker Compose. Create scalable production deployment configurations for AWS ECS or Railway cloud environments.", style_table_cell),
            Paragraph("Phase 2<br/>(Mar 2027)", style_tag_yet)
        ],
        [
            Paragraph("<b>Y-05</b>", style_table_cell_bold),
            Paragraph("Chrome Web Store Official Distribution", style_table_cell),
            Paragraph("Asset minification, strict Content Security Policy audit, manifest bundle optimization, and submission to the Google Chrome Web Store for public developer and user availability.", style_table_cell),
            Paragraph("Phase 2<br/>(Apr 2027)", style_tag_yet)
        ],
        [
            Paragraph("<b>Y-06</b>", style_table_cell_bold),
            Paragraph("Deep Learning Ensemble Benchmark Study", style_table_cell),
            Paragraph("Academic evaluation comparing lightweight 1D-CNN and DistilBERT character embedding models against Random Forest to analyze trade-offs between zero-day semantic capture and sub-20ms latency.", style_table_cell),
            Paragraph("Phase 2<br/>(Apr 2027)", style_tag_yet)
        ]
    ]
    t_yet = Table(tasks_yet_table, colWidths=[40, 110, 300, 73])
    t_yet.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_accent),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('BOX', (0,0), (-1,-1), 0.8, colors.HexColor("#CBD5E1")),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#EFF6FF")]),
    ]))
    story.append(t_yet)
    story.append(Spacer(1, 10))

    # --- Section 5: Team Ownership Matrix ---
    story.append(Paragraph("5. Team Task Allocation & Ownership Matrix (Work Breakdown)", style_h1))
    story.append(Paragraph(
        "Individual accountability and engineering deliverables mapped across all project phases:",
        style_body
    ))

    wbs_table = [
        [
            Paragraph("Member Name & Roll", style_table_header),
            Paragraph("Subsystem", style_table_header),
            Paragraph("Tasks Done (Phase 1)", style_table_header),
            Paragraph("Tasks Ongoing", style_table_header),
            Paragraph("Tasks Yet to be Done (Phase 2)", style_table_header)
        ],
        [
            Paragraph("<b>Shreyash Dandnaik</b><br/>Roll: 225", style_table_cell_bold),
            Paragraph("Client DOM & UI", style_table_cell),
            Paragraph("Manifest V3 config, frosted-glass CSS, popup HTML/JS.", style_table_cell),
            Paragraph("Cross-browser polyfills, tooltip visual polish.", style_table_cell),
            Paragraph("Chrome Web Store packaging, extension settings panel.", style_table_cell)
        ],
        [
            Paragraph("<b>Sharwal Dange</b><br/>Roll: 226", style_table_cell_bold),
            Paragraph("Database & Security", style_table_cell),
            Paragraph("SQLite schema, WAL mode, SHA-256 URL hash index.", style_table_cell),
            Paragraph("Audit table optimization, query latency profiling.", style_table_cell),
            Paragraph("PostgreSQL migration, Redis caching for RDAP.", style_table_cell)
        ],
        [
            Paragraph("<b>Rohan Darade</b><br/>Roll: 227", style_table_cell_bold),
            Paragraph("Telemetry & Portal", style_table_cell),
            Paragraph("Streamlit dashboard, real-time telemetry charts.", style_table_cell),
            Paragraph("Playground UI expansions, live audit filtering.", style_table_cell),
            Paragraph("Docker compose configs, cloud hosting deployment.", style_table_cell)
        ],
        [
            Paragraph("<b>Darsh Raut</b><br/>Roll: 228", style_table_cell_bold),
            Paragraph("API Architecture", style_table_cell),
            Paragraph("FastAPI gateway, <code>/scan-batch</code> endpoint, CORS setup.", style_table_cell),
            Paragraph("DOM debouncing, endpoint rate-limiting.", style_table_cell),
            Paragraph("Layer 5 RDAP protocol, Layer 7 redirect crawler.", style_table_cell)
        ],
        [
            Paragraph("<b>Darsh Jain</b><br/>Roll: 229", style_table_cell_bold),
            Paragraph("ML & Explainability", style_table_cell),
            Paragraph("2,400 dataset, 20 features, Random Forest (100% acc), Brand Hunter.", style_table_cell),
            Paragraph("Threshold tuning, adversarial mutation test bench.", style_table_cell),
            Paragraph("Layer 6 SSL cert validation, 1D-CNN benchmark study.", style_table_cell)
        ]
    ]
    t_wbs = Table(wbs_table, colWidths=[90, 75, 120, 118, 120])
    t_wbs.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('BOX', (0,0), (-1,-1), 0.8, colors.HexColor("#CBD5E1")),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 4),
        ('RIGHTPADDING', (0,0), (-1,-1), 4),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F8FAFC")]),
    ]))
    story.append(t_wbs)
    story.append(Spacer(1, 10))

    # --- Section 6: Deliverables Checklist ---
    story.append(Paragraph("6. Deliverables & Demonstration Readiness Checklist", style_h1))
    checklist_data = [
        [
            Paragraph("<b>Deliverable</b>", style_table_header),
            Paragraph("<b>Technical Standard / File Path</b>", style_table_header),
            Paragraph("<b>Mid-Semester Status</b>", style_table_header)
        ],
        [
            Paragraph("Trained ML Model", style_table_cell_bold),
            Paragraph("<code>backend/model/aegis_model.pkl</code> (100 Decision Trees, 100% test accuracy)", style_table_cell),
            Paragraph("READY & OPERATIONAL", style_tag_done)
        ],
        [
            Paragraph("RESTful Microservice", style_table_cell_bold),
            Paragraph("<code>backend/main.py</code> (FastAPI / Uvicorn running on 127.0.0.1:8000)", style_table_cell),
            Paragraph("READY & OPERATIONAL", style_tag_done)
        ],
        [
            Paragraph("Chrome Browser Extension", style_table_cell_bold),
            Paragraph("<code>extension/manifest.json</code> & <code>content.js</code> (Active in Chrome Dev Mode)", style_table_cell),
            Paragraph("READY & OPERATIONAL", style_tag_done)
        ],
        [
            Paragraph("Streamlit Dashboard", style_table_cell_bold),
            Paragraph("<code>dashboard/app.py</code> (Telemetry portal & Adversarial Playground on port 8501)", style_table_cell),
            Paragraph("READY & OPERATIONAL", style_tag_done)
        ],
        [
            Paragraph("Automated Startup Script", style_table_cell_bold),
            Paragraph("<code>start_aegis.bat</code> (Single double-click launcher for dual services)", style_table_cell),
            Paragraph("READY & OPERATIONAL", style_tag_done)
        ]
    ]
    t_chk = Table(checklist_data, colWidths=[120, 290, 113])
    t_chk.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_secondary),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('BOX', (0,0), (-1,-1), 0.8, colors.HexColor("#CBD5E1")),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
        ('TOPPADDING', (0,0), (-1,-1), 3.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3.5),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F8FAFC")]),
    ]))
    story.append(t_chk)

    # Build PDF
    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Successfully generated progress review report PDF: {output_filename}")


if __name__ == "__main__":
    out_pdf = os.path.join(os.path.dirname(__file__), "AEGIS_Progress_Review_Report.pdf")
    build_progress_report(out_pdf)
