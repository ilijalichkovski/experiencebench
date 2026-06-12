"""Deck family: build an on-brand HTML slide deck from /kb. Re-grounded on the v2 oracle.

Deliverable /app/deck.html; reward = required values + brand + length + anchored judge (unchanged).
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

SYS = """You turn a structured request for an internal HTML slide deck into ONE natural, realistic
message, as if a colleague wrote it. Output ONLY the message text — no preamble, no slide content,
no fences.
Hard rules:
- Keep the requested FORMAT, PERSONA voice, TONE, and LENGTH.
- The message MUST ask for a slide deck for the given audience.
- The message MUST mention EVERY coverage point listed (paraphrase ok; drop none, add none).
- State the as-of date so current figures are used.
- Facts must come ONLY from the internal knowledge base (/kb); deck must be on-brand.
- NEVER invent numbers/prices/versions/names. Vary phrasing; avoid boilerplate."""


def spec_fn(world, kis, as_of, axes):
    topics = [T.ki_topic(world, k) for k in kis]
    name, role = axes["persona"]
    cover = "\n".join(f"  - {t}" for t in topics)
    user = (f"FORMAT: {axes['fmt']}\nFROM: {name}, {role}\nTONE: {axes['tone']}\nLENGTH: {axes['verb']}\n"
            f"DECK AUDIENCE: {axes['aud']}\nAS-OF DATE (state this): {axes['date_str']}\n"
            f"COVERAGE POINTS (mention every one, paraphrased):\n{cover}\n\nWrite the {axes['fmt']} now.")
    extra = {"deliverable_path": "/app/deck.html"}
    return SYS, user, topics, extra


async def main(n, preview):
    world = O.load_world()
    await T.run_generation(world, "deck", n_tasks=n, out_dir="tasks_deck", spec_fn=spec_fn, preview=preview)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-tasks", type=int, default=300)
    ap.add_argument("--preview", type=int, default=0)
    a = ap.parse_args()
    asyncio.run(main(a.n_tasks, a.preview))
