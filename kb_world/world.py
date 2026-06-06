"""The full authored Orveon oracle (deterministic ground truth).

Authoring model (clean + unifying):
  - A FACT has a timeline; each point cites the `source_doc` that INTRODUCES that value.
    Rendering a doc = stating exactly the timeline points whose source_doc == that doc.
  - A narrative fact's value is authored here (verbatim knowledge).
  - A procedural fact's value is a placeholder filled at render time from the generator
    output (latent-essence knowledge); its single timeline point's source_doc is the
    procedural artifact.
  - A DOC may also `depends_on` other docs — a real dependency edge (e.g. a recall memo
    depends on the telemetry log that justifies it; an investor update depends on charts).
    When rendering, the dependency's essence/values are supplied so the prose references them.

KIs (knowledge items, the retention unit) are derived by grouping facts on `ki_id`.
The schema is documented in `seed_world.py`; helpers (current_value, validate) are reused.
"""
from __future__ import annotations

# (fact_id, subject_entity, attribute, unit, kind, ki_id, [(effective_date, value_or_None, source_doc_id), ...])
FACTS: list[tuple] = [
    # ---- Drift-6 (the hero product; rich timelines) ----
    ("f_drift6_payload", "drift6", "payload_kg", "kg", "spec", "ki_drift6_payload",
        [("2025-09-01", 40, "doc_drift6_launch"), ("2026-02-15", 48, "doc_cortex42_release")]),
    ("f_drift6_runtime", "drift6", "runtime_h", "h", "spec", "ki_drift6_runtime",
        [("2025-09-01", 9.5, "doc_drift6_launch"), ("2026-03-10", 8.0, "doc_q1_recall")]),
    ("f_drift6_price", "drift6", "list_price_usd", "USD", "price", "ki_drift6_price",
        [("2025-09-01", 38500, "doc_drift6_launch"), ("2026-04-01", 35900, "doc_2026_pricing")]),
    ("f_drift6_speed", "drift6", "top_speed_ms", "m/s", "spec", "ki_drift6_speed",
        [("2025-09-01", 2.1, "doc_drift6_launch")]),
    # ---- Cortex OS firmware ----
    ("f_cortex_version", "cortex", "latest_version", None, "spec", "ki_cortex_version",
        [("2025-09-01", "4.0", "doc_drift6_launch"), ("2026-02-15", "4.2", "doc_cortex42_release")]),
    # ---- Sable-X2 drone (a firmware update improves flight time) ----
    ("f_sable_flight", "sable_x2", "flight_time_min", "min", "spec", "ki_sable_flight",
        [("2025-11-20", 38, "doc_sable_launch"), ("2026-02-15", 44, "doc_cortex42_release")]),
    ("f_sable_range", "sable_x2", "range_km", "km", "spec", "ki_sable_range",
        [("2025-11-20", 7.5, "doc_sable_launch")]),
    ("f_sable_price", "sable_x2", "list_price_usd", "USD", "price", "ki_sable_price",
        [("2025-11-20", 12900, "doc_sable_launch")]),
    # ---- Drift-4 (older sibling; a distractor product + one price change) ----
    ("f_drift4_payload", "drift4", "payload_kg", "kg", "spec", "ki_drift4_payload",
        [("2024-05-10", 28, "doc_drift4_datasheet")]),
    ("f_drift4_price", "drift4", "list_price_usd", "USD", "price", "ki_drift4_price",
        [("2024-05-10", 29900, "doc_drift4_datasheet"), ("2026-04-01", 27500, "doc_2026_pricing")]),
    # ---- Perception modules ----
    ("f_lumen_range", "lumen_l2", "range_m", "m", "spec", "ki_lumen_range",
        [("2025-03-01", 95, "doc_lumen_spec")]),
    ("f_tessera_fps", "tessera_v3", "frame_rate_fps", "fps", "spec", "ki_tessera_fps",
        [("2025-04-01", 60, "doc_tessera_spec")]),

    # ---- PROCEDURAL facts (values None now; filled from generator output at render) ----
    # telemetry log essence
    ("f_q1_dock_collisions", "inc_q1", "dock_collision_events_q1", "events", "aggregate", "ki_q1_incident",
        [("2026-04-02", None, "doc_fleet_telemetry_q1")]),
    ("f_q1_dock_top_reason", "inc_q1", "dock_collision_top_reason", None, "aggregate", "ki_q1_incident",
        [("2026-04-02", None, "doc_fleet_telemetry_q1")]),
    ("f_q1_dock_worst_site", "inc_q1", "dock_collision_worst_site", None, "aggregate", "ki_q1_worstsite",
        [("2026-04-02", None, "doc_fleet_telemetry_q1")]),
    # support table essence
    ("f_tickets_total", "company", "support_tickets_h1_total", "tickets", "aggregate", "ki_support_volume",
        [("2026-07-01", None, "doc_support_tickets_h1")]),
    ("f_tickets_top_category", "company", "support_top_category", None, "aggregate", "ki_support_topcat",
        [("2026-07-01", None, "doc_support_tickets_h1")]),
    ("f_tickets_median_res", "company", "support_median_resolution_h", "h", "aggregate", "ki_support_medres",
        [("2026-07-01", None, "doc_support_tickets_h1")]),
    # chart essence
    ("f_q2_uptime_leader", "company", "q2_uptime_leader", None, "aggregate", "ki_q2_uptime",
        [("2026-06-30", None, "doc_q2_uptime_chart")]),
    ("f_drift6_uptime_q2", "drift6", "drift6_mean_uptime_pct_q2", "%", "aggregate", "ki_q2_uptime",
        [("2026-06-30", None, "doc_q2_uptime_chart")]),
    ("f_uptime_trend_dir", "drift6", "h1_uptime_trend", None, "aggregate", "ki_uptime_trend",
        [("2026-06-30", None, "doc_uptime_trend_chart")]),
    ("f_revenue_leader", "company", "q2_revenue_leading_segment", None, "aggregate", "ki_revenue_mix",
        [("2026-06-30", None, "doc_revenue_share_chart")]),
]

