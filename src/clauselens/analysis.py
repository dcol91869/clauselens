"""Error analysis → docs/RESULTS.md

Compares models per class, lists the most common label confusions, and quotes short examples of
missed and spurious clauses so the failure modes are concrete rather than just numbers.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import numpy as np

from .data import label_matrix, load
from .labels import LABELS, REVIEW_TIER


def _clip(text: str, n: int = 220) -> str:
    text = text.replace("|", "\\|")
    return text if len(text) <= n else text[: n - 1].rsplit(" ", 1)[0] + "…"


def confusions(y: np.ndarray, pred: np.ndarray, top: int = 12) -> list[tuple[str, str, int]]:
    """(true label, wrongly predicted label, count) where a chunk of the true class got the other label."""
    c: Counter = Counter()
    for i in np.flatnonzero(y.any(1)):
        for t in np.flatnonzero(y[i]):
            for p in np.flatnonzero(pred[i] & ~y[i].astype(bool)):
                c[(LABELS[t], LABELS[p])] += 1
    return [(a, b, n) for (a, b), n in c.most_common(top)]


def report(
    data: str | Path,
    runs: dict[str, str | Path],
    out: str | Path,
    examples_for: list[str] | None = None,
    primary: str | None = None,
) -> str:
    df = load(data)
    te = df[df.split == "test"].reset_index(drop=True)
    y = label_matrix(te.labels)
    loaded = {}
    for name, path in runs.items():
        path = Path(path)
        m = json.loads((path / "metrics.json").read_text())
        p = np.load(path / "test_probs.npy")
        th = np.array([m["per_class"][lab]["threshold"] for lab in LABELS])
        loaded[name] = (m, p, th)
    primary = primary or list(runs)[-1]

    lines = [
        "# Results and error analysis",
        "",
        f"Test set: CUAD official test contracts ({te.contract.nunique()} contracts, {len(te):,} clause chunks, "
        f"{int((y.sum(1) > 0).sum()):,} labelled). Thresholds were tuned on validation contracts only.",
        "",
        "## Headline",
        "",
        "| Metric | " + " | ".join(loaded) + " |",
        "|---|" + "---:|" * len(loaded),
    ]
    for key, label in [
        ("micro_f1", "Chunk micro-F1"),
        ("macro_f1", "Chunk macro-F1"),
        ("macro_ap", "Chunk macro AP"),
        ("contract_f1", "Contract-level F1"),
        ("contract_recall", "Contract-level recall"),
        ("contract_precision", "Contract-level precision"),
    ]:
        lines.append(f"| {label} | " + " | ".join(f"{m[key]:.3f}" for m, _, _ in loaded.values()) + " |")

    lines += [
        "",
        "## Per clause type (test F1)",
        "",
        "| Clause type | Tier | Support | " + " | ".join(loaded) + " |",
        "|---|---|---:|" + "---:|" * len(loaded),
    ]
    pm = loaded[primary][0]["per_class"]
    for lab in sorted(LABELS, key=lambda lab: -pm[lab]["f1"]):
        if pm[lab]["support"] == 0:
            continue
        lines.append(
            f"| {lab} | {REVIEW_TIER[lab]} | {pm[lab]['support']} | "
            + " | ".join(f"{m['per_class'][lab]['f1']:.2f}" for m, _, _ in loaded.values())
            + " |"
        )

    m, p, th = loaded[primary]
    pred = p >= th
    lines += [
        "",
        f"## Most common confusions ({primary})",
        "",
        "A clause of the true type that also (wrongly) received the predicted type.",
        "",
        "| True type | Also predicted as | Count |",
        "|---|---|---:|",
    ]
    lines += [f"| {a} | {b} | {n} |" for a, b, n in confusions(y, pred)]

    for lab in examples_for or []:
        j = LABELS.index(lab)
        fn = np.flatnonzero((y[:, j] == 1) & ~pred[:, j])
        fp = np.flatnonzero((y[:, j] == 0) & pred[:, j])
        lines += ["", f"### {lab}", "", f"Missed: {len(fn)} · spurious: {len(fp)} · support: {int(y[:, j].sum())}", ""]
        for kind, idx in (("Missed", fn), ("Spurious", fp)):
            for i in sorted(idx, key=lambda i: -p[i, j] if kind == "Spurious" else p[i, j])[:2]:
                lines.append(f'- **{kind}** (score {p[i, j]:.2f}): "{_clip(te.text[i])}"')
    text = "\n".join(lines) + "\n"
    Path(out).write_text(text)
    return text


def main(argv: list[str] | None = None) -> None:
    import argparse

    ap = argparse.ArgumentParser(prog="clauselens report")
    ap.add_argument("--data", default="data/chunks.parquet")
    ap.add_argument("--run", action="append", required=True, help="name=path, e.g. tfidf=results/tfidf")
    ap.add_argument("--out", default="docs/RESULTS.md")
    ap.add_argument("--examples", nargs="*", default=["Change Of Control", "Most Favored Nation", "Uncapped Liability"])
    a = ap.parse_args(argv)
    runs = dict(r.split("=", 1) for r in a.run)
    print(report(a.data, runs, a.out, a.examples))


if __name__ == "__main__":
    main()
