"""Custom multimodal harness program (v1, verifiers 0.1.14 function API).

We pass our own agent loop as `Harness(program=...)`. It runs host-side (policy calls go
through `state.get_client`, captured for RL) and owns a Prime Sandbox directly (create →
upload KB → 8-tool loop → read deck → delete). This is the only way to feed chart images to
the model; prebuilt harnesses are text-only.
"""
from __future__ import annotations

import io
import json
import tarfile
import time
from pathlib import Path

import verifiers as vf

from .tools import TOOL_SCHEMAS, ToolCtx, exec_tool

DATA = Path(__file__).resolve().parent / "data"
KB_DIR = DATA / "kb"
ASSETS_DIR = DATA / "assets"
WORKDIR = "/app"
DECK_PATH = "/app/deck.html"

SYSTEM_PROMPT = """You are an autonomous analyst agent at Orveon Robotics. Your job is to build a
polished, on-brand HTML slide deck that answers the user's task, using ONLY the company's internal
knowledge base. You operate by calling tools — every response you make is a tool call.

Knowledge base:
- Mounted read-only at `/kb`: dated documents (`.md`, `.csv`, `.log`) and charts (`.png`).
- It is the ONLY authoritative source. Never invent specs, prices, names, or numbers; if you need a
  fact, find it in `/kb`.
- Knowledge is often LATENT: a 13 MB log's meaning is an aggregate (e.g. how many failures, top
  cause), not its individual lines; a chart's meaning is the comparison/trend it shows. You must
  derive these yourself.
- The KB evolves over time. Use the value that is CURRENT as of the date in the task; do not state
  superseded/older values.

Workspace & deliverable:
- Your workspace is `/app`. Write your final answer to `/app/deck.html`: a single self-contained
  HTML file (inline CSS), one `<section>` per slide. Follow the brand guidelines in the KB exactly
  (colors, fonts, logo, voice).

Tools:
- `bash` — shell in the workspace (ls, grep, find, cat, wc, run python3 …) to explore `/kb` and run scripts.
- `read_file` — read a text file (paged) — docs, specs, csv, logs.
- `python` — persistent Python session; use it to parse and AGGREGATE large logs/tables.
- `view_image` — view a chart `.png` (it is rendered so you can read its contents).
- `write_file` / `edit` — create and revise `/app/deck.html`.
- `todo_write` — maintain a short plan/checklist as you work.
- `submit` — call this once `/app/deck.html` is complete; it ends the episode.

Recommended workflow: explore `/kb` → plan with `todo_write` → read the relevant documents and
derive any needed aggregates (with `python`) and chart facts (with `view_image`) → write
`/app/deck.html` → verify it → `submit`.

Manage your turn budget: do NOT over-explore. Once you have the needed facts, WRITE
`/app/deck.html` early (you can refine it afterward), and make sure you `write_file` the deck and
call `submit` before you run out of turns — a partial, submitted deck is far better than none."""


class KbAgentHarnessConfig(vf.HarnessConfig):
    docker_image: str = "python:3.11-slim"
    cpu_cores: float = 1.0
    memory_gb: float = 2.0
    disk_size_gb: float = 5.0
    sandbox_timeout_minutes: int = 20
    agent_max_turns: int = 40
    agent_max_tokens: int = 12000   # thinking model needs headroom per turn
    agent_temperature: float = 0.6
    closed_book: bool = False       # admission: skip KB upload (sandbox /kb stays empty)


