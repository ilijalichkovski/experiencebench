"""Gist-first verifiable data generation.

A GIST is a parametric claim about data (e.g. "NB-WEST has the most collisions", "failures
fell 16% Q2->Q3", "uptime trends down"). A template builds a modality-AGNOSTIC `GistDataset`
(canonical raw `records` + `assertions` + `statement` + intrinsic data-shape) whose params ARE
the answer — the data is constructed to embody the gist, so it is verifiable by construction.
A separate renderer (gist_render.py) emits the dataset as a log / table / chart; the
reproduce-check re-parses any modality back to records and recomputes the assertions.

Data shapes (modality-agnostic):
  - "events": rows are individual events; optional `category` column; the MEASURE is the row
    count (per category if present). Log/table show raw rows (agent must aggregate); chart shows
    the aggregate.
  - "timeseries": rows are {time, value}. Log/table show readings; chart is a line.
  - "paired": rows are {entity, x, y}. Log/table show pairs; chart is a scatter.

Each gist becomes a knowledge item (KI): `statement` (judge-checked) + `assertions` whose
concrete values are the deterministic answer key (unguessable → proves the agent aggregated).
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from typing import Any

from .procedural.common import rng

SITES = ["NB-WEST", "NB-EAST", "CASCADE-1", "CASCADE-2", "HARBOR-3"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep"]


@dataclass
class Assertion:
    """A deterministic, recomputable claim. `values` holds concrete checkable items
    (numbers/labels) that become required_values for the env answer key."""
    kind: str                       # count|argmax|delta|trend|correlation|outlier|threshold
    values: dict[str, Any]
    note: str = ""


@dataclass
class GistDataset:
    template: str
    shape: str                      # events | timeseries | paired
    records: list[dict]             # canonical RAW data (granular)
    columns: dict[str, str]         # roles -> column name (category?/time/value/x/y/entity)
    statement: str                  # NL gist (judge-checked)
    assertions: list[Assertion]
    chart_type: str                 # bar | line | pie | scatter
    compatible_modalities: list[str] = field(default_factory=list)
    title: str = ""

    def required_values(self) -> list:
        out: list = []
        for a in self.assertions:
            for v in a.values.values():
                if isinstance(v, (int, float, str)) and not isinstance(v, bool) and v not in out:
                    out.append(v)
        return out


def _r2(x: float) -> float:
    return round(float(x), 2)


# --------------------------------------------------------------------------- #
# templates -> GistDataset (data built to embody the gist)
# --------------------------------------------------------------------------- #
def t_aggregate(seed, *, measure="dock-collision events", period="Q1 2026", n=None) -> GistDataset:
    r = rng(seed)
    n = n if n is not None else r.randint(120, 900)
    return GistDataset(
        template="aggregate", shape="events", records=[{"event": measure} for _ in range(n)],
        columns={"event": "event"}, chart_type="bar", compatible_modalities=["table", "log"],
        title=f"{measure} — {period}",
        statement=f"There were {n} {measure} in {period}.",
        assertions=[Assertion("count", {"value": n, "measure": measure, "period": period})])


def t_ranking(seed, *, category="site", measure="dock-collisions", period="Q1",
              entities=None, action="needs intervention") -> GistDataset:
    r = rng(seed)
    ents = entities or SITES
    vals = sorted([r.randint(20, 110) for _ in ents], reverse=True)
    vals[0] = vals[1] + r.randint(40, 90)
    pairs = list(zip(ents, vals)); r.shuffle(pairs)
    records = [{category: e} for e, v in pairs for _ in range(v)]  # raw exploded events
    winner = max(pairs, key=lambda p: p[1])
    return GistDataset(
        template="ranking", shape="events", records=records,
        columns={"category": category}, chart_type="bar",
        compatible_modalities=["table", "log", "chart"], title=f"{measure} by {category} ({period})",
        statement=f"{winner[0]} had the most {measure} in {period} ({winner[1]}) and {action}.",
        assertions=[Assertion("argmax", {"winner": winner[0], "value": winner[1],
                                         "measure": measure}, note=action)])


def t_period_delta(seed, *, event="failures", a_label="Q2", b_label="Q3",
                   count_a=None, pct=None) -> GistDataset:
    r = rng(seed)
    count_a = count_a if count_a is not None else r.randint(200, 600)
    pct = pct if pct is not None else r.choice([-25, -16, -12, 12, 20, 33])
    count_b = round(count_a * (1 + pct / 100))
    records = ([{"period": a_label} for _ in range(count_a)]
               + [{"period": b_label} for _ in range(count_b)])
    real_pct = round(100 * (count_b - count_a) / count_a)
    direction = "fewer" if real_pct < 0 else "more"
    return GistDataset(
        template="period_delta", shape="events", records=records,
        columns={"category": "period"}, chart_type="bar",
        compatible_modalities=["table", "log", "chart"], title=f"{event}: {a_label} vs {b_label}",
        statement=f"There were {abs(real_pct)}% {direction} {event} in {b_label} than {a_label} "
                  f"({count_a} -> {count_b}).",
        assertions=[Assertion("delta", {"count_a": count_a, "count_b": count_b, "pct": abs(real_pct),
                                        "direction": direction, "a": a_label, "b": b_label,
                                        "event": event})])


def t_trend(seed, *, metric="mean uptime %", entity="Drift-6", n=6, start=None) -> GistDataset:
    r = rng(seed)
    start = start if start is not None else _r2(r.uniform(60, 80))
    step = r.choice([-1, 1]) * _r2(r.uniform(1.2, 3.5))
    vals = [_r2(start + step * i + r.uniform(-0.3, 0.3)) for i in range(n)]
    records = [{"month": MONTHS[i], "value": vals[i]} for i in range(n)]
    up = vals[-1] > vals[0]
    return GistDataset(
        template="trend", shape="timeseries", records=records,
        columns={"time": "month", "value": "value"}, chart_type="line",
        compatible_modalities=["table", "log", "chart"],
        title=f"{entity} {metric} ({MONTHS[0]}-{MONTHS[n-1]})",
        statement=f"{entity} {metric} {'rose' if up else 'fell'} from {vals[0]} to {vals[-1]} "
                  f"over {MONTHS[0]}-{MONTHS[n-1]} (trending {'up' if up else 'down'}).",
        assertions=[Assertion("trend", {"direction": "up" if up else "down", "start": vals[0],
                                        "end": vals[-1], "entity": entity})])


def t_correlation(seed, *, x="firmware age (months)", y="failure rate",
                  entities=None, sign="positive") -> GistDataset:
    r = rng(seed)
    ents = entities or [f"fleet-{i:02d}" for i in range(12)]
    recs = []
    for e in ents:
        xv = _r2(r.uniform(1, 24))
        base = xv if sign == "positive" else (25 - xv)
        recs.append({"entity": e, "x": xv, "y": _r2(base * r.uniform(0.85, 1.15) + r.uniform(-1, 1))})
    rho = _r2(statistics.correlation([p["x"] for p in recs], [p["y"] for p in recs]))
    real = "positive" if rho > 0 else "negative"
    return GistDataset(
        template="correlation", shape="paired", records=recs,
        columns={"entity": "entity", "x": "x", "y": "y"}, chart_type="scatter",
        compatible_modalities=["table", "log", "chart"], title=f"{y} vs {x}",
        statement=f"Higher {x} is associated with {'higher' if real=='positive' else 'lower'} {y} "
                  f"across the fleet (a {real} correlation).",
        assertions=[Assertion("correlation", {"sign": real, "x": x, "y": y})])


def t_anomaly(seed, *, category="robot", measure="error events", entities=None) -> GistDataset:
    r = rng(seed)
    ents = entities or [f"DR6-{i:03d}" for i in range(10)]
    vals = [r.randint(2, 15) for _ in ents]
    oi = r.randrange(len(ents))
    others_med = statistics.median([v for i, v in enumerate(vals) if i != oi])
    vals[oi] = int(max(1, others_med) * r.choice([6, 8, 10]))
    med = int(statistics.median(vals))           # median of the FINAL emitted data
    factor = round(vals[oi] / max(1, med))
    records = [{category: ents[i]} for i in range(len(ents)) for _ in range(vals[i])]
    return GistDataset(
        template="anomaly", shape="events", records=records,
        columns={"category": category}, chart_type="bar",
        compatible_modalities=["table", "log", "chart"], title=f"{measure} by {category}",
        statement=f"{ents[oi]} is an outlier with {vals[oi]} {measure}, about {factor}x the fleet "
                  f"median ({med}).",
        assertions=[Assertion("outlier", {"entity": ents[oi], "value": vals[oi], "median": med,
                                          "factor": factor})])


def t_threshold(seed, *, metric="latency (ms)", limit=None, n=14, entity="ingest API") -> GistDataset:
    r = rng(seed)
    limit = limit if limit is not None else r.choice([200, 250, 300])
    vals = [round(r.uniform(limit * 0.5, limit * 1.4)) for _ in range(n)]
    if sum(v > limit for v in vals) < 2:
        for i in r.sample(range(n), 3):
            vals[i] = limit + r.randint(10, 80)
    count = sum(v > limit for v in vals)
    records = [{"day": f"D{i+1}", "value": vals[i]} for i in range(n)]
    return GistDataset(
        template="threshold", shape="timeseries", records=records,
        columns={"time": "day", "value": "value"}, chart_type="line",
        compatible_modalities=["table", "log", "chart"], title=f"{entity} {metric}",
        statement=f"{entity} {metric} exceeded the {limit} limit on {count} of {n} days.",
        assertions=[Assertion("threshold", {"limit": limit, "count": count, "n": n,
                                            "metric": metric})])


TEMPLATES = {
    "aggregate": t_aggregate, "ranking": t_ranking, "period_delta": t_period_delta,
    "trend": t_trend, "correlation": t_correlation, "anomaly": t_anomaly, "threshold": t_threshold,
}
