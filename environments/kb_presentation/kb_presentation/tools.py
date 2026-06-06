"""The agent's 8 tools, executed against a Prime Sandbox.

Design: the harness loop calls `exec_tool(name, args, ctx)`; each returns a `ToolResult`
with the text that becomes the `role=tool` message, optional `images` (data URLs appended
as a following `role=user` message — Prime rejects images inside tool messages), and `done`
(set by `submit`). Everything operates over one sandbox filesystem, treated uniformly:
text via bash/read_file, images via view_image.
"""
from __future__ import annotations

import base64
import shlex
from dataclasses import dataclass, field
from typing import Any

MAX_OUT = 6000  # truncate tool output to keep context sane


@dataclass
class ToolCtx:
    sb: Any                      # prime_sandboxes.AsyncSandboxClient
    sid: str
    workdir: str = "/app"
    deck_path: str = "/app/deck.html"
    todos: list[dict] = field(default_factory=list)
    py_cells: list[str] = field(default_factory=list)


@dataclass
class ToolResult:
    content: str
    images: list[str] = field(default_factory=list)   # data URLs
    done: bool = False


def _trunc(s: str, n: int = MAX_OUT) -> str:
    s = s or ""
    return s if len(s) <= n else s[:n] + f"\n…[truncated {len(s) - n} chars]"


async def _run(ctx: ToolCtx, command: str, timeout: int = 60) -> tuple[str, int]:
    r = await ctx.sb.execute_command(sandbox_id=ctx.sid, command=command, timeout=timeout)
    out = (r.stdout or "") + (("\n[stderr]\n" + r.stderr) if getattr(r, "stderr", "") else "")
    return out, getattr(r, "exit_code", 0)


# --------------------------------------------------------------------------- #
# tool implementations
# --------------------------------------------------------------------------- #
async def t_bash(ctx: ToolCtx, command: str, timeout_s: int = 60) -> ToolResult:
    out, code = await _run(ctx, command, timeout=min(int(timeout_s), 600))
    return ToolResult(content=_trunc(f"(exit {code})\n{out}"))


async def t_read_file(ctx: ToolCtx, path: str, offset: int = 0, limit: int = 400) -> ToolResult:
    cmd = f"sed -n '{int(offset)+1},{int(offset)+int(limit)}p' {shlex.quote(path)}"
    out, code = await _run(ctx, cmd)
    if code != 0:
        return ToolResult(content=f"error reading {path} (exit {code})\n{_trunc(out)}")
    return ToolResult(content=_trunc(out))


async def t_write_file(ctx: ToolCtx, path: str, content: str) -> ToolResult:
    b64 = base64.b64encode(content.encode()).decode()
    cmd = (f"mkdir -p $(dirname {shlex.quote(path)}) && "
           f"printf %s {shlex.quote(b64)} | base64 -d > {shlex.quote(path)} && "
           f"wc -c {shlex.quote(path)}")
    out, code = await _run(ctx, cmd)
    return ToolResult(content=f"wrote {path}" if code == 0 else f"write failed (exit {code})\n{out}")


async def t_edit(ctx: ToolCtx, path: str, old: str, new: str) -> ToolResult:
    cur, code = await _run(ctx, f"cat {shlex.quote(path)}")
    if code != 0:
        return ToolResult(content=f"cannot read {path} (exit {code})")
    if old not in cur:
        return ToolResult(content=f"edit failed: `old` string not found in {path}")
    updated = cur.replace(old, new, 1)
    return await t_write_file(ctx, path, updated)


async def t_python(ctx: ToolCtx, code: str) -> ToolResult:
    """Pseudo-persistent REPL: prior cells re-run so names persist across calls (idempotent
    for analysis: reading files / computing). Returns only the new cell's stdout."""
    marker = "<<<KB_CELL_BOUNDARY>>>"
    script = "\n".join(ctx.py_cells) + f"\nprint({marker!r})\n" + code
    b64 = base64.b64encode(script.encode()).decode()
    cmd = (f"printf %s {shlex.quote(b64)} | base64 -d > /tmp/_session.py && "
           f"cd {shlex.quote(ctx.workdir)} && python3 /tmp/_session.py")
    out, code_rc = await _run(ctx, cmd, timeout=120)
    new_out = out.split(marker, 1)[-1] if marker in out else out
    if code_rc == 0:
        ctx.py_cells.append(code)
    return ToolResult(content=_trunc(f"(exit {code_rc})\n{new_out.strip()}"))


