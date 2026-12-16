---
language: en
license: cc-by-4.0
library_name: transformers
pipeline_tag: text-classification
tags: [legal, contracts, cuad, multi-label-classification, deberta-v3]
datasets: [theatticusproject/cuad]
base_model: microsoft/deberta-v3-small
---

# clauselens-deberta-v3-small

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

## Limitations and risks
- US public-company drafting; other jurisdictions and contract types may degrade accuracy.
- Detects the presence of a clause type, not its terms or how favourable they are.
- Rare classes have very few test examples, so their scores are uncertain.
- False negatives matter most in review: use recall-oriented thresholds (F-beta with beta > 1) where
  missing a clause is costly.

## Citation
Hendrycks, D., Burns, C., Chen, A., & Ball, S. (2021). CUAD: An Expert-Annotated NLP Dataset for Legal
Contract Review. NeurIPS Datasets and Benchmarks.
