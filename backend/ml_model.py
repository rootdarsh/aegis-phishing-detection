"""
AEGIS Hybrid Dual-Branch Machine Learning Ensemble
Combines:
  Branch A: Gradient Boosted Trees (HistGradientBoosting) over 28 lexical URL features
  Branch B: Subword Character N-Gram (2-5 char TF-IDF + LogisticRegression)
Includes vectorized local counterfactual explainability & suspicious n-gram attribution.
"""

import numpy as np


class HybridPhishingEnsemble:
    """Dual-branch ensemble combining structural lexical GBDT with character n-gram NLP."""

    def __init__(
        self,
        lexical_model,
        ngram_vectorizer,
        ngram_model,
        feature_names: list[str],
        legit_medians: dict[str, float],
        ngram_weight: float = 0.55,
    ):
        self.lexical_model = lexical_model
        self.ngram_vectorizer = ngram_vectorizer
        self.ngram_model = ngram_model
        self.feature_names = list(feature_names)
        self.legit_medians = dict(legit_medians)
        self.ngram_weight = float(ngram_weight)
        self.lexical_weight = round(1.0 - self.ngram_weight, 4)

    def predict_proba_components(self, urls: list[str], X_lex: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return (combined_phish_prob, lexical_phish_prob, ngram_phish_prob)."""
        p_lex = self.lexical_model.predict_proba(X_lex)[:, 1]
        X_ng = self.ngram_vectorizer.transform(urls)
        p_ng = self.ngram_model.predict_proba(X_ng)[:, 1]
        p_comb = self.ngram_weight * p_ng + self.lexical_weight * p_lex
        return p_comb, p_lex, p_ng

    def predict_proba(self, urls: list[str], X_lex: np.ndarray) -> np.ndarray:
        """Sklearn-style 2-column probability output [[1-p, p], ...]."""
        p_comb, _, _ = self.predict_proba_components(urls, X_lex)
        return np.column_stack([1.0 - p_comb, p_comb])

    def predict(self, urls: list[str], X_lex: np.ndarray, threshold: float = 0.5) -> np.ndarray:
        p_comb, _, _ = self.predict_proba_components(urls, X_lex)
        return (p_comb >= threshold).astype(int)

    def explain_local_features(self, features_dict: dict, top_k: int = 5) -> list[dict]:
        """
        Compute per-URL counterfactual feature contributions in one vectorized pass:
        measures how much each feature shifts the predicted phishing probability away from
        the legitimate training median baseline.
        """
        base_vec = np.array([features_dict[name] for name in self.feature_names], dtype=np.float64)
        orig_prob = float(self.lexical_model.predict_proba(base_vec.reshape(1, -1))[0, 1])

        n_feats = len(self.feature_names)
        perturbed = np.tile(base_vec, (n_feats, 1))
        for idx, name in enumerate(self.feature_names):
            perturbed[idx, idx] = self.legit_medians.get(name, 0.0)

        pert_probs = self.lexical_model.predict_proba(perturbed)[:, 1]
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
        """Extract character n-grams inside the URL with the strongest phishing weights."""
        vec = self.ngram_vectorizer.transform([url])
        if vec.nnz == 0:
            return []
        coefs = self.ngram_model.coef_[0]
        feat_names = self.ngram_vectorizer.get_feature_names_out()
        indices = vec.indices
        values = vec.data

        scored = []
        for col_idx, tfidf_val in zip(indices, values):
            weight = float(tfidf_val * coefs[col_idx])
            if weight > 0.05:
                scored.append({
                    "ngram": str(feat_names[col_idx]),
                    "contribution": round(weight, 3),
                })
        scored.sort(key=lambda item: item["contribution"], reverse=True)
        return scored[:top_k]
