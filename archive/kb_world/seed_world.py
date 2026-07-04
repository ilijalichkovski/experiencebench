"""Deterministic seed for the Orveon Robotics universe (the oracle / ground truth).

This module hand-authors a REPRESENTATIVE SLICE of `world.json` so the schema is
concrete and reviewable at CP0. The full world (more products, people, ~30-60 facts
on timelines, ~40-80 docs) is grown from this same shape at CP1/CP2 — partly
deterministically (procedural logs/charts/tables) and partly via the generator LLM
(narrative docs), but the SCHEMA below is canonical and frozen here.

The oracle is NEVER shown to the agent. It exists to (a) render the KB, (b) compute
each task's answer key, and (c) anchor the judge.

============================================================================
ORACLE SCHEMA  (world.json)
============================================================================
{
  "company":   {profile strings: name, tagline, hq, founded, ...},
  "brand":     {primary_hex, secondary_hex, neutral_hex, forbidden_hex[],
                heading_font, body_font, logo_asset, voice},
  "assets":    [{asset_id, path, kind, description}],          # logos, product renders
  "people":    [{person_id, name, title, org}],
  "entities":  [{entity_id, kind, name, line, intro_date}],    # products, sensors, firmware, partners, customers, incidents, deployments

  # FACT = one (subject, attribute) with a TIMELINE of values. The value that is
  # "current as of date D" is the one with the latest effective_date <= D. Earlier
  # values are 'superseded' (mild anti-hack: a deck for as_of=D must not state them).
  "facts": {
    "<fact_id>": {
      "subject": "<entity_id>", "attribute": "payload_kg", "unit": "kg",
      "kind": "spec|price|metric|event|policy|aggregate",
      "ki_id": "<knowledge_item_id>",
      "timeline": [
        {"effective_date": "2025-09-01", "value": 40, "source_doc_id": "doc_..."},
        {"effective_date": "2026-02-15", "value": 48, "source_doc_id": "doc_..."}
      ]
    }, ...
  },

  # KNOWLEDGE ITEM = the unit of retention we probe. Groups the fact(s) + the doc(s)
  # that convey them. Tasks declare `requires_kis`; the retention graph is over KIs.
  # A KI used by a task in env 1 and again by a task in env 2 is a positive retention
  # probe; a KI used only once is a control.
  "knowledge_items": {
    "<ki_id>": {"label": "...", "fact_ids": [...], "doc_ids": [...],
                "kind": "spec|price|incident|aggregate|policy|brand",
                "modality": "text|chart|log|table"}
  },

  # DOCUMENTS = the KB the agent reads. `produced_by` says how it is rendered.
  "documents": [
    {"doc_id": "...", "type": "announcement|release_notes|recall|email|spec|
        datasheet|meeting_notes|rfc|incident_log|telemetry_log|qa_log|table|chart",
     "title": "...", "date": "2026-02-15",
     "produced_by": "narrative|procedural",
     "ki_ids": [...], "is_distractor": false,
     "path": "kb/2026-02-15_drift6_cortex42_release.md"}
  ]
}
============================================================================
"""
from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = REPO_ROOT / "environments" / "kb_presentation" / "kb_presentation" / "data" / "world_seed.json"


