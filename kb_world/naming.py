"""Realistic KB file paths: natural names with real-world variability, arranged in folders.

Avoids tells like `gist_017_anomaly_supply_chain_log.csv`. Produces e.g.
`supply-chain/exports/Late shipments by vendor 2026-Q2.csv`, `engineering/logs/api_errors-2026-05-03.log`,
`finance/reports/Q2 revenue mix.png`, `products/Drift-8 datasheet.md`.
"""
from __future__ import annotations

import re

AREA_BY_THEME = {
    "fleet_reliability": "operations", "battery_energy": "operations", "sensors": "operations",
    "drones_sable": "operations", "manufacturing_qa": "manufacturing", "supply_chain": "supply-chain",
    "software_firmware": "engineering", "support_crm": "support", "sales_finance": "finance",
    "security": "security", "deployments": "customer-success",
}
AREA_BY_DOCTYPE = {
    "announcement": "announcements", "release_notes": "engineering/releases", "recall": "bulletins",
    "datasheet": "products", "spec": "products", "policy": "policies", "email": "correspondence",
    "memo": "reports", "meeting_notes": "meetings", "brand_guide": "brand",
}
SUB = {"log": "logs", "table": "exports", "chart": "reports"}
EXT = {"log": "log", "table": "csv", "chart": "png", "text": "md"}


def _words(s: str) -> list[str]:
    return [w for w in re.sub(r"[^A-Za-z0-9 ]+", " ", s).split() if w][:6]


def gist_path(rng, theme: str, modality: str, base_text: str, date: str) -> str:
    """Realistic relative path (under kb/) for a gist artifact."""
    area = AREA_BY_THEME.get(theme, "reports"); sub = SUB.get(modality, "data")
    ext = EXT.get(modality, "dat")
    words = _words(base_text) or ["report"]
    ym, ymd = date[:7], date
    style = rng.choice(["snake", "kebab", "title", "prefix", "plain"])
    if style == "snake":
        name = "_".join(w.lower() for w in words) + f"_{ym}"
    elif style == "kebab":
        name = "-".join(w.lower() for w in words) + f"-{ymd}"
    elif style == "title":
        name = " ".join(words) + f" {ym}"
    elif style == "prefix":
        name = f"{ym} " + " ".join(words)
    else:
        name = " ".join(words)
    return f"kb/{area}/{sub}/{name}.{ext}"


def narrative_path(rng, doc_type: str, base_text: str, date: str) -> str:
    """Realistic relative path (under kb/) for a narrative doc."""
    area = AREA_BY_DOCTYPE.get(doc_type, "reports")
    words = _words(base_text) or ["note"]
    ym = date[:7]
    style = rng.choice(["title", "title", "snake", "prefix"])
    if style == "snake":
        name = "_".join(w.lower() for w in words)
    elif style == "prefix":
        name = f"{ym} " + " ".join(words)
    else:
        name = " ".join(words)
    return f"kb/{area}/{name}.md"


def dedupe(path: str, taken: set[str]) -> str:
    if path not in taken:
        taken.add(path); return path
    stem, dot, ext = path.rpartition(".")
    i = 2
    while f"{stem} ({i}).{ext}" in taken:
        i += 1
    p = f"{stem} ({i}).{ext}"; taken.add(p); return p
