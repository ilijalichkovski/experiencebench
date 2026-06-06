"""CP4 diagnosis: run open-book rollouts on representative tasks with 122B + claude-opus-4.8,
capture the FULL deterministic breakdown + judge + reward, and SAVE each rollout (deck +
transcript + breakdown) to runs/diagnose/ for inspection. Reveals whether the binary gate is
zeroing partial work vs genuine inability to aggregate, and whether a frontier model can do it.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "environments" / "kb_presentation"))

import verifiers as vf
from verifiers.types import ClientConfig

from kb_presentation.harness import KbAgentHarnessConfig, run_agent
from kb_presentation import reward as R

TASKS = REPO / "environments" / "kb_presentation" / "kb_presentation" / "data" / "tasks"
OUT = REPO / "runs" / "diagnose"
PRIME = "https://api.pinference.ai/api/v1"
DEFAULT_TASKS = ["task_083", "task_052", "task_093", "task_057"]
MODELS = ["Qwen/Qwen3.5-122B-A10B", "anthropic/claude-opus-4.8"]


async def diagnose(task_name: str, model: str, sem: asyncio.Semaphore) -> dict:
    spec = json.loads((TASKS / f"{task_name}.json").read_text())
    info = dict(spec["info"]); info.setdefault("instruction", spec["instruction"])
    cfg = KbAgentHarnessConfig(closed_book=False)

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
                break
            except Exception as e:  # noqa: BLE001
                if attempt == 2:
                    return {"task": task_name, "model": model, "error": str(e)[:200]}
                await asyncio.sleep(8 * (attempt + 1))
    deck = state.get("deck_html") or ""
    reward, det = await R.compose(deck, info, R.get_judge_client())
    j = det.get("judge", {"overall": 0.0})
    comp = state.get("completion") or []
    tools = {}
    for m in comp:
        for tc in (m.get("tool_calls") or []):
            tc = json.loads(tc) if isinstance(tc, str) else tc
            fn = tc.get("function") if isinstance(tc.get("function"), dict) else tc
            tools[fn.get("name")] = tools.get(fn.get("name"), 0) + 1
    mslug = model.replace("/", "_")
    rec = {"task": task_name, "model": model, "reward": round(reward, 3),
           "breakdown": {k: det[k] for k in ("gate", "det_score", "values_present", "values_hit",
                         "values_total", "stale_hits", "forbidden_hex_hit", "primary_present",
                         "assets_ok", "fabricated_assets", "length_ok", "deck_chars")},
           "judge": j, "tools_used": tools, "n_msgs": len(comp),
           "required_values": info["required_values"], "forbidden_values": info["forbidden_values"],
           "required_insights": info.get("required_insights", [])}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{task_name}__{mslug}.json").write_text(json.dumps({**rec, "deck_html": deck, "transcript": comp}, indent=2))
    return rec


async def main(task_names, conc) -> int:
    sem = asyncio.Semaphore(conc)
    jobs = [diagnose(t, m, sem) for t in task_names for m in MODELS]
    rows = await asyncio.gather(*jobs)
    print("\n=== diagnosis (open-book) ===")
    for r in rows:
        if "error" in r:
            print(f"  {r['task']} {r['model']}: ERROR {r['error']}"); continue
        b = r["breakdown"]
        print(f"\n{r['task']} | {r['model'].split('/')[-1]} | reward={r['reward']} msgs={r['n_msgs']} tools={r['tools_used']}")
        print(f"   gate={b['gate']} det={b['det_score']} values={b['values_hit']}/{b['values_total']} "
              f"stale={b['stale_hits']} hex={b['forbidden_hex_hit']} primary={b['primary_present']} "
              f"assets_ok={b['assets_ok']} fab={b['fabricated_assets']} len={b['deck_chars']}")
        print(f"   judge={ {k: r['judge'].get(k) for k in ('coverage','correctness','on_brand','structure','overall')} }")
    print(f"\nsaved full rollouts to {OUT.relative_to(REPO)}/")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", nargs="*", default=DEFAULT_TASKS)
    ap.add_argument("--concurrency", type=int, default=4)
    a = ap.parse_args()
    raise SystemExit(asyncio.run(main(a.tasks, a.concurrency)))
