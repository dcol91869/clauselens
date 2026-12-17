"""Fine-tune a transformer encoder for multi-label clause classification.

Design choices
- Multi-label head (sigmoid per class): a clause can be both "Cap On Liability" and "Uncapped Liability".
- Negative downsampling for training only (~90% of chunks have no label); val/test use every chunk,
  so the reported metrics reflect the real imbalance a reviewer faces.
- Per-class pos_weight (sqrt-scaled, capped) so rare clause types aren't ignored.
- Dynamic padding and length-sorted batches: most clauses are short, so this is a large speed-up on CPU.
- Model selection on validation macro average precision (threshold-free); per-class thresholds are
  then tuned on validation and frozen before the test set is touched.
- `--max-minutes` stops training cleanly inside CI time limits.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn
from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup

from .data import label_matrix, load
from .labels import LABELS
from .metrics import evaluate, summary, tune_thresholds


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def build(model_name: str):
    tok = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSequenceClassification.from_pretrained(
        model_name,
        num_labels=len(LABELS),
        problem_type="multi_label_classification",
        id2label=dict(enumerate(LABELS)),
        label2id={lab: i for i, lab in enumerate(LABELS)},
    )
    loaded = next(model.parameters()).dtype
    # Recent transformers load weights in the checkpoint's stored dtype. Some checkpoints (e.g.
    # DeBERTa-v3) would then train in half precision on CPU, where AdamW's first update overflows
    # and every later loss is NaN. Always train in float32.
    model = model.float()
    print(f"model weights loaded as {loaded}; training in {next(model.parameters()).dtype}", flush=True)
    return tok, model


def sample_train(df: pd.DataFrame, neg_ratio: float, seed: int) -> pd.DataFrame:
    pos = df[df.n_labels > 0]
    neg = df[df.n_labels == 0]
    n_neg = min(len(neg), int(len(pos) * neg_ratio))
    return pd.concat([pos, neg.sample(n_neg, random_state=seed)]).sample(frac=1.0, random_state=seed)


def pos_weights(y: np.ndarray, cap: float = 5.0) -> torch.Tensor:
    pos = y.sum(0)
    neg = len(y) - pos
    return torch.tensor(np.clip(np.sqrt(neg / np.maximum(pos, 1)), 1.0, cap), dtype=torch.float32)


def _batches(texts: list[str], tok, max_len: int, batch_size: int, sort: bool):
    order = np.argsort([len(t) for t in texts]) if sort else np.arange(len(texts))
    for i in range(0, len(order), batch_size):
        idx = order[i : i + batch_size]
        enc = tok([texts[j] for j in idx], truncation=True, max_length=max_len, padding=True, return_tensors="pt")
        yield idx, enc


@torch.no_grad()
def predict_proba(
    model, tok, texts: list[str], max_len: int = 256, batch_size: int = 64, log_every: int = 0
) -> np.ndarray:
    model.eval()
    out = np.zeros((len(texts), model.config.num_labels), dtype=np.float32)
    t0 = time.time()
    for b, (idx, enc) in enumerate(_batches(texts, tok, max_len, batch_size, sort=True)):
        out[idx] = torch.sigmoid(model(**enc).logits).float().numpy()
        if log_every and (b + 1) % log_every == 0:
            done = (b + 1) * batch_size
            print(f"  scoring {done}/{len(texts)} ({done / (time.time() - t0):.1f}/s)", flush=True)
    if not np.isfinite(out).all():
        bad = int((~np.isfinite(out)).any(axis=1).sum())
        raise RuntimeError(f"model produced non-finite scores for {bad}/{len(texts)} chunks: weights diverged")
    return out


def train(
    df: pd.DataFrame,
    model,
    tok,
    out_dir: str | Path,
    epochs: int = 3,
    lr: float = 3e-5,
    batch_size: int = 16,
    max_len: int = 256,
    neg_ratio: float = 3.0,
    warmup: float = 0.06,
    weight_decay: float = 0.01,
    seed: int = 13,
    max_minutes: float | None = None,
    eval_every_epoch: bool = True,
    log_every: int = 50,
    max_train_samples: int | None = None,
) -> dict:
    set_seed(seed)
    torch.set_num_threads(os.cpu_count() or 1)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tr = sample_train(df[df.split == "train"], neg_ratio, seed)
    if max_train_samples and len(tr) > max_train_samples:
        tr = tr.sample(max_train_samples, random_state=seed)
    va, te = df[df.split == "val"], df[df.split == "test"]
    print(
        f"torch {torch.__version__} | threads {torch.get_num_threads()} | train {len(tr):,} | val {len(va):,} | "
        f"test {len(te):,}",
        flush=True,
    )
    y_tr, y_va, y_te = label_matrix(tr.labels), label_matrix(va.labels), label_matrix(te.labels)

    loss_fn = nn.BCEWithLogitsLoss(pos_weight=pos_weights(y_tr))
    no_decay = ("bias", "LayerNorm.weight", "layernorm", "norm.weight")
    params = [
        {
            "params": [p for n, p in model.named_parameters() if not any(k in n for k in no_decay)],
            "weight_decay": weight_decay,
        },
        {"params": [p for n, p in model.named_parameters() if any(k in n for k in no_decay)], "weight_decay": 0.0},
    ]
    opt = torch.optim.AdamW(params, lr=lr)
    steps_per_epoch = math.ceil(len(tr) / batch_size)
    sched = get_linear_schedule_with_warmup(opt, int(warmup * steps_per_epoch * epochs), steps_per_epoch * epochs)

    texts = tr.text.tolist()
    deadline = time.time() + max_minutes * 60 if max_minutes else None
    history, best_ap, step = [], -1.0, 0
    t0 = time.time()
    for epoch in range(epochs):
        model.train()
        rng = np.random.default_rng(seed + epoch)
        # bucket by length then shuffle buckets: fast dynamic padding without a fixed order
        order = np.argsort([len(t) + rng.uniform(0, 80) for t in texts])
        chunks = [order[i : i + batch_size] for i in range(0, len(order), batch_size)]
        rng.shuffle(chunks)
        running = 0.0
        skipped, max_skipped = 0, max(10, len(chunks) // 100)
        for b, idx in enumerate(chunks):
            enc = tok([texts[j] for j in idx], truncation=True, max_length=max_len, padding=True, return_tensors="pt")
            loss = loss_fn(model(**enc).logits, torch.from_numpy(y_tr[idx]))
            if not torch.isfinite(loss):
                # DeBERTa-v3 can produce non-finite logits on rare batches; skip the update
                # rather than let one bad batch poison the weights.
                opt.zero_grad(set_to_none=True)
                skipped += 1
                if skipped > max_skipped:
                    raise RuntimeError(f"training diverged: {skipped} batches with non-finite loss")
                continue
            loss.backward()
            gnorm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            if not torch.isfinite(gnorm):
                opt.zero_grad(set_to_none=True)
                skipped += 1
                if skipped > max_skipped:
                    raise RuntimeError(f"training diverged: {skipped} batches with non-finite gradients")
                continue
            opt.step()
            sched.step()
            opt.zero_grad(set_to_none=True)
            running += loss.item()
            step += 1
            if log_every and ((b + 1) % log_every == 0 or b + 1 in (1, 5, 10, 25)):
                rate = step * batch_size / (time.time() - t0)
                print(
                    f"epoch {epoch + 1} step {b + 1}/{len(chunks)} loss {running / log_every:.4f} "
                    f"({rate:.1f} samples/s)",
                    flush=True,
                )
                running = 0.0
            if deadline and time.time() > deadline:
                print("time budget reached: stopping training", flush=True)
                break
        if eval_every_epoch or epoch == epochs - 1 or (deadline and time.time() > deadline):
            p_va = predict_proba(model, tok, va.text.tolist(), max_len, log_every=20)
            m = evaluate(va, y_va, p_va, tune_thresholds(y_va, p_va))
            history.append({"epoch": epoch + 1, "steps": step, **summary(m)})
            print(f"epoch {epoch + 1} val: {summary(m)}", flush=True)
            if m["macro_ap"] > best_ap:
                best_ap = m["macro_ap"]
                model.save_pretrained(out_dir / "model")
                tok.save_pretrained(out_dir / "model")
        if deadline and time.time() > deadline:
            break

    model = AutoModelForSequenceClassification.from_pretrained(out_dir / "model")
    p_va = predict_proba(model, tok, va.text.tolist(), max_len)
    th = tune_thresholds(y_va, p_va)
    p_te = predict_proba(model, tok, te.text.tolist(), max_len, log_every=40)
    metrics = evaluate(te, y_te, p_te, th)
    (out_dir / "model" / "thresholds.json").write_text(
        json.dumps(dict(zip(LABELS, th.round(3).tolist(), strict=True)), indent=2)
    )
    np.save(out_dir / "test_probs.npy", p_te)
    report = {
        "summary": summary(metrics),
        "history": history,
        "train_samples": len(tr),
        "train_minutes": round((time.time() - t0) / 60, 1),
        "config": {
            "epochs": epochs,
            "lr": lr,
            "batch_size": batch_size,
            "max_len": max_len,
            "neg_ratio": neg_ratio,
            "seed": seed,
        },
    }
    (out_dir / "metrics.json").write_text(json.dumps({**metrics, **report}, indent=2, default=float))
    return {**metrics, **report}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/chunks.parquet")
    ap.add_argument("--model", default="microsoft/deberta-v3-small")
    ap.add_argument("--out", default="results/transformer")
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=3e-5)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--max-len", type=int, default=256)
    ap.add_argument("--neg-ratio", type=float, default=3.0)
    ap.add_argument("--max-minutes", type=float)
    ap.add_argument("--max-train-samples", type=int)
    ap.add_argument("--seed", type=int, default=13)
    ap.add_argument("--push-to-hub", help="Hugging Face repo id, e.g. user/clauselens-deberta-v3-small")
    a = ap.parse_args()

    print(f"loading {a.model}", flush=True)
    tok, model = build(a.model)
    print("model loaded", flush=True)
    res = train(
        load(a.data),
        model,
        tok,
        a.out,
        epochs=a.epochs,
        lr=a.lr,
        batch_size=a.batch_size,
        max_len=a.max_len,
        neg_ratio=a.neg_ratio,
        seed=a.seed,
        max_minutes=a.max_minutes,
    )
    print(json.dumps(res["summary"], indent=2))
    if a.push_to_hub and os.environ.get("HF_TOKEN"):
        from huggingface_hub import HfApi

        api = HfApi(token=os.environ["HF_TOKEN"])
        api.create_repo(a.push_to_hub, exist_ok=True)
        api.upload_folder(
            folder_path=str(Path(a.out) / "model"),
            repo_id=a.push_to_hub,
            commit_message=f"clauselens: test micro-F1 {res['summary']['micro_f1']:.3f}",
        )
        print(f"pushed to https://huggingface.co/{a.push_to_hub}")


if __name__ == "__main__":
    main()
