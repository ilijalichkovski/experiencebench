"""CP4 split: build a retention-probing train/eval split over the ADMITTED tasks.

The headline goal is cross-task (later cross-env) retention: knowledge surfaced while training on
one task, probed on a held-out task. So the eval set is deliberately two-flavoured:

  - RETENTION probes : every KI the eval task needs is ALSO exercised by >=1 TRAIN task. The model
                       saw the fact during training (different task) -> can it recall + reuse it?
  - SINGLE-USE controls: the eval task's KI(s) appear in NO train task. Never trained -> baseline.
                       Retention is real only if probe accuracy >> control accuracy.

We hold out ~20%. A task is a clean CONTROL only if all its KIs are unique to it among admitted
tasks (holding it out removes those KIs from train entirely). A task is a RETENTION probe only if
every KI it needs is shared with another admitted task (so train still covers it). We then verify
train covers every retention-probe KI.

Input  : runs/admission_<tag>.json (rows with admit=True) + task files (info.requires_kis)
Output : environments/kb_presentation/kb_presentation/data/splits.json + stats to stdout.
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "environments" / "kb_presentation" / "kb_presentation" / "data"
TASKS = DATA / "tasks"


def kis_of(task_name: str) -> set[str]:
    spec = json.loads((TASKS / f"{task_name}.json").read_text())
    return set(spec["info"].get("requires_kis", []) or [])


def main(tag: str, eval_frac: float, seed: int) -> int:
    rows = json.loads((REPO / "runs" / f"admission_{tag}.json").read_text())
    admitted = [r["task"] for r in rows if r.get("admit")]
    rng = random.Random(seed)
    rng.shuffle(admitted)

    ki_tasks: dict[str, list[str]] = {}
    for t in admitted:
        for ki in kis_of(t):
            ki_tasks.setdefault(ki, []).append(t)
    ki_freq = {ki: len(ts) for ki, ts in ki_tasks.items()}

    target_eval = max(1, round(len(admitted) * eval_frac))
    n_control = target_eval // 2
    n_retention = target_eval - n_control

    eval_control, eval_retention = [], []
    for t in admitted:
        kis = kis_of(t)
        if not kis:
            continue
        # CONTROL: every KI of t is unique to t among admitted
        if len(eval_control) < n_control and all(ki_freq.get(ki, 0) <= 1 for ki in kis):
            eval_control.append(t)
        # RETENTION: every KI of t is shared (appears in >=2 admitted tasks)
        elif len(eval_retention) < n_retention and all(ki_freq.get(ki, 0) >= 2 for ki in kis):
            eval_retention.append(t)

    held = set(eval_control) | set(eval_retention)
    train = [t for t in admitted if t not in held]

    # verify: every retention-probe KI is still covered by >=1 train task (no leakage the wrong way)
    train_kis = set().union(*(kis_of(t) for t in train)) if train else set()
    bad = [t for t in eval_retention if not kis_of(t).issubset(train_kis)]
    # demote any retention probe whose KIs aren't all in train (move to train; pick a replacement none)
    for t in bad:
        eval_retention.remove(t)
        train.append(t)
    # control sanity: a control KI must NOT be in train
    leaked_controls = [t for t in eval_control if kis_of(t) & train_kis]
    for t in leaked_controls:
        eval_control.remove(t)
        train.append(t)

    out = {
        "tag": tag, "seed": seed, "n_admitted": len(admitted),
        "train": sorted(train),
        "eval_retention": sorted(eval_retention),
        "eval_control": sorted(eval_control),
    }
    (DATA / "splits.json").write_text(json.dumps(out, indent=2))

    print(f"=== retention split [{tag}] ({len(admitted)} admitted) ===")
    print(f"  train          : {len(train)}")
    print(f"  eval_retention : {len(eval_retention)}  (KIs also trained -> recall+reuse probe)")
    print(f"  eval_control   : {len(eval_control)}  (KIs never trained -> baseline)")
    if bad:
        print(f"  (demoted {len(bad)} retention candidates whose KIs weren't fully in train)")
    if leaked_controls:
        print(f"  (demoted {len(leaked_controls)} controls whose KIs leaked into train)")
    # retention-probe detail: which train tasks share each probe's KI
    print("\n  retention probes -> shared KI -> # train tasks carrying it:")
    for t in sorted(eval_retention):
        for ki in sorted(kis_of(t)):
            n_tr = sum(1 for x in train if ki in kis_of(x))
            print(f"    {t}: {ki} (in {n_tr} train tasks)")
    print(f"\n  total distinct KIs across admitted: {len(ki_freq)}; "
          f"shared (>=2 tasks): {sum(1 for v in ki_freq.values() if v >= 2)}")
    print(f"  wrote {DATA / 'splits.json'}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="full_9bcentric")
    ap.add_argument("--eval-frac", type=float, default=0.20)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    raise SystemExit(main(a.tag, a.eval_frac, a.seed))
