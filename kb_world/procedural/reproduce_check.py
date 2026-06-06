"""Independent verification that each procedural artifact's recorded 'essence' matches
the raw data, by re-parsing the emitted files from scratch (no shared state with the
generator). Run after generating samples; exits non-zero on any mismatch.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

from . import chart_gen, log_gen, table_gen


def _check(label: str, got, expected) -> bool:
    ok = got == expected
    print(f"  [{'OK ' if ok else 'FAIL'}] {label}: recomputed={got!r} recorded={expected!r}")
    return ok


def main(out: str) -> int:
    out_p = Path(out)
    fails = 0

    # ---- LOG ----
    print("== telemetry_log ==")
    art = log_gen.generate_fleet_log(out)
    rec = {f.attribute: f.value for f in art.derived_facts}
    agg = log_gen.aggregate_from_file(str(out_p / art.raw_paths[0]))
    fails += not _check("dock_collision_events_q1", agg["dock_total"], rec["dock_collision_events_q1"])
    fails += not _check("dock_collision_top_reason", agg["dock_top_reason"], rec["dock_collision_top_reason"])
    fails += not _check("dock_collision_worst_site", agg["dock_worst_site"], rec["dock_collision_worst_site"])
    fails += not _check("error_event_rate_pct", agg["error_pct"], rec["error_event_rate_pct"])

    # ---- TABLE ----
    print("== table (support tickets) ==")
    art = table_gen.generate_support_tickets(out)
    rec = {f.attribute: f.value for f in art.derived_facts}
    agg = table_gen.aggregate_from_file(str(out_p / art.raw_paths[0]))
    fails += not _check("support_tickets_h1_total", agg["total"], rec["support_tickets_h1_total"])
    fails += not _check("support_top_category", agg["top_category"], rec["support_top_category"])
    fails += not _check("support_median_resolution_h", agg["median_res"], rec["support_median_resolution_h"])
    fails += not _check("support_escalation_pct", agg["escalation_pct"], rec["support_escalation_pct"])

    # ---- CHARTS (recompute essence from the oracle CSV, independent of derived_facts) ----
    print("== charts ==")
    for gen in chart_gen.ALL_CHARTS:
        art = gen(out)
        rec = {f.attribute: f.value for f in art.derived_facts}
        csv_path = next(p for p in art.oracle_paths if p.endswith(".csv"))
        with (out_p / csv_path).open() as f:
            rows = list(csv.reader(f))
        header, data = rows[0], rows[1:]
        if art.stats["chart_type"] == "bar":
            pairs = [(r[0], float(r[1])) for r in data]
            leader = max(pairs, key=lambda p: p[1])[0]
            fails += not _check("q2_uptime_leader", leader, rec["q2_uptime_leader"])
        elif art.stats["chart_type"] == "line":
            vals = [float(r[1]) for r in data]
            direction = "increasing" if vals[-1] > vals[0] else "decreasing"
            fails += not _check("h1_uptime_trend", direction, rec["h1_uptime_trend"])
        elif art.stats["chart_type"] == "pie":
            pairs = [(r[0], float(r[1])) for r in data]
            leader = max(pairs, key=lambda p: p[1])[0]
            fails += not _check("q2_revenue_leading_segment", leader, rec["q2_revenue_leading_segment"])

    print(f"\n{'ALL PASS' if fails == 0 else f'{fails} MISMATCH(ES)'}")
    return 1 if fails else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="kb_presentation_env/data/_cp1_samples")
    args = ap.parse_args()
    raise SystemExit(main(args.out))
