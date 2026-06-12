"""Custom multimodal harness program (verifiers v1 class API).

Prime's hosted runtime uses the v1 `Taskset`/`Harness` API. We provide a custom agent loop as a
`program` (a module-level fn referenced by `ProgramConfig(fn=...)`), run on the base `vf.Harness`.
The loop drives the policy via `runtime.submit_model_request` (captured for RL), owns a Prime
Sandbox directly (create → upload KB → 7-tool loop → read `/app/deck.html` → delete), and attaches
chart images as a following user message (the only way to feed images to the model).
"""
from __future__ import annotations

import io
import json
import tarfile
import time
from pathlib import Path

import verifiers as vf
from verifiers.types import Tool, ToolMessage, UserMessage

from .tools import TOOL_SCHEMAS, ToolCtx, exec_tool

PROGRAM_FN = "kb_presentation.harness:kb_agent_program"

DATA = Path(__file__).resolve().parent / "data"
KB_DIR = DATA / "kb"
ASSETS_DIR = DATA / "assets"
WORKDIR = "/app"
DECK_PATH = "/app/deck.html"

# sandbox spec (fixed for training; closed-book admission is a separate offline path)
DOCKER_IMAGE = "python:3.11-slim"
CPU_CORES = 1.0
MEMORY_GB = 2.0
DISK_GB = 5.0
SANDBOX_TIMEOUT_MIN = 20
DEFAULT_MAX_TURNS = 30   # balance: enough turns for the agent to write a deck (signal) vs speed/cost
# The hosted-training policy serving is text-only; injecting base64 image messages breaks the
# trajectory (non-serializable / no sampling_args). Keep rollouts text-only for training.
ATTACH_IMAGES = False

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

Your deliverable is the file `/app/deck.html`. When it is complete, simply stop calling tools.

Recommended workflow: explore `/kb` → plan with `todo_write` → read the relevant documents and
derive any needed aggregates (with `python`) and chart facts (with `view_image`) → write
`/app/deck.html` → verify and refine it.

IMPORTANT — your ONLY deliverable is the file `/app/deck.html`. Analysis alone is worthless: you
MUST `write_file` the deck. Do not over-explore — once you have the key facts (often within the
first several turns), write a first COMPLETE draft of `/app/deck.html`, then refine it. A partial
saved deck is far better than none; a deck you only describe in chat does not count."""

_KB_INTRO = """You are an autonomous analyst agent at Orveon Robotics. You work ONLY from the company's
internal knowledge base, mounted read-only at `/kb` (dated `.md`/`.csv`/`.log` documents). It is the
ONLY authoritative source — never invent specs, prices, versions, names, or numbers; find every fact
in `/kb`. The KB evolves over time: use the value CURRENT as of the date in the task; do NOT state
superseded/older values. Tools: `bash`, `read_file`, `python`, `write_file`, `edit`, `todo_write`."""

TECHDOC_PROMPT = _KB_INTRO + """

Your job: write a STRUCTURED Markdown technical document to `/app/DOC.md` that answers the task. It
MUST include every required section as a Markdown heading, and state the CURRENT specs/versions/
fault-codes verbatim from `/kb`. Be complete, accurate, and well-structured.

Your ONLY deliverable is `/app/DOC.md`. Explore `/kb`, find the current values, then `write_file` a
complete `/app/DOC.md`. A document you only describe in chat does not count — you MUST write the file."""

CODE_PROMPT = _KB_INTRO + """

Your job: write a Python file to `/app/solution.py` that defines a dict named `catalog` where
`catalog[entity_id][attribute]` is the CURRENT value read from `/kb`, for exactly the (entity,
attribute) entries the task lists. Use the canonical entity_ids and attribute names as written in the
task. The file must be valid Python that runs without error (a CI step imports `catalog` and checks
the values against ground truth). Do NOT invent values — read each from `/kb`.

