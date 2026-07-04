"""Task-quality calibration (NOT continual learning): per task, in single-task isolation, score two
INDEPENDENT OpenCode rollouts with the env reward (reward.compose):

  1. NOVELTY     — closed-book: empty ./kb (no knowledge dependencies)        -> expect LOW reward
  2. LEARNABILITY— open-targeted: ./kb = ONLY the docs this task depends on    -> expect HIGH reward

Well-formed iff NOVEL (closed < TAU_LOW: unguessable without the KB) AND LEARNABLE (open > TAU_HIGH:
solvable when handed exactly its dependencies) — the ADR-0001 D8/D24/D30 admission protocol, run
through the OpenCode harness with the strong Qwen model. Each rollout = a FRESH session + workspace
(no cross-task context). Per-task deps = the docs holding the task's `requires_kis` (KI->doc_ids);
deck also gets the brand guide + assets.

Resilience: every rollout is wrapped (timeout/exception -> empty deliverable, never crashes the run);
each gets an ISOLATED OpenCode store (XDG_DATA_HOME) so any concurrency is SQLite-safe; results stream
to a JSONL so a crash loses at most the in-flight rollouts; --resume skips already-scored (task,cond)
and RECOVERS any deliverable already written on disk (from a prior run) instead of re-running it.

Usage:
  PRIME_API_KEY=... python icl/run_calibration.py --concurrency 12 --tag full
"""
from __future__ import annotations

import argparse
import asyncio
import glob
import json
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "environments" / "kb_presentation"))

from kb_world import oracle as O  # noqa: E402
from kb_presentation import reward as R  # noqa: E402
from icl.run_icl import (  # noqa: E402
    DATA, DELIVERABLE, FAMILY_DIRS, OPENCODE, _build_prompt, _load_env, _sum_tokens,
    score_code_local, PRICE_IN_PER_M, PRICE_OUT_PER_M,
)

TAU_LOW, TAU_HIGH = 0.30, 0.60          # ADR D30 admission bands
OPENCODE_JSON = REPO / "icl" / "opencode.json"
RECOVER_GLOB = "/tmp/calib/sh*"         # prior run's workspaces (deliverables to salvage)


def _docs_index(world: dict) -> tuple[dict, dict]:
    return ({d["doc_id"]: d for d in world["documents"]}, world["knowledge_items"])


def build_dep_kb(world_docs: dict, ki: dict, task: dict, ws: Path) -> int:
    """Populate ws/kb with ONLY the docs the task's required KIs live in (+ brand/assets for deck)."""
    (ws / "kb").mkdir(parents=True, exist_ok=True)
    doc_ids: set[str] = set()
    for k in task["info"].get("requires_kis", []):
        doc_ids |= set(ki.get(k, {}).get("doc_ids", []))
    n = 0
    for d in doc_ids:
        doc = world_docs.get(d)
        if doc and (DATA / doc["path"]).exists():
            dst = ws / doc["path"]
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(DATA / doc["path"], dst); n += 1
    if task["info"].get("family") == "deck":                       # deck needs brand scaffolding
        for b in (DATA / "kb" / "brand").glob("*.md"):
            dst = ws / "kb" / "brand" / b.name
            dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy(b, dst)
        if (DATA / "assets").exists():
            shutil.copytree(DATA / "assets", ws / "kb" / "assets", dirs_exist_ok=True)
    return n


def _recovered_ws(family: str, task_name: str, cond: str) -> Path | None:
    """Find a prior workspace whose deliverable was already written (salvage it, don't re-run)."""
    deliv = DELIVERABLE[family]
    for base in sorted(glob.glob(f"{RECOVER_GLOB}/{family}/{task_name}_{cond}")):
        p = Path(base) / deliv
        if p.exists() and p.stat().st_size > 0:
            return Path(base)
    return None


