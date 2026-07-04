"""CP4: grow the oracle with gist KIs (procedural, cheap, verifiable-by-construction).

Loads the existing narrative oracle (world.json from CP2) and ADDS N gist KIs sampled across
themes x templates x modalities, rendering each as a dated KB doc and recording it as a
knowledge item (statement + required_values). Writes the grown world.json + kb_index.

Narrative KIs (the other ~half) come from the CP2 narrative facts already in world.json; use
--narrative-target to report the balance. Run reproduce-check inline so every gist doc provably
embodies its gist.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from kb_world import gists as G
from kb_world import gist_render as R
from kb_world import naming
from kb_world import oracle as O

DATA = REPO / "environments" / "kb_presentation" / "kb_presentation" / "data"
EXT = {"table": "csv", "log": "log", "chart": "png"}


def _spread_date(r, i, n):
    base = dt.date(2025, 9, 1)
    return (base + dt.timedelta(days=int(285 * i / max(1, n)))).isoformat()


def main(n_gist: int, seed0: int) -> int:
    world = O.load_world()
    from kb_world.procedural.common import rng
    r = rng(seed0)

    # idempotent: drop previously-generated gist KIs + their docs before re-adding
    kis = world["knowledge_items"]
    for kid in [k for k, v in kis.items() if v.get("kind") == "gist"]:
        del kis[kid]
    world["documents"] = [d for d in world["documents"] if not d["doc_id"].startswith("doc_gist_")]
    n_narr = sum(1 for k in kis.values() if k.get("kind") != "gist")
    taken = {d["path"] for d in world["documents"]}
    added, fails = 0, 0
    for i in range(n_gist):
        g, modality, theme = G.sample_gist(seed=seed0 + i)
        date = _spread_date(r, i, n_gist)
        relpath = naming.dedupe(naming.gist_path(r, theme, modality, g.title, date), taken)
        meta = R.render(g, modality, str(DATA), relpath)
        ok, diffs = R.verify(g, R.recompute(g, R.parse(modality, str(DATA), meta["raw_paths"],
                                                        meta["oracle_paths"], g)))
        if not ok:
            fails += 1
            continue
        doc_id, ki_id = f"doc_gist_{i:03d}", f"ki_gist_{i:03d}_{g.template}_{theme}_{modality}"
        world["documents"].append({
            "doc_id": doc_id, "type": f"{g.template}_{modality}", "title": g.title, "date": date,
            "produced_by": "procedural", "ki_ids": [ki_id], "is_distractor": False,
            "depends_on": [], "path": relpath, "modality": modality,
            "gen": {"template": g.template, "theme": theme, "modality": modality, "seed": seed0 + i}})
        kis[ki_id] = {
            "label": g.statement, "kind": "gist", "modality": modality, "template": g.template,
            "theme": theme, "doc_ids": [doc_id], "statement": g.statement, "topic": g.topic,
            "required_values": g.required_values(),
            "assertions": [{"kind": a.kind, **a.values} for a in g.assertions]}
        added += 1

    (DATA / "world.json").write_text(json.dumps(world, indent=2))
    (DATA / "kb_index.json").write_text(json.dumps(O.kb_index(world), indent=2))
    n_gist_total = sum(1 for k in kis.values() if k.get("kind") == "gist")
    print(f"added {added} gist KIs ({fails} reproduce-check fails skipped)")
    print(f"oracle KIs: narrative={n_narr}  gist={n_gist_total}  total={len(kis)}")
    print(f"documents: {len(world['documents'])}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-gist", type=int, default=36)
    ap.add_argument("--seed0", type=int, default=5000)
    a = ap.parse_args()
    raise SystemExit(main(a.n_gist, a.seed0))