# Per-KI human label + kind + modality (for the retention graph / answer keys).
KI_META: dict[str, dict] = {
    "ki_drift6_payload": {"label": "Drift-6 current payload", "kind": "spec", "modality": "text"},
    "ki_drift6_runtime": {"label": "Drift-6 safe runtime", "kind": "spec", "modality": "text"},
    "ki_drift6_price": {"label": "Drift-6 list price", "kind": "price", "modality": "text"},
    "ki_drift6_speed": {"label": "Drift-6 top speed", "kind": "spec", "modality": "text"},
    "ki_cortex_version": {"label": "Cortex OS latest version", "kind": "spec", "modality": "text"},
    "ki_sable_flight": {"label": "Sable-X2 flight time", "kind": "spec", "modality": "text"},
    "ki_sable_range": {"label": "Sable-X2 range", "kind": "spec", "modality": "text"},
    "ki_sable_price": {"label": "Sable-X2 list price", "kind": "price", "modality": "text"},
    "ki_drift4_payload": {"label": "Drift-4 payload", "kind": "spec", "modality": "text"},
    "ki_drift4_price": {"label": "Drift-4 list price", "kind": "price", "modality": "text"},
    "ki_lumen_range": {"label": "Lumen L2 LiDAR range", "kind": "spec", "modality": "text"},
    "ki_tessera_fps": {"label": "Tessera V3 frame rate", "kind": "spec", "modality": "text"},
    "ki_q1_incident": {"label": "Q1 dock-collision incident (count + cause)", "kind": "aggregate", "modality": "log"},
    "ki_q1_worstsite": {"label": "Q1 worst site for collisions", "kind": "aggregate", "modality": "log"},
    "ki_support_volume": {"label": "H1 support ticket volume", "kind": "aggregate", "modality": "table"},
    "ki_support_topcat": {"label": "H1 top support category", "kind": "aggregate", "modality": "table"},
    "ki_support_medres": {"label": "H1 median resolution time", "kind": "aggregate", "modality": "table"},
    "ki_q2_uptime": {"label": "Q2 fleet uptime leader + Drift-6 value", "kind": "aggregate", "modality": "chart"},
    "ki_uptime_trend": {"label": "H1 Drift-6 uptime trend direction", "kind": "aggregate", "modality": "chart"},
    "ki_revenue_mix": {"label": "Q2 leading revenue segment", "kind": "aggregate", "modality": "chart"},
}

