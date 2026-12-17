# clauselens

![clauselens: find the clauses that matter in a commercial contract](docs/assets/clauselens-banner.png)

**Find the clauses that matter in a commercial contract.** A fine-tuned transformer (DistilRoBERTa) trained on
CUAD, 510 contracts annotated by lawyers, to detect 37 clause types: change of control, uncapped
liability, most-favoured-nation, non-compete, anti-assignment and more. It's evaluated honestly against a strong classical baseline, at the level a reviewer actually
cares about, and on a CPU-only budget the classical baseline still wins (see Results).

[![model on Hugging Face](https://img.shields.io/badge/%F0%9F%A4%97%20model-clauselens--distilroberta--base-yellow)](https://huggingface.co/dcol91869/clauselens-distilroberta-base)
[![CI](https://github.com/dcol91869/clauselens/actions/workflows/ci.yml/badge.svg)](https://github.com/dcol91869/clauselens/actions/workflows/ci.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![data](https://img.shields.io/badge/data-CUAD%20v1%20(CC%20BY%204.0)-orange)
![licence](https://img.shields.io/badge/licence-Apache--2.0-green)

<!-- RESULTS:START -->
## Results

Test set: CUAD's official test split (102 contracts, 15,401 clause chunks, 1,600 labelled), never
seen in training or threshold tuning. Per-class thresholds were tuned on validation contracts only.

| Metric | TF-IDF + logistic regression | DistilRoBERTa (fine-tuned) | DeBERTa-v3-small (fine-tuned) |
|---|---:|---:|---:|
| Chunk micro-F1 | **0.575** | 0.481 | 0.365 |
| Chunk macro-F1 (37 types) | **0.517** | 0.445 | 0.355 |
| Chunk macro average precision | **0.557** | 0.474 | 0.335 |
| **Contract-level F1** ("does this contract contain clause X?") | **0.806** | 0.719 | 0.663 |
| Contract-level recall | 0.818 | 0.796 | **0.821** |
| Contract-level precision | **0.795** | 0.656 | 0.556 |

**The baseline wins, and that is the finding.** Both transformers were trained on a free GitHub
Actions CPU runner with the same budget: up to 3 epochs or 200 minutes of training, whichever came
first, on 26,168 chunks (negatives downsampled 3:1), 256-token windows, learning rate 3e-5. The time
limit came first: DistilRoBERTa completed 2.4 epochs and the slower DeBERTa-v3-small 2.0. Under that
budget:

- DistilRoBERTa beats TF-IDF on some semantically varied clauses: Non-Disparagement (0.50 vs 0.24),
  Minimum Commitment (0.52 vs 0.44) and Insurance (0.77 vs 0.71), and ties on Governing Law and
  Anti-Assignment.
- Both transformers lose on rare classes. Thresholds tuned on a handful of validation examples transfer
  badly: for DistilRoBERTa, Most Favored Nation has 3 test positives and 249 false positives at a 0.10
  threshold.
- DeBERTa-v3-small was still learning when the budget ran out (validation micro-F1 0.24 after one
  epoch, 0.41 after two). DeBERTa-v3 is known to need more steps and a higher learning rate than
  RoBERTa-family models, so this is under-training, not a ceiling. It matches the baseline on
  contract-level recall (0.821), the metric that matters most for "flag it for a lawyer".

**Engineering note.** The first DeBERTa runs failed. Its checkpoint is stored in float16; recent
`transformers` load weights in the stored dtype, so fine-tuning ran in half precision on CPU, AdamW's
first update overflowed, and every later loss was NaN. Training now always casts to float32 and logs
the checkpoint dtype, and it stops early with a clear error if losses go non-finite rather than burning
four hours of compute.

What I'd do next with a GPU: train on all negatives at 512 tokens, run DeBERTa-v3 at a higher learning
rate (5e-5 to 1e-4) for more epochs, try a legal-domain encoder with safetensors weights, and fall back
to a global threshold for classes with too few validation positives. The `train.yml` workflow takes the
model name and epochs as inputs.

Full per-clause results for all three models, confusions and quoted error examples:
[docs/RESULTS.md](docs/RESULTS.md).
<!-- RESULTS:END -->

## The task, framed for review work

CUAD marks character spans in full contracts. Reviewers read *clauses*, so clauselens:

1. **Segments** each contract into clause-sized chunks with exact character offsets
   (paragraphs, then sentences for long paragraphs, short fragments merged).
2. **Labels** a chunk with every clause type whose annotated span covers at least half of the
   chunk or of the span. Every one of CUAD's 9,825 clause annotations maps to at least one chunk.
3. Trains a **multi-label** classifier, since one clause can be both a liability cap and a carve-out
   from it.
4. Evaluates at **two levels**:
   - *chunk level*: is each clause labelled correctly?
   - *contract level*: did we flag at least one clause of type X in every contract that has one?
     A missed change-of-control clause is the expensive error, so this is the metric a practice
     would set targets on.

Only about 10% of chunks carry any label. That imbalance is the real difficulty: finding a few
needles in a long document.

## Design decisions

| Decision | Why |
|---|---|
| Split by **contract**, using CUAD's official test contracts | Clause wording repeats within a contract; splitting by chunk would leak and inflate scores |
| Exclude 4 metadata categories (parties, dates, document name) | They're entity extraction, not clause classification |
| TF-IDF (word + char n-grams) one-vs-rest baseline | Strong on formulaic clauses and cheap; the transformer has to earn its cost |
| Negative downsampling **for training only** | Speeds training; validation and test keep the true 9:1 imbalance |
| Per-class `pos_weight` (sqrt-scaled, capped at 5) | Rare types (Most Favored Nation, Price Restrictions) still get gradient signal |
| Model selection on validation macro AP, then per-class thresholds on validation | Threshold-free selection; the test set is touched exactly once |
| Dynamic padding with length-bucketed batches | Most clauses are short, so it's several times faster on CPU |
| Illustrative **review tiers** (high / medium / info) | Output a reviewer can act on: read the red ones first |

## Quick start

```bash
pip install -e ".[train]"

# 1. Data (CUAD v1, CC BY 4.0)
git clone --depth 1 https://github.com/TheAtticusProject/cuad /tmp/cuad
unzip -q /tmp/cuad/data.zip -d /tmp/cuad_data
clauselens prepare --cuad /tmp/cuad_data

# 2. Baseline (about 10 minutes on a laptop)
clauselens baseline

# 3. Fine-tune (GPU recommended; CPU works with --max-minutes)
clauselens train --model distilroberta-base --out results/distilroberta-base

# 4. Compare and analyse errors
clauselens report --run tfidf=results/tfidf --run distilroberta=results/distilroberta-base

# 5. Review a contract
clauselens predict examples/sample_agreement.txt --model results/distilroberta-base/model --html report.html
```

`predict` prints a summary and writes an HTML report with flagged clauses highlighted by review tier:

```
high    Change Of Control                      clauses=1   max=0.97
high    Anti-Assignment                        clauses=1   max=0.95
high    Uncapped Liability                     clauses=1   max=0.88
...
```

### Training on GitHub Actions
`Actions → Train and evaluate → Run workflow` fine-tunes on a standard GitHub runner, evaluates
against the baseline, uploads the model as an artefact, commits `docs/RESULTS.md`, and pushes to the
Hugging Face Hub if you give a `hub_repo` and set an `HF_TOKEN` secret.

### Demo app
`app/` is a ready-to-deploy Hugging Face Space (Gradio): paste a contract, get the flagged clauses and
a summary table. Copy the folder into a new Space and set `MODEL_ID`.

## Repository layout

```
src/clauselens/
  labels.py     37 clause types + review tiers
  data.py       CUAD → clause chunks, overlap labelling, contract-level splits
  baseline.py   TF-IDF + one-vs-rest logistic regression
  train.py      transformer fine-tuning (multi-label, pos_weight, dynamic padding, time budget)
  metrics.py    chunk- and contract-level metrics, per-class threshold tuning
  analysis.py   per-class comparison, confusions, error examples → docs/RESULTS.md
  predict.py    whole-contract inference, summary table, HTML report
  cli.py        prepare | baseline | train | report | predict
app/            Hugging Face Space (Gradio)
examples/       an original sample agreement (fictional parties)
tests/          17 tests on synthetic fixtures with a tiny local model: no downloads in CI
```

## Limitations

- CUAD contracts are US public-company filings (EDGAR); drafting conventions in other jurisdictions,
  and in private or consumer contracts, differ. Expect lower accuracy on Australian or UK precedents
  without further fine-tuning.
- Labels mark *where* a clause type appears, not whether it's favourable. A detected "Cap On
  Liability" says nothing about the cap's amount or carve-outs.
- Some clause types have very few test examples (Most Favored Nation: 3 chunks), so their per-class
  scores are noisy.
- This is a triage aid that points a lawyer at text to read. It is not legal advice and shouldn't
  replace review.

## Data and attribution

CUAD v1 by The Atticus Project, licensed CC BY 4.0. Hendrycks, Burns, Chen & Ball, *CUAD: An
Expert-Annotated NLP Dataset for Legal Contract Review*, NeurIPS 2021. The dataset isn't
redistributed here; scripts download it from the authors' repository.

## Licence

Code: Apache-2.0. Model weights trained on CUAD inherit CC BY 4.0 attribution requirements.
