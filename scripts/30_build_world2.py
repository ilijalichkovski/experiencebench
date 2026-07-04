"""Build + render the v2 oracle (rich entities + functional-spec layer + introduced_at).

Writes data/world2.json (side file) by default so the working deck env on world.json is untouched
until validated. Pass --swap to promote: back up world.json -> world_v1_backup.json and write world.json.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from kb_world import world2, render2
from kb_world import render_common as R
from kb_world import oracle as O
from kb_world.inference import PrimeClient

DATA = R.DATA


def validate_v2(world: dict) -> list[str]:
    problems = R.validate(world)
    for ki_id, ki in world["knowledge_items"].items():
        if "introduced_at" not in ki:
            problems.append(f"KI {ki_id}: missing introduced_at")
    for d in world["documents"]:
        if "introduced_at" not in d:
            problems.append(f"doc {d['doc_id']}: missing introduced_at")
    return problems


def main(force: bool, limit: int | None, swap: bool) -> int:
    R.KB.mkdir(parents=True, exist_ok=True)
    world = world2.build_world2()
    print(f"authored: {len(world['entities'])} entities, {len(world['facts'])} facts, "
          f"{len(world['knowledge_items'])} KIs, {len(world['documents'])} docs")

    docs = list(world["documents"])
    if limit:
        keep = {d["doc_id"] for d in docs[:limit]}
        world["documents"] = [d for d in docs if d["doc_id"] in keep]
    client = PrimeClient()
    print("\n[1/3] rendering docs (LLM datasheets/notes + deterministic funcspec)...")
    results = render2.render_world2(world, client, force=force)
    if limit:
        world["documents"] = docs
    for r in results:
        print(f"  {r['doc_id']:30s} {r['status']:9s}" + (f" chars={r.get('chars')}" if r.get("chars") else "")
              + (f" MISSING={r['missing']}" if r.get("missing") else ""))

    print("\n[2/3] assets...")
    R.write_assets(world)

    print("\n[3/3] write oracle + validate...")
    out = DATA / ("world.json" if swap else "world2.json")
    if swap and (DATA / "world.json").exists():
        shutil.copy(DATA / "world.json", DATA / "world_v1_backup.json")
    out.write_text(json.dumps(world, indent=2))
    (DATA / "kb_index.json").write_text(json.dumps(O.kb_index(world), indent=2))
    problems = validate_v2(world) if not limit else []
    print(f"  wrote {out.name} ({len(world['documents'])} docs)")
    print("  validation:", "OK" if not problems else f"{len(problems)} PROBLEMS")
    for p in problems[:25]:
        print("   -", p)
    print("\ncost:", client.ledger.summary().splitlines()[0])
    return 1 if problems else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--limit", type=int, default=None, help="cap docs rendered (debug)")
    ap.add_argument("--swap", action="store_true", help="promote to world.json (back up v1)")
    a = ap.parse_args()
    raise SystemExit(main(a.force, a.limit, a.swap))
