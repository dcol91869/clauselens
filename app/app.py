"""Gradio demo for Hugging Face Spaces.

Set MODEL_ID to the Hub repo of the fine-tuned model (default below). Paste a contract, get the
clauses a reviewer should read first, colour-coded by review priority.
"""

from __future__ import annotations

import os
from pathlib import Path

import gradio as gr

from clauselens.labels import REVIEW_TIER
from clauselens.predict import ClauseDetector, summary_table

MODEL_ID = os.environ.get("MODEL_ID", "dcol91869/clauselens-distilroberta-base")
SAMPLE = (Path(__file__).parent / "sample_agreement.txt").read_text()
detector = ClauseDetector(MODEL_ID)


def analyse(text: str):
    findings = detector.analyse(text)
    spans, cur = [], 0
    for f in sorted(findings, key=lambda f: f.start):
        if f.start > cur:
            spans.append((text[cur : f.start], None))
        spans.append((text[f.start : f.end], f"{f.tier.upper()}: {', '.join(f.labels)}"))
        cur = f.end
    spans.append((text[cur:], None))
    rows = [[r["clause_type"], r["tier"], r["count"], round(r["max_score"], 2)] for r in summary_table(findings)]
    return spans, rows


with gr.Blocks(title="clauselens: contract clause triage") as demo:
    gr.Markdown(
        "# clauselens\nFinds 37 clause types from the CUAD taxonomy in a contract and ranks them for review. "
        "A model fine-tuned on 408 expert-annotated commercial contracts.\n\n"
        "*Triage aid only, not legal advice. Don't paste confidential documents into a public demo.*"
    )
    with gr.Row():
        inp = gr.Textbox(value=SAMPLE, lines=24, label="Contract text")
        with gr.Column():
            table = gr.Dataframe(headers=["Clause type", "Tier", "Clauses", "Max score"], label="Summary")
            out = gr.HighlightedText(
                label="Flagged clauses",
                combine_adjacent=False,
                show_legend=False,
                color_map={f"{t.upper()}": c for t, c in {"high": "red", "medium": "orange", "info": "blue"}.items()},
            )
    gr.Button("Analyse", variant="primary").click(analyse, inp, [out, table])
    gr.Markdown(
        f"Model: `{MODEL_ID}` · Clause tiers are an illustrative review priority "
        f"({sum(v == 'high' for v in REVIEW_TIER.values())} high-priority types)."
    )

if __name__ == "__main__":
    demo.launch()
