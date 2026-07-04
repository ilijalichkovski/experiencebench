"""CP4: sample many random gists across themes x templates x modalities, render, reproduce-check,
and print the variety for review. Also reports template/theme/modality coverage."""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from kb_world import gists as G
from kb_world import gist_render as R

OUT = "environments/kb_presentation/kb_presentation/data/_theme_samples"
N = 40


def main() -> int:
    fails = 0
    tmpl_c, theme_c, mod_c = Counter(), Counter(), Counter()
    print(f"=== {N} random gists (template x theme x modality) ===")
    for i in range(N):
        g, modality, theme = G.sample_gist(seed=1000 + i)
        ext = {"table": "csv", "log": "log", "chart": "png"}[modality]
        meta = R.render(g, modality, OUT, f"kb/{i:02d}_{g.template}_{theme}_{modality}.{ext}")
        agg = R.parse(modality, OUT, meta["raw_paths"], meta["oracle_paths"], g)
        ok, diffs = R.verify(g, R.recompute(g, agg))
        fails += 0 if ok else 1
        tmpl_c[g.template] += 1; theme_c[theme] += 1; mod_c[modality] += 1
        flag = "OK " if ok else "FAIL"
        if i < 16 or not ok:  # print a readable sample + any failures
            print(f"[{flag}] {g.template:12s} {theme:16s} {modality:5s} | {g.statement}"
                  + ("" if ok else f"  DIFFS={diffs}"))
    print(f"\ncoverage: templates={dict(tmpl_c)}")
    print(f"          themes={dict(theme_c)}")
    print(f"          modalities={dict(mod_c)}")
    print(f"\n{'ALL PASS' if fails == 0 else f'{fails}/{N} FAILURES'}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
