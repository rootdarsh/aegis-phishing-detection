import argparse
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
from sklearn.ensemble import (
    ExtraTreesClassifier,
    HistGradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.feature_extraction.text import TfidfVectorizer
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
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

# Add backend directory to sys.path cleanly
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(CURRENT_DIR)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from feature_extractor import FEATURE_NAMES, extract_features_from_url  # noqa: E402
from ml_model import HybridPhishingEnsemble  # noqa: E402

RAW_URLS_PATH = os.path.join(CURRENT_DIR, "raw_urls.csv")


def fetch_real_dataset() -> pd.DataFrame:
    """
    Download and curate real-world phishing and legitimate URLs from:
    1) Hannousse & Yahiouche benchmark (HuggingFace pirocheto/phishing-url)
    2) OpenPhish live active feed
    3) Tranco Top 1M domains (balanced HTTPS paths)
    """
    print("[1/6] Downloading real-world URL datasets...")
    r_tr = requests.get(
        "https://huggingface.co/api/datasets/pirocheto/phishing-url/parquet/default/train/0.parquet",
        timeout=30,
    )
    r_te = requests.get(
        "https://huggingface.co/api/datasets/pirocheto/phishing-url/parquet/default/test/0.parquet",
        timeout=30,
    )
    df_tr = pd.read_parquet(io.BytesIO(r_tr.content))[["url", "status"]].copy()
    df_te = pd.read_parquet(io.BytesIO(r_te.content))[["url", "status"]].copy()
    df_hf = pd.concat([df_tr, df_te], ignore_index=True)
    df_hf["label"] = (df_hf["status"] == "phishing").astype(int)
    df_hf["source"] = "huggingface_pirocheto"

    r_op = requests.get("https://openphish.com/feed.txt", timeout=15)
    op_urls = [u.strip() for u in r_op.text.splitlines() if u.strip().startswith("http")]
    df_op = pd.DataFrame({"url": op_urls, "label": 1, "source": "openphish_live"})

    r_tranco = requests.get("https://tranco-list.eu/top-1m.csv.zip", timeout=30)
    z = zipfile.ZipFile(io.BytesIO(r_tranco.content))
    tranco_csv = z.namelist()[0]
    tranco_df = pd.read_csv(z.open(tranco_csv), header=None, names=["rank", "domain"], nrows=1500)
    random.seed(42)
    benign_domains = tranco_df["domain"].sample(n=len(op_urls), random_state=42).tolist()
    benign_paths = [
        "", "/", "/about", "/login", "/docs", "/search?q=overview",
        "/products", "/pricing", "/support", "/blog"
    ]
    tranco_urls = [f"https://{d}{random.choice(benign_paths)}" for d in benign_domains]
    df_tranco = pd.DataFrame({"url": tranco_urls, "label": 0, "source": "tranco_top1m"})

    combined = pd.concat([df_hf[["url", "label", "source"]], df_op, df_tranco], ignore_index=True)
    combined["url"] = combined["url"].astype(str).str.strip()
    combined = combined.drop_duplicates(subset=["url"]).reset_index(drop=True)
    combined.to_csv(RAW_URLS_PATH, index=False)
    return combined


def load_or_fetch_dataset(refresh: bool = False) -> pd.DataFrame:
    if not refresh and os.path.exists(RAW_URLS_PATH):
        print(f"[1/6] Loading curated real-world URL dataset from {RAW_URLS_PATH}...")
        return pd.read_csv(RAW_URLS_PATH)
    return fetch_real_dataset()


def evaluate_predictions(name: str, y_true: np.ndarray, y_prob: np.ndarray, inf_ms: float, train_sec: float, cv_mean: float = None, cv_std: float = None) -> dict:
    y_pred = (y_prob >= 0.5).astype(int)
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

    print(f"[2/6] Extracting {len(FEATURE_NAMES)} lexical features for {len(urls)} real URLs...")
    t_ext_start = time.perf_counter()
    feature_rows = [[f[name] for name in FEATURE_NAMES] for f in (extract_features_from_url(u) for u in urls)]
    extract_ms_per_url = ((time.perf_counter() - t_ext_start) * 1000.0) / max(len(urls), 1)

    X = np.array(feature_rows, dtype=np.float64)
    y = np.array(labels, dtype=np.int64)
    url_arr = np.array(urls, dtype=object)

    # Save structured feature matrix
    df = pd.DataFrame(X, columns=FEATURE_NAMES)
    df["url"] = urls
    df["label"] = y
    if "source" in raw_df.columns:
        df["source"] = raw_df["source"].tolist()
    dataset_path = os.path.join(CURRENT_DIR, "aegis_dataset.csv")
    df.to_csv(dataset_path, index=False)
    print(f"       Saved feature matrix {df.shape} ({extract_ms_per_url:.3f} ms/URL)")

    # Stratified 80/20 split by index so both feature matrix & raw URLs stay aligned
    idx_all = np.arange(len(df))
    idx_train, idx_test = train_test_split(idx_all, test_size=0.20, random_state=42, stratify=y)
    X_train, X_test = X[idx_train], X[idx_test]
    y_train, y_test = y[idx_train], y[idx_test]
    urls_train, urls_test = url_arr[idx_train].tolist(), url_arr[idx_test].tolist()

    # Median feature values of legitimate training URLs for counterfactual explainability
    legit_mask = y_train == 0
    legit_medians = {
        name: round(float(np.median(X_train[legit_mask, idx])), 4)
        for idx, name in enumerate(FEATURE_NAMES)
    }

    print(f"[3/6] Benchmarking 5 ML architectures on {len(X_train)} train / {len(X_test)} test samples...")
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    comparison_results = []

    tabular_models = {
        "Logistic Regression (Lexical)": Pipeline([
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression(max_iter=1000, C=1.0, random_state=42)),
        ]),
        "Extra Trees (Lexical)": ExtraTreesClassifier(
            n_estimators=200, max_depth=24, min_samples_split=4, random_state=42, n_jobs=1
        ),
        "Random Forest (Lexical)": RandomForestClassifier(
            n_estimators=200, max_depth=22, min_samples_split=4, min_samples_leaf=2, random_state=42, n_jobs=1
        ),
        "HistGradientBoosting (Lexical)": HistGradientBoostingClassifier(
            max_iter=300, max_depth=10, learning_rate=0.07, l2_regularization=1.0, random_state=42
        ),
    }

    fitted_tabular = {}
    for name, clf in tabular_models.items():
        t0 = time.perf_counter()
        cv_auc = cross_val_score(clf, X_train, y_train, cv=cv, scoring="roc_auc", n_jobs=1)
        clf.fit(X_train, y_train)
        train_sec = time.perf_counter() - t0

        t_inf = time.perf_counter()
        probs = clf.predict_proba(X_test)[:, 1]
        inf_ms = ((time.perf_counter() - t_inf) * 1000.0) / len(X_test)

        entry = evaluate_predictions(name, y_test, probs, inf_ms, train_sec, cv_auc.mean(), cv_auc.std())
        comparison_results.append(entry)
        fitted_tabular[name] = clf
        print(
            f"  - {name:30s} | Acc: {entry['accuracy']*100:6.2f}% | F1: {entry['f1_score']*100:6.2f}% | "
            f"AUC: {entry['roc_auc']:.4f} | CV: {entry['cv_roc_auc_mean']:.4f} | Inf: {inf_ms:.4f} ms/URL"
        )

    # Branch B: Character N-Gram TF-IDF + LogisticRegression
    t0_ng = time.perf_counter()
    # 5-fold CV AUC for Hybrid Ensemble
    cv_hybrid_aucs = []
    for fold_tr, fold_val in cv.split(X_train, y_train):
        u_ftr = [urls_train[i] for i in fold_tr]
        u_fval = [urls_train[i] for i in fold_val]
        f_vec = TfidfVectorizer(analyzer="char", ngram_range=(2, 5), max_features=8000, sublinear_tf=True)
        f_ng = LogisticRegression(max_iter=1000, C=4.0, random_state=42)
        f_ng.fit(f_vec.fit_transform(u_ftr), y_train[fold_tr])

        f_hgb = HistGradientBoostingClassifier(
            max_iter=300, max_depth=10, learning_rate=0.07, l2_regularization=1.0, random_state=42
        )
        f_hgb.fit(X_train[fold_tr], y_train[fold_tr])

        p_fold = 0.55 * f_ng.predict_proba(f_vec.transform(u_fval))[:, 1] + 0.45 * f_hgb.predict_proba(X_train[fold_val])[:, 1]
        cv_hybrid_aucs.append(roc_auc_score(y_train[fold_val], p_fold))

    ngram_vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(2, 5), max_features=8000, sublinear_tf=True)
    X_tfidf_train = ngram_vectorizer.fit_transform(urls_train)
    ngram_clf = LogisticRegression(max_iter=1000, C=4.0, random_state=42)
    ngram_clf.fit(X_tfidf_train, y_train)

    champion = HybridPhishingEnsemble(
        lexical_model=fitted_tabular["HistGradientBoosting (Lexical)"],
        ngram_vectorizer=ngram_vectorizer,
        ngram_model=ngram_clf,
        feature_names=FEATURE_NAMES,
        legit_medians=legit_medians,
        ngram_weight=0.55,
    )
    hybrid_train_sec = time.perf_counter() - t0_ng

    t_inf_h = time.perf_counter()
    hybrid_probs, _, _ = champion.predict_proba_components(urls_test, X_test)
    hybrid_inf_ms = ((time.perf_counter() - t_inf_h) * 1000.0) / len(X_test)

    hybrid_entry = evaluate_predictions(
        "AEGIS Hybrid (HGB + Char N-Gram)",
        y_test,
        hybrid_probs,
        hybrid_inf_ms,
        hybrid_train_sec,
        float(np.mean(cv_hybrid_aucs)),
        float(np.std(cv_hybrid_aucs)),
    )
    comparison_results.append(hybrid_entry)
    print(
        f"  - {hybrid_entry['model_name']:30s} | Acc: {hybrid_entry['accuracy']*100:6.2f}% | "
        f"F1: {hybrid_entry['f1_score']*100:6.2f}% | AUC: {hybrid_entry['roc_auc']:.4f} | "
        f"CV: {hybrid_entry['cv_roc_auc_mean']:.4f} | Inf: {hybrid_inf_ms:.4f} ms/URL"
    )

    # Sort leaderboard descending by ROC-AUC
    comparison_results.sort(key=lambda r: (r["roc_auc"], r["f1_score"]), reverse=True)
    best_meta = comparison_results[0]

    print(f"\n[4/6] Champion Model: {best_meta['model_name']} (Acc={best_meta['accuracy']*100:.2f}%, ROC-AUC={best_meta['roc_auc']})")

    # ROC Curve coordinates
    fpr, tpr, _ = roc_curve(y_test, hybrid_probs)
    idx_points = np.linspace(0, len(fpr) - 1, min(30, len(fpr)), dtype=int)
    roc_points = [{"fpr": round(float(fpr[i]), 4), "tpr": round(float(tpr[i]), 4)} for i in idx_points]

    # Global Permutation Importance on the lexical GBDT branch
    print("[5/6] Computing permutation feature importances on held-out test set...")
    perm = permutation_importance(
        fitted_tabular["HistGradientBoosting (Lexical)"],
        X_test,
        y_test,
        n_repeats=5,
        random_state=42,
        scoring="roc_auc",
        n_jobs=1,
    )
    raw_imp = np.maximum(perm.importances_mean, 0.0)
    if raw_imp.sum() > 0:
        raw_imp = raw_imp / raw_imp.sum()
    importances = dict(zip(FEATURE_NAMES, [round(float(v), 4) for v in raw_imp]))
    sorted_features = dict(sorted(importances.items(), key=lambda item: item[1], reverse=True))

    https_legit = round(float((raw_df[raw_df["label"] == 0]["url"].str.startswith("https://")).mean()), 4)
    https_phish = round(float((raw_df[raw_df["label"] == 1]["url"].str.startswith("https://")).mean()), 4)

    metrics = {
        "model_type": best_meta["model_name"],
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
    print(f"[6/6] Saved champion ensemble to {model_path} and metrics to {metrics_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train and benchmark AEGIS ML models on real URLs.")
    parser.add_argument("--refresh", action="store_true", help="Re-download fresh datasets from online sources.")
    args = parser.parse_args()
    train_and_evaluate(refresh=args.refresh)
