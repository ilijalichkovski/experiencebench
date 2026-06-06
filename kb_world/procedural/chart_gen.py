"""Generate charts as KB images whose KNOWLEDGE is the comparison/trend they show.

Each chart emits:
  - a PNG into the KB (agent-visible; load-bearing — the multimodal solver reads it),
  - the matplotlib source + the underlying CSV into an ORACLE-PRIVATE dir (text artifacts
    that let the non-vision generator/judge validate and regenerate without seeing pixels),
  - derived facts: the latent essence (which series leads, the trend direction, top share).

Brand colors come from the oracle so charts look on-brand.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .common import DerivedFact, ProceduralArtifact, rng

TEAL = "#1F6F6B"
ORANGE = "#E8743B"
INK = "#15131F"
PALETTE = [TEAL, ORANGE, "#6B8F71", "#B0823B", "#3B6BB0"]


def _save_oracle_text(oracle_dir: Path, slug: str, code: str, header: list[str], rows: list[list]) -> list[str]:
    oracle_dir.mkdir(parents=True, exist_ok=True)
    code_p = oracle_dir / f"{slug}.py"
    csv_p = oracle_dir / f"{slug}.csv"
    code_p.write_text(code)
    with csv_p.open("w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)
    return [str(code_p), str(csv_p)]


def generate_bar_uptime(
    out_dir: str,
    doc_id: str = "doc_q2_uptime_chart",
    filename: str = "kb/2026-06-30_q2_uptime.png",
    seed: int = 99,
) -> ProceduralArtifact:
    r = rng(seed)
    out = Path(out_dir); (out / "kb").mkdir(parents=True, exist_ok=True)
    models = ["Drift-4", "Drift-6", "Sable-X2"]
    vals = [round(r.uniform(58, 92), 1) for _ in models]
    raw = out / filename
    code = (
        "import matplotlib.pyplot as plt\n"
        f"models = {models!r}\nvals = {vals!r}\n"
        "fig, ax = plt.subplots(figsize=(6,3.4))\n"
        f"ax.bar(models, vals, color={PALETTE[:3]!r})\n"
        "ax.set_title('Fleet mean uptime by model (Q2 2026)')\n"
        "ax.set_ylabel('mean uptime %')\n"
        "for i,v in enumerate(vals): ax.text(i, v+0.6, str(v), ha='center')\n"
        "fig.tight_layout(); fig.savefig('out.png', dpi=120)\n"
    )
    fig, ax = plt.subplots(figsize=(6, 3.4))
    ax.bar(models, vals, color=PALETTE[:3])
    ax.set_title("Fleet mean uptime by model (Q2 2026)")
    ax.set_ylabel("mean uptime %")
    for i, v in enumerate(vals):
        ax.text(i, v + 0.6, str(v), ha="center")
    fig.tight_layout(); fig.savefig(raw, dpi=120); plt.close(fig)

    oracle = _save_oracle_text(out / "_oracle/charts", "q2_uptime", code,
                               ["model", "uptime_pct"], list(zip(models, vals)))
    lead_i = max(range(len(vals)), key=lambda i: vals[i])
    facts = [
        DerivedFact("f_q2_uptime_leader", "q2_uptime_leader", models[lead_i], None,
                    essence=f"{models[lead_i]} led Q2 fleet uptime at {vals[lead_i]}%.",
                    derivation="argmax of bar heights"),
        DerivedFact("f_drift6_uptime_q2", "drift6_mean_uptime_pct_q2", vals[models.index("Drift-6")], "%",
                    essence=f"Drift-6 Q2 mean uptime was {vals[models.index('Drift-6')]}%.",
                    derivation="read Drift-6 bar value"),
    ]
    art = ProceduralArtifact(kind="chart", raw_paths=[str(raw.relative_to(out))],
                             oracle_paths=[str(Path(p).relative_to(out)) for p in oracle], derived_facts=facts)
    art.stats = {"chart_type": "bar", "series": dict(zip(models, vals)), "bytes": raw.stat().st_size}
    return art


def generate_line_trend(
    out_dir: str,
    doc_id: str = "doc_uptime_trend_chart",
    filename: str = "kb/2026-06-30_uptime_trend.png",
    seed: int = 7,
) -> ProceduralArtifact:
    r = rng(seed)
    out = Path(out_dir); (out / "kb").mkdir(parents=True, exist_ok=True)
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
    base = r.uniform(62, 70)
    vals = []
    for i in range(6):
        base += r.uniform(0.5, 3.0)  # upward trend
        vals.append(round(base, 1))
    raw = out / filename
    code = (
        "import matplotlib.pyplot as plt\n"
        f"months = {months!r}\nvals = {vals!r}\n"
        "fig, ax = plt.subplots(figsize=(6,3.4))\n"
        f"ax.plot(months, vals, marker='o', color={TEAL!r})\n"
        "ax.set_title('Drift-6 monthly uptime trend (H1 2026)')\nax.set_ylabel('uptime %')\n"
        "fig.tight_layout(); fig.savefig('out.png', dpi=120)\n"
    )
    fig, ax = plt.subplots(figsize=(6, 3.4))
    ax.plot(months, vals, marker="o", color=TEAL)
    ax.set_title("Drift-6 monthly uptime trend (H1 2026)")
    ax.set_ylabel("uptime %")
    fig.tight_layout(); fig.savefig(raw, dpi=120); plt.close(fig)

    oracle = _save_oracle_text(out / "_oracle/charts", "uptime_trend", code,
                               ["month", "uptime_pct"], list(zip(months, vals)))
    direction = "increasing" if vals[-1] > vals[0] else "decreasing"
    facts = [
        DerivedFact("f_uptime_trend_dir", "h1_uptime_trend", direction, None,
                    essence=f"Drift-6 uptime trended {direction} over H1 "
                            f"(+{round(vals[-1]-vals[0],1)} pts, {vals[0]}%→{vals[-1]}%).",
                    derivation="compare last vs first point"),
    ]
    art = ProceduralArtifact(kind="chart", raw_paths=[str(raw.relative_to(out))],
                             oracle_paths=[str(Path(p).relative_to(out)) for p in oracle], derived_facts=facts)
    art.stats = {"chart_type": "line", "series": dict(zip(months, vals)), "bytes": raw.stat().st_size}
    return art


def generate_pie_share(
    out_dir: str,
    doc_id: str = "doc_revenue_share_chart",
    filename: str = "kb/2026-06-30_revenue_share.png",
    seed: int = 21,
) -> ProceduralArtifact:
    r = rng(seed)
    out = Path(out_dir); (out / "kb").mkdir(parents=True, exist_ok=True)
    segs = ["Drift AMRs", "Sable drones", "Perception modules", "Support & SaaS"]
    raw_vals = [r.uniform(1, 6) for _ in segs]
    tot = sum(raw_vals)
    shares = [round(100 * v / tot, 1) for v in raw_vals]
    raw = out / filename
    code = (
        "import matplotlib.pyplot as plt\n"
        f"segs = {segs!r}\nshares = {shares!r}\n"
        "fig, ax = plt.subplots(figsize=(5,5))\n"
        f"ax.pie(shares, labels=segs, autopct='%1.1f%%', colors={PALETTE[:4]!r})\n"
        "ax.set_title('Revenue share by segment (Q2 2026)')\n"
        "fig.tight_layout(); fig.savefig('out.png', dpi=120)\n"
    )
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.pie(shares, labels=segs, autopct="%1.1f%%", colors=PALETTE[:4])
    ax.set_title("Revenue share by segment (Q2 2026)")
    fig.tight_layout(); fig.savefig(raw, dpi=120); plt.close(fig)

    oracle = _save_oracle_text(out / "_oracle/charts", "revenue_share", code,
                               ["segment", "share_pct"], list(zip(segs, shares)))
    lead_i = max(range(len(shares)), key=lambda i: shares[i])
    facts = [
        DerivedFact("f_revenue_leader", "q2_revenue_leading_segment", segs[lead_i], None,
                    essence=f"{segs[lead_i]} was the largest revenue segment "
                            f"({shares[lead_i]}%) in Q2.",
                    derivation="argmax of pie shares"),
    ]
    art = ProceduralArtifact(kind="chart", raw_paths=[str(raw.relative_to(out))],
                             oracle_paths=[str(Path(p).relative_to(out)) for p in oracle], derived_facts=facts)
    art.stats = {"chart_type": "pie", "series": dict(zip(segs, shares)), "bytes": raw.stat().st_size}
    return art


ALL_CHARTS = [generate_bar_uptime, generate_line_trend, generate_pie_share]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="kb_presentation_env/data/_cp1_samples")
    args = ap.parse_args()
    for gen in ALL_CHARTS:
        art = gen(args.out)
        print(f"wrote {art.raw_paths[0]}  ({art.stats['chart_type']}, {art.stats['bytes']/1000:.0f} kB)"
              f"  oracle: {art.oracle_paths}")
        for fct in art.derived_facts:
            print(f"  - {fct.attribute} = {fct.value}  :: {fct.essence}")
