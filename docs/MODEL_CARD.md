---
language: en
license: cc-by-4.0
library_name: transformers
pipeline_tag: text-classification
tags: [legal, contracts, cuad, multi-label-classification, roberta]
datasets: [theatticusproject/cuad]
base_model: distilbert/distilroberta-base
---

# clauselens-distilroberta-base

Multi-label classifier that tags contract clauses with 37 CUAD clause types (e.g. Change Of Control,
Uncapped Liability, Most Favored Nation, Non-Compete, Anti-Assignment). Code, training workflow and
evaluation: https://github.com/dcol91869/clauselens

## Intended use
Triage in contract review: point a reviewer at clauses that probably need attention, ordered by an
illustrative priority tier. Run it over the clause-sized chunks produced by `clauselens.data.segment`,
and apply the per-class thresholds in `thresholds.json` (tuned on validation contracts).

**Not for:** automated legal decisions, judging whether a clause is favourable, or any use
without a qualified reviewer.

## Training data
CUAD v1 (510 US commercial contracts from EDGAR, CC BY 4.0). Official test contracts (102) are held
out; 10% of the remaining contracts are used for validation. Positive chunks: all of them;
negatives downsampled 3:1 for training only.

## Evaluation
See `metrics.json` and the repository's `docs/RESULTS.md` for chunk-level micro/macro F1, macro
average precision, contract-level F1/recall, per-class results and error analysis against a TF-IDF
baseline.

| Test metric (102 CUAD test contracts) | This model | TF-IDF baseline |
|---|---:|---:|
| Chunk micro-F1 | 0.481 | 0.575 |
| Chunk macro-F1 | 0.445 | 0.517 |
| Contract-level F1 | 0.719 | 0.806 |
| Contract-level recall | 0.796 | 0.818 |

Trained on CPU only (2.4 epochs within a 200-minute budget, 26,168 chunks, max 256 tokens). It does **not** beat the TF-IDF
baseline overall; use it as a reference point, not a production model. It is the stronger of the
two transformers tried: DeBERTa-v3-small, under the same budget, reached test micro-F1 0.365 and
contract-level F1 0.663.

## Limitations and risks
- US public-company drafting; other jurisdictions and contract types may degrade accuracy.
- Detects the presence of a clause type, not its terms or how favourable they are.
- Rare classes have very few test examples, so their scores are uncertain.
- False negatives matter most in review: use recall-oriented thresholds (F-beta with beta > 1) where
  missing a clause is costly.

## Citation
Hendrycks, D., Burns, C., Chen, A., & Ball, S. (2021). CUAD: An Expert-Annotated NLP Dataset for Legal
Contract Review. NeurIPS Datasets and Benchmarks.