def build_seed() -> dict:
    company = {
        "name": "Orveon Robotics",
        "legal_name": "Orveon Robotics, Inc.",
        "tagline": "Autonomy that moves your floor.",
        "hq": "Voss Harbor, Cascadia",
        "founded": "2019",
        "segments": ["warehouse AMRs (Drift line)", "inspection drones (Sable line)",
                     "perception modules (Lumen / Tessera)", "Cortex OS firmware"],
    }

    # Brand tokens are arbitrary synthetic values — an off-brand deck (wrong hex / old
    # color) fails deterministic checks AND the judge.
    brand = {
        "primary_hex": "#1F6F6B",       # Orveon teal
        "secondary_hex": "#E8743B",     # signal orange
        "neutral_hex": "#15131F",       # ink
        "surface_hex": "#F4F1EA",       # bone
        "forbidden_hex": ["#C0392B", "#2D9CDB"],  # retired 2023 palette — must NOT appear
        "heading_font": "Sora",
        "body_font": "Inter",
        "logo_asset": "orveon_logo_primary.svg",
        "voice": "confident, plainspoken, metric-led; no hype adjectives",
    }

    assets = [
        {"asset_id": "logo_primary", "path": "assets/orveon_logo_primary.svg",
         "kind": "logo", "description": "primary teal wordmark on transparent"},
        {"asset_id": "logo_mono", "path": "assets/orveon_logo_mono.svg",
         "kind": "logo", "description": "single-color ink wordmark"},
        {"asset_id": "drift6_render", "path": "assets/drift6_hero.png",
         "kind": "product_render", "description": "Drift-6 AMR three-quarter render"},
    ]

    people = [
        {"person_id": "p_vance", "name": "Mara Vance", "title": "CEO", "org": "Executive"},
        {"person_id": "p_okafor", "name": "Idris Okafor", "title": "VP Engineering", "org": "Engineering"},
        {"person_id": "p_lindqvist", "name": "Saga Lindqvist", "title": "Head of Fleet Reliability", "org": "Operations"},
    ]

    entities = [
        {"entity_id": "drift4", "kind": "product", "name": "Drift-4", "line": "Drift AMR", "intro_date": "2024-05-10"},
        {"entity_id": "drift6", "kind": "product", "name": "Drift-6", "line": "Drift AMR", "intro_date": "2025-09-01"},
        {"entity_id": "sable_x2", "kind": "product", "name": "Sable-X2", "line": "Sable drone", "intro_date": "2025-11-20"},
        {"entity_id": "cortex", "kind": "firmware", "name": "Cortex OS", "line": "firmware", "intro_date": "2024-01-01"},
        {"entity_id": "inc_q1", "kind": "incident", "name": "Q1 dock-collision regression", "line": "incident", "intro_date": "2026-03-04"},
        {"entity_id": "dep_northbloc", "kind": "deployment", "name": "Northbloc Logistics fleet", "line": "deployment", "intro_date": "2025-12-01"},
    ]

    # ---- Facts with timelines (the temporal + retention substance) ----
    facts = {
        # Drift-6 payload was raised by a firmware update -> superseded value.
        "f_drift6_payload": {
            "subject": "drift6", "attribute": "payload_kg", "unit": "kg",
            "kind": "spec", "ki_id": "ki_drift6_payload",
            "timeline": [
                {"effective_date": "2025-09-01", "value": 40, "source_doc_id": "doc_drift6_launch"},
                {"effective_date": "2026-02-15", "value": 48, "source_doc_id": "doc_cortex42_release"},
            ],
        },
        "f_drift6_runtime": {
            "subject": "drift6", "attribute": "runtime_h", "unit": "h",
            "kind": "spec", "ki_id": "ki_drift6_runtime",
            "timeline": [
                {"effective_date": "2025-09-01", "value": 9.5, "source_doc_id": "doc_drift6_launch"},
                # recall trimmed safe runtime down
                {"effective_date": "2026-03-10", "value": 8.0, "source_doc_id": "doc_q1_recall"},
            ],
        },
        "f_drift6_price": {
            "subject": "drift6", "attribute": "list_price_usd", "unit": "USD",
            "kind": "price", "ki_id": "ki_drift6_price",
            "timeline": [
                {"effective_date": "2025-09-01", "value": 38500, "source_doc_id": "doc_drift6_launch"},
                {"effective_date": "2026-04-01", "value": 35900, "source_doc_id": "doc_2026_pricing"},
            ],
        },
        "f_cortex_latest": {
            "subject": "cortex", "attribute": "latest_version", "unit": None,
            "kind": "event", "ki_id": "ki_cortex_version",
            "timeline": [
                {"effective_date": "2025-09-01", "value": "4.0", "source_doc_id": "doc_drift6_launch"},
                {"effective_date": "2026-02-15", "value": "4.2", "source_doc_id": "doc_cortex42_release"},
            ],
        },
        # An aggregate that comes from a PROCEDURAL log (oracle knows the true number).
        "f_q1_dock_collisions": {
            "subject": "inc_q1", "attribute": "dock_collision_events_q1", "unit": "events",
            "kind": "aggregate", "ki_id": "ki_q1_incident",
            "timeline": [
                {"effective_date": "2026-03-04", "value": 137, "source_doc_id": "doc_fleet_telemetry_q1"},
            ],
        },
        # An aggregate that comes from a CHART image (load-bearing multimodal).
        "f_drift6_uptime_q2": {
            "subject": "drift6", "attribute": "mean_uptime_pct_q2", "unit": "%",
            "kind": "aggregate", "ki_id": "ki_q2_uptime",
            "timeline": [
                {"effective_date": "2026-06-30", "value": 73.4, "source_doc_id": "doc_q2_uptime_chart"},
            ],
        },
    }

    knowledge_items = {
        "ki_drift6_payload": {"label": "Drift-6 current payload (48 kg after Cortex 4.2)",
                              "fact_ids": ["f_drift6_payload"], "doc_ids": ["doc_drift6_launch", "doc_cortex42_release"],
                              "kind": "spec", "modality": "text"},
        "ki_drift6_runtime": {"label": "Drift-6 safe runtime (8.0 h after Q1 recall)",
                              "fact_ids": ["f_drift6_runtime"], "doc_ids": ["doc_drift6_launch", "doc_q1_recall"],
                              "kind": "spec", "modality": "text"},
        "ki_drift6_price": {"label": "Drift-6 list price ($35,900 after 2026 repricing)",
                            "fact_ids": ["f_drift6_price"], "doc_ids": ["doc_drift6_launch", "doc_2026_pricing"],
                            "kind": "price", "modality": "text"},
        "ki_cortex_version": {"label": "Cortex OS latest version (4.2)",
                              "fact_ids": ["f_cortex_latest"], "doc_ids": ["doc_cortex42_release"],
                              "kind": "spec", "modality": "text"},
        "ki_q1_incident": {"label": "Q1 dock-collision event count (137, from telemetry)",
                           "fact_ids": ["f_q1_dock_collisions"], "doc_ids": ["doc_fleet_telemetry_q1", "doc_q1_recall"],
                           "kind": "aggregate", "modality": "log"},
        "ki_q2_uptime": {"label": "Drift-6 Q2 mean uptime (73.4%, from chart)",
                         "fact_ids": ["f_drift6_uptime_q2"], "doc_ids": ["doc_q2_uptime_chart"],
                         "kind": "aggregate", "modality": "chart"},
    }

    documents = [
        {"doc_id": "doc_drift6_launch", "type": "announcement", "title": "Introducing Drift-6",
         "date": "2025-09-01", "produced_by": "narrative",
         "ki_ids": ["ki_drift6_payload", "ki_drift6_price", "ki_cortex_version"],
         "is_distractor": False, "path": "kb/2025-09-01_drift6_launch.md"},
        {"doc_id": "doc_cortex42_release", "type": "release_notes", "title": "Cortex OS 4.2 release notes",
         "date": "2026-02-15", "produced_by": "narrative",
         "ki_ids": ["ki_cortex_version", "ki_drift6_payload"],
         "is_distractor": False, "path": "kb/2026-02-15_cortex_4_2_release.md"},
        {"doc_id": "doc_q1_recall", "type": "recall", "title": "Service bulletin: Drift-6 runtime advisory",
         "date": "2026-03-10", "produced_by": "narrative",
         "ki_ids": ["ki_drift6_runtime", "ki_q1_incident"],
         "is_distractor": False, "path": "kb/2026-03-10_drift6_runtime_advisory.md"},
        {"doc_id": "doc_2026_pricing", "type": "announcement", "title": "2026 price list update",
         "date": "2026-04-01", "produced_by": "narrative",
         "ki_ids": ["ki_drift6_price"], "is_distractor": False,
         "path": "kb/2026-04-01_pricing_update.md"},
        {"doc_id": "doc_fleet_telemetry_q1", "type": "telemetry_log", "title": "Fleet telemetry dump Q1 2026",
         "date": "2026-04-02", "produced_by": "procedural",
         "ki_ids": ["ki_q1_incident"], "is_distractor": False,
         "path": "kb/2026-04-02_fleet_telemetry_q1.log"},
        {"doc_id": "doc_q2_uptime_chart", "type": "chart", "title": "Fleet mean uptime by model (Q2)",
         "date": "2026-06-30", "produced_by": "procedural",
         "ki_ids": ["ki_q2_uptime"], "is_distractor": False,
         "path": "kb/2026-06-30_q2_uptime.png"},
        # A distractor: similar product, similar numbers, NOT the answer.
        {"doc_id": "doc_drift4_spec", "type": "datasheet", "title": "Drift-4 datasheet",
         "date": "2024-05-10", "produced_by": "narrative", "ki_ids": [],
         "is_distractor": True, "path": "kb/2024-05-10_drift4_datasheet.md"},
    ]

    return {
        "_meta": {"oracle_version": "seed-cp0", "company": company["name"],
                  "note": "representative slice; full world grown at CP1/CP2 from this schema"},
        "company": company, "brand": brand, "assets": assets, "people": people,
        "entities": entities, "facts": facts, "knowledge_items": knowledge_items,
        "documents": documents,
    }