def _fresh_turn(ro: dict, model: str, timeout: int) -> tuple[Path, int, int]:
    """Blocking + resilient: build workspace/KB, run ONE fresh isolated OpenCode session."""
    ws = ro["ws"]; ws.mkdir(parents=True, exist_ok=True)
    shutil.copy(OPENCODE_JSON, ws / "opencode.json")
    (ws / "kb").mkdir(exist_ok=True)
    if ro["cond"] == "open":
        build_dep_kb(ro["world_docs"], ro["ki"], ro["task"], ws)
    deliv = ws / DELIVERABLE[ro["family"]]
    deliv.unlink(missing_ok=True)
    import os as _os
    env = {**_os.environ, "XDG_DATA_HOME": str(ws / ".ocdata")}    # isolated SQLite per rollout
    cmd = [OPENCODE, "run", "--dir", str(ws), "-m", f"prime/{model}",
           "--format", "json", "--dangerously-skip-permissions", _build_prompt(ro["task"])]
    out = ""
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env, cwd=str(ws))
        out = proc.stdout or ""
    except Exception:                                              # timeout / crash -> empty, never raise
        out = ""
    tin, tout = _sum_tokens(out)
    return ws, tin, tout


async def _handle(ro, sem, lock, model, timeout, results_path, loop, ex) -> None:
    async with sem:                               # bound BOTH the opencode turn AND the judge call
        rec = _recovered_ws(ro["family"], ro["task"]["task_name"], ro["cond"])
        if rec is not None:
            ws, tin, tout, recovered = rec, 0, 0, True
        else:
            ws, tin, tout = await loop.run_in_executor(ex, _fresh_turn, ro, model, timeout)
            recovered = False
        deliv = ws / DELIVERABLE[ro["family"]]
        text = deliv.read_text() if deliv.exists() else ""
        info = ro["task"]["info"]
        ce = score_code_local(ws, info.get("expected_bindings", {})) if ro["family"] == "code" else None
        total, bd = await R.compose(text, info, R.get_judge_client(), code_exec=ce)
    row = {"task": ro["task"]["task_name"], "family": ro["family"], "cond": ro["cond"],
           "as_of": info["as_of"], "reward": round(float(total), 4),
           "values": bd.get("values_present"), "recovered": recovered, "tin": tin, "tout": tout}
    async with lock:
        with open(results_path, "a") as f:
            f.write(json.dumps(row) + "\n")


def _breakdown(results_path: Path, fams: list[str]) -> None:
    by_task: dict[tuple, dict] = {}
    for line in results_path.read_text().splitlines():
        r = json.loads(line)
        e = by_task.setdefault((r["family"], r["task"]), {"family": r["family"], "as_of": r["as_of"]})
        e[r["cond"]] = r["reward"]
    rows = []
    for (fam, name), e in by_task.items():
        if "closed" not in e or "open" not in e:
            continue
        novel, learn = e["closed"] < TAU_LOW, e["open"] > TAU_HIGH
        rows.append({"task": name, "family": e["family"], "closed": e["closed"], "open": e["open"],
                     "novel": novel, "learnable": learn, "good": novel and learn})
    N = len(rows)
    print(f"\n=== calibration breakdown ({N} fully-scored tasks) ===")
    for fam in fams:
        fr = [r for r in rows if r["family"] == fam]
        if not fr:
            continue
        nf = len(fr)
        print(f"[{fam:8s}] n={nf:3d}  mean closed={sum(r['closed'] for r in fr)/nf:.3f}  "
              f"mean open={sum(r['open'] for r in fr)/nf:.3f}  "
              f"novel={sum(r['novel'] for r in fr)}/{nf}  "
              f"learnable={sum(r['learnable'] for r in fr)}/{nf}  GOOD={sum(r['good'] for r in fr)}/{nf}")
    print(f"[TOTAL   ] n={N:3d}  novel={sum(r['novel'] for r in rows)}/{N}  "
          f"learnable={sum(r['learnable'] for r in rows)}/{N}  GOOD={sum(r['good'] for r in rows)}/{N}")
    # leakers: not novel (reward leaks closed-book) or not learnable (can't solve with its deps)
    leak = [r for r in rows if not r["novel"]]
    hard = [r for r in rows if not r["learnable"]]
    if leak:
        print(f"\nNON-NOVEL (closed>={TAU_LOW}, reward leaks without KB) — {len(leak)}:")
        for r in sorted(leak, key=lambda x: -x["closed"])[:25]:
            print(f"  {r['task']:12s} {r['family']:8s} closed={r['closed']:.3f} open={r['open']:.3f}")
    if hard:
        print(f"\nNOT-LEARNABLE (open<={TAU_HIGH} even with deps) — {len(hard)}:")
        for r in sorted(hard, key=lambda x: x["open"])[:25]:
            print(f"  {r['task']:12s} {r['family']:8s} closed={r['closed']:.3f} open={r['open']:.3f}")


