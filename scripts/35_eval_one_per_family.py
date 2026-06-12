"""Per-family end-to-end validation: run ONE real rollout for deck/techdoc/code through the actual
v1 harness (sandbox + tools + per-family deliverable), then score with the real reward. Confirms the
harness writes the right deliverable name per family and (code) executes solution.py + extracts
bindings. This is the gate before re-pushing the env.

Usage: PRIME_API_KEY=... python scripts/35_eval_one_per_family.py [--model M] [--families deck,code]
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "verifiers"))
sys.path.insert(0, str(REPO / "environments" / "kb_presentation"))

import verifiers as vf
from verifiers.types import ClientConfig
from verifiers.v1.model import ModelConfig

from kb_presentation.harness import KbAgentHarnessConfig, PROGRAM_FN, _program_value
from kb_presentation import reward as R

DATA = REPO / "environments/kb_presentation/kb_presentation/data"
FAMILY_DIRS = {"deck": "tasks_deck", "techdoc": "tasks_techdoc", "code": "tasks_code"}


def _load_env() -> None:
    env = REPO / ".env"
    if env.exists():
        import os
        for line in env.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _pick(family: str) -> dict:
    d = DATA / FAMILY_DIRS[family]
    files = sorted(d.glob("*.json"))
    # prefer a multi-KI task (deeper recombination) to exercise more values
    for p in files:
        spec = json.loads(p.read_text())
        if len(spec["info"].get("requires_kis", [])) >= 2:
            return spec
    return json.loads(files[0].read_text())


async def run_family(family: str, model: str, cfg: KbAgentHarnessConfig) -> dict:
    spec = _pick(family)
    info = dict(spec["info"]); info["instruction"] = spec["instruction"]

    hcfg = cfg.model_copy(update={
        "program": _program_value(PROGRAM_FN),
        "model": ModelConfig(
            name=model,
            client=ClientConfig(client_type="openai_chat_completions",
                                api_base_url="https://api.pinference.ai/api/v1",
                                api_key_var="PRIME_API_KEY"),
            sampling_args={"max_tokens": 12000, "temperature": 0.6}),
    })
    harness = vf.Harness(config=hcfg)

    task = vf.Task({"prompt": [{"role": "user", "content": spec["instruction"]}],
                   "info": info, "answer": ""}).freeze()
    state = await harness.run(task)

    deliverable = state.get("deck_html") or ""
    code_exec = state.get("code_exec")
    total, bd = await R.compose(deliverable, info, R.get_judge_client(), code_exec=code_exec)
    return {
        "family": family, "task": spec["task_name"], "as_of": info["as_of"],
        "requires_kis": len(info.get("requires_kis", [])),
        "deliverable_chars": len(deliverable),
        "reward": round(float(total), 4),
        "values_present": bd.get("values_present"),
        "sections_present": bd.get("sections_present"),
        "code_exec_ok": bd.get("code_exec_ok"),
        "bindings": f"{bd.get('bindings_correct','-')}/{bd.get('bindings_total','-')}",
        "judge": bd.get("judge", {}).get("overall"),
        "expected_deliverable": info.get("deliverable_path"),
    }


async def main(a) -> int:
    _load_env()
    cfg = KbAgentHarnessConfig()
    fams = a.families.split(",") if a.families else ["deck", "techdoc", "code"]
    results = []
    for fam in fams:
        print(f"\n=== rollout: {fam} (model={a.model}) ===", flush=True)
        try:
            r = await run_family(fam, a.model, cfg)
            results.append(r)
            print(json.dumps(r, indent=2))
        except Exception as e:
            import traceback; traceback.print_exc()
            results.append({"family": fam, "error": str(e)})
    print("\n===== SUMMARY =====")
    for r in results:
        if "error" in r:
            print(f"  {r['family']:8s} ERROR {r['error']}")
        else:
            print(f"  {r['family']:8s} reward={r['reward']:.3f} chars={r['deliverable_chars']:5d} "
                  f"vals={r['values_present']} sec={r['sections_present']} "
                  f"exec_ok={r['code_exec_ok']} bind={r['bindings']} judge={r['judge']}")
    print(f"\nspend ${R.spend()['usd']:.3f}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen3-235B-A22B-Instruct-2507")
    ap.add_argument("--families", default="")
    raise SystemExit(asyncio.run(main(ap.parse_args())))
