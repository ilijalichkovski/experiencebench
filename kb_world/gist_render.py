"""Render a GistDataset to a modality (table / log / chart) and re-parse it back to recompute
the assertions — proving the data embodies the gist in whatever form it took.

Charts ship a PNG (agent-visible) + an oracle-side CSV of the plotted (aggregated) data used
for text-side verification; logs/tables present the RAW granular rows so the agent must
aggregate. All three re-parse to the same canonical aggregate, so assertions match by construction.
"""
from __future__ import annotations

import csv
import datetime as dt
import statistics
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .gists import GistDataset

TEAL, ORANGE = "#1F6F6B", "#E8743B"
_BASE = dt.datetime(2026, 1, 1)


# --------------------------------------------------------------------------- #
# render
# --------------------------------------------------------------------------- #
def render(gist: GistDataset, modality: str, out_dir: str, slug: str) -> dict:
    out = Path(out_dir)
    (out / "kb").mkdir(parents=True, exist_ok=True)
    if modality == "table":
        return _render_table(gist, out, slug)
    if modality == "log":
        return _render_log(gist, out, slug)
    if modality == "chart":
        return _render_chart(gist, out, slug)
    raise ValueError(modality)


def _render_table(gist: GistDataset, out: Path, slug: str) -> dict:
    p = out / "kb" / f"{slug}.csv"
    fields = list(gist.records[0].keys())
    with p.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(gist.records)
    return {"raw_paths": [f"kb/{slug}.csv"], "oracle_paths": [], "rows": len(gist.records)}


def _render_log(gist: GistDataset, out: Path, slug: str) -> dict:
    p = out / "kb" / f"{slug}.log"
    with p.open("w") as f:
        for i, rec in enumerate(gist.records):
            ts = (_BASE + dt.timedelta(minutes=i)).isoformat() + "Z"
            fields = " ".join(f"{k}={rec[k]}" for k in rec)
            f.write(f"{ts} {fields}\n")
    return {"raw_paths": [f"kb/{slug}.log"], "oracle_paths": [], "rows": len(gist.records)}


def _render_chart(gist: GistDataset, out: Path, slug: str) -> dict:
    """Plot the chart directly from the pre-registered gist params. No oracle data file:
    the chart embodies the gist by construction; verification compares the agent's inferred
    gist against the pre-registered one (not against re-derived chart text)."""
    png = out / "kb" / f"{slug}.png"
    fig, ax = plt.subplots(figsize=(6, 3.6))
    if gist.shape == "events":
        cat = gist.columns.get("category")
        if cat:
            counts = Counter(rec[cat] for rec in gist.records)
            labels, vals = list(counts.keys()), list(counts.values())
            if gist.chart_type == "pie":
                ax.pie(vals, labels=labels, autopct="%1.0f%%")
            else:
                ax.bar(labels, vals, color=TEAL); ax.set_ylabel("count")
            plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
        else:
            ax.bar(["total"], [len(gist.records)], color=TEAL)
    elif gist.shape == "timeseries":
        tcol, vcol = gist.columns["time"], gist.columns["value"]
        ax.plot([r[tcol] for r in gist.records], [float(r[vcol]) for r in gist.records],
                marker="o", color=TEAL)
    else:  # paired
        ax.scatter([float(r["x"]) for r in gist.records], [float(r["y"]) for r in gist.records],
                   color=TEAL)
    ax.set_title(gist.title); fig.tight_layout(); fig.savefig(png, dpi=120); plt.close(fig)
    return {"raw_paths": [f"kb/{slug}.png"], "oracle_paths": [], "rows": len(gist.records)}


# --------------------------------------------------------------------------- #
# parse back -> canonical aggregate
# --------------------------------------------------------------------------- #
def _num(s):
    try:
        return int(s)
    except (ValueError, TypeError):
        try:
            return float(s)
        except (ValueError, TypeError):
            return s


def _aggregate_records(gist: GistDataset, recs: list[dict]) -> dict:
    if gist.shape == "events":
        cat = gist.columns.get("category")
        if cat:
            return {"by_cat": dict(Counter(rec[cat] for rec in recs))}
        return {"by_cat": {"total": len(recs)}}
    if gist.shape == "timeseries":
        tcol, vcol = gist.columns["time"], gist.columns["value"]
        return {"series": [(rec[tcol], float(rec[vcol])) for rec in recs]}
    return {"points": [(float(rec["x"]), float(rec["y"])) for rec in recs]}


def parse(modality: str, out_dir: str, paths: list[str], oracle_paths: list[str],
          gist: GistDataset) -> dict:
    """Charts are verified by construction (recompute from the pre-registered records, no file
    read). Logs/tables emit raw rows, so we re-parse the file to confirm aggregation holds."""
    if modality == "chart":
        return _aggregate_records(gist, gist.records)
    recs = _read_raw(modality, Path(out_dir) / paths[0])
    return _aggregate_records(gist, recs)


def _read_raw(modality: str, path: Path) -> list[dict]:
    if modality == "table":
        return list(csv.DictReader(path.open()))
    recs = []
    for line in path.read_text().splitlines():
        parts = line.split(" ", 1)
        fields = parts[1] if len(parts) > 1 else ""
        rec = {}
        for kv in fields.split(" "):
            if "=" in kv:
                k, v = kv.split("=", 1); rec[k] = v
        if rec:
            recs.append(rec)
    return recs


# --------------------------------------------------------------------------- #
# recompute assertions from the parsed aggregate
# --------------------------------------------------------------------------- #
def recompute(gist: GistDataset, agg: dict) -> dict:
    t = gist.template
    if t == "aggregate":
        return {"value": agg["by_cat"]["total"]}
    if t in ("ranking",):
        w = max(agg["by_cat"].items(), key=lambda kv: kv[1])
        return {"winner": w[0], "value": w[1]}
    if t == "anomaly":
        items = agg["by_cat"]; w = max(items.items(), key=lambda kv: kv[1])
        med = int(statistics.median(items.values()))
        return {"entity": w[0], "value": w[1], "median": med, "factor": round(w[1] / max(1, med))}
    if t == "period_delta":
        a = gist.assertions[0].values
        ca, cb = agg["by_cat"][a["a"]], agg["by_cat"][a["b"]]
        return {"count_a": ca, "count_b": cb, "pct": abs(round(100 * (cb - ca) / ca)),
                "direction": "fewer" if cb < ca else "more"}
    if t == "trend":
        ys = [v for _, v in agg["series"]]
        return {"direction": "up" if ys[-1] > ys[0] else "down", "start": ys[0], "end": ys[-1]}
    if t == "threshold":
        limit = gist.assertions[0].values["limit"]
        return {"count": sum(1 for _, v in agg["series"] if v > limit), "limit": limit}
    if t == "correlation":
        xs = [x for x, _ in agg["points"]]; ys = [y for _, y in agg["points"]]
        return {"sign": "positive" if statistics.correlation(xs, ys) > 0 else "negative"}
    return {}


def verify(gist: GistDataset, computed: dict) -> tuple[bool, list[str]]:
    declared = gist.assertions[0].values
    diffs = []
    for k, v in computed.items():
        if k in declared and declared[k] != v:
            diffs.append(f"{k}: declared={declared[k]!r} recomputed={v!r}")
    return (not diffs), diffs
