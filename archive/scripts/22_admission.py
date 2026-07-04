"""CP4 admission: certify each task is novel + learnable + trainable, in single-task isolation.

Per task, scored with the env reward (graded compose):
  1. novel    : frontier CLOSED-book (empty /kb) reward < TAU_LOW
  2. learnable: frontier OPEN-book   reward > TAU_HIGH
  3. trainable: 9B OPEN-book pass@k > pass@1  (some-but-not-saturated success; reported even if weak)

Frontier = deepseek-v4-pro for text tasks, kimi-k2.6 (multimodal) for tasks that require a chart KI.
Closed-book uses fewer turns (it will fail anyway). Concurrent + per-rollout retry (Prime 502s).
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

DATA = REPO / "environments" / "kb_presentation" / "kb_presentation" / "data"
TASKS = DATA / "tasks"
PRIME = "https://api.pinference.ai/api/v1"
# Frontier choice (see ADR D34, revised twice):
#  - deepseek-v4-pro: over-explores (bash/read for 40 turns), never writes /app/deck.html → reward ~0.
#  - kimi-k2.6: does not emit OpenAI tool_calls in this harness → empty decks → reward ~0.
#  - claude-opus-4.8: tool-calls + writes decks reliably, incl. chart tasks (task_083=1.0) → the one
#    working agentic frontier. Pricier ($15/$75 Mtok), so use sparingly. FLAGGED for review.
FRONTIER_TEXT = FRONTIER_CHART = "anthropic/claude-opus-4.8"
TARGET = "Qwen/Qwen3.5-9B"
TAU_LOW, TAU_HIGH, TAU_SUCCESS = 0.30, 0.60, 0.55
OPEN_TURNS, CLOSED_TURNS = 40, 15

_KI_MOD = {k: v.get("modality") for k, v in json.loads((DATA / "world.json").read_text())["knowledge_items"].items()}


def needs_chart(spec: dict) -> bool:
    return any(_KI_MOD.get(k) == "chart" for k in spec["info"]["requires_kis"])


async def rollout(spec: dict, model: str, closed: bool, max_turns: int, sem: asyncio.Semaphore) -> float:
    info = dict(spec["info"]); info.setdefault("instruction", spec["instruction"])
    cfg = KbAgentHarnessConfig(closed_book=closed, agent_max_turns=max_turns)

    async def program(task, state):
        return await run_agent(task, state, cfg)

    async with sem:
        for attempt in range(3):
            try:
                h = vf.Harness(program=program, client=ClientConfig(
                    client_type="openai_chat_completions", api_base_url=PRIME,
                    api_key_var="PRIME_API_KEY"), model=model, max_turns=max_turns)
                task = vf.Task({"prompt": [{"role": "user", "content": spec["instruction"]}],
                               "info": info, "answer": ""}).freeze()
                state = await h.run(task)
                total, _ = await R.compose(state.get("deck_html") or "", info, R.get_judge_client())
                return total
            except Exception as e:  # noqa: BLE001
                if attempt == 2:
                    print(f"  rollout failed ({model} closed={closed}): {type(e).__name__}: {str(e)[:100]}")
                    return 0.0
                await asyncio.sleep(8 * (attempt + 1))
    return 0.0


async def main(n: int, k: int, conc: int, seed: int, tag: str, no_frontier: bool) -> int:
    specs = [json.loads(p.read_text()) for p in sorted(TASKS.glob("*.json"))]
    random.Random(seed).shuffle(specs)
    if n:
        specs = specs[:n]
    sem = asyncio.Semaphore(conc)
    t0 = time.time()

    async def per_task(spec):
        # 9B-centric mode (no_frontier): claude frontier costs ~$7-8/open rollout → prohibitive at
        # scale (deepseek/kimi don't function as agents here). Certify with the TARGET itself:
        # novelty from 9B closed-book, learnable+trainable from 9B open-book pass@k.
        if no_frontier:
            res = await asyncio.gather(
                rollout(spec, TARGET, True, CLOSED_TURNS, sem),
                *[rollout(spec, TARGET, False, OPEN_TURNS, sem) for _ in range(k)])
            c, ns = res[0], res[1:]
            o = max(ns) if ns else 0.0
            frontier = TARGET
        else:
            frontier = FRONTIER_CHART if needs_chart(spec) else FRONTIER_TEXT
            res = await asyncio.gather(
                rollout(spec, frontier, True, CLOSED_TURNS, sem),
                rollout(spec, frontier, False, OPEN_TURNS, sem),
                *[rollout(spec, TARGET, False, OPEN_TURNS, sem) for _ in range(k)])
            c, o, ns = res[0], res[1], res[2:]
        succ = sum(1 for x in ns if x >= TAU_SUCCESS)
        if no_frontier:  # learnable proven by the target itself reaching TAU_HIGH at least once
            flags = {"novel": c < TAU_LOW, "learnable": max(ns) > TAU_HIGH if ns else False,
                     "trainable": succ >= 1}
        else:
            flags = {"novel": c < TAU_LOW, "learnable": o > TAU_HIGH,
                     "trainable": 0 < succ < k or (succ >= 1 and ns[0] < TAU_SUCCESS)}
        return {"task": spec["task_name"], "frontier": frontier.split("/")[-1], "chart": needs_chart(spec),
                "closed": round(c, 3), "open": round(o, 3), "p9b": [round(x, 2) for x in ns],
                "succ9b": succ, **flags, "admit": all(flags.values())}

    rows = await asyncio.gather(*[per_task(s) for s in specs])
    print(f"\n=== admission [{tag}] ({len(specs)} tasks, k={k}, {time.time()-t0:.0f}s) ===")
    for r in rows:
        print(f"  {r['task']:9s} {'CH' if r['chart'] else '  '} closed={r['closed']:.2f} open={r['open']:.2f} "
              f"9b={r['p9b']} [{'N' if r['novel'] else '.'}{'L' if r['learnable'] else '.'}"
              f"{'T' if r['trainable'] else '.'}]{' ADMIT' if r['admit'] else ''}")
    N = len(rows)
    print(f"\nnovel={sum(r['novel'] for r in rows)}/{N} learnable={sum(r['learnable'] for r in rows)}/{N} "
          f"trainable={sum(r['trainable'] for r in rows)}/{N} ADMITTED={sum(r['admit'] for r in rows)}/{N}")
    print(f"mean closed={sum(r['closed'] for r in rows)/N:.3f} mean open={sum(r['open'] for r in rows)/N:.3f}")
    sp = R.spend()
    print(f"SPEND this run: ${sp['usd']:.3f} over {sp['calls']} model calls "
          f"(~${sp['usd']/max(N,1):.3f}/task)")
    (REPO / "runs").mkdir(exist_ok=True)
    (REPO / "runs" / f"admission_{tag}.json").write_text(json.dumps(rows, indent=2))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--concurrency", type=int, default=8)
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--tag", default="calib")
    ap.add_argument("--no-frontier", action="store_true",
                    help="9B-centric admission: certify novelty + learnability + trainability from "
                         "the target alone (skip the costly claude frontier).")
    a = ap.parse_args()
    raise SystemExit(asyncio.run(main(a.n, a.k, a.concurrency, a.seed, a.tag, a.no_frontier)))
