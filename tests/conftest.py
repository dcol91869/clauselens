import json
import random

import pandas as pd
import pytest

KEYS = {
    "Governing Law": "This Agreement is governed by the laws of {place} and the parties submit to its courts.",
    "Change Of Control": "Any change of control of {party} shall be deemed an assignment under this Agreement.",
    "Anti-Assignment": "{party} shall not assign or transfer this Agreement without prior written consent.",
    "Cap On Liability": "{party}'s aggregate liability shall not exceed the fees paid in the prior twelve months.",
    "Audit Rights": "{party} may inspect and audit the books and records on reasonable notice.",
}
FILLER = [
    "The parties have executed this Agreement as of the date first written above.",
    "Capitalised terms have the meanings given in Schedule A.",
    "Notices must be in writing and delivered by hand or email to the address in Schedule B.",
    "This page is intentionally left blank.",
    "Headings are for convenience only and do not affect interpretation.",
]


def make_contract(rng: random.Random) -> tuple[str, list[tuple[int, int, str]]]:
    parts, spans, pos = [], [], 0
    lines = [
        (t.format(place=rng.choice(["Victoria", "Ontario", "Delaware"]), party=rng.choice(["Supplier", "Customer"])), k)
        for k, t in KEYS.items()
        if rng.random() < 0.8
    ]
    lines += [(f, None) for f in rng.sample(FILLER, 4)]
    rng.shuffle(lines)
    for i, (text, label) in enumerate(lines):
        line = f"{i + 1}. {text}"
        if label:
            s = pos + line.index(text)
            spans.append((s, s + len(text), label))
        parts.append(line)
        pos += len(line) + 2
    return "\n\n".join(parts), spans


def cuad_json(contracts: list[tuple[str, str, list]]) -> dict:
    data = []
    for title, text, spans in contracts:
        qas = {}
        for s, e, lab in spans:
            qas.setdefault(lab, []).append({"text": text[s:e], "answer_start": s})
        data.append(
            {
                "title": title,
                "paragraphs": [
                    {
                        "context": text,
                        "qas": [
                            {"id": f"{title}__{lab}", "question": lab, "answers": a, "is_impossible": False}
                            for lab, a in qas.items()
                        ],
                    }
                ],
            }
        )
    return {"version": "test", "data": data}


@pytest.fixture(scope="session")
def mini_cuad(tmp_path_factory):
    rng = random.Random(0)
    contracts = [(f"C{i:03d}", *make_contract(rng)) for i in range(60)]
    d = tmp_path_factory.mktemp("cuad")
    (d / "CUADv1.json").write_text(json.dumps(cuad_json(contracts)))
    (d / "test.json").write_text(json.dumps(cuad_json(contracts[:12])))
    return d


@pytest.fixture(scope="session")
def mini_df(mini_cuad) -> pd.DataFrame:
    from clauselens.data import build

    return build(mini_cuad, val_frac=0.15)
