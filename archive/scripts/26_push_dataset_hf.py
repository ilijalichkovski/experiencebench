"""Push the 3,000 deck tasks to a PRIVATE HF dataset (ilijalichkovski/expbench-0).

Each task's `info` has heterogeneous nested fields (mixed-type lists, dicts), which breaks Arrow
schema inference, so we store the whole task record as a JSON STRING in a `data` column (+ flat
`task_name`/`split` for filtering). The env parses `data` back on load. Splits: HF `train` = train
tasks; HF `eval` = eval_retention + eval_control (the sub-split stays in each record's `split`).
"""
from __future__ import annotations

import glob
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TASKS = REPO / "environments" / "kb_presentation" / "kb_presentation" / "data" / "tasks"
HF_REPO = "ilijalichkovski/expbench-0"


def _load_env() -> None:
    env = REPO / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def main() -> int:
    _load_env()
    token = os.environ.get("HF_TOKEN")
    if not token:
        print("ERROR: HF_TOKEN not set"); return 1
    from datasets import Dataset, DatasetDict

    recs = [json.loads(Path(p).read_text()) for p in sorted(glob.glob(str(TASKS / "*.json")))]
    if not recs:
        print("ERROR: no task files found"); return 1

    def row(r: dict) -> dict:
        return {"task_name": r["task_name"], "split": r.get("split", "train"),
                "data": json.dumps(r, ensure_ascii=False)}

    train = [row(r) for r in recs if r.get("split") == "train"]
    ev = [row(r) for r in recs if str(r.get("split", "")).startswith("eval")]
    dd = DatasetDict({"train": Dataset.from_list(train), "eval": Dataset.from_list(ev)})
    print(f"pushing {len(train)} train + {len(ev)} eval = {len(recs)} tasks → {HF_REPO} (private)")
    dd.push_to_hub(HF_REPO, private=True, token=token)
    print("done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
