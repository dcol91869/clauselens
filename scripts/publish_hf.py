"""Publish a trained clauselens model to the Hugging Face Hub and deploy the demo Space.

Run by .github/workflows/publish.yml. Expects the training artefact unpacked in ./artefact
(model/ + metrics.json) and these environment variables:

    HF_TOKEN      Hugging Face write token
    MODEL_NAME    run name, e.g. distilroberta-base
    HF_USER       Hugging Face user or organisation
    DEPLOY_SPACE  "true" to create/update <HF_USER>/clauselens
    RUN_URL       link to the training run, recorded in the model card
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

from huggingface_hub import HfApi
from huggingface_hub.errors import HfHubHTTPError

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "artefact"


def model_card(model_id: str, base_model: str, metrics: dict, run_url: str) -> str:
    card = (ROOT / "docs" / "MODEL_CARD.md").read_text()
    name = model_id.split("/")[-1]
    card = re.sub(r"^base_model: .*$", f"base_model: {base_model}", card, count=1, flags=re.M)
    card = re.sub(r"^# clauselens-.*$", f"# {name}", card, count=1, flags=re.M)
    s = metrics.get("summary", metrics)
    card += (
        "\n## This upload\n"
        f"- Training run: {run_url}\n"
        f"- Test chunk micro-F1 {s['micro_f1']:.3f}, macro-F1 {s['macro_f1']:.3f}, "
        f"contract-level F1 {s['contract_f1']:.3f}, contract-level recall {s['contract_recall']:.3f}\n"
        "- Weights are safetensors; per-class decision thresholds are in `thresholds.json`.\n"
    )
    return card


def main() -> int:
    token = os.environ.get("HF_TOKEN")
    if not token:
        print("HF_TOKEN secret is not set", file=sys.stderr)
        return 1
    name = os.environ["MODEL_NAME"]
    user = os.environ["HF_USER"]
    run_url = os.environ.get("RUN_URL", "")
    model_dir = ART / "model"
    metrics = json.loads((ART / "metrics.json").read_text())
    base_model = json.loads((model_dir / "config.json").read_text()).get("_name_or_path", name)

    api = HfApi(token=token)
    who = api.whoami()["name"]
    print(f"authenticated as {who}")

    model_id = f"{user}/clauselens-{name}"
    api.create_repo(model_id, repo_type="model", exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        for f in model_dir.iterdir():
            if f.suffix in {".bin", ".pt", ".pth", ".pkl"}:
                continue  # publish safetensors only
            shutil.copy2(f, stage / f.name)
        shutil.copy2(ART / "metrics.json", stage / "metrics.json")
        (stage / "README.md").write_text(model_card(model_id, base_model, metrics, run_url))
        api.upload_folder(
            folder_path=str(stage),
            repo_id=model_id,
            commit_message=f"clauselens {name}: test micro-F1 {metrics['summary']['micro_f1']:.3f}",
        )
    print(f"model: https://huggingface.co/{model_id}")

    space_ok = False
    if os.environ.get("DEPLOY_SPACE", "true").lower() == "true":
        space_id = f"{user}/clauselens"
        try:
            api.create_repo(space_id, repo_type="space", space_sdk="gradio", exist_ok=True)
            api.add_space_variable(space_id, "MODEL_ID", model_id)
            api.upload_folder(
                folder_path=str(ROOT / "app"),
                repo_id=space_id,
                repo_type="space",
                commit_message=f"Deploy clauselens demo with {model_id}",
            )
            space_ok = True
            print(f"space: https://huggingface.co/spaces/{space_id}")
        except HfHubHTTPError as e:
            if e.response is not None and e.response.status_code == 402:
                # Hugging Face requires a PRO plan to host Gradio Spaces on free CPU hardware.
                print("::warning::Space not deployed: this Hugging Face account needs PRO to host a Gradio Space")
            else:
                raise

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as fh:
            fh.write(f"Model: https://huggingface.co/{model_id}\n\n")
            if space_ok:
                fh.write(f"Demo: https://huggingface.co/spaces/{user}/clauselens\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
