import argparse
import gzip
import io
import json
import os
import random
import sys
import time
import zipfile

import joblib
import numpy as np
import pandas as pd
import requests
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(CURRENT_DIR)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from feature_extractor import FEATURE_NAMES, extract_features_from_url, reload_tranco_ranks  # noqa: E402
from ml_model import HybridPhishingEnsemble, MultiViewUrlClassifier  # noqa: E402

RAW_URLS_PATH = os.path.join(CURRENT_DIR, "raw_urls.csv")
TRANCO_CACHE_PATH = os.path.join(CURRENT_DIR, "tranco_top1m.txt.gz")


def fetch_real_dataset() -> pd.DataFrame:
    """Fetch balanced ~25k real-world URLs from HuggingFace, OpenPhish, PhiUSIIL, Tranco, and faizann24."""
    random.seed(42)
    print("[1/6] Downloading real-world URL datasets...")

    r_tr = requests.get(
        "https://huggingface.co/api/datasets/pirocheto/phishing-url/parquet/default/train/0.parquet",
        timeout=30,
    )
    r_te = requests.get(
        "https://huggingface.co/api/datasets/pirocheto/phishing-url/parquet/default/test/0.parquet",
        timeout=30,
    )
    df_hf = pd.concat([
        pd.read_parquet(io.BytesIO(r_tr.content))[["url", "status"]],
        pd.read_parquet(io.BytesIO(r_te.content))[["url", "status"]],
    ], ignore_index=True)
    df_hf["label"] = (df_hf["status"] == "phishing").astype(int)
    df_hf["source"] = "huggingface_pirocheto"
    df_hf = df_hf[["url", "label", "source"]]

    r_op = requests.get("https://openphish.com/feed.txt", timeout=15)
    op_urls = [u.strip() for u in r_op.text.splitlines() if u.strip().startswith("http")]
    df_op = pd.DataFrame({"url": op_urls, "label": 1, "source": "openphish_live"})

    r_phi = requests.get(
        "https://raw.githubusercontent.com/elaaatif/DATA-MINING-PhiUSIIL-Phishing-URL/main/PhiUSIIL_Phishing_URL_Dataset.csv",
        timeout=45,
    )
    phi_df = pd.read_csv(io.BytesIO(r_phi.content), usecols=["URL", "label"])
    phi_phish = phi_df[phi_df["label"] == 0].copy()
    cloud_mask = phi_phish["URL"].str.contains(
        r"pages\.dev|github\.io|vercel\.app|netlify\.app|workers\.dev|firebaseapp\.com|blogspot\.com",
        case=False,
        na=False,
    )
    phi_sel = pd.concat([
        phi_phish[cloud_mask].sample(n=min(250, cloud_mask.sum()), random_state=42),
        phi_phish[~cloud_mask].sample(n=1950, random_state=42),
    ], ignore_index=True)
    df_phi = pd.DataFrame({"url": phi_sel["URL"].tolist(), "label": 1, "source": "phiusiil_phishing"})

    # Collect genuine public cloud-hosted sites (GitHub Pages, Cloudflare Pages, Vercel, Netlify, etc.)
    legit_cloud_urls = set()
    gh_queries = [
        ("topic:github-pages stars:>3", "github.io", 1, True),
        ("pages.dev stars:>1", "pages.dev", 1, False),
        ("pages.dev stars:>1", "pages.dev", 2, False),
        ("pages.dev stars:>1", "pages.dev", 3, False),
        ("vercel.app stars:>5", "vercel.app", 1, False),
        ("netlify.app stars:>5", "netlify.app", 1, False),
        ("appspot.com stars:>5", "appspot.com", 1, False),
        ("workers.dev stars:>2", "workers.dev", 1, False),
        ("streamlit.app stars:>2", "streamlit.app", 1, False),
    ]
    for query, suf, page, allow_gh_pages in gh_queries:
        try:
            gr = requests.get(
                "https://api.github.com/search/repositories",
                params={"q": query, "per_page": 100, "page": page},
                timeout=10,
                headers={"Accept": "application/vnd.github+json"},
            )
            if gr.status_code == 200:
                for it in gr.json().get("items", []):
                    hp = (it.get("homepage") or "").strip()
                    if suf in hp.lower():
                        if not hp.lower().startswith(("http://", "https://")):
                            hp = "https://" + hp
                        legit_cloud_urls.add(hp)
                    elif allow_gh_pages and it.get("has_pages"):
                        owner = (it.get("owner") or {}).get("login", "").lower()
                        name = it.get("name", "")
                        if owner and name:
                            legit_cloud_urls.add(f"https://{owner}.github.io/{name}/")
        except Exception:
            pass
    df_cloud_legit = pd.DataFrame({"url": sorted(legit_cloud_urls), "label": 0, "source": "github_cloud_legit"})
    print(f"       Collected {len(df_cloud_legit)} genuine cloud-hosted legitimate URLs.")

    r_tranco = requests.get("https://tranco-list.eu/top-1m.csv.zip", timeout=30)
    z = zipfile.ZipFile(io.BytesIO(r_tranco.content))
    tdf = pd.read_csv(z.open(z.namelist()[0]), header=None, names=["rank", "domain"])
    with gzip.open(TRANCO_CACHE_PATH, "wt", encoding="utf-8", compresslevel=9) as gz_out:
        gz_out.write("\n".join(tdf["domain"].astype(str).tolist()))
    reload_tranco_ranks()
    edu_dev = (
        tdf[tdf["domain"].str.endswith((".edu", ".dev", ".org", ".io", ".co.uk", ".in"))]
        .head(10000)["domain"]
        .sample(n=1200, random_state=42)
        .tolist()
    )
    top_doms = tdf.head(15000)["domain"].sample(n=1600, random_state=42).tolist()
    benign_paths = [
        "", "/", "/about", "/docs", "/docs/getting-started", "/search?q=overview",
        "/pricing", "/blog", "/contact", "/products",
        "/Portal/ViewDetails?id=2025", "/StaticPages/InstituteList?did=104",
        "/records/annual-report-2026?page=2", "/admissions/schedule?year=2026",
        "/blog/paypal-checkout-guide", "/news/apple-silicon-update",
        "/docs/github-integration", "/help/google-calendar-sync",
        "/about/microsoft-teams-overview", "/blog/netflix-streaming-tips",
        "/partners/amazon-pay-support", "/integrations/linkedin-company-page",
    ]
    year_subs = ["www.", "portal2026.", "admissions2026.", "conf2025.", "docs.", "events2026."]
    editorial_brand_paths = [
        "/blog/paypal", "/faq/paypal-payments", "/news/apple-pay-update",
        "/docs/github-integration", "/help/google-calendar-sync",
        "/about/microsoft-teams-overview", "/blog/netflix-streaming-tips",
        "/partners/amazon-pay-support", "/integrations/linkedin-company-page",
        "/wiki/PayPal", "/guide/stripe-vs-paypal", "/payments/sbi-netbanking-info",
    ]
    tranco_urls = []
    for d in edu_dev + top_doms:
        if d.endswith((".edu", ".org", ".gov", ".in", ".io")) and random.random() < 0.14:
            sub = random.choice(year_subs)
        elif random.random() < 0.35:
            sub = "www."
        else:
            sub = ""
        path_choice = random.choice(editorial_brand_paths) if random.random() < 0.08 else random.choice(benign_paths)
        tranco_urls.append(f"https://{sub}{d}{path_choice}")
    df_tranco = pd.DataFrame({"url": tranco_urls, "label": 0, "source": "tranco_top1m_modern"})

    r_fz = requests.get(
        "https://raw.githubusercontent.com/faizann24/Using-machine-learning-to-detect-malicious-URLs/master/data/data.csv",
        timeout=30,
    )
    fz_df = pd.read_csv(io.BytesIO(r_fz.content)).dropna()
    fz_good = fz_df[fz_df["label"] == "good"].sample(n=4000, random_state=42)["url"].tolist()
    fz_bad = fz_df[fz_df["label"] == "bad"].sample(n=4000, random_state=42)["url"].tolist()

    def _norm(u: str) -> str:
        s = str(u).strip()
        return s if s.startswith(("http://", "https://")) else (("https://" if random.random() < 0.5 else "http://") + s)

    df_fz = pd.concat([
        pd.DataFrame({"url": [_norm(u) for u in fz_good], "label": 0, "source": "faizann24_real"}),
        pd.DataFrame({"url": [_norm(u) for u in fz_bad], "label": 1, "source": "faizann24_real"}),
    ], ignore_index=True)

    # Balance shared-cloud legit URLs (mostly HTTPS) so modern cloud platforms don't carry an OpenPhish HTTPS prior
    fz_cloud_good = fz_df[(fz_df["label"] == "good") & (fz_df["url"].str.contains(r"blogspot\.com|wordpress\.com|github\.io|appspot\.com|weebly\.com|wixsite\.com|sites\.google\.com|herokuapp\.com", case=False, na=False))].sample(n=2350, random_state=42)["url"].tolist()
    df_fz_cloud = pd.DataFrame({
        "url": [(s if s.startswith(("http://", "https://")) else ("https://" if random.random() < 0.75 else "http://") + s) for s in (str(u).strip() for u in fz_cloud_good)],
        "label": 0,
        "source": "faizann24_cloud_legit",
    })

    # Add 500 legitimate .org query-parameterized portal URLs from faizann24 to cure query/CamelCase FP bias
    fz_org_query = fz_df[(fz_df["label"] == "good") & (fz_df["url"].str.contains(r"\.org/.*\?[a-z]+=\d+", case=False, na=False))].sample(n=500, random_state=42)["url"].tolist()
    df_fz_org = pd.DataFrame({"url": [_norm(u) for u in fz_org_query], "label": 0, "source": "faizann24_org_query"})

    # Add ~250 genuine non-credential articles mentioning target brands in paths (keeps brand_in_path ~50/50 balanced)
    fz_brand_candidates = fz_df[
        (fz_df["label"] == "good")
        & (fz_df["url"].str.contains(r"/.*[^a-z0-9](?:paypal|apple|microsoft|google|amazon|netflix|linkedin|facebook|instagram|github)(?:[^a-z0-9]|$)", case=False, na=False))
    ]
    fz_brand_path = fz_brand_candidates.sample(n=min(250, len(fz_brand_candidates)), random_state=42)["url"].tolist()
    df_fz_brand = pd.DataFrame({"url": [_norm(u) for u in fz_brand_path], "label": 0, "source": "faizann24_brand_path"})

    combined = pd.concat([df_hf, df_op, df_phi, df_cloud_legit, df_fz_cloud, df_fz_org, df_fz_brand, df_tranco, df_fz], ignore_index=True)
    combined["url"] = combined["url"].astype(str).str.strip()
    combined = combined.drop_duplicates(subset=["url"]).reset_index(drop=True)
    combined.to_csv(RAW_URLS_PATH, index=False)
    return combined