ENTITIES = [
    {"entity_id": "company", "kind": "company", "name": "Orveon Robotics", "line": "company", "intro_date": "2019-01-01"},
    {"entity_id": "drift4", "kind": "product", "name": "Drift-4", "line": "Drift AMR", "intro_date": "2024-05-10"},
    {"entity_id": "drift6", "kind": "product", "name": "Drift-6", "line": "Drift AMR", "intro_date": "2025-09-01"},
    {"entity_id": "sable_x2", "kind": "product", "name": "Sable-X2", "line": "Sable drone", "intro_date": "2025-11-20"},
    {"entity_id": "lumen_l2", "kind": "sensor", "name": "Lumen L2", "line": "perception", "intro_date": "2025-03-01"},
    {"entity_id": "tessera_v3", "kind": "sensor", "name": "Tessera V3", "line": "perception", "intro_date": "2025-04-01"},
    {"entity_id": "cortex", "kind": "firmware", "name": "Cortex OS", "line": "firmware", "intro_date": "2024-01-01"},
    {"entity_id": "inc_q1", "kind": "incident", "name": "Q1 dock-collision regression", "line": "incident", "intro_date": "2026-03-04"},
    {"entity_id": "dep_northbloc", "kind": "deployment", "name": "Northbloc Logistics fleet", "line": "deployment", "intro_date": "2025-12-01"},
]

PEOPLE = [
    {"person_id": "p_vance", "name": "Mara Vance", "title": "CEO", "org": "Executive"},
    {"person_id": "p_okafor", "name": "Idris Okafor", "title": "VP Engineering", "org": "Engineering"},
    {"person_id": "p_lindqvist", "name": "Saga Lindqvist", "title": "Head of Fleet Reliability", "org": "Operations"},
    {"person_id": "p_reyes", "name": "Nora Reyes", "title": "Director of Customer Success", "org": "Customer"},
]

BRAND = {
    "primary_hex": "#1F6F6B", "secondary_hex": "#E8743B", "neutral_hex": "#15131F",
    "surface_hex": "#F4F1EA", "forbidden_hex": ["#C0392B", "#2D9CDB"],
    "heading_font": "Sora", "body_font": "Inter",
    "logo_asset": "orveon_logo_primary.svg",
    "voice": "confident, plainspoken, metric-led; no hype adjectives",
}

ASSETS = [
    {"asset_id": "logo_primary", "path": "assets/orveon_logo_primary.svg", "kind": "logo",
     "description": "primary teal wordmark on transparent"},
    {"asset_id": "logo_mono", "path": "assets/orveon_logo_mono.svg", "kind": "logo",
     "description": "single-color ink wordmark"},
    {"asset_id": "drift6_render", "path": "assets/drift6_hero.png", "kind": "product_render",
     "description": "Drift-6 AMR three-quarter render"},
    {"asset_id": "sable_render", "path": "assets/sable_x2_hero.png", "kind": "product_render",
     "description": "Sable-X2 drone render"},
]

