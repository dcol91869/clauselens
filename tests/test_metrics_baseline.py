import numpy as np
import pandas as pd
import pytest

from clauselens.baseline import run
from clauselens.labels import LABEL2ID
from clauselens.metrics import chunk_metrics, contract_metrics, summary, tune_thresholds


def test_tune_thresholds_separable():
    y = np.zeros((100, 37))
    y[:20, 0] = 1
    p = np.zeros((100, 37))
    p[:20, 0] = 0.7
    p[20:, 0] = 0.3
    th = tune_thresholds(y, p)
    assert 0.3 < th[0] <= 0.7
    assert th[1] == 0.5  # classes without positives keep the default


def test_chunk_metrics_counts():
    y = np.zeros((4, 37))
    y[0, 0] = y[1, 0] = 1
    p = np.zeros((4, 37))
    p[0, 0] = p[2, 0] = 0.9
    m = chunk_metrics(y, p, np.full(37, 0.5))
    assert m["micro_precision"] == pytest.approx(0.5) and m["micro_recall"] == pytest.approx(0.5)


def test_contract_metrics_any_chunk():
    df = pd.DataFrame({"contract": ["A", "A", "B"]})
    y = np.zeros((3, 37))
    y[0, 3] = 1  # contract A has class 3 in chunk 0
    p = np.zeros((3, 37))
    p[1, 3] = 0.9  # ... detected in a different chunk of A still counts at contract level
    p[2, 4] = 0.9  # spurious class 4 in B
    m = contract_metrics(df, y, p, np.full(37, 0.5))
    assert m["contract_recall"] == 1.0 and m["contract_precision"] == 0.5


def test_baseline_learns_keyword_clauses(mini_df, tmp_path):
    m = run(mini_df, tmp_path)
    s = summary(m)
    assert s["micro_f1"] > 0.9, s
    assert m["per_class"]["Governing Law"]["f1"] > 0.9
    assert (tmp_path / "tfidf_baseline.joblib").exists() and (tmp_path / "test_probs.npy").exists()
    assert np.load(tmp_path / "test_probs.npy").shape[1] == len(LABEL2ID)
