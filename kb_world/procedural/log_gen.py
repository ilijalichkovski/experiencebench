"""Generate large, realistic fleet-telemetry / incident logs whose KNOWLEDGE is latent.

The agent can't memorize a 30k-line log; it must parse + aggregate to recover the essence
(e.g. "137 dock-collisions in Q1, top cause sensor_dropout, worst site NB-WEST"). The
generator computes those aggregates from the events it actually emits → exact oracle facts.

Log line format (single space-delimited, regex-parseable):
  <ISO8601> robot=<RID> site=<SITE> evt=<EVENT> sev=<SEV> code=<CODE> reason=<REASON> dur_ms=<INT> batt=<INT>
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
from pathlib import Path

from .common import DerivedFact, ProceduralArtifact, human_int, rng

LINE_RE = re.compile(
    r"^(?P<ts>\S+) robot=(?P<robot>\S+) site=(?P<site>\S+) evt=(?P<evt>\S+) "
    r"sev=(?P<sev>\S+) code=(?P<code>\S+) reason=(?P<reason>\S+) dur_ms=(?P<dur>\d+) batt=(?P<batt>\d+)$"
)

# Event taxonomy: (event, severity, code, [reason pool]). Normal ops dominate; errors are rare.
NORMAL_EVENTS = [
    ("heartbeat", "INFO", "E000", ["nominal"]),
    ("task_complete", "INFO", "E010", ["pick_ok", "drop_ok", "transit_ok"]),
    ("nav_replan", "INFO", "E020", ["congestion", "operator_path", "dynamic_obstacle"]),
    ("dock_ok", "INFO", "E030", ["charge_ok"]),
]
ERROR_EVENTS = [
    ("dock_collision", "ERROR", "E217", ["sensor_dropout", "odometry_drift", "marker_occlusion", "late_brake"]),
    ("estop", "ERROR", "E150", ["human_proximity", "tilt_fault", "comms_loss"]),
    ("battery_fault", "ERROR", "E180", ["cell_imbalance", "thermal_cutoff"]),
    ("sensor_dropout", "WARN", "E120", ["lidar_timeout", "camera_frame_drop"]),
]


def generate_fleet_log(
    out_dir: str,
    doc_id: str = "doc_fleet_telemetry_q1",
    filename: str = "kb/2026-04-02_fleet_telemetry_q1.log",
    seed: int = 1337,
    sites: tuple[str, ...] = ("NB-WEST", "NB-EAST", "CASCADE-1", "CASCADE-2", "HARBOR-3"),
    robots_per_site: int = 18,
    start: str = "2026-01-01",
    days: int = 90,
    events_per_robot_day: int = 14,
    error_rate: float = 0.018,          # fraction of events that are error/warn
    hot_site: str = "NB-WEST",          # site with elevated dock-collision rate (creates a clear 'essence')
    hot_multiplier: float = 3.2,
) -> ProceduralArtifact:
    r = rng(seed)
    start_d = dt.date.fromisoformat(start)
    # Unique short code per site so robot IDs never collide across sites.
    site_code: dict[str, str] = {}
    for s in sites:
        alnum = "".join(ch for ch in s if ch.isalnum()).upper()
        code = alnum[:3]
        while code in site_code.values():           # disambiguate collisions (CASCADE-1/-2)
            code = code[:2] + alnum[len(code)] if len(code) < len(alnum) else code + "X"
        site_code[s] = code
    robots = [f"DR6-{site_code[s]}{i:03d}" for s in sites for i in range(robots_per_site)]
    robot_site = {f"DR6-{site_code[s]}{i:03d}": s for s in sites for i in range(robots_per_site)}

    out = Path(out_dir)
    (out / "kb").mkdir(parents=True, exist_ok=True)
    raw_path = out / filename

    # --- emit events ---
    records: list[dict] = []
    for day in range(days):
        date = start_d + dt.timedelta(days=day)
        for robot in robots:
            site = robot_site[robot]
            n = max(1, int(r.gauss(events_per_robot_day, 3)))
            for _ in range(n):
                secs = r.randint(0, 86399)
                ts = dt.datetime.combine(date, dt.time()) + dt.timedelta(seconds=secs)
                # decide error vs normal; hot site has elevated collision propensity
                local_err = error_rate * (hot_multiplier if site == hot_site else 1.0)
                if r.random() < local_err:
                    evt, sev, code, reasons = r.choice(ERROR_EVENTS)
                else:
                    evt, sev, code, reasons = r.choice(NORMAL_EVENTS)
                reason = r.choice(reasons)
                records.append({
                    "ts": ts, "robot": robot, "site": site, "evt": evt,
                    "sev": sev, "code": code, "reason": reason,
                    "dur": r.randint(5, 4000), "batt": r.randint(8, 100),
                })
    records.sort(key=lambda e: e["ts"])

    with raw_path.open("w") as f:
        for e in records:
            f.write(
                f"{e['ts'].isoformat()}Z robot={e['robot']} site={e['site']} evt={e['evt']} "
                f"sev={e['sev']} code={e['code']} reason={e['reason']} dur_ms={e['dur']} batt={e['batt']}\n"
            )

    # --- derive the latent essence from what we actually emitted ---
    agg = _aggregate(records)
    facts = [
        DerivedFact("f_q1_dock_collisions", "dock_collision_events_q1", agg["dock_total"], "events",
                    essence=f"There were {human_int(agg['dock_total'])} dock-collision events fleet-wide in Q1.",
                    derivation="count lines where evt=dock_collision"),
        DerivedFact("f_q1_dock_top_reason", "dock_collision_top_reason", agg["dock_top_reason"], None,
                    essence=f"The leading dock-collision cause was '{agg['dock_top_reason']}' "
                            f"({human_int(agg['dock_reason_counts'][agg['dock_top_reason']])} events).",
                    derivation="argmax of reason counts among evt=dock_collision"),
        DerivedFact("f_q1_dock_worst_site", "dock_collision_worst_site", agg["dock_worst_site"], None,
                    essence=f"{agg['dock_worst_site']} had the most dock-collisions "
                            f"({human_int(agg['dock_site_counts'][agg['dock_worst_site']])}).",
                    derivation="argmax of site counts among evt=dock_collision"),
        DerivedFact("f_q1_robots_affected", "robots_with_collision", agg["robots_affected"], "robots",
                    essence=f"{human_int(agg['robots_affected'])} distinct robots logged at least one dock-collision.",
                    derivation="count distinct robot among evt=dock_collision"),
        DerivedFact("f_q1_error_rate_pct", "error_event_rate_pct", agg["error_pct"], "%",
                    essence=f"About {agg['error_pct']}% of all telemetry events were ERROR-severity.",
                    derivation="100 * count(sev=ERROR) / total_lines"),
    ]
    art = ProceduralArtifact(kind="telemetry_log", raw_paths=[str(raw_path.relative_to(out))],
                             derived_facts=facts)
    art.stats = {"lines": len(records), "bytes": raw_path.stat().st_size,
                 "robots": len(robots), "sites": len(sites), "days": days,
                 "dock_total": agg["dock_total"]}
    return art


def _aggregate(records: list[dict]) -> dict:
    from collections import Counter
    dock = [e for e in records if e["evt"] == "dock_collision"]
    reason_counts = Counter(e["reason"] for e in dock)
    site_counts = Counter(e["site"] for e in dock)
    n_err = sum(1 for e in records if e["sev"] == "ERROR")
    return {
        "dock_total": len(dock),
        "dock_reason_counts": dict(reason_counts),
        "dock_top_reason": reason_counts.most_common(1)[0][0] if reason_counts else None,
        "dock_site_counts": dict(site_counts),
        "dock_worst_site": site_counts.most_common(1)[0][0] if site_counts else None,
        "robots_affected": len({e["robot"] for e in dock}),
        "error_pct": round(100 * n_err / max(1, len(records)), 2),
    }


def aggregate_from_file(path: str) -> dict:
    """Independent re-parse used by the reproduce-check (no shared state with the generator)."""
    records = []
    for line in Path(path).read_text().splitlines():
        m = LINE_RE.match(line)
        if not m:
            continue
        d = m.groupdict()
        records.append({"robot": d["robot"], "site": d["site"], "evt": d["evt"],
                        "sev": d["sev"], "reason": d["reason"]})
    return _aggregate(records)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="kb_presentation_env/data/_cp1_samples")
    ap.add_argument("--seed", type=int, default=1337)
    args = ap.parse_args()
    art = generate_fleet_log(args.out, seed=args.seed)
    print(f"wrote {art.raw_paths[0]}  ({human_int(art.stats['lines'])} lines, "
          f"{art.stats['bytes']/1e6:.2f} MB)")
    print("derived essence:")
    for fct in art.derived_facts:
        print(f"  - {fct.attribute} = {fct.value}  :: {fct.essence}")