def _build_kb_tar() -> bytes:
    """Tar the agent-visible KB (docs + assets) — NOT the oracle (world.json/_oracle)."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        if KB_DIR.exists():
            for p in sorted(KB_DIR.iterdir()):
                if p.is_file():
                    tar.add(p, arcname=p.name)
        if ASSETS_DIR.exists():
            for p in sorted(ASSETS_DIR.iterdir()):
                if p.is_file():
                    tar.add(p, arcname=f"assets/{p.name}")
    return buf.getvalue()


def _assistant_msg(msg) -> dict:
    out: dict = {"role": "assistant", "content": msg.content or ""}
    if getattr(msg, "tool_calls", None):
        out["tool_calls"] = [
            {"id": tc.id, "type": "function",
             "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
            for tc in msg.tool_calls
        ]
    return out


async def run_agent(task: vf.Task, state: vf.State, cfg: "KbAgentHarnessConfig") -> vf.State:
    from prime_sandboxes import AsyncSandboxClient, CreateSandboxRequest

    client = state.get_client(api="chat")
    model = state.get_model()

    sb = AsyncSandboxClient()
    sid = None
    try:
        sb_obj = await sb.create(CreateSandboxRequest(
            name=f"kb-deck-{int(time.time()*1000)%10**9}", docker_image=cfg.docker_image,
            start_command="tail -f /dev/null", cpu_cores=cfg.cpu_cores, memory_gb=cfg.memory_gb,
            disk_size_gb=cfg.disk_size_gb, timeout_minutes=cfg.sandbox_timeout_minutes,
            network_access=False))
        sid = sb_obj.id
        await sb.wait_for_creation(sid)
        await sb.execute_command(sandbox_id=sid, command=f"mkdir -p /kb {WORKDIR}")
        if not cfg.closed_book:            # closed-book admission leaves /kb empty
            import os as _os
            import tempfile as _tmp
            with _tmp.NamedTemporaryFile(suffix=".tar.gz", delete=False) as _tf:
                _tf.write(_build_kb_tar())
                _tar_local = _tf.name
            try:
                await sb.upload_file(sid, "/tmp/kb.tar.gz", _tar_local)
            finally:
                _os.unlink(_tar_local)
            await sb.execute_command(sandbox_id=sid, command="tar xzf /tmp/kb.tar.gz -C /kb")

        ctx = ToolCtx(sb=sb, sid=sid, workdir=WORKDIR, deck_path=DECK_PATH)
        messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}, *list(task["prompt"])]
        n_prefix = len(messages)

        # Qwen3.5 thinking-mode emits tool calls as XML inside the reasoning block, which the
        # server leaves unparsed (tool_calls=null) -> dead turns. Disabling thinking fixes it
        # (llama.cpp#20837). Qwen-only kwarg; other providers (e.g. Claude) must not receive it.
        extra = ({"extra_body": {"chat_template_kwargs": {"enable_thinking": False}}}
                 if "qwen3.5" in (model or "").lower() else {})
        for _ in range(cfg.agent_max_turns):
            resp = await client.chat.completions.create(
                model=model, messages=messages, tools=TOOL_SCHEMAS, tool_choice="auto",
                max_tokens=cfg.agent_max_tokens, temperature=cfg.agent_temperature, **extra)
            msg = resp.choices[0].message
            messages.append(_assistant_msg(msg))
            if not getattr(msg, "tool_calls", None):
                break  # standard tool-loop: no tool call ends the rollout (honest signal)
            images: list[str] = []
            done = False
            for tc in msg.tool_calls:
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except Exception:
                    args = {}
                res = await exec_tool(tc.function.name, args, ctx)
                messages.append({"role": "tool", "tool_call_id": tc.id, "content": res.content})
                images.extend(res.images)
                done = done or res.done
            if images:  # Prime rejects images in tool messages → deliver as a user message
                messages.append({"role": "user",
                                 "content": [{"type": "image_url", "image_url": {"url": u}} for u in images]})
            if done:
                break

        deck = ""
        try:
            r = await sb.execute_command(sandbox_id=sid, command=f"cat {DECK_PATH} 2>/dev/null | head -c 200000")
            deck = r.stdout or ""
        except Exception:
            pass
        state["deck_html"] = deck
        state["todos"] = ctx.todos
        state["completion"] = messages[n_prefix:]
    finally:
        if sid:
            try:
                await sb.delete(sid)
            except Exception:
                pass
        try:
            await sb.aclose()
        except Exception:
            pass
    return state


def load_harness(config: vf.HarnessConfig | None = None) -> vf.Harness:
    cfg = config if isinstance(config, KbAgentHarnessConfig) else KbAgentHarnessConfig(config) \
        if config is not None else KbAgentHarnessConfig()

    async def program(task: vf.Task, state: vf.State) -> vf.State:
        return await run_agent(task, state, cfg)

    return vf.Harness(program=program, system_prompt=SYSTEM_PROMPT, max_turns=cfg.agent_max_turns)
