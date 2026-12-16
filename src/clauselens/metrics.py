"""Evaluation at two levels.

Chunk level: does each clause get the right labels? (micro/macro F1, per-class P/R/F1, average precision)
Contract level: for each contract and category, did we flag *at least one* clause of that type when
one exists? This is the reviewer's question ("does this contract have a change-of-control clause?"),
and a missed clause is usually costlier than an extra one to glance at.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from .labels import LABELS


def tune_thresholds(
    y: np.ndarray, p: np.ndarray, beta: float = 1.0, grid: np.ndarray | None = None, default: float = 0.5
) -> np.ndarray:
    """Per-class threshold maximising F-beta on validation. beta > 1 favours recall."""
    # Training rebalances classes, which inflates probabilities, so the grid reaches up to 0.995.
    grid = (
        grid
        if grid is not None
        else np.round(np.r_[np.arange(0.05, 0.95, 0.025), 0.95, 0.96, 0.97, 0.98, 0.99, 0.995], 3)
    )
    th = np.full(y.shape[1], default)
    for j in range(y.shape[1]):
        if y[:, j].sum() == 0:
            continue
        best, best_f = default, -1.0
        for t in grid:
            pred = p[:, j] >= t
            tp = float((pred & (y[:, j] == 1)).sum())
            fp = float((pred & (y[:, j] == 0)).sum())
            fn = float((~pred & (y[:, j] == 1)).sum())
            denom = (1 + beta**2) * tp + beta**2 * fn + fp
            f = (1 + beta**2) * tp / denom if denom else 0.0
            if f > best_f:
                best, best_f = float(t), f
        th[j] = best
    return th


def _prf(tp: float, fp: float, fn: float) -> tuple[float, float, float]:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def chunk_metrics(y: np.ndarray, p: np.ndarray, th: np.ndarray) -> dict[str, Any]:
    pred = p >= th
    yb = y.astype(bool)
    tp, fp, fn = (pred & yb).sum(0), (pred & ~yb).sum(0), (~pred & yb).sum(0)
    per_class = {}
    for j, lab in enumerate(LABELS):
        pr, rc, f1 = _prf(tp[j], fp[j], fn[j])
        ap = float(average_precision_score(y[:, j], p[:, j])) if y[:, j].sum() else float("nan")
        per_class[lab] = {
            "precision": pr,
            "recall": rc,
            "f1": f1,
            "ap": ap,
            "support": int(y[:, j].sum()),
            "threshold": float(th[j]),
        }
    present = [lab for lab in LABELS if per_class[lab]["support"] > 0]
    mp, mr, mf = _prf(tp.sum(), fp.sum(), fn.sum())
    return {
        "micro_precision": mp,
        "micro_recall": mr,
        "micro_f1": mf,
        "macro_f1": float(np.mean([per_class[lab]["f1"] for lab in present])),
        "macro_ap": float(np.nanmean([per_class[lab]["ap"] for lab in present])),
        "per_class": per_class,
    }


def contract_metrics(df: pd.DataFrame, y: np.ndarray, p: np.ndarray, th: np.ndarray) -> dict[str, Any]:
    """Category presence per contract: true if any chunk has the label / any chunk is predicted."""
    pred = p >= th
    contracts = df["contract"].to_numpy()
    tp = fp = fn = 0
    per_class = {lab: [0, 0, 0] for lab in LABELS}
    for c in np.unique(contracts):
        m = contracts == c
        truth, hit = y[m].any(0), pred[m].any(0)
        for j, lab in enumerate(LABELS):
            k = 0 if truth[j] and hit[j] else 1 if hit[j] else 2 if truth[j] else None
            if k is not None:
                per_class[lab][k] += 1
        tp += int((truth & hit).sum())
        fp += int((~truth & hit).sum())
        fn += int((truth & ~hit).sum())
    pr, rc, f1 = _prf(tp, fp, fn)
    return {
        "contract_precision": pr,
        "contract_recall": rc,
        "contract_f1": f1,
        "per_class_recall": {lab: (v[0] / (v[0] + v[2]) if v[0] + v[2] else None) for lab, v in per_class.items()},
    }


def evaluate(df: pd.DataFrame, y: np.ndarray, p: np.ndarray, th: np.ndarray) -> dict[str, Any]:
    return {
        **chunk_metrics(y, p, th),
        **contract_metrics(df, y, p, th),
        "n_chunks": int(len(y)),
        "n_contracts": int(df["contract"].nunique()),
    }


def summary(m: dict[str, Any]) -> dict[str, float]:
    keys = [
        "micro_f1",
        "macro_f1",
        "macro_ap",
        "micro_precision",
        "micro_recall",
        "contract_f1",
        "contract_recall",
        "contract_precision",
    ]
    return {k: round(float(m[k]), 4) for k in keys}
