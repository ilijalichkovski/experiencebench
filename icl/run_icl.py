"""Lean in-context-learning (ICL) harness: stream an agent (OpenCode CLI) through the task sequence
in ONE persistent session, growing the KB on the filesystem as the schedule advances, scoring each
task with the SAME reward the RL env uses. This is the agentic / continual-in-context baseline to
compare against an RL-trained policy.

Design (minimal, no MCP/sandbox/condor): one workspace dir with a growing ./kb; per task, feed the
instruction to the persistent OpenCode session (it BLOCKS until the turn ends), read the deliverable
file, score it, log per-task reward. New KB docs appear as `as_of` increases; old ones persist, so
later tasks probe long-term memory. The agent protocol (workspace + prompt + deliverable + score) is
agent-agnostic — a Claude-Code adapter drops in by replacing `_run_turn`.

Usage:
  PRIME_API_KEY=... python icl/run_icl.py --family techdoc --split eval_retention --n 5
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "environments" / "kb_presentation"))

from kb_world import oracle as O
from kb_presentation import reward as R

DATA = REPO / "environments" / "kb_presentation" / "kb_presentation" / "data"
KB_SRC = DATA / "kb"
FAMILY_DIRS = {"deck": "tasks_deck", "techdoc": "tasks_techdoc", "code": "tasks_code"}
DELIVERABLE = {"deck": "deck.html", "techdoc": "DOC.md", "code": "solution.py"}
OPENCODE = os.environ.get("OPENCODE_BIN", str(Path.home() / ".opencode/bin/opencode"))


def _load_env():
    env = REPO / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def load_tasks(family: str, split: str):
    d = DATA / FAMILY_DIRS[family]
    rows = [json.loads(p.read_text()) for p in sorted(d.glob("*.json"))]
    rows = [r for r in rows if r.get("split") == split or (split == "eval" and r["split"].startswith("eval"))]
    rows.sort(key=lambda r: r["info"]["as_of"])     # curriculum / stream order
    return rows


# --- KB growth on schedule ---------------------------------------------------
def advance_kb(world, ws_kb: Path, as_of: str) -> int:
    """Copy in docs whose date <= as_of that aren't there yet (old docs persist)."""
    n = 0
    for d in world["documents"]:
        if d["date"] > as_of:
            continue
        src = DATA / d["path"]
        dst = ws_kb.parent / d["path"]            # ws/kb/...
        if src.exists() and not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(src, dst); n += 1
    # assets once
    adst = ws_kb.parent / "kb" / "assets"
    if (DATA / "assets").exists() and not adst.exists():
        shutil.copytree(DATA / "assets", adst, dirs_exist_ok=True)
    return n


# --- local code scorer (no Prime sandbox; ICL is self-contained) -------------
def score_code_local(ws: Path, expected: dict) -> dict:
    sol = ws / "solution.py"
    if not sol.exists():
        return {"exec_ok": False, "bindings": {}}
    extractor = REPO / "icl" / "_extract.py"
    extractor.write_text(
        "import json,runpy,sys\n"
        "paths=json.loads(sys.argv[1]); ns={}; ok=True\n"
        "try:\n ns=runpy.run_path(sys.argv[2])\nexcept Exception:\n ok=False\n"
        "def res(p):\n cur=ns\n for k in p.split('.'):\n  cur=cur[k] if isinstance(cur,dict) and k in cur else None\n  if cur is None: return None\n return cur\n"
        "out={}\n"
        "for p in paths:\n v=res(p)\n try: json.dumps(v)\n except Exception: v=str(v)\n out[p]=v\n"
        "print(json.dumps({'exec_ok':ok,'bindings':out}))\n")
    try:
        r = subprocess.run([sys.executable, str(extractor), json.dumps(list(expected)), str(sol)],
                           capture_output=True, text=True, timeout=20)
        return json.loads((r.stdout or "{}").strip().splitlines()[-1])
    except Exception:
        return {"exec_ok": False, "bindings": {}}


# --- OpenCode adapter (one persistent session) -------------------------------
# Reuse the RL harness' per-family system prompts so the ICL agent gets the SAME instructions (fair
# ICL-vs-RL comparison), with the sandbox paths rewritten to this workspace (/kb -> ./kb, /app -> .).
from kb_presentation.harness import SYSTEM_PROMPT as _DECK_SYS, TECHDOC_PROMPT as _TECH_SYS, \
    CODE_PROMPT as _CODE_SYS

def _rewrite_paths(s: str) -> str:
    # Single, non-overlapping pass: `/app/...` -> `./...`, `/app` -> `.`, and `/kb` -> `./kb`
    # (one regex sub so we never double-rewrite `./kb` into `../kb`).
    s = s.replace("/app/", "./").replace("/app", ".")
    return re.sub(r"/kb\b", "./kb", s)

_FAMILY_SYS = {"deck": _rewrite_paths(_DECK_SYS), "techdoc": _rewrite_paths(_TECH_SYS),
               "code": _rewrite_paths(_CODE_SYS)}


def _build_prompt(task) -> str:
    fam = task["info"]["family"]
    return (_FAMILY_SYS[fam] + "\n\n--- TASK ---\n" + task["instruction"].strip() +
            f"\n\nWrite your final deliverable to ./{DELIVERABLE[fam]} in this directory; read only "
            f"from ./kb. The file is your ONLY graded output.")