_MIME = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "gif": "image/gif"}


async def t_view_image(ctx: ToolCtx, path: str) -> ToolResult:
    out, code = await _run(ctx, f"base64 -w0 {shlex.quote(path)} 2>/dev/null || base64 {shlex.quote(path)}")
    if code != 0 or not out.strip():
        return ToolResult(content=f"could not read image {path} (exit {code})")
    ext = path.rsplit(".", 1)[-1].lower()
    mime = _MIME.get(ext, "image/png")
    data_url = f"data:{mime};base64,{out.strip()}"
    return ToolResult(content=f"[image {path} is shown in the next message]", images=[data_url])


async def t_todo_write(ctx: ToolCtx, todos: list) -> ToolResult:
    norm = []
    for t in todos:
        if isinstance(t, str):
            norm.append({"content": t, "status": "pending"})
        elif isinstance(t, dict):
            norm.append({"content": str(t.get("content", "")), "status": str(t.get("status", "pending"))})
    ctx.todos = norm
    rendered = "\n".join(f"  [{ {'completed':'x','in_progress':'~'}.get(t['status'],' ') }] {t['content']}"
                         for t in norm)
    return ToolResult(content="Updated plan:\n" + rendered)


async def t_submit(ctx: ToolCtx) -> ToolResult:
    return ToolResult(content="Deck submitted; episode will end.", done=True)


HANDLERS = {
    "bash": t_bash, "read_file": t_read_file, "write_file": t_write_file, "edit": t_edit,
    "python": t_python, "view_image": t_view_image, "todo_write": t_todo_write, "submit": t_submit,
}


async def exec_tool(name: str, args: dict, ctx: ToolCtx) -> ToolResult:
    fn = HANDLERS.get(name)
    if fn is None:
        return ToolResult(content=f"unknown tool: {name}")
    try:
        return await fn(ctx, **(args or {}))
    except TypeError as e:
        return ToolResult(content=f"bad arguments for {name}: {e}")
    except Exception as e:  # noqa: BLE001
        return ToolResult(content=f"{name} error: {type(e).__name__}: {e}")


# --------------------------------------------------------------------------- #
# OpenAI tool schemas (what the model sees)
# --------------------------------------------------------------------------- #
def _fn(name, desc, props, required):
    return {"type": "function", "function": {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": props, "required": required}}}

TOOL_SCHEMAS = [
    _fn("bash", "Run a shell command in the workspace (ls, grep, find, cat, wc, python3, etc.). "
        "Use this to explore the /kb knowledge base and aggregate large logs/tables.",
        {"command": {"type": "string"}, "timeout_s": {"type": "integer", "default": 60}}, ["command"]),
    _fn("read_file", "Read a slice of a text file (paged by line). Good for large docs/logs.",
        {"path": {"type": "string"}, "offset": {"type": "integer", "default": 0},
         "limit": {"type": "integer", "default": 400}}, ["path"]),
    _fn("write_file", "Create/overwrite a file with the given content (e.g. /app/deck.html).",
        {"path": {"type": "string"}, "content": {"type": "string"}}, ["path", "content"]),
    _fn("edit", "Replace the first occurrence of `old` with `new` in a file.",
        {"path": {"type": "string"}, "old": {"type": "string"}, "new": {"type": "string"}},
        ["path", "old", "new"]),
    _fn("python", "Run Python in a persistent session (names defined persist across calls). "
        "Use for parsing/aggregating logs and tables. Returns stdout.",
        {"code": {"type": "string"}}, ["code"]),
    _fn("view_image", "View an image file (e.g. a chart .png). The image is rendered into the "
        "conversation so you can read its contents.", {"path": {"type": "string"}}, ["path"]),
    _fn("todo_write", "Record/update your task plan as a checklist of {content, status} items "
        "(status: pending|in_progress|completed).",
        {"todos": {"type": "array", "items": {"type": "object"}}}, ["todos"]),
    _fn("submit", "Finalize: signal that /app/deck.html is complete and end the episode.", {}, []),
]
