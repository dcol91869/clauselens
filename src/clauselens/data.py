"""CUAD → clause-level multi-label dataset.

CUAD annotates character spans in full contracts. A reviewer doesn't read spans; they read clauses.
So we:
  1. segment each contract into clause-sized chunks with exact character offsets
  2. label a chunk with every category whose annotated span substantially overlaps it
  3. split by *contract* (CUAD's official test contracts are the test set), so no contract's text
     appears in both training and evaluation

Most chunks have no label (boilerplate, definitions, signature blocks). That imbalance is the real
task: find the few clauses that matter in a long document.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .labels import LABEL2ID, LABELS

MIN_CHARS = 40
MAX_CHARS = 1200
OVERLAP_RATIO = 0.5

_PARA = re.compile(r"\n\s*\n|\n(?=\s*(?:\d+(?:\.\d+)*\.?|\([a-zA-Z0-9]+\)|[A-Z][A-Z ]{3,}:?)\s)")
_SENT = re.compile(r"(?<=[.;])\s+(?=[A-Z(\"'])")
_WS = re.compile(r"\s+")


@dataclass(frozen=True)
class Chunk:
    start: int
    end: int


def _split_spans(text: str, start: int, end: int, pattern: re.Pattern) -> list[tuple[int, int]]:
    out, cur = [], start
    for m in pattern.finditer(text, start, end):
        out.append((cur, m.start()))
        cur = m.end()
    out.append((cur, end))
    return [(s, e) for s, e in out if text[s:e].strip()]


def _trim(text: str, s: int, e: int) -> tuple[int, int]:
    while s < e and text[s].isspace():
        s += 1
    while e > s and text[e - 1].isspace():
        e -= 1
    return s, e


def segment(text: str, min_chars: int = MIN_CHARS, max_chars: int = MAX_CHARS) -> list[Chunk]:
    """Paragraphs → sentences for long paragraphs → merge fragments; offsets index into `text`."""
    pieces: list[tuple[int, int]] = []
    for ps, pe in _split_spans(text, 0, len(text), _PARA):
        ps, pe = _trim(text, ps, pe)
        if pe - ps <= max_chars:
            pieces.append((ps, pe))
            continue
        for ss, se in _split_spans(text, ps, pe, _SENT):
            ss, se = _trim(text, ss, se)
            while se - ss > max_chars:  # hard wrap very long sentences on whitespace
                cut = text.rfind(" ", ss, ss + max_chars)
                cut = cut if cut > ss + min_chars else ss + max_chars
                pieces.append((ss, cut))
                ss, se = _trim(text, cut, se)
            if se > ss:
                pieces.append((ss, se))

    merged: list[list[int]] = []
    for s, e in pieces:
        if (
            merged
            and (e - s < min_chars or merged[-1][1] - merged[-1][0] < min_chars)
            and e - merged[-1][0] <= max_chars
        ):
            merged[-1][1] = e
        else:
            merged.append([s, e])
    return [Chunk(s, e) for s, e in merged if len(_WS.sub("", text[s:e])) >= 3]


def label_chunks(
    chunks: list[Chunk], spans: list[tuple[int, int, str]], ratio: float = OVERLAP_RATIO
) -> list[list[str]]:
    """A chunk gets a label when the overlap covers ≥ `ratio` of the shorter of (chunk, span)."""
    out = []
    for c in chunks:
        labels = set()
        for s, e, cat in spans:
            ov = min(c.end, e) - max(c.start, s)
            if ov > 0 and ov >= ratio * min(c.end - c.start, e - s):
                labels.add(cat)
        out.append(sorted(labels))
    return out


def _cuad_spans(paragraph: dict) -> list[tuple[int, int, str]]:
    spans = []
    for qa in paragraph["qas"]:
        cat = qa["id"].split("__")[-1]
        if cat not in LABEL2ID:
            continue
        for ans in qa["answers"]:
            s = ans["answer_start"]
            spans.append((s, s + len(ans["text"]), cat))
    return spans


def build(cuad_dir: str | Path, val_frac: float = 0.1, seed: int = 13) -> pd.DataFrame:
    """Return one row per chunk: contract, split, offsets, text, labels (list), label vector."""
    cuad_dir = Path(cuad_dir)
    data = json.loads((cuad_dir / "CUADv1.json").read_text())["data"]
    test_titles = {d["title"] for d in json.loads((cuad_dir / "test.json").read_text())["data"]}

    train_titles = sorted({d["title"] for d in data} - test_titles)
    rng = np.random.default_rng(seed)
    val_titles = set(rng.choice(train_titles, size=max(1, int(len(train_titles) * val_frac)), replace=False))

    rows = []
    for doc in data:
        title = doc["title"]
        split = "test" if title in test_titles else "val" if title in val_titles else "train"
        for para in doc["paragraphs"]:
            text = para["context"]
            chunks = segment(text)
            for c, labels in zip(chunks, label_chunks(chunks, _cuad_spans(para)), strict=True):
                rows.append(
                    {
                        "contract": title,
                        "split": split,
                        "start": c.start,
                        "end": c.end,
                        "text": _WS.sub(" ", text[c.start : c.end]).strip(),
                        "labels": labels,
                    }
                )
    df = pd.DataFrame(rows)
    df["n_labels"] = df["labels"].map(len)
    return df


def label_matrix(labels: pd.Series) -> np.ndarray:
    y = np.zeros((len(labels), len(LABELS)), dtype=np.float32)
    for i, ls in enumerate(labels):
        for lab in ls:
            y[i, LABEL2ID[lab]] = 1.0
    return y


def load(path: str | Path) -> pd.DataFrame:
    df = pd.read_parquet(path)
    df["labels"] = df["labels"].map(list)
    return df


def coverage(df: pd.DataFrame, cuad_dir: str | Path) -> dict[str, float]:
    """Share of annotated spans that ended up labelling at least one chunk (sanity check on segmentation)."""
    data = json.loads((Path(cuad_dir) / "CUADv1.json").read_text())["data"]
    total = hit = 0
    by_title = {t: g for t, g in df.groupby("contract")}
    for doc in data:
        g = by_title.get(doc["title"])
        for para in doc["paragraphs"]:
            for s, e, cat in _cuad_spans(para):
                total += 1
                if g is not None and any(
                    cat in ls for ls, cs, ce in zip(g["labels"], g["start"], g["end"], strict=True) if ce > s and cs < e
                ):
                    hit += 1
    return {"spans": total, "covered": hit, "coverage": hit / max(total, 1)}
