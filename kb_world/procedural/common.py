"""Shared helpers for procedural KB generators (logs / tables / charts).

Design principle (the 'latent essence' rule): a generator emits a large raw artifact
(log / table / chart) AND computes the *derived facts* — the condensed insight a human
would retain ("the system failed 137 times, mostly from sensor dropout") — from the data
it actually emitted. The oracle stores the derived facts; the raw artifact goes in the KB.

Ground truth is therefore exact *by construction*. `reproduce_check.py` independently
re-parses each raw artifact and recomputes the aggregates to confirm oracle == data, so a
generator bug can never silently desync the answer key.

Generators are deterministic given a seed.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any


@dataclass
class DerivedFact:
    """One unit of latent-essence knowledge derived from a raw artifact."""
    fact_id: str
    attribute: str
    value: Any
    unit: str | None
    essence: str            # the human-readable condensed insight (what should be retained)
    derivation: str         # how to compute it from the raw artifact (for the answer key / judge)


@dataclass
class ProceduralArtifact:
    kind: str                                   # 'telemetry_log' | 'table' | 'chart' | ...
    raw_paths: list[str] = field(default_factory=list)      # KB-visible files (agent reads these)
    oracle_paths: list[str] = field(default_factory=list)   # oracle-private (e.g. chart source/CSV)
    derived_facts: list[DerivedFact] = field(default_factory=list)
    stats: dict[str, Any] = field(default_factory=dict)     # size / line counts for review


def rng(seed: int | str) -> random.Random:
    return random.Random(seed if isinstance(seed, int) else hash(seed) & 0xFFFFFFFF)


def human_int(n: int) -> str:
    return f"{n:,}"
