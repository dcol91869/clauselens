"""Run a trained model over a whole contract and report the clauses a reviewer should look at.

    clauselens predict contract.txt --model dcol91869/clauselens-deberta-v3-small --html report.html

Works with either backend:
  - a fine-tuned transformer (local directory or Hugging Face Hub id; thresholds.json alongside)
  - the TF-IDF baseline (.joblib)
"""

from __future__ import annotations

import html
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from .data import _WS, segment
from .labels import LABELS, REVIEW_TIER

TIER_ORDER = {"high": 0, "medium": 1, "info": 2}
TIER_COLOUR = {"high": "#fca5a5", "medium": "#fde68a", "info": "#bfdbfe"}


@dataclass
class Finding:
    start: int
    end: int
    text: str
    labels: list[str]
    scores: dict[str, float]
    tier: str


class ClauseDetector:
    def __init__(self, model: str | Path, max_len: int = 256):
        self.max_len = max_len
        model = str(model)
        if model.endswith(".joblib"):
            import joblib

            self.backend = "tfidf"
            self.model = joblib.load(model)
            self.thresholds = np.asarray(self.model.thresholds)
        else:
            from transformers import AutoModelForSequenceClassification, AutoTokenizer

            self.backend = "transformer"
            self.tok = AutoTokenizer.from_pretrained(model)
            self.model = AutoModelForSequenceClassification.from_pretrained(model)
            self.thresholds = self._load_thresholds(model)

    @staticmethod
    def _load_thresholds(model: str) -> np.ndarray:
        path = Path(model) / "thresholds.json"
        if not path.exists():
            from huggingface_hub import hf_hub_download

            path = Path(hf_hub_download(model, "thresholds.json"))
        th = json.loads(path.read_text())
        return np.array([th[lab] for lab in LABELS])

    def scores(self, texts: list[str]) -> np.ndarray:
        if self.backend == "tfidf":
            return self.model.predict_proba(texts)
        from .train import predict_proba

        return predict_proba(self.model, self.tok, texts, self.max_len)

    def analyse(self, contract: str) -> list[Finding]:
        chunks = segment(contract)
        texts = [_WS.sub(" ", contract[c.start : c.end]).strip() for c in chunks]
        if not texts:
            return []
        p = self.scores(texts)
        hits = p >= self.thresholds
        out = []
        for i, c in enumerate(chunks):
            labs = [LABELS[j] for j in np.flatnonzero(hits[i])]
            if labs:
                labs.sort(key=lambda lab: (TIER_ORDER[REVIEW_TIER[lab]], -p[i, LABELS.index(lab)]))
                out.append(
                    Finding(
                        c.start,
                        c.end,
                        texts[i],
                        labs,
                        {lab: round(float(p[i, LABELS.index(lab)]), 3) for lab in labs},
                        REVIEW_TIER[labs[0]],
                    )
                )
        return out


def summary_table(findings: list[Finding]) -> list[dict]:
    """One row per clause type found: how many clauses, best score, review tier."""
    agg: dict[str, dict] = {}
    for f in findings:
        for lab in f.labels:
            row = agg.setdefault(lab, {"clause_type": lab, "tier": REVIEW_TIER[lab], "count": 0, "max_score": 0.0})
            row["count"] += 1
            row["max_score"] = max(row["max_score"], f.scores[lab])
    return sorted(agg.values(), key=lambda r: (TIER_ORDER[r["tier"]], -r["max_score"]))


def to_html(contract: str, findings: list[Finding], title: str = "Clause review") -> str:
    parts, cur = [], 0
    for f in sorted(findings, key=lambda f: f.start):
        parts.append(html.escape(contract[cur : f.start]))
        tip = html.escape(", ".join(f"{lab} ({f.scores[lab]:.2f})" for lab in f.labels))
        badge = html.escape(" · ".join(f.labels))
        parts.append(
            f'<mark style="background:{TIER_COLOUR[f.tier]}" title="{tip}">{html.escape(contract[f.start : f.end])}'
            f'<sup class="b">{badge}</sup></mark>'
        )
        cur = f.end
    parts.append(html.escape(contract[cur:]))
    rows = "".join(
        f"<tr><td>{html.escape(r['clause_type'])}</td><td>{r['tier']}</td><td>{r['count']}</td>"
        f"<td>{r['max_score']:.2f}</td></tr>"
        for r in summary_table(findings)
    )
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>body{{font:15px/1.6 system-ui,sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem;color:#1f2937}}
pre{{white-space:pre-wrap;font:14px/1.6 ui-serif,Georgia,serif}}mark{{padding:2px 0;border-radius:3px}}
sup.b{{font:600 10px system-ui;color:#374151;margin-left:4px}}table{{border-collapse:collapse;margin:1rem 0}}
td,th{{border-bottom:1px solid #e5e7eb;padding:4px 12px;text-align:left}}
.note{{color:#6b7280;font-size:13px}}</style></head>
<body><h1>{html.escape(title)}</h1>
<p class="note">Automated triage aid: it highlights clauses for a lawyer to read and is
not legal advice. Colours: red = high review priority, amber = medium, blue = informational.</p>
<table><tr><th>Clause type</th><th>Tier</th><th>Clauses</th><th>Max score</th></tr>{rows}</table>
<pre>{"".join(parts)}</pre></body></html>"""


def main(argv: list[str] | None = None) -> None:
    import argparse

    ap = argparse.ArgumentParser(prog="clauselens-predict")
    ap.add_argument("contract", help="plain-text contract")
    ap.add_argument("--model", required=True, help="HF id, local model dir, or tfidf .joblib")
    ap.add_argument("--html", help="write a highlighted HTML report here")
    ap.add_argument("--json", help="write findings as JSON here")
    a = ap.parse_args(argv)
    text = Path(a.contract).read_text(encoding="utf-8", errors="replace")
    findings = ClauseDetector(a.model).analyse(text)
    for r in summary_table(findings):
        print(f"{r['tier']:<7} {r['clause_type']:<38} clauses={r['count']:<3} max={r['max_score']:.2f}")
    if a.html:
        Path(a.html).write_text(to_html(text, findings, Path(a.contract).stem))
    if a.json:
        Path(a.json).write_text(json.dumps([asdict(f) for f in findings], indent=2))


if __name__ == "__main__":
    main()
