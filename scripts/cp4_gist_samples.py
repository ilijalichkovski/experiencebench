"""CP4 step 1: exercise the gist-first generator. For each template, render the SAME gist in
every compatible modality, re-parse, recompute assertions, and verify it holds — proving the
gist is verifiable by construction independent of modality."""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from kb_world import gists as G
from kb_world import gist_render as R

OUT = "environments/kb_presentation/kb_presentation/data/_gist_samples"


def main() -> None:
    fails = 0
    for i, (name, fn) in enumerate(G.TEMPLATES.items()):
        gist = fn(seed=100 + i)
        print(f"\n=== {name} ===")
        print("  statement:", gist.statement)
        print("  required_values:", gist.required_values())
        print("  modalities:", gist.compatible_modalities)
        for modality in gist.compatible_modalities:
            ext = {"table": "csv", "log": "log", "chart": "png"}[modality]
            meta = R.render(gist, modality, OUT, f"kb/{name}_{modality}.{ext}")
            agg = R.parse(modality, OUT, meta["raw_paths"], meta["oracle_paths"], gist)
            computed = R.recompute(gist, agg)
            ok, diffs = R.verify(gist, computed)
            fails += 0 if ok else 1
            print(f"    [{ 'OK ' if ok else 'FAIL'}] {modality:6s} rows={meta['rows']:>4} "
                  f"recomputed={computed}" + ("" if ok else f"  DIFFS={diffs}"))
    print(f"\n{'ALL PASS' if fails == 0 else f'{fails} FAILURES'}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
