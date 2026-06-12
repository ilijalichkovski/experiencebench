"""Push all three task families to the private HF dataset ilijalichkovski/expbench-1.

Flat columns task_name/split/family/as_of let the taskset pre-filter cheaply; the full task record
is stored as a JSON string in `data` (parsed on load). HF splits: train (all families' train rows) +
eval (eval_retention + eval_control).
"""
from __future__ import annotations

import glob
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "environments" / "kb_presentation" / "kb_presentation" / "data"
HF_REPO = "ilijalichkovski/expbench-1"
FAMILY_DIRS = {"deck": "tasks_deck", "techdoc": "tasks_techdoc", "code": "tasks_code"}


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

    train, ev = [], []
    for fam, d in FAMILY_DIRS.items():
        files = sorted(glob.glob(str(DATA / d / "*.json")))
        if not files:
            print(f"WARN: no tasks for {fam} ({d})"); continue
        for p in files:
            r = json.loads(Path(p).read_text())
            row = {"task_name": f"{fam}_{r['task_name']}", "split": r.get("split", "train"),
                   "family": r["info"].get("family", fam), "as_of": r["info"].get("as_of", ""),
                   "data": json.dumps(r, ensure_ascii=False)}
            (train if row["split"] == "train" else ev).append(row)
        print(f"  {fam}: {len(files)} tasks")

    dd = DatasetDict({"train": Dataset.from_list(train), "eval": Dataset.from_list(ev)})
    print(f"pushing {len(train)} train + {len(ev)} eval = {len(train)+len(ev)} tasks -> {HF_REPO} (private)")
    dd.push_to_hub(HF_REPO, private=True, token=token)
    print("done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
