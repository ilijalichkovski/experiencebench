"""CP4 admission: certify each task is novel + learnable + trainable, in single-task isolation.

Per task, 3 checks (scored with the env reward = deterministic gate x anchored judge):
  1. novel    : 122B CLOSED-book (empty /kb) reward < tau_low
  2. learnable: 122B OPEN-book   reward > tau_high
  3. trainable: 9B OPEN-book pass@k > pass@1  (some-but-not-saturated success → RL gradient)

Runs rollouts concurrently with per-rollout retry (Prime 502s). Calibrate on a subset first
(--n), then run the full set. Reports per-task flags + the admission band + cost note.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import random
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "environments" / "kb_presentation"))

import verifiers as vf
from verifiers.types import ClientConfig

from kb_presentation.harness import KbAgentHarnessConfig, run_agent
from kb_presentation import reward as R

TASKS = REPO / "environments" / "kb_presentation" / "kb_presentation" / "data" / "tasks"
PRIME = "https://api.pinference.ai/api/v1"
M122, M9B = "Qwen/Qwen3.5-122B-A10B", "Qwen/Qwen3.5-9B"
TAU_LOW, TAU_HIGH, TAU_SUCCESS = 0.30, 0.70, 0.60


async def score(deck: str, info: dict) -> float:
    det = R.deterministic(deck, info)
    if not det["gate"]:
        return 0.15 * det["det_score"]
    j = await R.judge(deck, info, info.get("instruction", ""), R.get_judge_client())
    return 0.4 * det["det_score"] + 0.6 * float(j.get("overall", 0.0))


async def rollout(spec: dict, model: str, closed: bool, sem: asyncio.Semaphore) -> float:
    info = dict(spec["info"]); info.setdefault("instruction", spec["instruction"])
    cfg = KbAgentHarnessConfig(closed_book=closed)

    async def program(task, state):
        return await run_agent(task, state, cfg)

    async with sem:
        for attempt in range(3):
            try:
                h = vf.Harness(program=program, client=ClientConfig(
                    client_type="openai_chat_completions", api_base_url=PRIME,
                    api_key_var="PRIME_API_KEY"), model=model, max_turns=cfg.agent_max_turns)
                task = vf.Task({"prompt": [{"role": "user", "content": spec["instruction"]}],
                               "info": info, "answer": ""}).freeze()
                state = await h.run(task)
                return await score(state.get("deck_html") or "", info)
            except Exception as e:  # noqa: BLE001
                if attempt == 2:
                    print(f"  rollout failed ({model} closed={closed}): {type(e).__name__}: {str(e)[:120]}")
                    return 0.0
                await asyncio.sleep(8 * (attempt + 1))
    return 0.0


async def main(n: int, k: int, conc: int, seed: int) -> int:
    specs = [json.loads(p.read_text()) for p in sorted(TASKS.glob("*.json"))]
    random.Random(seed).shuffle(specs)
    specs = specs[:n]
    sem = asyncio.Semaphore(conc)
    t0 = time.time()

    async def per_task(spec):
        closed = rollout(spec, M122, True, sem)
        openbk = rollout(spec, M122, False, sem)
        nine = [rollout(spec, M9B, False, sem) for _ in range(k)]
        res = await asyncio.gather(closed, openbk, *nine)
        c, o, ns = res[0], res[1], res[2:]
        succ = sum(1 for x in ns if x >= TAU_SUCCESS)
        flags = {"novel": c < TAU_LOW, "learnable": o > TAU_HIGH,
                 "trainable": 0 < succ < k or (succ >= 1 and ns[0] < TAU_SUCCESS)}
        admit = all(flags.values())
        return {"task": spec["task_name"], "closed122": round(c, 3), "open122": round(o, 3),
                "p9b": [round(x, 2) for x in ns], "succ9b": succ, **flags, "admit": admit}

    rows = await asyncio.gather(*[per_task(s) for s in specs])
    print(f"\n=== admission ({n} tasks, k={k}, {time.time()-t0:.0f}s) ===")
    for r in rows:
        print(f"  {r['task']:9s} closed={r['closed122']:.2f} open={r['open122']:.2f} "
              f"9b={r['p9b']} succ={r['succ9b']}/{k} "
              f"[{'N' if r['novel'] else '.'}{'L' if r['learnable'] else '.'}"
              f"{'T' if r['trainable'] else '.'}] {'ADMIT' if r['admit'] else ''}")
    nov = sum(r["novel"] for r in rows); lrn = sum(r["learnable"] for r in rows)
    trn = sum(r["trainable"] for r in rows); adm = sum(r["admit"] for r in rows)
    print(f"\nnovel={nov}/{n} learnable={lrn}/{n} trainable={trn}/{n} ADMITTED={adm}/{n}")
    print(f"mean closed122={sum(r['closed122'] for r in rows)/n:.3f}  "
          f"mean open122={sum(r['open122'] for r in rows)/n:.3f}")
    (REPO / "runs").mkdir(exist_ok=True)
    (REPO / "runs" / "admission_calib.json").write_text(json.dumps(rows, indent=2))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=24)
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--concurrency", type=int, default=8)
    ap.add_argument("--seed", type=int, default=3)
    a = ap.parse_args()
    raise SystemExit(asyncio.run(main(a.n, a.k, a.concurrency, a.seed)))