async def main(a) -> int:
    _load_env()
    world = O.load_world()
    world_docs, ki = _docs_index(world)
    fams = a.families.split(",") if a.families else ["deck", "techdoc", "code"]
    wsroot = Path(a.workdir).resolve(); wsroot.mkdir(parents=True, exist_ok=True)
    results = REPO / "runs" / f"calibration_{a.tag}.jsonl"
    results.parent.mkdir(exist_ok=True)

    done: set[tuple[str, str, str]] = set()
    if results.exists() and a.resume:
        for line in results.read_text().splitlines():
            r = json.loads(line); done.add((r["family"], r["task"], r["cond"]))
    elif results.exists():
        results.unlink()

    rollouts = []
    for fam in fams:
        d = DATA / FAMILY_DIRS[fam]
        tasks = sorted(d.glob("*.json"))
        for p in tasks:
            t = json.loads(p.read_text())
            for cond in ("closed", "open"):
                if (fam, t["task_name"], cond) in done:
                    continue
                rollouts.append({"task": t, "family": fam, "cond": cond, "world_docs": world_docs,
                                 "ki": ki, "ws": wsroot / fam / f"{t['task_name']}_{cond}"})
    print(f"calibration: {len(rollouts)} rollouts to do (resume skipped {len(done)}), "
          f"model={a.model}, conc={a.concurrency}")
    t0 = time.time()
    sem = asyncio.Semaphore(a.concurrency)
    lock = asyncio.Lock()
    loop = asyncio.get_event_loop()
    with ThreadPoolExecutor(max_workers=a.concurrency) as ex:
        await asyncio.gather(*[_handle(ro, sem, lock, a.model, a.timeout, results, loop, ex)
                               for ro in rollouts])
    print(f"done in {time.time()-t0:.0f}s")

    _breakdown(results, fams)
    rows = [json.loads(l) for l in results.read_text().splitlines()]
    tin = sum(r["tin"] for r in rows); tout = sum(r["tout"] for r in rows)
    agent = tin / 1e6 * PRICE_IN_PER_M + tout / 1e6 * PRICE_OUT_PER_M
    print(f"\nfresh tokens {tin/1e6:.2f}M in / {tout/1e6:.2f}M out  |  agent ${agent:.3f} + "
          f"judge ${R.spend()['usd']:.3f}  ({sum(1 for r in rows if r['recovered'])} recovered from disk)")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--families", default="")
    ap.add_argument("--model", default="Qwen/Qwen3-235B-A22B-Instruct-2507")
    ap.add_argument("--concurrency", type=int, default=12)
    ap.add_argument("--timeout", type=int, default=480)
    ap.add_argument("--tag", default="full")
    ap.add_argument("--resume", action="store_true", default=True)
    ap.add_argument("--no-resume", dest="resume", action="store_false")
    ap.add_argument("--workdir", default="/tmp/calib_rerun")
    raise SystemExit(asyncio.run(main(ap.parse_args())))
