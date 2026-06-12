"""Code family: write /app/solution.py encoding the CURRENT spec catalog from /kb as Python, which
CI (our scorer) validates against ground truth. The deliverable must EMBED recalled values, so it
fails closed-book unless the model learned the facts — a genuine knowledge-internalization test.

Deliverable defines a dict `catalog` so catalog[entity_id][attribute] == current value. Sub-kind
`assert_specs` additionally writes `assert` statements (self-documentation). Reward = the file
executes + fraction of expected_bindings correct (checked against ground truth) + forbidden/stale
absent + anchored judge. Verification is REAL (execution + value compare), not keyword matching.
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from kb_world import oracle as O
import taskgen_common as T

CODE_KINDS = ["constants_module", "assert_specs"]
SYS = """You turn a structured request into ONE natural, realistic message asking an engineer to write
a small Python file. Output ONLY the message text — no preamble, no code, no fences.
Hard rules:
- Keep the requested FORMAT, PERSONA voice, TONE, LENGTH.
- The message MUST ask the engineer to write a Python file at /app/solution.py that defines a dict
  named `catalog`, where catalog[<entity_id>][<attribute>] is the CURRENT value read from /kb.
- The message MUST list EVERY (entity, attribute) pair to include (paraphrase ok, drop none).
- State the as-of date so current values are used. Values MUST come ONLY from /kb; do not invent them.
- Vary phrasing; sound like a real engineering request (CI catalog, spec snapshot, regression fixture)."""


def _bindings(world, kis, as_of):
    """{'catalog.<entity>.<attr>': value} for the current value of every fact in the KIs."""
    binds, pairs = {}, []
    for ki_id in kis:
        ki = world["knowledge_items"][ki_id]
        for fid in ki.get("fact_ids", []):
            f = world["facts"][fid]
            val, _ = O.current_value(f, as_of)
            if val is None:
                continue
            ent, attr = f["subject"], f["attribute"]
            binds[f"catalog.{ent}.{attr}"] = val
            pairs.append((ent, attr))
    return binds, pairs


def spec_fn(world, kis, as_of, axes):
    binds, pairs = _bindings(world, kis, as_of)
    code_kind = CODE_KINDS[hash(tuple(kis)) % len(CODE_KINDS)]
    name, role = axes["persona"]
    names = {e["entity_id"]: e["name"] for e in world["entities"]}
    # value-free coverage points (entity + humanized attribute), for the prompt + coverage guard
    keys = [f"{names.get(e, e)} — {T.humanize(a)}" for e, a in pairs]
    topics = keys
    cover = "\n".join(f"  - catalog[\"{e}\"][\"{a}\"]  ({names.get(e,e)} {T.humanize(a)})" for e, a in pairs)
    assert_note = (" Also add `assert` statements documenting each value." if code_kind == "assert_specs" else "")
    user = (f"FORMAT: {axes['fmt']}\nFROM: {name}, {role}\nTONE: {axes['tone']}\nLENGTH: {axes['verb']}\n"
            f"TASK: ask for a Python file /app/solution.py defining a dict `catalog` with the CURRENT "
            f"values from /kb.{assert_note}\nAS-OF DATE (state this): {axes['date_str']}\n"
            f"INCLUDE EXACTLY THESE ENTRIES (mention each; values come from /kb):\n{cover}\n\n"
            f"Write the {axes['fmt']} now.")
    extra = {"deliverable_path": "/app/solution.py", "code_kind": code_kind, "expected_bindings": binds}
    return SYS, user, topics, extra


async def main(n, preview):
    world = O.load_world()
    await T.run_generation(world, "code", n_tasks=n, out_dir="tasks_code", spec_fn=spec_fn,
                          multi_frac=0.5, preview=preview)  # code tasks lean multi-entry (richer recall)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-tasks", type=int, default=300)
    ap.add_argument("--preview", type=int, default=0)
    a = ap.parse_args()
    asyncio.run(main(a.n_tasks, a.preview))