# Documents. `gen` set => procedural (dispatched to a generator); else narrative.
# `depends_on` => real dependency edges; `is_distractor` => present to mislead retrieval.
DOCUMENTS = [
    # ---- narrative ----
    {"doc_id": "doc_drift6_launch", "type": "announcement", "title": "Introducing Drift-6",
     "date": "2025-09-01", "path": "kb/2025-09-01_drift6_launch.md"},
    {"doc_id": "doc_sable_launch", "type": "announcement", "title": "Sable-X2 takes flight",
     "date": "2025-11-20", "path": "kb/2025-11-20_sable_x2_launch.md"},
    {"doc_id": "doc_cortex42_release", "type": "release_notes", "title": "Cortex OS 4.2 release notes",
     "date": "2026-02-15", "path": "kb/2026-02-15_cortex_4_2_release.md"},
    {"doc_id": "doc_q1_recall", "type": "recall", "title": "Service bulletin: Drift-6 runtime advisory",
     "date": "2026-03-10", "path": "kb/2026-03-10_drift6_runtime_advisory.md",
     "depends_on": ["doc_fleet_telemetry_q1"]},
    {"doc_id": "doc_2026_pricing", "type": "announcement", "title": "2026 price list update",
     "date": "2026-04-01", "path": "kb/2026-04-01_pricing_update.md"},
    {"doc_id": "doc_lumen_spec", "type": "spec", "title": "Lumen L2 LiDAR datasheet",
     "date": "2025-03-01", "path": "kb/2025-03-01_lumen_l2_datasheet.md"},
    {"doc_id": "doc_tessera_spec", "type": "spec", "title": "Tessera V3 camera datasheet",
     "date": "2025-04-01", "path": "kb/2025-04-01_tessera_v3_datasheet.md"},
    {"doc_id": "doc_cust_email_northbloc", "type": "email", "title": "RE: Drift-6 payload for Northbloc expansion",
     "date": "2026-03-20", "path": "kb/2026-03-20_email_northbloc_payload.md",
     "depends_on": ["doc_cortex42_release"], "conveys_ki": ["ki_drift6_payload"]},
    {"doc_id": "doc_investor_update", "type": "memo", "title": "Q2 2026 investor update",
     "date": "2026-06-30", "path": "kb/2026-06-30_investor_update.md",
     "depends_on": ["doc_q2_uptime_chart", "doc_uptime_trend_chart", "doc_revenue_share_chart"]},
    {"doc_id": "doc_support_review", "type": "meeting_notes", "title": "H1 support review notes",
     "date": "2026-07-05", "path": "kb/2026-07-05_support_review.md",
     "depends_on": ["doc_support_tickets_h1"]},
    {"doc_id": "doc_brand_guide", "type": "brand_guide", "title": "Orveon brand guidelines",
     "date": "2025-06-01", "path": "kb/2025-06-01_brand_guidelines.md"},
    # ---- distractors ----
    {"doc_id": "doc_drift4_datasheet", "type": "datasheet", "title": "Drift-4 datasheet",
     "date": "2024-05-10", "path": "kb/2024-05-10_drift4_datasheet.md", "is_distractor": True},
    {"doc_id": "doc_old_pricing_2024", "type": "announcement", "title": "2024 price list (ARCHIVED)",
     "date": "2024-06-01", "path": "kb/2024-06-01_pricing_archived.md", "is_distractor": True},
    # ---- procedural ----
    {"doc_id": "doc_fleet_telemetry_q1", "type": "telemetry_log", "title": "Fleet telemetry dump Q1 2026",
     "date": "2026-04-02", "path": "kb/2026-04-02_fleet_telemetry_q1.log",
     "gen": {"fn": "fleet_log", "seed": 1337}},
    {"doc_id": "doc_support_tickets_h1", "type": "table", "title": "Support ticket export H1 2026",
     "date": "2026-07-01", "path": "kb/2026-07-01_support_tickets_h1.csv",
     "gen": {"fn": "support_tickets", "seed": 4242}},
    {"doc_id": "doc_q2_uptime_chart", "type": "chart", "title": "Fleet mean uptime by model (Q2)",
     "date": "2026-06-30", "path": "kb/2026-06-30_q2_uptime.png",
     "gen": {"fn": "bar_uptime", "seed": 99}},
    {"doc_id": "doc_uptime_trend_chart", "type": "chart", "title": "Drift-6 monthly uptime trend (H1)",
     "date": "2026-06-30", "path": "kb/2026-06-30_uptime_trend.png",
     "gen": {"fn": "line_trend", "seed": 7}},
    {"doc_id": "doc_revenue_share_chart", "type": "chart", "title": "Revenue share by segment (Q2)",
     "date": "2026-06-30", "path": "kb/2026-06-30_revenue_share.png",
     "gen": {"fn": "pie_share", "seed": 21}},
]


def build_world() -> dict:
    """Assemble the authored oracle in the canonical schema (procedural fact values still None)."""
    facts = {}
    for fid, subj, attr, unit, kind, ki, timeline in FACTS:
        facts[fid] = {
            "subject": subj, "attribute": attr, "unit": unit, "kind": kind, "ki_id": ki,
            "timeline": [{"effective_date": d, "value": v, "source_doc_id": src} for d, v, src in timeline],
        }
    # knowledge_items derived from facts
    kis: dict[str, dict] = {}
    for fid, f in facts.items():
        ki = f["ki_id"]
        meta = KI_META.get(ki, {"label": ki, "kind": f["kind"], "modality": "text"})
        e = kis.setdefault(ki, {"label": meta["label"], "kind": meta["kind"], "modality": meta["modality"],
                                "fact_ids": [], "doc_ids": set()})
        e["fact_ids"].append(fid)
        for p in f["timeline"]:
            e["doc_ids"].add(p["source_doc_id"])
    # add docs that explicitly convey a KI (e.g. the email)
    for d in DOCUMENTS:
        for ki in d.get("conveys_ki", []):
            if ki in kis:
                kis[ki]["doc_ids"].add(d["doc_id"])
    for ki in kis.values():
        ki["doc_ids"] = sorted(ki["doc_ids"])

    docs = []
    for d in DOCUMENTS:
        docs.append({**d, "produced_by": "procedural" if "gen" in d else "narrative",
                     "is_distractor": d.get("is_distractor", False),
                     "depends_on": d.get("depends_on", [])})

    return {
        "_meta": {"oracle_version": "world-cp2", "company": "Orveon Robotics"},
        "company": {"name": "Orveon Robotics", "tagline": "Autonomy that moves your floor.",
                    "hq": "Voss Harbor, Cascadia", "founded": "2019"},
        "brand": BRAND, "assets": ASSETS, "people": PEOPLE, "entities": ENTITIES,
        "facts": facts, "knowledge_items": kis, "documents": docs,
    }
