"""Gist-first verifiable data generation (rich, noisy, needs real processing).

A GIST is a parametric claim about data. A template builds a modality-agnostic `GistDataset`
whose params ARE the answer — data is constructed to embody the gist, so it is verifiable by
construction. Crucially the raw data is REALISTIC and NOISY: count gists mix the signal events
among many distractor events with multiple fields (ts/id/src/sev/evt/dur_ms), so the agent must
FILTER then aggregate; series gists carry several metric columns so the agent must pick the right
one. A `compute` spec (filter→aggregate) drives recompute, so reproduce-check holds in any modality.

Each gist becomes a KI: a judge-checked `statement` + deterministic `required_values` + a value-free
`topic`.
"""
from __future__ import annotations

import datetime as dt
import statistics
from dataclasses import dataclass, field
from typing import Any

from .procedural.common import rng

SITES = ["NB-WEST", "NB-EAST", "CASCADE-1", "CASCADE-2", "HARBOR-3"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
SEVS = ["INFO", "INFO", "INFO", "WARN", "ERROR"]
NOISE_EVENTS = ["heartbeat", "status_report", "health_check", "route_sync", "idle_tick",
                "config_reload", "telemetry_ping", "cache_flush"]
_BASE = dt.datetime(2026, 1, 1)


@dataclass
class Assertion:
    kind: str
    values: dict[str, Any]
    note: str = ""


@dataclass
class GistDataset:
    template: str
    shape: str                      # events | timeseries | paired
    records: list[dict]             # RAW noisy rows
    columns: dict[str, str]
    compute: dict                   # filter->aggregate spec driving recompute
    statement: str
    assertions: list[Assertion]
    chart_type: str
    compatible_modalities: list[str] = field(default_factory=list)
    title: str = ""
    topic: str = ""

    def required_values(self) -> list:
        out: list = []
        for a in self.assertions:
            for v in a.values.values():
                if isinstance(v, (int, float, str)) and not isinstance(v, bool) and v not in out:
                    out.append(v)
        return out


def _r2(x: float) -> float:
    return round(float(x), 2)


import re as _re


def _slug(s: str) -> str:
    return _re.sub(r"[^a-z0-9]+", "_", s.lower().replace("%", "pct")).strip("_")


def _events(r, signal_evt, counts, group_field, noise_ratio=1.4):
    """Build noisy event rows. `counts` = int (total signal) or {group_val: count}.
    Realistic: irregular timestamps, random-ish event ids, mixed severities + distractor events."""
    rows: list[tuple] = []
    if isinstance(counts, dict):
        groups = list(counts)
        for gv, c in counts.items():
            rows += [(gv, signal_evt, "ERROR")] * c
    else:
        groups = None
        rows += [(None, signal_evt, "ERROR")] * counts
    n_noise = int(len(rows) * noise_ratio) + 5
    for _ in range(n_noise):
        gv = r.choice(groups) if groups else None
        rows.append((gv, r.choice(NOISE_EVENTS), r.choice(SEVS)))
    r.shuffle(rows)
    recs = []
    t = _BASE
    for (gv, evt, sev) in rows:
        t += dt.timedelta(seconds=r.randint(3, 240))   # irregular gaps
        rec = {"ts": t.isoformat() + "Z", "id": f"EVT-{r.randint(100000, 999999)}",
               "src": gv or f"node-{r.randint(1, 40):02d}", "sev": sev, "evt": evt,
               "dur_ms": r.randint(1, 5000)}
        if group_field:
            rec[group_field] = gv
        recs.append(rec)
    return recs


def _series(r, value_field, points, noise_metrics):
    recs = []
    for label, v in points:
        rec = {"day": label, value_field: v}
        for nm in noise_metrics:
            rec[nm] = _r2(r.uniform(10, 100))
        recs.append(rec)
    return recs


# --------------------------------------------------------------------------- #
# templates
# --------------------------------------------------------------------------- #
def t_aggregate(seed, *, measure="dock-collision events", period="Q1 2026", n=None) -> GistDataset:
    r = rng(seed); n = n if n is not None else r.randint(120, 900)
    ev = _slug(measure)
    recs = _events(r, ev, n, None)
    return GistDataset("aggregate", "events", recs, {"event": "evt"},
                       {"op": "count", "filter": {"field": "evt", "value": ev}},
                       f"There were {n} {measure} in {period}.",
                       [Assertion("count", {"value": n, "measure": measure, "period": period})],
                       "bar", ["table", "log"], f"{measure} — {period}")


def t_ranking(seed, *, category="site", measure="dock-collisions", period="Q1",
              entities=None, action="needs intervention") -> GistDataset:
    r = rng(seed); ents = entities or SITES; ev = _slug(measure)
    vals = sorted([r.randint(20, 110) for _ in ents], reverse=True); vals[0] = vals[1] + r.randint(40, 90)
    pairs = list(zip(ents, vals)); r.shuffle(pairs); counts = dict(pairs)
    recs = _events(r, ev, counts, category)
    winner = max(pairs, key=lambda p: p[1])
    return GistDataset("ranking", "events", recs, {"category": category, "event": "evt"},
                       {"op": "argmax", "filter": {"field": "evt", "value": ev}, "group": category},
                       f"{winner[0]} had the most {measure} in {period} ({winner[1]}) and {action}.",
                       [Assertion("argmax", {"winner": winner[0], "value": winner[1], "measure": measure}, action)],
                       "bar", ["table", "log", "chart"], f"{measure} by {category} ({period})")


def t_period_delta(seed, *, event="failures", a_label="Q2", b_label="Q3", count_a=None, pct=None) -> GistDataset:
    r = rng(seed)
    count_a = count_a if count_a is not None else r.randint(200, 600)
    pct = pct if pct is not None else r.choice([-25, -16, -12, 12, 20, 33])
    count_b = round(count_a * (1 + pct / 100)); ev = _slug(event)
    recs = _events(r, ev, {a_label: count_a, b_label: count_b}, "period")
    real = round(100 * (count_b - count_a) / count_a); direction = "fewer" if real < 0 else "more"
    return GistDataset("period_delta", "events", recs, {"category": "period", "event": "evt"},
                       {"op": "delta", "filter": {"field": "evt", "value": ev}, "group": "period",
                        "a": a_label, "b": b_label},
                       f"There were {abs(real)}% {direction} {event} in {b_label} than {a_label} "
                       f"({count_a} -> {count_b}).",
                       [Assertion("delta", {"count_a": count_a, "count_b": count_b, "pct": abs(real),
                                            "direction": direction, "a": a_label, "b": b_label, "event": event})],
                       "bar", ["table", "log", "chart"], f"{event}: {a_label} vs {b_label}")


def t_anomaly(seed, *, category="robot", measure="error events", entities=None) -> GistDataset:
    r = rng(seed); ents = entities or [f"DR6-{i:03d}" for i in range(10)]; ev = _slug(measure)
    vals = [r.randint(2, 15) for _ in ents]; oi = r.randrange(len(ents))
    others_med = statistics.median([v for i, v in enumerate(vals) if i != oi])
    vals[oi] = int(max(1, others_med) * r.choice([6, 8, 10]))
    med = int(statistics.median(vals)); factor = round(vals[oi] / max(1, med))
    recs = _events(r, ev, dict(zip(ents, vals)), category)
    return GistDataset("anomaly", "events", recs, {"category": category, "event": "evt"},
                       {"op": "outlier", "filter": {"field": "evt", "value": ev}, "group": category},
                       f"{ents[oi]} is an outlier with {vals[oi]} {measure}, about {factor}x the fleet "
                       f"median ({med}).",
                       [Assertion("outlier", {"entity": ents[oi], "value": vals[oi], "median": med, "factor": factor})],
                       "bar", ["table", "log", "chart"], f"{measure} by {category}")


def t_trend(seed, *, metric="mean uptime %", entity="Drift-6", n=12, start=None) -> GistDataset:
    r = rng(seed); start = start if start is not None else _r2(r.uniform(60, 80))
    step = r.choice([-1, 1]) * _r2(r.uniform(1.0, 2.6))
    vals = [_r2(start + step * i + r.uniform(-0.4, 0.4)) for i in range(n)]
    vf = _slug(metric)
    recs = _series(r, vf, list(zip(MONTHS[:n], vals)), ["throughput", "queue_depth"])
    up = vals[-1] > vals[0]
    return GistDataset("trend", "timeseries", recs, {"time": "day", "value": vf},
                       {"op": "trend", "value_field": vf},
                       f"{entity} {metric} {'rose' if up else 'fell'} from {vals[0]} to {vals[-1]} over "
                       f"{MONTHS[0]}-{MONTHS[n-1]} (trending {'up' if up else 'down'}).",
                       [Assertion("trend", {"direction": "up" if up else "down", "start": vals[0],
                                            "end": vals[-1], "entity": entity})],
                       "line", ["table", "log", "chart"], f"{entity} {metric} ({MONTHS[0]}-{MONTHS[n-1]})")


def t_threshold(seed, *, metric="latency (ms)", limit=None, n=30, entity="ingest API") -> GistDataset:
    r = rng(seed); limit = limit if limit is not None else r.choice([200, 250, 300])
    vals = [round(r.uniform(limit * 0.5, limit * 1.4)) for _ in range(n)]
    if sum(v > limit for v in vals) < 2:
        for i in r.sample(range(n), 3):
            vals[i] = limit + r.randint(10, 80)
    count = sum(v > limit for v in vals); vf = _slug(metric)
    recs = _series(r, vf, [(f"D{i+1}", vals[i]) for i in range(n)], ["requests", "errors"])
    return GistDataset("threshold", "timeseries", recs, {"time": "day", "value": vf},
                       {"op": "threshold", "value_field": vf, "limit": limit},
                       f"{entity} {metric} exceeded the {limit} limit on {count} of {n} days.",
                       [Assertion("threshold", {"limit": limit, "count": count, "n": n, "metric": metric})],
                       "line", ["table", "log", "chart"], f"{entity} {metric}")


def t_correlation(seed, *, x="firmware age (months)", y="failure rate", entities=None, sign="positive") -> GistDataset:
    r = rng(seed); ents = entities or [f"fleet-{i:02d}" for i in range(30)]
    recs = []
    for e in ents:
        xv = _r2(r.uniform(1, 24)); base = xv if sign == "positive" else (25 - xv)
        recs.append({"entity": e, "x": xv, "y": _r2(base * r.uniform(0.85, 1.15) + r.uniform(-1.5, 1.5)),
                     "region": r.choice(["N", "S", "E", "W"]), "samples": r.randint(50, 500)})
    rho = _r2(statistics.correlation([p["x"] for p in recs], [p["y"] for p in recs]))
    real = "positive" if rho > 0 else "negative"
    return GistDataset("correlation", "paired", recs, {"entity": "entity", "x": "x", "y": "y"},
                       {"op": "correlation", "x": "x", "y": "y"},
                       f"Higher {x} is associated with {'higher' if real=='positive' else 'lower'} {y} "
                       f"across the fleet (a {real} correlation).",
                       [Assertion("correlation", {"sign": real, "x": x, "y": y})],
                       "scatter", ["table", "log", "chart"], f"{y} vs {x}")


TEMPLATES = {
    "aggregate": t_aggregate, "ranking": t_ranking, "period_delta": t_period_delta,
    "trend": t_trend, "correlation": t_correlation, "anomaly": t_anomaly, "threshold": t_threshold,
}

PERIOD_PAIRS = [("Q1", "Q2"), ("Q2", "Q3"), ("Q3", "Q4"), ("H1", "H2"), ("2024", "2025")]
PERIODS = ["Q1 2026", "Q2 2026", "Q3 2026", "H1 2026", "FY2025"]
ACTIONS = ["needs intervention", "should be prioritized for maintenance",
           "warrants a site audit", "requires a remediation plan"]

# Minimal realism constraints: only restrict modalities where a format would be implausible
# (e.g. revenue/financial KPIs are not raw event logs). Everything else keeps full variability —
# in a real company a fact shows up in many forms (logs, exports, dashboards).
ALLOWED_MODALITIES = {
    "sales_finance": {"table", "chart"},        # revenue/orders KPIs: exports & dashboards, not raw logs
    "manufacturing_qa": {"table", "chart"},     # yield/defect KPIs: QA dashboards & exports
}

THEMES: dict[str, dict] = {
    "fleet_reliability": {
        "categories": {"site": SITES, "robot": [f"DR6-{i:03d}" for i in range(8)]},
        "events": ["dock-collisions", "e-stops", "failed recoveries"],
        "timeseries": [("mean uptime", "%"), ("MTBF", "hrs")],
        "threshold": ("recovery time", "s", 90), "correlation": ("utilization %", "failure rate")},
    "battery_energy": {
        "categories": {"robot": [f"DR6-{i:03d}" for i in range(8)], "dock": [f"DOCK-{i}" for i in range(6)]},
        "events": ["thermal cutoffs", "deep-discharge events", "charge faults"],
        "timeseries": [("battery capacity", "%"), ("energy per 100 tasks", "kWh")],
        "threshold": ("cell temperature", "C", 55), "correlation": ("charge cycles", "capacity loss %")},
    "manufacturing_qa": {
        "categories": {"supplier": ["Kestrel", "Halden", "Orrin", "Bellweather", "Tamsin"],
                       "line": [f"LINE-{i}" for i in range(1, 5)]},
        "events": ["defects", "reworks", "failed QA tests"],
        "timeseries": [("line yield", "%"), ("units per shift", "units")],
        "threshold": ("defect rate", "ppm", 800), "correlation": ("line speed", "defect rate")},
    "software_firmware": {
        "categories": {"service": ["ingest", "scheduler", "gateway", "telemetry", "auth"],
                       "firmware": ["Cortex 3.8", "Cortex 4.0", "Cortex 4.1", "Cortex 4.2"]},
        "events": ["API errors", "crash reports", "failed deploys"],
        "timeseries": [("p95 latency", "ms"), ("rollout", "%")],
        "threshold": ("p95 latency", "ms", 250), "correlation": ("firmware age (months)", "failure rate")},
    "support_crm": {
        "categories": {"category": ["battery", "navigation", "docking", "perception", "firmware"],
                       "product": ["Drift-4", "Drift-6", "Sable-X2"]},
        "events": ["tickets", "escalations", "reopened tickets"],
        "timeseries": [("median resolution", "hrs"), ("CSAT", "%")],
        "threshold": ("resolution time", "hrs", 48), "correlation": ("ticket volume", "churn %")},
    "sales_finance": {
        "categories": {"segment": ["Drift AMRs", "Sable drones", "Perception", "Support & SaaS"],
                       "region": ["Cascadia", "Northbloc", "Harborline", "Meridian", "Sundace"]},
        "events": ["orders", "cancellations", "upgrades"],
        "timeseries": [("ARR", "$M"), ("units shipped", "units")],
        "threshold": ("discount", "%", 20), "correlation": ("discount %", "gross margin %")},
    "security": {
        "categories": {"gateway": ["GW-A", "GW-B", "GW-C", "GW-D"],
                       "account_type": ["operator", "admin", "service", "vendor"]},
        "events": ["failed logins", "intrusion alerts", "policy violations"],
        "timeseries": [("patch compliance", "%"), ("alerts per day", "alerts")],
        "threshold": ("failed logins per hour", "count", 30), "correlation": ("exposure score", "incidents")},
    "supply_chain": {
        "categories": {"vendor": ["Kestrel", "Halden", "Orrin", "Bellweather", "Tamsin"],
                       "component": ["LIDAR-mod", "drive-unit", "battery-pack", "MCU-board", "camera"]},
        "events": ["stock-outs", "late shipments", "quality holds"],
        "timeseries": [("lead time", "days"), ("BOM cost", "$")],
        "threshold": ("lead time", "days", 21), "correlation": ("vendor concentration %", "delay days")},
    "drones_sable": {
        "categories": {"drone": [f"SX2-{i:03d}" for i in range(8)],
                       "route": ["R-NORTH", "R-COAST", "R-INLAND", "R-RIDGE"]},
        "events": ["geofence breaches", "mission aborts", "link drops"],
        "timeseries": [("mission success", "%"), ("flight hours", "hrs")],
        "threshold": ("wind speed at abort", "m/s", 12), "correlation": ("wind speed", "abort rate")},
    "sensors": {
        "categories": {"sensor": ["Lumen-L2", "Lumen-L3", "Tessera-V3"],
                       "robot": [f"DR6-{i:03d}" for i in range(8)]},
        "events": ["sensor dropouts", "miscalibrations", "frame drops"],
        "timeseries": [("detection accuracy", "%"), ("false-positive rate", "%")],
        "threshold": ("false-positive rate", "%", 5), "correlation": ("calibration age (days)", "false-positive rate")},
    "deployments": {
        "categories": {"customer": ["Northbloc Logistics", "Harborline Freight", "Meridian Foods",
                                     "Cascade Retail", "Sundace Mfg"], "site": SITES},
        "events": ["onboarding incidents", "SLA breaches", "support visits"],
        "timeseries": [("fleet size", "robots"), ("SLA compliance", "%")],
        "threshold": ("SLA breaches per month", "count", 3), "correlation": ("fleet size", "incident rate")},
}


def sample_gist(seed) -> tuple[GistDataset, str, str]:
    r = rng(seed)
    template = r.choice(list(TEMPLATES))
    theme_name = r.choice(list(THEMES)); th = THEMES[theme_name]
    cat_name, cat_ents = r.choice(list(th["categories"].items()))
    if template == "aggregate":
        meas = r.choice(th["events"]); per = r.choice(PERIODS)
        g = t_aggregate(seed, measure=meas, period=per); g.topic = f"how many {meas} occurred in {per}"
    elif template == "ranking":
        meas = r.choice(th["events"])
        g = t_ranking(seed, category=cat_name, measure=meas, period=r.choice(["Q1", "Q2", "Q3"]),
                      entities=cat_ents, action=r.choice(ACTIONS))
        g.topic = f"which {cat_name} had the most {meas}, and what action it needs"
    elif template == "anomaly":
        meas = r.choice(th["events"])
        g = t_anomaly(seed, category=cat_name, measure=meas, entities=cat_ents)
        g.topic = f"which {cat_name} is the outlier in {meas} (and by how much vs the median)"
    elif template == "period_delta":
        a, b = r.choice(PERIOD_PAIRS); ev = r.choice(th["events"])
        g = t_period_delta(seed, event=ev, a_label=a, b_label=b); g.topic = f"how {ev} changed from {a} to {b}"
    elif template == "trend":
        m, u = r.choice(th["timeseries"]); ent = r.choice(cat_ents)
        g = t_trend(seed, metric=f"{m} ({u})", entity=ent); g.topic = f"the {m} trend for {ent}"
    elif template == "threshold":
        m, u, lim = th["threshold"]; ent = r.choice(cat_ents)
        g = t_threshold(seed, metric=f"{m} ({u})", limit=lim, entity=ent)
        g.topic = f"how often {ent} {m} exceeded its limit"
    else:
        x, y = th["correlation"]
        g = t_correlation(seed, x=x, y=y); g.topic = f"the relationship between {x} and {y}"
    allowed = ALLOWED_MODALITIES.get(theme_name)
    mods = [m for m in g.compatible_modalities if (allowed is None or m in allowed)]
    modality = r.choice(mods or g.compatible_modalities)
    return g, modality, theme_name
