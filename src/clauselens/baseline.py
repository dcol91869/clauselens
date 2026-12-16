"""Classical baseline: TF-IDF (word 1-2 grams + char 3-5 grams) → one-vs-rest logistic regression.

Strong, cheap and explainable. The transformer has to beat it by a margin to justify its cost.
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier

from .data import label_matrix
from .metrics import evaluate, tune_thresholds


class TfidfBaseline:
    def __init__(self, C: float = 4.0, max_features: int = 200_000):
        self.word = TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=2,
            max_features=max_features,
            sublinear_tf=True,
            lowercase=True,
            strip_accents="unicode",
        )
        self.char = TfidfVectorizer(
            analyzer="char_wb", ngram_range=(3, 5), min_df=3, max_features=max_features, sublinear_tf=True
        )
        self.clf = OneVsRestClassifier(
            LogisticRegression(C=C, max_iter=2000, class_weight="balanced", solver="liblinear"), n_jobs=1
        )
        self.thresholds: np.ndarray | None = None

    def _x(self, texts, fit: bool = False):
        if fit:
            return hstack([self.word.fit_transform(texts), self.char.fit_transform(texts)]).tocsr()
        return hstack([self.word.transform(texts), self.char.transform(texts)]).tocsr()

    def fit(self, texts, y: np.ndarray) -> TfidfBaseline:
        self.clf.fit(self._x(texts, fit=True), y)
        return self

    def predict_proba(self, texts) -> np.ndarray:
        return self.clf.predict_proba(self._x(texts))


def run(df: pd.DataFrame, out_dir: str | Path, beta: float = 1.0) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tr, va, te = (df[df.split == s] for s in ("train", "val", "test"))
    model = TfidfBaseline().fit(tr.text.tolist(), label_matrix(tr.labels))
    y_va, y_te = label_matrix(va.labels), label_matrix(te.labels)
    th = tune_thresholds(y_va, model.predict_proba(va.text.tolist()), beta=beta)
    model.thresholds = th
    p_te = model.predict_proba(te.text.tolist())
    metrics = evaluate(te, y_te, p_te, th)
    joblib.dump(model, out_dir / "tfidf_baseline.joblib")
    np.save(out_dir / "test_probs.npy", p_te)
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2, default=float))
    return metrics
