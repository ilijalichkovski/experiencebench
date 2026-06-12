"""Techdoc family: write a structured Markdown technical document (/app/DOC.md) stating the CURRENT
specs/versions/fault-codes from /kb, with required sections. Reward = required values + required
sections + forbidden/stale absent + anchored judge.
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

DOCTYPES = ["spec_sheet", "integration_guide", "fault_code_reference", "release_note"]
REQUIRED_SECTIONS = {
    "spec_sheet": ["Overview", "Specifications", "Operating Notes"],
    "integration_guide": ["Overview", "Prerequisites", "Configuration", "Troubleshooting"],
    "fault_code_reference": ["Summary", "Fault Codes", "Recommended Actions"],
    "release_note": ["Summary", "Changes", "Affected Models", "Upgrade Notes"],
}
SYS = """You turn a structured documentation request into ONE natural, realistic message asking a
technical writer to produce an internal Markdown document. Output ONLY the message text — no preamble,
no document content, no fences.
Hard rules:
- Keep the requested FORMAT, PERSONA voice, TONE, LENGTH.
- The message MUST ask for a Markdown technical document of the stated kind, saved to /app/DOC.md.
- The message MUST list the required SECTIONS and mention EVERY coverage point (paraphrase ok).
- State the as-of date so current specs/versions are used.
- All facts must come ONLY from the internal knowledge base (/kb). Do NOT invent values.
- Vary phrasing; sound like a real colleague."""


def spec_fn(world, kis, as_of, axes):
    # choose doctype: if any faultcode KI present prefer fault_code_reference, else rotate by hash
    has_fault = any("faultcodes" in k for k in kis)
    doctype = "fault_code_reference" if has_fault and len(kis) <= 2 else DOCTYPES[hash(tuple(kis)) % len(DOCTYPES)]
    sections = REQUIRED_SECTIONS[doctype]
    topics = [T.ki_topic(world, k) for k in kis]
    name, role = axes["persona"]
    cover = "\n".join(f"  - {t}" for t in topics)
    secs = ", ".join(sections)
    user = (f"FORMAT: {axes['fmt']}\nFROM: {name}, {role}\nTONE: {axes['tone']}\nLENGTH: {axes['verb']}\n"
            f"DOCUMENT KIND: {doctype.replace('_',' ')} (Markdown, saved to /app/DOC.md)\n"
            f"REQUIRED SECTIONS (must all appear as headings): {secs}\n"
            f"AS-OF DATE (state this): {axes['date_str']}\n"
            f"COVERAGE POINTS the document must state (paraphrase, drop none):\n{cover}\n\n"
            f"Write the {axes['fmt']} requesting this document now.")
    extra = {"deliverable_path": "/app/DOC.md", "doctype": doctype, "required_sections": sections}
    return SYS, user, topics, extra


async def main(n, preview):
    world = O.load_world()
    await T.run_generation(world, "techdoc", n_tasks=n, out_dir="tasks_techdoc", spec_fn=spec_fn, preview=preview)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-tasks", type=int, default=300)
    ap.add_argument("--preview", type=int, default=0)
    a = ap.parse_args()
    asyncio.run(main(a.n_tasks, a.preview))