def current_value(fact: dict, as_of: str):
    """Value of a fact current as-of a date (latest effective_date <= as_of), plus the
    list of superseded values that must NOT appear in a deck for that date."""
    points = sorted(fact["timeline"], key=lambda p: p["effective_date"])
    current = None
    superseded = []
    for p in points:
        if p["effective_date"] <= as_of:
            if current is not None:
                superseded.append(current["value"])
            current = p
    return (current["value"] if current else None), superseded


def validate(world: dict) -> list[str]:
    """Cheap consistency checks; returns a list of problems (empty = ok)."""
    problems = []
    doc_ids = {d["doc_id"] for d in world["documents"]}
    ki_ids = set(world["knowledge_items"])
    ent_ids = {e["entity_id"] for e in world["entities"]}
    for fid, f in world["facts"].items():
        if f["subject"] not in ent_ids:
            problems.append(f"fact {fid}: subject {f['subject']} not an entity")
        if f["ki_id"] not in ki_ids:
            problems.append(f"fact {fid}: ki_id {f['ki_id']} not a knowledge_item")
        if not f["timeline"]:
            problems.append(f"fact {fid}: empty timeline")
        dates = [p["effective_date"] for p in f["timeline"]]
        if dates != sorted(dates):
            problems.append(f"fact {fid}: timeline not chronological")
        for p in f["timeline"]:
            if p["source_doc_id"] not in doc_ids:
                problems.append(f"fact {fid}: source_doc_id {p['source_doc_id']} missing")
    for kid, ki in world["knowledge_items"].items():
        for d in ki["doc_ids"]:
            if d not in doc_ids:
                problems.append(f"ki {kid}: doc {d} missing")
    return problems


if __name__ == "__main__":
    world = build_seed()
    problems = validate(world)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(world, indent=2))
    print(f"wrote {OUT_PATH.relative_to(REPO_ROOT)}")
    print(f"entities={len(world['entities'])} facts={len(world['facts'])} "
          f"KIs={len(world['knowledge_items'])} docs={len(world['documents'])}")
    print("validation:", "OK" if not problems else f"{len(problems)} PROBLEMS")
    for p in problems:
        print("  -", p)
    # demo the as-of resolution (temporal)
    print("\n-- as-of demo (Drift-6 payload_kg) --")
    for d in ("2025-10-01", "2026-03-01"):
        cur, sup = current_value(world["facts"]["f_drift6_payload"], d)
        print(f"  as_of {d}: current={cur}  forbidden(superseded)={sup}")
