"""Render a GistDataset to table / log / chart and re-parse it to recompute the assertions.

Logs/tables carry the RAW noisy rows (many fields + distractor events), so recovering the gist
needs real filtering + aggregation (driven by the `compute` spec). Charts plot the aggregate
(filter->group) directly from the pre-registered records and are verified by construction.
"""
from __future__ import annotations

import csv
import statistics
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .gists import GistDataset

TEAL, ORANGE = "#1F6F6B", "#E8743B"


# --------------------------------------------------------------------------- #
# compute spec helpers
# --------------------------------------------------------------------------- #
def _filtered(records: list[dict], comp: dict) -> list[dict]:
    f = comp.get("filter")
    if not f:
        return records
    return [r for r in records if str(r.get(f["field"])) == str(f["value"])]


def _grouped_counts(records: list[dict], comp: dict) -> dict:
    g = comp["group"]
    return dict(Counter(r[g] for r in _filtered(records, comp)))


def recompute(gist: GistDataset, records: list[dict]) -> dict:
    c = gist.compute
    op = c["op"]
    if op == "count":
        return {"value": len(_filtered(records, c))}
    if op == "argmax":
        w = max(_grouped_counts(records, c).items(), key=lambda kv: kv[1])
        return {"winner": w[0], "value": w[1]}
    if op == "outlier":
        items = _grouped_counts(records, c); w = max(items.items(), key=lambda kv: kv[1])
        med = int(statistics.median(items.values()))
        return {"entity": w[0], "value": w[1], "median": med, "factor": round(w[1] / max(1, med))}
    if op == "delta":
        gc = _grouped_counts(records, c); ca, cb = gc[c["a"]], gc[c["b"]]
        return {"count_a": ca, "count_b": cb, "pct": abs(round(100 * (cb - ca) / ca)),
                "direction": "fewer" if cb < ca else "more"}
    if op == "trend":
        ys = [float(r[c["value_field"]]) for r in records]
        return {"direction": "up" if ys[-1] > ys[0] else "down", "start": ys[0], "end": ys[-1]}
    if op == "threshold":
        lim = c["limit"]
        return {"count": sum(1 for r in records if float(r[c["value_field"]]) > lim), "limit": lim}
    if op == "correlation":
        xs = [float(r[c["x"]]) for r in records]; ys = [float(r[c["y"]]) for r in records]
        return {"sign": "positive" if statistics.correlation(xs, ys) > 0 else "negative"}
    return {}


def verify(gist: GistDataset, computed: dict) -> tuple[bool, list[str]]:
    declared = gist.assertions[0].values
    diffs = [f"{k}: declared={declared[k]!r} got={v!r}"
             for k, v in computed.items() if k in declared and declared[k] != v]
    return (not diffs), diffs


# --------------------------------------------------------------------------- #
# render
# --------------------------------------------------------------------------- #
def render(gist: GistDataset, modality: str, out_dir: str, slug: str) -> dict:
    out = Path(out_dir); (out / "kb").mkdir(parents=True, exist_ok=True)
    if modality == "table":
        p = out / "kb" / f"{slug}.csv"
        fields = list(gist.records[0].keys())
        with p.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(gist.records)
        return {"raw_paths": [f"kb/{slug}.csv"], "oracle_paths": [], "rows": len(gist.records)}
    if modality == "log":
        p = out / "kb" / f"{slug}.log"
        with p.open("w") as f:
            for rec in gist.records:
                ts = rec.get("ts", "")
                kv = " ".join((f'{k}="{rec[k]}"' if " " in str(rec[k]) else f"{k}={rec[k]}")
                              for k in rec if k != "ts")
                f.write((f"{ts} " if ts else "") + kv + "\n")
        return {"raw_paths": [f"kb/{slug}.log"], "oracle_paths": [], "rows": len(gist.records)}
    if modality == "chart":
        return _render_chart(gist, out, slug)
    raise ValueError(modality)


def _render_chart(gist: GistDataset, out: Path, slug: str) -> dict:
    png = out / "kb" / f"{slug}.png"
    fig, ax = plt.subplots(figsize=(6.2, 3.8)); c = gist.compute; op = c["op"]
    if op in ("argmax", "outlier", "delta"):
        counts = _grouped_counts(gist.records, c)
        if gist.chart_type == "pie":
            ax.pie(list(counts.values()), labels=list(counts), autopct="%1.0f%%")
        else:
            ax.bar(list(counts), list(counts.values()), color=TEAL); ax.set_ylabel("count")
            plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    elif op == "count":
        ax.bar(["total"], [len(_filtered(gist.records, c))], color=TEAL)
    elif op in ("trend", "threshold"):
        vf = c["value_field"]; ys = [float(r[vf]) for r in gist.records]
        ax.plot([r["day"] for r in gist.records], ys, marker="o", color=TEAL)
        if op == "threshold":
            ax.axhline(c["limit"], color=ORANGE, ls="--")
        plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    else:  # correlation
        ax.scatter([float(r[c["x"]]) for r in gist.records],
                   [float(r[c["y"]]) for r in gist.records], color=TEAL)
    ax.set_title(gist.title); fig.tight_layout(); fig.savefig(png, dpi=120); plt.close(fig)
    return {"raw_paths": [f"kb/{slug}.png"], "oracle_paths": [], "rows": len(gist.records)}


# --------------------------------------------------------------------------- #
# parse back to records
# --------------------------------------------------------------------------- #
def parse(modality: str, out_dir: str, paths: list[str], oracle_paths: list[str],
          gist: GistDataset) -> list[dict]:
    if modality == "chart":
        return gist.records                       # verified by construction
    p = Path(out_dir) / paths[0]
    if modality == "table":
        return list(csv.DictReader(p.open()))
    import re
    pat = re.compile(r'(\w+)=("[^"]*"|\S+)')   # handles quoted values containing spaces
    recs = []
    for line in p.read_text().splitlines():
        rec = {k: v.strip('"') for k, v in pat.findall(line)}
        if rec:
            recs.append(rec)
    return recs
