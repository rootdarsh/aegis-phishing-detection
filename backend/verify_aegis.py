"""Fast automated regression & integration smoke suite for AEGIS v2.1."""

import os
import sys

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BACKEND_DIR)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

import main  # noqa: E402
from multimodal_scanner import analyze_message_bait, scan_qr_image_bytes  # noqa: E402

URL_CASES = [
    ("https://vit-tt.pages.dev/", False, "Safe"),
    ("https://my-portfolio.pages.dev/", False, "Safe"),
    ("https://vit-timetable.vercel.app/", False, "Safe"),
    ("https://cdnbbsr.s3waas.gov.in/s35679fb79d04e9ed91e292858c54df4e8/uploads/2026/02/20260227943837217.pdf", False, "Safe"),
    ("https://fe2026.mahacet.org/StaticPages/frmInstituteWiseAllotmentList?did=2021", False, "Safe"),
    ("https://investor.pypl.com/news-and-events/news-details/2026/PayPal-and-Venmo-Commit-More-Than-3-5-Million-in-Giving-Tuesday-Donation-Matches/default.aspx", False, "Safe"),
    ("https://eatclub.com.au/blog/paypal", False, "Safe"),
    ("https://newsroom.paypal-corp.com/news", False, "Safe"),
    ("https://newsroom.paypal-corp.com/news", True, "Safe"),
    ("https://online.upsmfac.org/online/result.aspx", True, "Safe"),
    ("https://www.google.com.br/search?q=suporte+itau", False, "Safe"),
    ("https://www.flipkart.com/account/login", False, "Safe"),
    ("https://zoom.us/signin", False, "Safe"),
    ("https://app.notion.so/login?redirect=https://app.notion.so/home", False, "Safe"),
    ("https://paypa1.com/login", False, "Dangerous"),
    ("https://paypall.com/", False, "Dangerous"),
    ("https://micros0ft-verify.com/", False, "Dangerous"),
    ("https://taliraphaely.com/lds/Linkedin/Linkedin/", False, "Dangerous"),
    ("https://evil-site.xyz/paypal/login.php", False, "Dangerous"),
    ("https://sites.google.com/view/paypal-verify-account-2026", False, "Dangerous"),
    ("https://vk.com/away.php?to=http://evil-login.xyz/paypal", False, "Dangerous"),
    ("https://verify-paypal.sytes.net/", False, "Dangerous"),
    ("https://wpk12-np8-n2i9-fvngg-06122026-aa.pages.dev/", False, "Dangerous"),
]


def run_suite() -> int:
    failures = 0
    for url, deep, expected in URL_CASES:
        res = main.analyze_url(url, deep=deep)
        ok = res["verdict"] == expected
        mark = "PASS" if ok else "FAIL"
        print(f"[{mark}] {res['risk_score']:>3} {res['verdict']:<10} (exp={expected:<9}, deep={str(deep):<5}) | {url}")
        if not ok:
            failures += 1

    qr_path = os.path.join(PROJECT_ROOT, "dashboard", "demo_quishing_qr.png")
    if os.path.exists(qr_path):
        with open(qr_path, "rb") as f:
            qr_res = scan_qr_image_bytes(f.read(), main.analyze_url)
        qr_ok = qr_res.get("qr_detected") and qr_res.get("overall_verdict") == "Dangerous"
        print(f"[{'PASS' if qr_ok else 'FAIL'}] QR Quishing Demo -> {qr_res.get('overall_verdict')} ({qr_res.get('highest_risk_score')})")
        if not qr_ok:
            failures += 1

    bait_res = analyze_message_bait(
        'URGENT: Your SBI KYC expires within 24 hours! <a href="https://sbi-kyc-update.xyz/login">https://www.sbi.co.in</a>',
        main.analyze_url,
        deep=False,
    )
    bait_ok = bait_res.get("verdict") == "Dangerous" and bool(bait_res.get("anchor_spoofing_detected"))
    print(f"[{'PASS' if bait_ok else 'FAIL'}] Bait Message Analyzer -> {bait_res.get('verdict')} ({bait_res.get('overall_risk_score')})")
    if not bait_ok:
        failures += 1

    print(f"\nSummary: {len(URL_CASES) + 2 - failures}/{len(URL_CASES) + 2} checks passed.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(run_suite())
