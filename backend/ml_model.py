"""
AEGIS 2-Level Stacking Hybrid Ensemble (v2.1)
Combines 4 diverse base learners via Out-of-Fold Stacking Meta-Learning:
  1. HistGradientBoostingClassifier (38 lexical & positional features)
  2. RandomForestClassifier (38 lexical & positional features)
  3. Neural Network MLPClassifier (38 scaled lexical features)
  4. Multi-View URL TF-IDF Classifier:
       - Hostname character n-grams (2-5 chars)
       - Path + Query character n-grams (3-5 chars)
       - Word-level URL token n-grams (1-2 tokens)
"""

import urllib.parse

import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from feature_extractor import CLOUD_HOSTING_SUFFIXES


def _neutralize_cloud_host(host: str) -> str:
    """Replace multi-tenant cloud suffix (e.g. pages.dev) with generic .cloudhost for platform-neutral NLP."""
    for suf in CLOUD_HOSTING_SUFFIXES:
        dot_suf = "." + suf
        if host.endswith(dot_suf) and len(host) > len(dot_suf):
            return host[: -len(suf)] + "cloudhost"
    return host


def split_url_views(urls: list[str]) -> tuple[list[str], list[str], list[str]]:
    """Split each URL cleanly into (host_view, path_query_view, full_url)."""
    hosts = []
    paths = []
    fulls = []
    for raw in urls:
        s = str(raw).strip()
        with_scheme = s if s.lower().startswith(("http://", "https://")) else "http://" + s
        try:
            p = urllib.parse.urlparse(with_scheme)
            raw_host = p.netloc.split(":")[0].lower()
            host = _neutralize_cloud_host(raw_host)
            pq = ((p.path or "/") + ("?" + p.query if p.query else "")).lower()
        except Exception:
            raw_host = s.lower()
            host = _neutralize_cloud_host(raw_host)
            pq = "/"
        hosts.append(host)
        paths.append(pq)
        norm_full = s.lower().replace(raw_host, host, 1) if raw_host and raw_host != host else s.lower()
        fulls.append(norm_full)
    return hosts, paths, fulls


class MultiViewUrlClassifier:
    """Separate Host Char-Ngram, Path Char-Ngram, and Word-Token TF-IDF Classifier."""

    def __init__(self, c_reg: float = 1.8):
        self.c_reg = float(c_reg)
        self.host_vec = TfidfVectorizer(
            analyzer="char_wb", ngram_range=(2, 5), max_features=6000, min_df=2, sublinear_tf=True
        )
        self.path_vec = TfidfVectorizer(
            analyzer="char_wb", ngram_range=(3, 5), max_features=6000, min_df=2, sublinear_tf=True
        )
        self.word_vec = TfidfVectorizer(
            token_pattern=r"[a-zA-Z0-9]{2,}", ngram_range=(1, 2), max_features=4000, min_df=2, sublinear_tf=True
        )
        self.clf = LogisticRegression(C=self.c_reg, max_iter=1000, random_state=42)

    def _transform(self, urls: list[str], fit: bool = False):
        hosts, paths, fulls = split_url_views(urls)
        if fit:
            Xh = self.host_vec.fit_transform(hosts)
            Xp = self.path_vec.fit_transform(paths)
            Xw = self.word_vec.fit_transform(fulls)
        else:
            Xh = self.host_vec.transform(hosts)
            Xp = self.path_vec.transform(paths)
            Xw = self.word_vec.transform(fulls)
        return hstack([Xh, Xp, Xw]).tocsr()

    def fit(self, urls: list[str], y: np.ndarray):
        X = self._transform(urls, fit=True)
        self.clf.fit(X, y)
        return self

    def predict_proba(self, urls: list[str]) -> np.ndarray:
        X = self._transform(urls, fit=False)
        return self.clf.predict_proba(X)

    def explain_tokens(self, url: str, top_k: int = 4) -> list[dict]:
        """Extract top weighted host, path, or word tokens contributing to phishing risk."""
        hosts, paths, fulls = split_url_views([url])
        Xh = self.host_vec.transform(hosts)
        Xp = self.path_vec.transform(paths)
        Xw = self.word_vec.transform(fulls)

        n_h = Xh.shape[1]
        n_p = Xp.shape[1]
        h_names = self.host_vec.get_feature_names_out()
        p_names = self.path_vec.get_feature_names_out()
        w_names = self.word_vec.get_feature_names_out()

        X_all = hstack([Xh, Xp, Xw]).tocsr()
        if X_all.nnz == 0:
            return []

        coefs = self.clf.coef_[0]
        scored = []
        for col_idx, val in zip(X_all.indices, X_all.data):
            w = float(val * coefs[col_idx])
            if w <= 0.05:
                continue
            if col_idx < n_h:
                label = f"Host:{h_names[col_idx]}"
            elif col_idx < n_h + n_p:
                label = f"Path:{p_names[col_idx - n_h]}"
            else:
                label = f"Word:{w_names[col_idx - n_h - n_p]}"
            scored.append({"ngram": label, "contribution": round(w, 3)})

        scored.sort(key=lambda item: item["contribution"], reverse=True)
        return scored[:top_k]