# Prime inference price for the agent model ($/1M tokens). OpenCode reports tokens but cost=0 for the
# custom Prime provider, so we price it ourselves. Qwen3-235B-A22B-Instruct-2507 = $0.10 in / $0.20 out.
PRICE_IN_PER_M = float(os.environ.get("ICL_PRICE_IN", "0.10"))
PRICE_OUT_PER_M = float(os.environ.get("ICL_PRICE_OUT", "0.20"))


def _sum_tokens(out: str) -> tuple[int, int]:
    """Sum input/output tokens across every LLM-call usage record in OpenCode's JSONL stream."""
    tin = tout = 0
    for mt in re.finditer(r'"tokens"\s*:\s*\{([^}]*)\}', out):
        body = mt.group(1)
        mi = re.search(r'"input"\s*:\s*(\d+)', body)
        mo = re.search(r'"output"\s*:\s*(\d+)', body)
        if mi:
            tin += int(mi.group(1))
        if mo:
            tout += int(mo.group(1))
    return tin, tout


def _run_turn(ws: Path, prompt: str, model: str, session_id: str | None) -> tuple[str | None, int, int]:
    cmd = [OPENCODE, "run", "--dir", str(ws), "-m", f"prime/{model}",
           "--format", "json", "--dangerously-skip-permissions"]
    if session_id:
        cmd += ["-s", session_id]
    cmd += [prompt]
    env = {**os.environ}
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900, env=env, cwd=str(ws))
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    m = re.search(r'"sessionID"\s*:\s*"([^"]+)"', out) or re.search(r'"session"\s*:\s*"([^"]+)"', out)
    tin, tout = _sum_tokens(proc.stdout or "")
    return (m.group(1) if m else session_id), tin, tout


def main(a) -> int:
    _load_env()
    world = O.load_world()
    tasks = load_tasks(a.family, a.split)[: (a.n or None)]
    ws = Path(a.workdir).resolve(); ws.mkdir(parents=True, exist_ok=True)
    shutil.copy(REPO / "icl" / "opencode.json", ws / "opencode.json")   # provider config in-workspace
    (ws / "kb").mkdir(exist_ok=True)
    log = (ws / f"icl_{a.family}_{a.split}.jsonl").open("w")
    session_id, prev = None, None
    tot_in = tot_out = 0
    judge0 = R.spend()["usd"]
    print(f"ICL stream: {len(tasks)} {a.family}/{a.split} tasks, model={a.model}, ws={ws}")
    for i, t in enumerate(tasks):
        info = t["info"]; as_of = info["as_of"]; fam = info["family"]
        new_docs = advance_kb(world, ws / "kb", as_of)
        deliverable = ws / DELIVERABLE[fam]
        deliverable.unlink(missing_ok=True)
        t0 = time.time()
        session_id, tin, tout = _run_turn(ws, _build_prompt(t), a.model, session_id)
        tot_in += tin; tot_out += tout
        text = deliverable.read_text() if deliverable.exists() else ""
        code_exec = score_code_local(ws, info.get("expected_bindings", {})) if fam == "code" else None
        import asyncio
        total, bd = asyncio.run(R.compose(text, info, R.get_judge_client(), code_exec=code_exec))
        agent_usd = (tin / 1e6) * PRICE_IN_PER_M + (tout / 1e6) * PRICE_OUT_PER_M
        rec = {"i": i, "task": t["task_name"], "family": fam, "split": t.get("split", ""), "as_of": as_of,
               "reward": round(total, 4), "new_docs": new_docs, "kb_docs": len(list((ws/"kb").rglob("*.md"))),
               "sec": round(time.time()-t0, 1), "bindings": f"{bd.get('bindings_correct','-')}/{bd.get('bindings_total','-')}",
               "values": bd.get("values_present"), "judge": bd.get("judge", {}).get("overall"),
               "tok_in": tin, "tok_out": tout, "agent_usd": round(agent_usd, 4)}
        log.write(json.dumps(rec) + "\n"); log.flush()
        print(f"  [{i:02d}] {as_of} r={total:.3f} kb={rec['kb_docs']} vals={rec['values']} "
              f"tok={tin//1000}k/{tout//1000}k ${agent_usd:.4f} {rec['sec']}s")
        prev = as_of
    rewards = [json.loads(l)["reward"] for l in
               (ws / f"icl_{a.family}_{a.split}.jsonl").read_text().splitlines()]
    n = len(rewards)
    judge_usd = R.spend()["usd"] - judge0
    agent_usd = (tot_in / 1e6) * PRICE_IN_PER_M + (tot_out / 1e6) * PRICE_OUT_PER_M
    per_task = (agent_usd + judge_usd) / max(n, 1)
    print(f"\nmean reward: {sum(rewards)/n:.3f} over {n} tasks")
    print(f"tokens: {tot_in/1e6:.2f}M in / {tot_out/1e6:.2f}M out  |  "
          f"agent ${agent_usd:.3f} + judge ${judge_usd:.3f} = ${agent_usd+judge_usd:.3f}")
    print(f"PER-TASK avg cost: ${per_task:.4f}")
    for label, count in [("per-family eval (45)", 45), ("per-family full (300)", 300),
                          ("all-families train stream (765)", 765), ("all 900 tasks", 900)]:
        print(f"  projected {label:34s}: ${per_task*count:7.2f}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--family", choices=["deck", "techdoc", "code"], default="techdoc")
    ap.add_argument("--split", default="eval_retention")
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--model", default="Qwen/Qwen3-235B-A22B-Instruct-2507")
    ap.add_argument("--workdir", default="/tmp/icl_ws")
    raise SystemExit(main(ap.parse_args()))
