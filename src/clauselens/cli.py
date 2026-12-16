"""clauselens command line.

clauselens prepare  --cuad path/to/cuad_data --out data/chunks.parquet
clauselens baseline --data data/chunks.parquet --out results/tfidf
clauselens train    --data data/chunks.parquet --model microsoft/deberta-v3-small --out results/deberta
clauselens report   --run tfidf=results/tfidf --run deberta=results/deberta
clauselens predict  contract.txt --model results/deberta/model --html report.html
"""

from __future__ import annotations

import json
import sys


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "prepare":
        import argparse

        from .data import build, coverage

        ap = argparse.ArgumentParser(prog="clauselens prepare")
        ap.add_argument("--cuad", required=True, help="directory with CUADv1.json and test.json")
        ap.add_argument("--out", default="data/chunks.parquet")
        a = ap.parse_args(rest)
        df = build(a.cuad)
        from pathlib import Path

        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(a.out, index=False)
        stats = df.groupby("split").agg(
            contracts=("contract", "nunique"),
            chunks=("text", "size"),
            labelled=("n_labels", lambda s: int((s > 0).sum())),
        )
        print(stats.to_string())
        print(json.dumps(coverage(df, a.cuad)))
    elif cmd == "baseline":
        import argparse

        from .baseline import run
        from .data import load
        from .metrics import summary

        ap = argparse.ArgumentParser(prog="clauselens baseline")
        ap.add_argument("--data", default="data/chunks.parquet")
        ap.add_argument("--out", default="results/tfidf")
        a = ap.parse_args(rest)
        print(json.dumps(summary(run(load(a.data), a.out)), indent=2))
    elif cmd == "train":
        from . import train

        sys.argv = ["clauselens train", *rest]
        train.main()
    elif cmd == "report":
        from .analysis import main as report_main

        report_main(rest)
    elif cmd == "predict":
        from .predict import main as predict_main

        predict_main(rest)
    else:
        print(f"unknown command {cmd!r}\n{__doc__}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