Your ONLY deliverable is `/app/solution.py`. Explore `/kb`, recall the current values, then
`write_file` the complete module. Code you only describe in chat does not count."""

# per-family: (deliverable_path, system_prompt). The state slot "deck_html" is reused as the generic
# deliverable-text channel for ALL families (keeps a single reward + the prime-rl state schema intact).
FAMILY_DELIVERABLE = {
    "deck":    ("/app/deck.html",   SYSTEM_PROMPT),
    "techdoc": ("/app/DOC.md",      TECHDOC_PROMPT),
    "code":    ("/app/solution.py", CODE_PROMPT),
}

# fixed extractor: exec the agent's solution.py in the sandbox, resolve each expected dotted path,
# print JSON of {path: value}. The agent only supplies `catalog`; this harness code does the checking.
_CODE_EXTRACTOR = r'''
import json, runpy, sys
paths = json.loads(sys.argv[1])
ns = {}
exec_ok = True
try:
    ns = runpy.run_path("/app/solution.py")
except Exception as e:
    exec_ok = False
def resolve(p):
    cur = ns
    for part in p.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, dict):
            # allow string keys that look numeric/mismatched
            return None, False
        else:
            return None, False
    return cur, True
out = {}
for p in paths:
    v, ok = resolve(p)
    try:
        json.dumps(v)
    except Exception:
        v = str(v)
    out[p] = v if ok else None
print(json.dumps({"exec_ok": exec_ok, "bindings": out}))
'''


class KbAgentHarnessConfig(vf.HarnessConfig):
    """Execution settings. max_turns defaults to 40 (the agent's hard turn cap)."""
    max_turns: int = DEFAULT_MAX_TURNS


def _build_kb_tar() -> bytes:
    """Tar the agent-visible KB (docs + assets), preserving the folder hierarchy."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        if KB_DIR.exists():
            for p in sorted(KB_DIR.rglob("*")):
                if p.is_file():
                    tar.add(p, arcname=str(p.relative_to(KB_DIR)))
        if ASSETS_DIR.exists():
            for p in sorted(ASSETS_DIR.rglob("*")):
                if p.is_file():
                    tar.add(p, arcname=f"assets/{p.relative_to(ASSETS_DIR)}")
    return buf.getvalue()


def _tool_defs() -> list[Tool]:
    out = []
    for s in TOOL_SCHEMAS:
        fn = s["function"]
        out.append(Tool(name=fn["name"], description=fn.get("description", ""),
                           parameters=fn["parameters"], strict=False))
    return out


def _is_empty(msg) -> bool:
    if getattr(msg, "tool_calls", None):
        return False
    c = getattr(msg, "content", None)
    return not (c and str(c).strip())


def _get_runtime(state):
    """The runtime is reached from `state` (the program is injected only task + state)."""
    if hasattr(state, "_runtime"):
        return state._runtime()
    from verifiers.v1.runtime import load_runtime_from_state
    return load_runtime_from_state(state)


async def kb_agent_program(task: vf.Task, state: vf.State) -> vf.State:
    """The agent loop: drives the policy via runtime.submit_model_request, owns a sandbox."""
    from prime_sandboxes import AsyncSandboxClient, CreateSandboxRequest
    from verifiers.utils.message_utils import normalize_messages
    from verifiers.v1.utils.endpoint_utils import assistant_completion_from_messages
    from verifiers.v1.utils.json_utils import json_args

    runtime = _get_runtime(state)
    tool_defs = _tool_defs()
    state["deck_html"] = ""   # generic deliverable-text slot (present even if the rollout errors)

    info = dict(task["info"]) if "info" in task else {}
    family = info.get("family", "deck")
    deck_path, sys_prompt = FAMILY_DELIVERABLE.get(family, FAMILY_DELIVERABLE["deck"])
    deck_name = deck_path.rsplit("/", 1)[-1]

    messages = [
        *normalize_messages([{"role": "system", "content": sys_prompt}]),
        *normalize_messages(state.get("prompt", []), field_name="state.prompt"),
    ]
    # mode="json" so every value is JSON-native (state is asserted JSON-serializable in training)
    prompt_messages = [m.model_dump(mode="json", exclude_none=True) for m in messages]

    def sync_completion() -> None:
        rendered = [m.model_dump(mode="json", exclude_none=True) for m in messages]
        comp = assistant_completion_from_messages(prompt_messages, rendered)
        state["completion"] = json.loads(json.dumps(comp, default=str))   # force JSON-serializable

    import asyncio as _asyncio
    import os as _os
    import tempfile as _tmp

    sb = AsyncSandboxClient()
    sid = None
    try:
        # Best-effort sandbox setup with retries. On failure we proceed sandbox-less: tools then
        # return errors but the agent STILL makes model requests. A rollout with zero model requests
        # produces sampling_args=None and crashes prime-rl's interleave_rollout at training time
        # (eval tolerates it, training does not) — so every rollout must reach the model loop.
        for _attempt in range(3):
            try:
                sb_obj = await sb.create(CreateSandboxRequest(
                    name=f"kb-deck-{int(time.time() * 1000) % 10**9}", docker_image=DOCKER_IMAGE,
                    start_command="tail -f /dev/null", cpu_cores=CPU_CORES, memory_gb=MEMORY_GB,
                    disk_size_gb=DISK_GB, timeout_minutes=SANDBOX_TIMEOUT_MIN, network_access=False))
                sid = sb_obj.id
                await sb.wait_for_creation(sid)
                await sb.execute_command(sandbox_id=sid, command=f"mkdir -p /kb {WORKDIR}")
                with _tmp.NamedTemporaryFile(suffix=".tar.gz", delete=False) as _tf:
                    _tf.write(_build_kb_tar())
                    _tar_local = _tf.name
                try:
                    await sb.upload_file(sid, "/tmp/kb.tar.gz", _tar_local)
                finally:
                    _os.unlink(_tar_local)
                await sb.execute_command(sandbox_id=sid, command="tar xzf /tmp/kb.tar.gz -C /kb")
                break
            except Exception:
                sid = None
                if _attempt < 2:
                    await _asyncio.sleep(3 * (_attempt + 1))

        ctx = ToolCtx(sb=sb, sid=sid, workdir=WORKDIR, deck_path=DECK_PATH)
        deck_written = False
        no_act = 0
        turn = 0
        try:
            max_turns = state.get_max_turns(DEFAULT_MAX_TURNS) or DEFAULT_MAX_TURNS
        except Exception:
            max_turns = DEFAULT_MAX_TURNS
        if sid is None:        # sandbox failed: tools all error, so end fast (still ≥1 model request)
            max_turns = min(max_turns, 3)
        while turn < max_turns:   # hard cap (don't rely on the runtime to enforce max_turns)
            turn += 1
            try:
                # always make the FIRST model request so a rollout never has zero requests
                # (zero requests -> sampling_args=None -> crashes training interleave); stops from turn 2+
                if turn > 1 and await runtime.is_completed(task, state):
                    break
            except Exception:
                pass
            # exactly ONE model request per turn (matches the reference loop; multiple requests
            # per turn corrupt the trajectory -> sampling_args=None in interleave_rollout).
            response = await runtime.submit_model_request(messages, task, state, tool_defs=tool_defs)
            msg = response.message
            messages.append(msg)
            sync_completion()

            tcs = list(getattr(msg, "tool_calls", None) or [])
            if not tcs:
                if deck_written:
                    break
                no_act += 1
                if no_act >= 4:
                    break
                continue
            no_act = 0
            images: list[str] = []
            for tc in tcs:
                try:
                    args = json_args(tc.arguments)
                except Exception:
                    args = {}
                res = await exec_tool(tc.name, args, ctx)
                messages.append(ToolMessage(tool_call_id=tc.id, content=res.content))
                images.extend(res.images)
                if tc.name in ("write_file", "edit") and deck_name in str(args.get("path", "")):
                    deck_written = True
            sync_completion()
            if images:
                if ATTACH_IMAGES:   # multimodal: deliver the chart as a user-role image message
                    messages.append(UserMessage(
                        content=[{"type": "image_url", "image_url": {"url": u}} for u in images]))
                else:               # text-only training: tell the agent the chart isn't viewable
                    messages.append(UserMessage(content=(
                        "[charts cannot be rendered in this session — rely on the underlying "
                        "data files in /kb instead]")))
                sync_completion()

        deck = ""
        try:
            r = await sb.execute_command(
                sandbox_id=sid, command=f"cat {deck_path} 2>/dev/null | head -c 200000")
            deck = r.stdout or ""
        except Exception:
            pass
        state["deck_html"] = deck

        # code family: execute the agent's solution.py in the sandbox + extract the bindings,
        # while the sandbox ctx is still live (no second sandbox at reward time).
        if family == "code" and sid is not None:
            try:
                import base64 as _b64
                paths = list((info.get("expected_bindings") or {}).keys())
                b64 = _b64.b64encode(_CODE_EXTRACTOR.encode()).decode()
                await sb.execute_command(
                    sandbox_id=sid,
                    command=f"printf %s {b64} | base64 -d > /tmp/_extract.py")
                pj = __import__("shlex").quote(json.dumps(paths))
                r = await sb.execute_command(
                    sandbox_id=sid, command=f"cd /app && python3 /tmp/_extract.py {pj} 2>/dev/null")
                state["code_exec"] = json.loads((r.stdout or "{}").strip().splitlines()[-1])
            except Exception:
                state["code_exec"] = {"exec_ok": False, "bindings": {}}
    except Exception:
        # The program must NEVER raise: a rollout that errors yields a malformed RolloutOutput
        # (sampling_args=None) that crashes prime-rl's interleave_rollout at training time.
        pass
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
    # prime-rl extracts TOP-LEVEL state["sampling_args"]/["trajectory"] as required columns, but the
    # runtime keeps sampling_args under state["runtime"]. Mirror it up so interleave_rollout doesn't
    # see None (output["sampling_args"]["temperature"]).
    try:
        rt = state.get("runtime") or {}
        if not state.get("sampling_args") and isinstance(rt, dict) and rt.get("sampling_args"):
            state["sampling_args"] = rt["sampling_args"]
        if not state.get("sampling_args"):
            state["sampling_args"] = {"temperature": 0.6, "max_tokens": 12000}
    except Exception:
        pass
    return state


def _program_value(fn_ref: str):
    """Return a program spec the runtime accepts, across verifiers variants (ProgramConfig vs dict)."""
    try:
        return vf.ProgramConfig(fn=fn_ref)          # lazy export on the runtime's verifiers
    except Exception:
        pass
    try:
        from verifiers.v1.program import ProgramConfig
        return ProgramConfig(fn=fn_ref)
    except Exception:
        return {"fn": fn_ref}                        # Mapping form (compile_program accepts it)


def load_harness(config: KbAgentHarnessConfig | None = None) -> vf.Harness:
    cfg = config if config is not None else KbAgentHarnessConfig()
    if getattr(cfg, "max_turns", -1) is None or cfg.max_turns <= 0:
        cfg = cfg.model_copy(update={"max_turns": DEFAULT_MAX_TURNS})
    cfg = cfg.model_copy(update={"program": _program_value(PROGRAM_FN)})
    return vf.Harness(config=cfg)
