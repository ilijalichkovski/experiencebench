"""CP3: full standalone run of the multimodal log+chart task (q1_incident_review).

Exercises the real run_agent loop (sandbox + 8 tools incl. python aggregation over the 13MB
log and view_image on the uptime chart), then scores with the full reward. Avoids prime eval's
flaky preflight while running the identical harness code path.
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "environments" / "kb_presentation"))

import verifiers as vf
from verifiers.types import ClientConfig

from kb_presentation.harness import KbAgentHarnessConfig, run_agent
from kb_presentation import reward as R

TASK = REPO / "environments/kb_presentation/kb_presentation/data/tasks/q1_incident_review.json"


async def main() -> None:
    spec = json.loads(TASK.read_text())
    info = dict(spec["info"]); info["instruction"] = spec["instruction"]
    cfg = KbAgentHarnessConfig()

    async def program(task, state):
        return await run_agent(task, state, cfg)

    harness = vf.Harness(
        program=program,
        client=ClientConfig(client_type="openai_chat_completions",
                            api_base_url="https://api.pinference.ai/api/v1",
                            api_key_var="PRIME_API_KEY"),
        model="Qwen/Qwen3.5-9B", max_turns=cfg.agent_max_turns)

    task = vf.Task({"prompt": [{"role": "user", "content": spec["instruction"]}],
                    "info": info, "answer": ""}).freeze()
    state = await harness.run(task)

    comp = state.get("completion") or []
    tools_used = {}
    for m in comp:
        if isinstance(m, dict):
            for tc in (m.get("tool_calls") or []):
                tc = json.loads(tc) if isinstance(tc, str) else tc
                fn = tc.get("function") if isinstance(tc.get("function"), dict) else tc
                tools_used[fn.get("name")] = tools_used.get(fn.get("name"), 0) + 1
    deck = state.get("deck_html") or ""
    det = R.deterministic(deck, info)
    j = await R.judge(deck, info, info["instruction"], R.get_judge_client()) if det["gate"] else {"overall": 0.0}
    total = 0.4 * det["det_score"] + 0.6 * float(j.get("overall", 0)) if det["gate"] else 0.15 * det["det_score"]

    print("=== multimodal task: q1_incident_review ===")
    print("completion msgs:", len(comp))
    print("tools used:", tools_used)
    print("required_values:", info["required_values"])
    print("deck_chars:", det["deck_chars"], "| values_present:", det["values_present"],
          "| stale:", det["stale_hits"], "| gate:", det["gate"])
    print("judge:", {k: j.get(k) for k in ("coverage", "correctness", "on_brand", "structure", "overall")})
    print("TOTAL REWARD: %.3f" % total)
    print("view_image used:", "view_image" in tools_used, "| python used:", "python" in tools_used)


if __name__ == "__main__":
    asyncio.run(main())