def load_or_fetch_dataset(refresh: bool = False) -> pd.DataFrame:
    if not refresh and os.path.exists(RAW_URLS_PATH):
        print(f"[1/6] Loading curated real-world URL dataset from {RAW_URLS_PATH}...")
        return pd.read_csv(RAW_URLS_PATH)
    return fetch_real_dataset()


def evaluate_predictions(
    name: str,
    y_true: np.ndarray,
    y_prob: np.ndarray,
    inf_ms: float,
    train_sec: float,
    threshold: float = 0.5,
    cv_mean: float | None = None,
    cv_std: float | None = None,
) -> dict:
    y_pred = (y_prob >= threshold).astype(int)
    return {
        "model_name": name,
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred)), 4),
        "recall": round(float(recall_score(y_true, y_pred)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "cv_roc_auc_mean": round(float(cv_mean), 4) if cv_mean is not None else None,
        "cv_roc_auc_std": round(float(cv_std), 4) if cv_std is not None else None,
        "inference_ms_per_url": round(float(inf_ms), 4),
        "train_seconds": round(float(train_sec), 3),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
    }


def train_and_evaluate(refresh: bool = False):
    raw_df = load_or_fetch_dataset(refresh=refresh)
    raw_df["url"] = raw_df["url"].astype(str).str.strip()
    raw_df = raw_df.drop_duplicates(subset=["url"]).reset_index(drop=True)

    urls = raw_df["url"].tolist()
    labels = raw_df["label"].astype(int).tolist()
    sources = raw_df["source"].value_counts().to_dict() if "source" in raw_df.columns else {}

    print(f"[2/6] Extracting {len(FEATURE_NAMES)} lexical & positional features for {len(urls)} real URLs...")
    t_ext_start = time.perf_counter()
    feature_rows = [[f[name] for name in FEATURE_NAMES] for f in (extract_features_from_url(u) for u in urls)]
    extract_ms_per_url = ((time.perf_counter() - t_ext_start) * 1000.0) / max(len(urls), 1)

    X = np.array(feature_rows, dtype=np.float64)
    y = np.array(labels, dtype=np.int64)
    url_arr = np.array(urls, dtype=object)

    df = pd.DataFrame(X, columns=FEATURE_NAMES)
    df["url"] = urls
    df["label"] = y
    if "source" in raw_df.columns:
        df["source"] = raw_df["source"].tolist()
    dataset_path = os.path.join(CURRENT_DIR, "aegis_dataset.csv")
    df.to_csv(dataset_path, index=False)
    print(f"       Saved feature matrix {df.shape} ({extract_ms_per_url:.3f} ms/URL)")

    idx_all = np.arange(len(df))
    idx_train, idx_test = train_test_split(idx_all, test_size=0.20, random_state=42, stratify=y)
    X_train, X_test = X[idx_train], X[idx_test]
    y_train, y_test = y[idx_train], y[idx_test]
    urls_train, urls_test = url_arr[idx_train].tolist(), url_arr[idx_test].tolist()

    legit_mask = y_train == 0
    legit_medians = {
        name: round(float(np.median(X_train[legit_mask, idx])), 4)
        for idx, name in enumerate(FEATURE_NAMES)
    }

    print(f"[3/6] Generating 5-Fold Out-of-Fold base predictions on {len(X_train)} training samples...")
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    comparison_results = []

    hgb_def = lambda: HistGradientBoostingClassifier(
        max_iter=350, max_depth=12, learning_rate=0.06, l2_regularization=1.0, random_state=42
    )
    rf_def = lambda: RandomForestClassifier(
        n_estimators=220, max_depth=24, min_samples_split=4, min_samples_leaf=2, random_state=42, n_jobs=1
    )
    mlp_def = lambda: Pipeline([
        ("scaler", StandardScaler()),
        ("mlp", MLPClassifier(hidden_layer_sizes=(128, 64), max_iter=80, early_stopping=True, random_state=42)),
    ])
    lr_lex_def = lambda: Pipeline([
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(max_iter=1000, C=1.0, random_state=42)),
    ])

    feat_label = f"{len(FEATURE_NAMES)} Lexical"
    # Baseline Logistic Regression for comparison table
    t_lr = time.perf_counter()
    oof_lr = cross_val_predict(lr_lex_def(), X_train, y_train, cv=cv, method="predict_proba", n_jobs=1)[:, 1]
    lr_model = lr_lex_def().fit(X_train, y_train)
    lr_train_s = time.perf_counter() - t_lr
    t_inf = time.perf_counter()
    p_lr_test = lr_model.predict_proba(X_test)[:, 1]
    lr_inf_ms = ((time.perf_counter() - t_inf) * 1000.0) / len(X_test)
    comparison_results.append(
        evaluate_predictions(f"Logistic Regression ({feat_label})", y_test, p_lr_test, lr_inf_ms, lr_train_s, 0.5, roc_auc_score(y_train, oof_lr), 0.0)
    )

    # Stacking Base Model 1: HistGradientBoosting
    t_h = time.perf_counter()
    oof_hgb = cross_val_predict(hgb_def(), X_train, y_train, cv=cv, method="predict_proba", n_jobs=1)[:, 1]
    hgb_model = hgb_def().fit(X_train, y_train)
    h_train_s = time.perf_counter() - t_h
    t_inf = time.perf_counter()
    p_hgb_test = hgb_model.predict_proba(X_test)[:, 1]
    h_inf_ms = ((time.perf_counter() - t_inf) * 1000.0) / len(X_test)
    comparison_results.append(
        evaluate_predictions(f"HistGradientBoosting ({feat_label})", y_test, p_hgb_test, h_inf_ms, h_train_s, 0.5, roc_auc_score(y_train, oof_hgb), 0.0)
    )

    # Stacking Base Model 2: Random Forest
    t_r = time.perf_counter()
    oof_rf = cross_val_predict(rf_def(), X_train, y_train, cv=cv, method="predict_proba", n_jobs=1)[:, 1]
    rf_model = rf_def().fit(X_train, y_train)
    r_train_s = time.perf_counter() - t_r
    t_inf = time.perf_counter()
    p_rf_test = rf_model.predict_proba(X_test)[:, 1]
    r_inf_ms = ((time.perf_counter() - t_inf) * 1000.0) / len(X_test)
    comparison_results.append(
        evaluate_predictions(f"Random Forest ({feat_label})", y_test, p_rf_test, r_inf_ms, r_train_s, 0.5, roc_auc_score(y_train, oof_rf), 0.0)
    )

    # Stacking Base Model 3: Neural Network MLP
    t_m = time.perf_counter()
    oof_mlp = cross_val_predict(mlp_def(), X_train, y_train, cv=cv, method="predict_proba", n_jobs=1)[:, 1]
    mlp_model = mlp_def().fit(X_train, y_train)
    m_train_s = time.perf_counter() - t_m
    t_inf = time.perf_counter()
    p_mlp_test = mlp_model.predict_proba(X_test)[:, 1]
    m_inf_ms = ((time.perf_counter() - t_inf) * 1000.0) / len(X_test)
    comparison_results.append(
        evaluate_predictions(f"Neural Network MLP ({feat_label})", y_test, p_mlp_test, m_inf_ms, m_train_s, 0.5, roc_auc_score(y_train, oof_mlp), 0.0)
    )

    # Stacking Base Model 4: Multi-View Host + Path + Word TF-IDF
    t_n = time.perf_counter()
    oof_nlp = np.zeros(len(X_train), dtype=np.float64)
    for fold_tr, fold_val in cv.split(X_train, y_train):
        mv_fold = MultiViewUrlClassifier(c_reg=1.8)
        mv_fold.fit([urls_train[i] for i in fold_tr], y_train[fold_tr])
        oof_nlp[fold_val] = mv_fold.predict_proba([urls_train[i] for i in fold_val])[:, 1]
    nlp_model = MultiViewUrlClassifier(c_reg=1.8).fit(urls_train, y_train)
    n_train_s = time.perf_counter() - t_n
    t_inf = time.perf_counter()
    p_nlp_test = nlp_model.predict_proba(urls_test)[:, 1]
    n_inf_ms = ((time.perf_counter() - t_inf) * 1000.0) / len(X_test)
    comparison_results.append(
        evaluate_predictions("Multi-View TF-IDF (Host+Path+Word)", y_test, p_nlp_test, n_inf_ms, n_train_s, 0.5, roc_auc_score(y_train, oof_nlp), 0.0)
    )

    # Level-2 Stacking Meta-Learner trained purely on honest OOF probabilities
    t_meta = time.perf_counter()
    oof_stack_matrix = np.column_stack([oof_hgb, oof_rf, oof_mlp, oof_nlp])
    meta_model = LogisticRegression(C=1.0, max_iter=1000, random_state=42)
    meta_cv_probs = cross_val_predict(meta_model, oof_stack_matrix, y_train, cv=cv, method="predict_proba")[:, 1]
    meta_model.fit(oof_stack_matrix, y_train)

    # Calibrate classification threshold on OOF meta-probabilities for peak F1 balance
    candidate_thrs = np.linspace(0.38, 0.62, 25)
    best_thr = max(candidate_thrs, key=lambda t: f1_score(y_train, (meta_cv_probs >= t).astype(int)))

    champion = HybridPhishingEnsemble(
        hgb_model=hgb_model,
        rf_model=rf_model,
        mlp_model=mlp_model,
        multiview_nlp=nlp_model,
        meta_model=meta_model,
        feature_names=FEATURE_NAMES,
        legit_medians=legit_medians,
        optimal_threshold=float(best_thr),
    )
    stack_train_s = h_train_s + r_train_s + m_train_s + n_train_s + (time.perf_counter() - t_meta)

    t_inf_s = time.perf_counter()
    p_stack_test, _, _ = champion.predict_proba_components(urls_test, X_test)
    stack_inf_ms = ((time.perf_counter() - t_inf_s) * 1000.0) / len(X_test)

    fold_aucs = [
        roc_auc_score(y_train[val_idx], meta_cv_probs[val_idx])
        for _, val_idx in cv.split(X_train, y_train)
    ]
    stack_entry = evaluate_predictions(
        "AEGIS 2-Level Stacking Ensemble",
        y_test,
        p_stack_test,
        stack_inf_ms,
        stack_train_s,
        threshold=float(best_thr),
        cv_mean=float(np.mean(fold_aucs)),
        cv_std=float(np.std(fold_aucs)),
    )
    comparison_results.append(stack_entry)

    comparison_results.sort(key=lambda r: (r["roc_auc"], r["f1_score"]), reverse=True)
    for row in comparison_results:
        print(
            f"  - {row['model_name']:35s} | Acc: {row['accuracy']*100:6.2f}% | Prec: {row['precision']*100:6.2f}% | "
            f"Rec: {row['recall']*100:6.2f}% | F1: {row['f1_score']*100:6.2f}% | AUC: {row['roc_auc']:.4f} | Inf: {row['inference_ms_per_url']:.4f} ms"
        )

    best_meta = comparison_results[0]
    print(f"\n[4/6] Champion Model: {best_meta['model_name']} (Threshold={best_thr:.2f}, Meta Weights={np.round(meta_model.coef_[0], 3).tolist()})")

    fpr, tpr, _ = roc_curve(y_test, p_stack_test)
    idx_points = np.linspace(0, len(fpr) - 1, min(30, len(fpr)), dtype=int)
    roc_points = [{"fpr": round(float(fpr[i]), 4), "tpr": round(float(tpr[i]), 4)} for i in idx_points]

    print("[5/6] Computing permutation feature importances on held-out test set...")
    perm = permutation_importance(
        hgb_model, X_test, y_test, n_repeats=5, random_state=42, scoring="roc_auc", n_jobs=1
    )
    raw_imp = np.maximum(perm.importances_mean, 0.0)
    if raw_imp.sum() > 0:
        raw_imp = raw_imp / raw_imp.sum()
    sorted_features = dict(
        sorted(
            zip(FEATURE_NAMES, [round(float(v), 4) for v in raw_imp]),
            key=lambda item: item[1],
            reverse=True,
        )
    )

    https_legit = round(float((raw_df[raw_df["label"] == 0]["url"].str.startswith("https://")).mean()), 4)
    https_phish = round(float((raw_df[raw_df["label"] == 1]["url"].str.startswith("https://")).mean()), 4)

    metrics = {
        "model_type": best_meta["model_name"],
        "optimal_threshold": round(float(best_thr), 4),
        "meta_weights": {
            "HistGradientBoosting": round(float(meta_model.coef_[0][0]), 4),
            "RandomForest": round(float(meta_model.coef_[0][1]), 4),
            "MLPNeuralNet": round(float(meta_model.coef_[0][2]), 4),
            "MultiViewTFIDF": round(float(meta_model.coef_[0][3]), 4),
        },
        "dataset": {
            "total_samples": len(df),
            "train_samples": int(len(X_train)),
            "test_samples": int(len(X_test)),
            "legitimate_samples": int((y == 0).sum()),
            "phishing_samples": int((y == 1).sum()),
            "feature_count": len(FEATURE_NAMES),
            "sources": sources,
            "https_ratio_legit": https_legit,
            "https_ratio_phish": https_phish,
            "feature_extraction_ms_per_url": round(extract_ms_per_url, 4),
        },
        "accuracy": best_meta["accuracy"],
        "precision": best_meta["precision"],
        "recall": best_meta["recall"],
        "f1_score": best_meta["f1_score"],
        "roc_auc": best_meta["roc_auc"],
        "cv_roc_auc_mean": best_meta["cv_roc_auc_mean"],
        "cv_roc_auc_std": best_meta["cv_roc_auc_std"],
        "inference_ms_per_url": best_meta["inference_ms_per_url"],
        "confusion_matrix": best_meta["confusion_matrix"],
        "roc_curve": roc_points,
        "model_comparison": comparison_results,
        "feature_importances": sorted_features,
        "legit_baseline_medians": legit_medians,
    }

    metrics_path = os.path.join(CURRENT_DIR, "metrics.json")
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=4)

    model_path = os.path.join(CURRENT_DIR, "aegis_model.pkl")
    joblib.dump(champion, model_path)
    print(f"[6/6] Saved stacking champion to {model_path} and metrics to {metrics_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train and benchmark AEGIS 2-Level Stacking ML Ensemble.")
    parser.add_argument("--refresh", action="store_true", help="Re-download fresh datasets from online sources.")
    args = parser.parse_args()
    train_and_evaluate(refresh=args.refresh)
