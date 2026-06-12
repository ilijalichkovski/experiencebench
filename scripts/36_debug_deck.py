"""Debug a single deck rollout: dump turn count, tool calls, and the tail of the transcript."""
from __future__ import annotations
import asyncio, json, sys
from pathlib import Path
REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "verifiers"))
sys.path.insert(0, str(REPO / "environments" / "kb_presentation"))
import verifiers as vf
from verifiers.types import ClientConfig
from verifiers.v1.model import ModelConfig
from kb_presentation.harness import KbAgentHarnessConfig, PROGRAM_FN, _program_value
DATA = REPO / "environments/kb_presentation/kb_presentation/data"

def _load_env():
    import os
    for line in (REPO / ".env").read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1); os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

async def main():
    _load_env()
    spec = json.loads((DATA / "tasks_deck/task_0001.json").read_text())
    info = dict(spec["info"]); info["instruction"] = spec["instruction"]
    cfg = KbAgentHarnessConfig().model_copy(update={
        "program": _program_value(PROGRAM_FN),
        "model": ModelConfig(name="Qwen/Qwen3-235B-A22B-Instruct-2507",
            client=ClientConfig(client_type="openai_chat_completions",
                api_base_url="https://api.pinference.ai/api/v1", api_key_var="PRIME_API_KEY"),
            sampling_args={"max_tokens": 12000, "temperature": 0.6})})
    harness = vf.Harness(config=cfg)
    task = vf.Task({"prompt": [{"role": "user", "content": spec["instruction"]}], "info": info, "answer": ""}).freeze()
    state = await harness.run(task)
    comp = state.get("completion") or []
    print("completion msgs:", len(comp), "| deck_html chars:", len(state.get("deck_html") or ""))
    tool_counts, write_paths = {}, []
    for m in comp:
        if not isinstance(m, dict): continue
        for tc in (m.get("tool_calls") or []):
            tc = json.loads(tc) if isinstance(tc, str) else tc
            fn = tc.get("function") if isinstance(tc.get("function"), dict) else tc
            name = fn.get("name"); tool_counts[name] = tool_counts.get(name, 0) + 1
            if name in ("write_file", "edit"):
                a = fn.get("arguments")
                try: a = json.loads(a) if isinstance(a, str) else a
                except Exception: a = {}
                write_paths.append(a.get("path"))
    print("tool counts:", tool_counts)
    print("write/edit paths:", write_paths)
    # last 2 assistant text messages
    texts = [m.get("content") for m in comp if isinstance(m, dict) and m.get("role") == "assistant" and m.get("content")]
    for t in texts[-2:]:
        print("--- assistant text (truncated) ---")
        print((t if isinstance(t, str) else json.dumps(t))[:1200])

asyncio.run(main())
