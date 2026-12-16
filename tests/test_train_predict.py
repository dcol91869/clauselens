import collections
import json
import re

import pytest

torch = pytest.importorskip("torch")
from transformers import BertConfig, BertForSequenceClassification, BertTokenizerFast  # noqa: E402

from clauselens.baseline import run as run_baseline  # noqa: E402
from clauselens.labels import LABELS  # noqa: E402
from clauselens.predict import ClauseDetector, summary_table, to_html  # noqa: E402
from clauselens.train import pos_weights, sample_train, train  # noqa: E402

SAMPLE = (
    "1. This Agreement is governed by the laws of Victoria and the parties submit to its courts.\n\n"
    "2. Notices must be in writing and delivered by hand or email to the address in Schedule B.\n\n"
    "3. Supplier shall not assign or transfer this Agreement without prior written consent."
)


@pytest.fixture(scope="module")
def tiny(mini_df, tmp_path_factory):
    d = tmp_path_factory.mktemp("tok")
    words = collections.Counter(w for t in mini_df.text for w in re.findall(r"\w+|[^\w\s]", t.lower()))
    (d / "vocab.txt").write_text("\n".join(["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]", *words]))
    tok = BertTokenizerFast(str(d / "vocab.txt"), do_lower_case=True)
    cfg = BertConfig(
        vocab_size=tok.vocab_size,
        hidden_size=32,
        num_hidden_layers=1,
        num_attention_heads=2,
        intermediate_size=64,
        num_labels=len(LABELS),
        problem_type="multi_label_classification",
        id2label=dict(enumerate(LABELS)),
        label2id={lab: i for i, lab in enumerate(LABELS)},
    )
    out = tmp_path_factory.mktemp("run")
    res = train(
        mini_df, BertForSequenceClassification(cfg), tok, out, epochs=2, lr=5e-3, batch_size=8, max_len=64, log_every=0
    )
    return out, res


def test_sampling_keeps_all_positives(mini_df):
    tr = mini_df[mini_df.split == "train"]
    s = sample_train(tr, 1.0, 0)
    assert (s.n_labels > 0).sum() == (tr.n_labels > 0).sum()
    assert (s.n_labels == 0).sum() <= (tr.n_labels > 0).sum()


def test_pos_weights_capped():
    import numpy as np

    y = np.zeros((1000, 3))
    y[:1, 0] = 1
    y[:500, 1] = 1
    w = pos_weights(y, cap=5.0)
    assert w[0] == 5.0 and w[1] == pytest.approx(1.0) and w[2] == 5.0


def test_train_writes_artifacts(tiny):
    out, res = tiny
    names = {p.name for p in (out / "model").iterdir()}
    assert {"config.json", "thresholds.json"} <= names
    assert set(json.loads((out / "model" / "thresholds.json").read_text())) == set(LABELS)
    assert {"summary", "history", "per_class"} <= set(res)
    assert (out / "test_probs.npy").exists()


def test_detector_transformer_backend(tiny):
    det = ClauseDetector(tiny[0] / "model", max_len=64)
    assert det.backend == "transformer"
    det.analyse(SAMPLE)  # runs end to end; a 2-epoch tiny model's accuracy isn't asserted


def test_detector_tfidf_backend_and_report(mini_df, tmp_path):
    run_baseline(mini_df, tmp_path)
    det = ClauseDetector(tmp_path / "tfidf_baseline.joblib")
    findings = det.analyse(SAMPLE)
    found = {lab for f in findings for lab in f.labels}
    assert {"Governing Law", "Anti-Assignment"} <= found
    assert all(SAMPLE[f.start : f.end].strip() for f in findings)
    rows = summary_table(findings)
    assert rows[0]["tier"] == "high"  # Anti-Assignment (high) is listed before Governing Law (info)
    html = to_html(SAMPLE, findings)
    assert html.count("<mark") == len(findings) and "not legal advice" in html
