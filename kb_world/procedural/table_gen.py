"""Generate large tabular dumps (CSV) whose KNOWLEDGE is an aggregate, not a row.

Example: a multi-thousand-row support-ticket export. No human remembers individual
tickets; the retained essence is "most tickets are battery issues, median resolution ~31h,
12% get escalated". The generator computes those from the rows it emits.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import statistics
from collections import Counter
from pathlib import Path

from .common import DerivedFact, ProceduralArtifact, human_int, rng

CATEGORIES = ["battery", "navigation", "docking", "perception", "firmware", "mechanical", "connectivity"]
PRODUCTS = ["Drift-4", "Drift-6", "Sable-X2"]
SEVERITIES = ["low", "medium", "high", "critical"]


def generate_support_tickets(
    out_dir: str,
    doc_id: str = "doc_support_tickets_h1",
    filename: str = "kb/2026-07-01_support_tickets_h1.csv",
    seed: int = 4242,
    n_tickets: int = 6200,
    start: str = "2026-01-01",
    days: int = 181,
    # category propensity (un-uniform → a clear 'top category' essence)
    cat_weights: tuple[float, ...] = (3.1, 1.6, 1.4, 1.2, 1.0, 0.7, 0.9),
) -> ProceduralArtifact:
    r = rng(seed)
    start_d = dt.date.fromisoformat(start)
    out = Path(out_dir)
    (out / "kb").mkdir(parents=True, exist_ok=True)
    raw_path = out / filename

    rows = []
    for i in range(n_tickets):
        opened = start_d + dt.timedelta(days=r.randint(0, days - 1))
        category = r.choices(CATEGORIES, weights=cat_weights, k=1)[0]
        product = r.choices(PRODUCTS, weights=(1.0, 2.4, 0.8), k=1)[0]
        sev = r.choices(SEVERITIES, weights=(4, 3, 2, 0.6), k=1)[0]
        # resolution hours depends on severity (so median is meaningful)
        base = {"low": 12, "medium": 28, "high": 52, "critical": 90}[sev]
        res_h = max(1, round(r.gauss(base, base * 0.35), 1))
        escalated = sev in ("high", "critical") and r.random() < 0.55
        rows.append({
            "ticket_id": f"T-{100000 + i}",
            "opened": opened.isoformat(),
            "product": product,
            "category": category,
            "severity": sev,
            "resolution_hours": res_h,
            "escalated": str(escalated).lower(),
            "status": r.choices(["closed", "closed", "closed", "open"], k=1)[0],
        })

    fields = list(rows[0].keys())
    with raw_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    agg = _aggregate(rows)
    facts = [
        DerivedFact("f_tickets_total", "support_tickets_h1_total", agg["total"], "tickets",
                    essence=f"{human_int(agg['total'])} support tickets were filed in H1 2026.",
                    derivation="row count"),
        DerivedFact("f_tickets_top_category", "support_top_category", agg["top_category"], None,
                    essence=f"'{agg['top_category']}' was the most common ticket category "
                            f"({agg['top_category_pct']}% of tickets).",
                    derivation="modal category; share = count/total"),
        DerivedFact("f_tickets_median_res", "support_median_resolution_h", agg["median_res"], "h",
                    essence=f"Median resolution time was {agg['median_res']} hours.",
                    derivation="median of resolution_hours"),
        DerivedFact("f_tickets_escalation_pct", "support_escalation_pct", agg["escalation_pct"], "%",
                    essence=f"{agg['escalation_pct']}% of tickets were escalated.",
                    derivation="100 * count(escalated=true) / total"),
        DerivedFact("f_tickets_top_product", "support_top_product", agg["top_product"], None,
                    essence=f"{agg['top_product']} generated the most tickets.",
                    derivation="modal product"),
    ]
    art = ProceduralArtifact(kind="table", raw_paths=[str(raw_path.relative_to(out))], derived_facts=facts)
    art.stats = {"rows": len(rows), "bytes": raw_path.stat().st_size, "columns": len(fields)}
    return art


def _aggregate(rows: list[dict]) -> dict:
    cats = Counter(r["category"] for r in rows)
    prods = Counter(r["product"] for r in rows)
    top_cat, top_cat_n = cats.most_common(1)[0]
    res = [float(r["resolution_hours"]) for r in rows]
    n_esc = sum(1 for r in rows if str(r["escalated"]).lower() == "true")
    return {
        "total": len(rows),
        "top_category": top_cat,
        "top_category_pct": round(100 * top_cat_n / len(rows), 1),
        "median_res": round(statistics.median(res), 1),
        "escalation_pct": round(100 * n_esc / len(rows), 1),
        "top_product": prods.most_common(1)[0][0],
    }


def aggregate_from_file(path: str) -> dict:
    """Independent re-parse for the reproduce-check."""
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    return _aggregate(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="kb_presentation_env/data/_cp1_samples")
    ap.add_argument("--seed", type=int, default=4242)
    args = ap.parse_args()
    art = generate_support_tickets(args.out, seed=args.seed)
    print(f"wrote {art.raw_paths[0]}  ({human_int(art.stats['rows'])} rows, "
          f"{art.stats['bytes']/1e6:.2f} MB)")
    print("derived essence:")
    for fct in art.derived_facts:
        print(f"  - {fct.attribute} = {fct.value}  :: {fct.essence}")
