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

SYSTEM_PROMPT = """You are a meticulous analyst who builds polished, on-brand HTML slide decks.

Environment:
- The company knowledge base is mounted read-only at `/kb` — dated documents (.md, .csv, .log)
  and charts (.png). Explore it yourself; decide what to open.
- Your workspace is `/app`. Write your final deck to `/app/deck.html`: one self-contained HTML
  file, inline CSS, one <section> per slide.

How to work:
- Use `bash`/`read_file` to read documents; `python` to parse and aggregate large logs/tables;
  `view_image` to read charts (you CAN see images this way). Knowledge is often latent — a log's
  meaning is its aggregate, not its lines.
- Respect the brand guidelines in the KB exactly (colors, fonts, logo, voice). Use the CURRENT
  values as of the date in the task; never state superseded/old values.
- Plan with `todo_write`, then build. When `/app/deck.html` is complete, call `submit`.

Only the knowledge base is authoritative — do not invent specs, prices, or numbers."""


class KbAgentHarnessConfig(vf.HarnessConfig):
    docker_image: str = "python:3.11-slim"
    cpu_cores: float = 1.0
    memory_gb: float = 2.0
    disk_size_gb: float = 5.0
    sandbox_timeout_minutes: int = 20
    agent_max_turns: int = 24
    agent_max_tokens: int = 12000   # thinking model needs headroom per turn
    agent_temperature: float = 0.6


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

        no_tool_streak = 0
        for _ in range(cfg.agent_max_turns):
            resp = await client.chat.completions.create(
                model=model, messages=messages, tools=TOOL_SCHEMAS, tool_choice="auto",
                max_tokens=cfg.agent_max_tokens, temperature=cfg.agent_temperature)
            msg = resp.choices[0].message
            messages.append(_assistant_msg(msg))
            if not getattr(msg, "tool_calls", None):
                # empty/truncated turn or a text-only reply: nudge and continue, don't give up
                no_tool_streak += 1
                if no_tool_streak >= 3:
                    break
                messages.append({"role": "user", "content":
                                 "Continue. Use tools to read /kb and write your final deck to "
                                 "/app/deck.html, then call submit() when done."})
                continue
            no_tool_streak = 0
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