class HybridPhishingEnsemble:
    """2-Level Out-of-Fold Stacking Meta-Learner combining 4 diverse base architectures."""

    def __init__(
        self,
        hgb_model,
        rf_model,
        mlp_model,
        multiview_nlp: MultiViewUrlClassifier,
        meta_model,
        feature_names: list[str],
        legit_medians: dict[str, float],
        optimal_threshold: float = 0.5,
    ):
        self.hgb_model = hgb_model
        self.rf_model = rf_model
        self.mlp_model = mlp_model
        self.multiview_nlp = multiview_nlp
        self.meta_model = meta_model
        self.feature_names = list(feature_names)
        self.legit_medians = dict(legit_medians)
        self.optimal_threshold = float(optimal_threshold)

    def predict_base_probabilities(self, urls: list[str], X_lex: np.ndarray) -> np.ndarray:
        """Return (N, 4) matrix of base probabilities: [p_hgb, p_rf, p_mlp, p_nlp]."""
        p_hgb = self.hgb_model.predict_proba(X_lex)[:, 1]
        p_rf = self.rf_model.predict_proba(X_lex)[:, 1]
        p_mlp = self.mlp_model.predict_proba(X_lex)[:, 1]
        p_nlp = self.multiview_nlp.predict_proba(urls)[:, 1]
        return np.column_stack([p_hgb, p_rf, p_mlp, p_nlp])

    def predict_proba_components(self, urls: list[str], X_lex: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return (stacked_prob, lexical_hgb_prob, multiview_nlp_prob)."""
        base_probs = self.predict_base_probabilities(urls, X_lex)
        p_stack = self.meta_model.predict_proba(base_probs)[:, 1]
        return p_stack, base_probs[:, 0], base_probs[:, 3]

    def predict_proba(self, urls: list[str], X_lex: np.ndarray) -> np.ndarray:
        p_stack, _, _ = self.predict_proba_components(urls, X_lex)
        return np.column_stack([1.0 - p_stack, p_stack])

    def predict(self, urls: list[str], X_lex: np.ndarray, threshold: float | None = None) -> np.ndarray:
        thr = self.optimal_threshold if threshold is None else float(threshold)
        p_stack, _, _ = self.predict_proba_components(urls, X_lex)
        return (p_stack >= thr).astype(int)

    def explain_local_features(self, features_dict: dict, top_k: int = 5) -> list[dict]:
        """
        Vectorized counterfactual attribution over the HistGradientBoosting branch:
        measures how much each feature shifts phishing probability relative to the
        legitimate training median.
        """
        base_vec = np.array([features_dict[name] for name in self.feature_names], dtype=np.float64)
        orig_prob = float(self.hgb_model.predict_proba(base_vec.reshape(1, -1))[0, 1])

        n_feats = len(self.feature_names)
        perturbed = np.tile(base_vec, (n_feats, 1))
        for idx, name in enumerate(self.feature_names):
            perturbed[idx, idx] = self.legit_medians.get(name, 0.0)

        pert_probs = self.hgb_model.predict_proba(perturbed)[:, 1]
        attributions = []
        for idx, name in enumerate(self.feature_names):
            delta = (orig_prob - float(pert_probs[idx])) * 100.0
            if abs(delta) >= 0.5:
                attributions.append({
                    "feature": name,
                    "value": features_dict[name],
                    "legit_median": self.legit_medians.get(name, 0.0),
                    "risk_contribution_pct": round(delta, 2),
                })

        attributions.sort(key=lambda item: item["risk_contribution_pct"], reverse=True)
        return attributions[:top_k]

    def explain_suspicious_ngrams(self, url: str, top_k: int = 4) -> list[dict]:
        return self.multiview_nlp.explain_tokens(url, top_k=top_k)
