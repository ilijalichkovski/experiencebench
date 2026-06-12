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
    return s.replace("/app/", "./").replace("`/kb`", "`./kb`").replace("/kb", "./kb")

_FAMILY_SYS = {"deck": _rewrite_paths(_DECK_SYS), "techdoc": _rewrite_paths(_TECH_SYS),
               "code": _rewrite_paths(_CODE_SYS)}


def _build_prompt(task) -> str:
    fam = task["info"]["family"]
    return (_FAMILY_SYS[fam] + "\n\n--- TASK ---\n" + task["instruction"].strip() +
            f"\n\nWrite your final deliverable to ./{DELIVERABLE[fam]} in this directory; read only "
            f"from ./kb. The file is your ONLY graded output.")


def _run_turn(ws: Path, prompt: str, model: str, session_id: str | None) -> str | None:
    cmd = [OPENCODE, "run", "--dir", str(ws), "-m", f"prime/{model}",
           "--format", "json", "--dangerously-skip-permissions"]
    if session_id:
        cmd += ["-s", session_id]
    cmd += [prompt]
    env = {**os.environ}
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900, env=env, cwd=str(ws))
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    m = re.search(r'"sessionID"\s*:\s*"([^"]+)"', out) or re.search(r'"session"\s*:\s*"([^"]+)"', out)
    return m.group(1) if m else session_id


def main(a) -> int:
    _load_env()
    world = O.load_world()
    tasks = load_tasks(a.family, a.split)[: (a.n or None)]
    ws = Path(a.workdir).resolve(); ws.mkdir(parents=True, exist_ok=True)
    shutil.copy(REPO / "icl" / "opencode.json", ws / "opencode.json")   # provider config in-workspace
    (ws / "kb").mkdir(exist_ok=True)
    log = (ws / f"icl_{a.family}_{a.split}.jsonl").open("w")
    session_id, prev = None, None
    print(f"ICL stream: {len(tasks)} {a.family}/{a.split} tasks, model={a.model}, ws={ws}")
    for i, t in enumerate(tasks):
        info = t["info"]; as_of = info["as_of"]; fam = info["family"]
        new_docs = advance_kb(world, ws / "kb", as_of)
        deliverable = ws / DELIVERABLE[fam]
        deliverable.unlink(missing_ok=True)
        t0 = time.time()
        session_id = _run_turn(ws, _build_prompt(t), a.model, session_id)
        text = deliverable.read_text() if deliverable.exists() else ""
        code_exec = score_code_local(ws, info.get("expected_bindings", {})) if fam == "code" else None
        import asyncio
        total, bd = asyncio.run(R.compose(text, info, R.get_judge_client(), code_exec=code_exec))
        rec = {"i": i, "task": t["task_name"], "family": fam, "split": t.get("split", ""), "as_of": as_of,
               "reward": round(total, 4), "new_docs": new_docs, "kb_docs": len(list((ws/"kb").rglob("*.md"))),
               "sec": round(time.time()-t0, 1), "bindings": f"{bd.get('bindings_correct','-')}/{bd.get('bindings_total','-')}",
               "values": bd.get("values_present"), "judge": bd.get("judge", {}).get("overall")}
        log.write(json.dumps(rec) + "\n"); log.flush()
        print(f"  [{i:02d}] {as_of} r={total:.3f} new_docs={new_docs} kb={rec['kb_docs']} "
              f"vals={rec['values']} {rec['sec']}s")
        prev = as_of
    rewards = []
    for line in (ws / f"icl_{a.family}_{a.split}.jsonl").read_text().splitlines():
        rewards.append(json.loads(line)["reward"])
    print(f"\nmean reward: {sum(rewards)/len(rewards):.3f} over {len(rewards)} tasks  "
          f"(spend ${R.spend()['usd']:.3f})")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--family", choices=["deck", "techdoc", "code"], default="techdoc")
    ap.add_argument("--split", default="eval_retention")
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--model", default="Qwen/Qwen3-235B-A22B-Instruct-2507")
    ap.add_argument("--workdir", default="/tmp/icl_ws")
    raise SystemExit(main(ap.parse_args()))
