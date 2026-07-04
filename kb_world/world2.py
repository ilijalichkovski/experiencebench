"""Orveon oracle v2 — a richer, temporally-evolving ground truth for the continual-learning benchmark.

Differences from world.py (v1):
  - RICH entities: each product/sensor/firmware has 8-15 clustered scalar attributes that all cite
    ONE datasheet `source_doc_id`, so a single rendered datasheet is SUBSTANTIAL (states many values),
    not a one-line stub. Knowledge is dense enough to be worth remembering.
  - FUNCTIONAL-SPEC layer: per entity, fault/error codes (+meaning/action/severity), operating modes,
    I/O interfaces, and config params. Each is a FACT (so it flows through oracle.ki_answer_key →
    required_values automatically) grouped into `funcspec` KIs, sourced by interface_reference /
    fault_code_reference docs. This is the primary substrate for the techdoc family and is assertable
    by the code (test-suite) family.
  - INTRODUCED_AT: every KI and doc carries an introduction date. The KB at time T = docs with
    date <= T (oracle.kb_index already filters on date). A KI is "available at T" iff introduced_at<=T.
    The value-timeline (stale/forbidden via current_value) is kept and is orthogonal.

Everything is deterministic (seeded), so the oracle is reproducible. This is the standalone v2 oracle
(no procedural-gist step); it is built + rendered by scripts/30_build_world2.py.
"""
from __future__ import annotations

import random
from datetime import date, timedelta

SEED = 7
OV = 0  # oracle build counter (unused; kept for parity)

# --------------------------------------------------------------------------- #
# Entity roster — introduced across the timeline (the temporal schedule, 2024-08 .. 2026-10)
#   (entity_id, name, kind, line, intro_date)
# --------------------------------------------------------------------------- #
ROSTER: list[tuple] = [
    ("cortex",     "Cortex OS",            "firmware", "Cortex firmware",   "2024-08-01"),
    ("drift4",     "Drift-4",              "amr",      "Drift AMR",         "2024-09-15"),
    ("lumen_l2",   "Lumen L2",             "lidar",    "Lumen perception",  "2024-10-20"),
    ("sable_x2",   "Sable-X2",             "drone",    "Sable drone",       "2024-11-25"),
    ("tessera_v3", "Tessera V3",           "camera",   "Tessera perception","2025-01-15"),
    ("drift6",     "Drift-6",              "amr",      "Drift AMR",         "2025-02-10"),
    ("halo",       "Halo Fleet Manager",   "software", "Halo software",     "2025-03-20"),
    ("dock_d1",    "Orveon Dock D1",       "dock",     "charging",          "2025-04-18"),
    ("sable_x3",   "Sable-X3",             "drone",    "Sable drone",       "2025-06-12"),
    ("lumen_l3",   "Lumen L3",             "lidar",    "Lumen perception",  "2025-08-05"),
    ("drift8",     "Drift-8 AMR",          "amr",      "Drift AMR",         "2025-09-22"),
    ("tessera_v4", "Tessera V4",           "camera",   "Tessera perception","2026-02-14"),
    ("cortex6",    "Cortex 6 Edge",        "firmware", "Cortex firmware",   "2026-04-01"),
    ("sable_x4",   "Sable-X4",             "drone",    "Sable drone",       "2026-07-09"),
]

# --------------------------------------------------------------------------- #
# Attribute schema per kind: (attribute, unit, kind, sampler(rng)->value)
# --------------------------------------------------------------------------- #
def _i(lo, hi, step=1):
    return lambda r: r.randrange(lo, hi + 1, step)


def _f(lo, hi, nd=1):
    return lambda r: round(r.uniform(lo, hi), nd)


def _ch(*vals):
    return lambda r: r.choice(list(vals))


SCHEMA: dict[str, list[tuple]] = {
    "amr": [
        ("payload_kg", "kg", "spec", _i(20, 80, 2)),
        ("runtime_h", "h", "spec", _f(6.0, 14.0, 1)),
        ("top_speed_ms", "m/s", "spec", _f(1.4, 3.2, 1)),
        ("turning_radius_m", "m", "spec", _f(0.5, 1.4, 2)),
        ("weight_kg", "kg", "spec", _i(90, 240, 5)),
        ("battery_kwh", "kWh", "spec", _f(1.2, 4.5, 1)),
        ("charge_time_h", "h", "spec", _f(1.0, 3.5, 1)),
        ("max_grade_pct", "%", "spec", _i(6, 18)),
        ("nav_accuracy_mm", "mm", "spec", _i(8, 40, 2)),
        ("ip_rating", None, "spec", _ch("IP54", "IP65", "IP66")),
        ("list_price_usd", "USD", "price", _i(24000, 62000, 100)),
        ("warranty_months", "months", "spec", _ch(12, 24, 36)),
    ],
    "drone": [
        ("flight_time_min", "min", "spec", _i(28, 52, 1)),
        ("control_range_km", "km", "spec", _f(4.0, 12.0, 1)),
        ("max_speed_ms", "m/s", "spec", _f(12.0, 24.0, 1)),
        ("max_wind_ms", "m/s", "spec", _f(8.0, 16.0, 1)),
        ("payload_kg", "kg", "spec", _f(0.8, 4.5, 1)),
        ("camera_mp", "MP", "spec", _ch(20, 24, 48)),
        ("weight_g", "g", "spec", _i(900, 2400, 50)),
        ("ip_rating", None, "spec", _ch("IP43", "IP54", "IP55")),
        ("list_price_usd", "USD", "price", _i(8900, 22000, 100)),
        ("warranty_months", "months", "spec", _ch(12, 24)),
    ],
    "lidar": [
        ("range_m", "m", "spec", _i(60, 220, 5)),
        ("points_per_sec", "pts/s", "spec", _ch(300000, 600000, 1200000)),
        ("fov_deg", "deg", "spec", _ch(120, 180, 270, 360)),
        ("accuracy_mm", "mm", "spec", _i(10, 40, 2)),
        ("power_w", "W", "spec", _i(6, 22)),
        ("weight_g", "g", "spec", _i(180, 700, 10)),
        ("list_price_usd", "USD", "price", _i(2200, 9800, 50)),
    ],
    "camera": [
        ("frame_rate_fps", "fps", "spec", _ch(30, 45, 60, 90)),
        ("resolution_mp", "MP", "spec", _ch(5, 8, 12, 20)),
        ("fov_deg", "deg", "spec", _ch(70, 90, 120)),
        ("latency_ms", "ms", "spec", _i(8, 40, 2)),
        ("power_w", "W", "spec", _f(2.0, 9.0, 1)),
        ("list_price_usd", "USD", "price", _i(900, 4200, 50)),
    ],
    "firmware": [
        ("latest_version", None, "spec", lambda r: f"{r.randint(4,7)}.{r.randint(0,4)}"),
        ("min_ram_mb", "MB", "spec", _ch(512, 1024, 2048)),
        ("supported_models", None, "spec", _ch("Drift + Sable", "Drift only", "all platforms")),
        ("ota_size_mb", "MB", "spec", _i(40, 320, 10)),
    ],
    "software": [
        ("latest_version", None, "spec", lambda r: f"{r.randint(2,5)}.{r.randint(0,9)}"),
        ("max_fleet_size", "robots", "spec", _ch(100, 250, 500, 1000)),
        ("seat_price_usd", "USD", "price", _i(40, 320, 10)),
        ("api_rate_limit", "req/min", "spec", _ch(600, 1200, 3000)),
    ],
    "dock": [
        ("charge_power_kw", "kW", "spec", _f(1.5, 7.0, 1)),
        ("bays", "bays", "spec", _ch(1, 2, 4)),
        ("footprint_m2", "m2", "spec", _f(0.4, 1.6, 2)),
        ("list_price_usd", "USD", "price", _i(2400, 9800, 50)),
    ],
}

# Which attributes are eligible for a later value-change (timeline 2nd point: stale/forbidden).
UPDATABLE = {"list_price_usd", "runtime_h", "payload_kg", "latest_version", "control_range_km",
             "flight_time_min", "frame_rate_fps", "range_m", "max_fleet_size", "seat_price_usd"}

# --------------------------------------------------------------------------- #
# Functional-spec templates (fault codes / modes / interfaces / config params)
# --------------------------------------------------------------------------- #
FAULT_BANK = [
    ("low_battery", "Battery below safe reserve", "Return to dock and recharge", "warn"),
    ("estop_engaged", "Emergency stop engaged", "Clear obstruction, reset E-stop", "critical"),
    ("lidar_dropout", "LiDAR returns lost > 200 ms", "Inspect lens, check CAN harness", "critical"),
    ("imu_drift", "IMU heading drift over threshold", "Recalibrate IMU at a known landmark", "warn"),
    ("motor_overtemp", "Drive motor over temperature", "Reduce duty cycle, allow cooldown", "critical"),
    ("payload_overload", "Payload exceeds rated limit", "Remove excess load", "warn"),
    ("comms_loss", "Fleet link lost > 5 s", "Check AP coverage; agent holds position", "warn"),
    ("dock_misalign", "Dock alignment out of tolerance", "Re-seat on dock fiducial", "info"),
    ("firmware_mismatch", "Firmware older than required", "Apply pending OTA update", "warn"),
    ("wheel_slip", "Sustained wheel slip detected", "Inspect floor traction, tires", "info"),
    ("geofence_breach", "Vehicle outside geofence", "Vehicle stops; operator must clear", "critical"),
    ("sensor_occluded", "Primary sensor occluded", "Clean sensor face, check mount", "warn"),
]
MODE_BANK = [
    ("escort", "Follows a tagged operator at a fixed standoff"),
    ("pick_path", "Executes a stored pick-and-place route"),
    ("patrol", "Continuous loop of a defined waypoint set"),
    ("manual", "Direct teleoperation via the Halo console"),
    ("charge_seek", "Autonomously returns to the nearest free dock"),
    ("survey", "Maps an area and reports a coverage grid"),
]
IFACE_BANK = [
    ("CAN-2", "bus", "1 Mbps", "drive + safety"),
    ("EtherCAT", "bus", "100 Mbps", "high-rate telemetry"),
    ("GPIO-8", "io", "n/a", "aux peripherals"),
    ("USB-C", "io", "10 Gbps", "service + logs"),
    ("RTSP", "net", "n/a", "camera stream"),
    ("MQTT", "net", "n/a", "fleet events"),
]
CONFIG_BANK = [
    ("max_tilt_deg", "deg", lambda r: r.randint(6, 16), "0-20"),
    ("standoff_m", "m", lambda r: round(r.uniform(0.5, 1.5), 1), "0.3-2.0"),
    ("heartbeat_s", "s", lambda r: r.choice([1, 2, 5]), "1-10"),
    ("speed_cap_pct", "%", lambda r: r.choice([60, 75, 90, 100]), "10-100"),
    ("log_level", None, lambda r: r.choice(["info", "warn", "debug"]), "debug|info|warn|error"),
]


# --------------------------------------------------------------------------- #
def _slug(name: str) -> str:
    return name.lower().replace(" ", "_").replace("-", "")


def _later(d: str, lo_days: int, hi_days: int, rng: random.Random) -> str:
    y, m, dd = (int(x) for x in d.split("-"))
    return (date(y, m, dd) + timedelta(days=rng.randint(lo_days, hi_days))).isoformat()


def build_world2() -> dict:
    rng = random.Random(SEED)
    facts: dict[str, dict] = {}
    kis: dict[str, dict] = {}
    documents: list[dict] = []
    entities: list[dict] = []
    funcspecs: dict[str, dict] = {}
    name_of = {eid: name for eid, name, *_ in ROSTER}

    def add_fact(fid, subj, attr, unit, kind, ki, timeline):
        facts[fid] = {"subject": subj, "attribute": attr, "unit": unit, "kind": kind, "ki_id": ki,
                      "timeline": [{"effective_date": d, "value": v, "source_doc_id": s} for d, v, s in timeline]}

    def add_ki(ki, label, kind, modality, fact_ids, doc_ids, introduced_at, **extra):
        kis[ki] = {"label": label, "kind": kind, "modality": modality,
                   "fact_ids": list(fact_ids), "doc_ids": sorted(set(doc_ids)),
                   "introduced_at": introduced_at, **extra}

    for eid, name, kind, line, intro in ROSTER:
        entities.append({"entity_id": eid, "kind": kind, "name": name, "line": line, "intro_date": intro})
        ds_doc = f"doc_{eid}_datasheet"
        ds_type = {"firmware": "release_notes", "software": "release_notes"}.get(kind, "datasheet")
        ds_path = f"kb/products/{name} {('release notes' if ds_type=='release_notes' else 'datasheet')}.md"
        documents.append({"doc_id": ds_doc, "type": ds_type, "title": f"{name} "
                          f"{'release notes' if ds_type=='release_notes' else 'datasheet'}",
                          "date": intro, "path": ds_path, "entity": eid})

        # ---- spec/price facts (all cite the datasheet at intro) ----
        update_doc = None
        for attr, unit, akind, sampler in SCHEMA.get(kind, []):
            fid = f"f_{eid}_{attr}"
            ki = f"ki_{eid}_{attr}"
            v0 = sampler(rng)
            tl = [(intro, v0, ds_doc)]
            # ~35% of updatable attrs get a later value-change tied to a release/price note
            if attr in UPDATABLE and rng.random() < 0.35:
                upd_date = _later(intro, 80, 360, rng)
                if upd_date <= "2026-10-15":
                    if update_doc is None:
                        update_doc = f"doc_{eid}_update"
                        documents.append({"doc_id": update_doc, "type": "release_notes",
                                          "title": f"{name} field update", "date": upd_date,
                                          "path": f"kb/engineering/releases/{name} field update.md",
                                          "entity": eid, "depends_on": [ds_doc]})
                    # nudge the value realistically
                    if isinstance(v0, (int, float)) and not isinstance(v0, str):
                        v1 = (round(v0 * rng.choice([0.9, 0.92, 1.08, 1.12]), 2)
                              if isinstance(v0, float) else int(v0 * rng.choice([0.9, 1.1])))
                    else:  # version string
                        major, minor = str(v0).split(".")
                        v1 = f"{major}.{int(minor)+1}"
                    tl.append((documents[-1]["date"] if update_doc and documents[-1]["doc_id"] == update_doc
                               else upd_date, v1, update_doc))
            add_fact(fid, eid, attr, unit, akind, ki, tl)
            add_ki(ki, f"{name} {attr.replace('_',' ')}", akind, "text", [fid],
                   [p[2] for p in tl], intro)

        # ---- functional-spec layer (products/drones/firmware get the rich set) ----
        if kind in ("amr", "drone"):
            fs_doc = f"doc_{eid}_faults"
            fs_date = _later(intro, 5, 40, rng)
            documents.append({"doc_id": fs_doc, "type": "fault_code_reference",
                              "title": f"{name} fault code reference", "date": fs_date,
                              "path": f"kb/engineering/refs/{name} fault code reference.md",
                              "entity": eid, "depends_on": [ds_doc]})
            if_doc = f"doc_{eid}_iface"
            documents.append({"doc_id": if_doc, "type": "interface_reference",
                              "title": f"{name} interface & integration guide", "date": fs_date,
                              "path": f"kb/engineering/refs/{name} interface guide.md",
                              "entity": eid, "depends_on": [ds_doc]})
            # fault codes -> facts (value = meaning) + one bundle KI
            n_faults = rng.randint(6, 9)
            chosen = rng.sample(FAULT_BANK, n_faults)
            fcodes = []
            fc_fids = []
            for i, (slug, meaning, action, sev) in enumerate(sorted(chosen, key=lambda x: x[0])):
                code = f"E{rng.randint(1,7)}{i:02d}"
                fid = f"f_{eid}_fault_{code}"
                add_fact(fid, eid, f"fault_{code}", None, "funcspec", f"ki_{eid}_faultcodes",
                         [(fs_date, meaning, fs_doc)])
                fc_fids.append(fid)
                fcodes.append({"code": code, "slug": slug, "meaning": meaning, "action": action, "severity": sev})
            add_ki(f"ki_{eid}_faultcodes", f"{name} fault codes", "funcspec", "text",
                   fc_fids, [fs_doc], fs_date, topic=f"the fault codes and meanings for {name}")
            # operating modes
            modes = rng.sample(MODE_BANK, rng.randint(3, 4))
            mode_fids = []
            for m, desc in modes:
                fid = f"f_{eid}_mode_{m}"
                add_fact(fid, eid, f"mode_{m}", None, "funcspec", f"ki_{eid}_modes", [(fs_date, desc, if_doc)])
                mode_fids.append(fid)
            add_ki(f"ki_{eid}_modes", f"{name} operating modes", "funcspec", "text",
                   mode_fids, [if_doc], fs_date, topic=f"the operating modes of {name}")
            # interfaces
            ifaces = rng.sample(IFACE_BANK, rng.randint(3, 4))
            if_fids = []
            for nm, cat, rate, use in ifaces:
                fid = f"f_{eid}_iface_{_slug(nm)}"
                add_fact(fid, eid, f"iface_{nm}", None, "funcspec", f"ki_{eid}_interfaces",
                         [(fs_date, f"{cat} @ {rate} ({use})", if_doc)])
                if_fids.append(fid)
            add_ki(f"ki_{eid}_interfaces", f"{name} interfaces", "funcspec", "text",
                   if_fids, [if_doc], fs_date, topic=f"the I/O interfaces of {name}")
            # config params
            cfgs = rng.sample(CONFIG_BANK, rng.randint(3, 4))
            cfg_fids = []
            cfg_items = []
            for pname, unit, sampler, rng_str in cfgs:
                dflt = sampler(rng)
                fid = f"f_{eid}_cfg_{pname}"
                add_fact(fid, eid, f"cfg_{pname}", unit, "funcspec", f"ki_{eid}_config",
                         [(fs_date, dflt, if_doc)])
                cfg_fids.append(fid)
                cfg_items.append({"param": pname, "default": dflt, "unit": unit, "range": rng_str})
            add_ki(f"ki_{eid}_config", f"{name} config defaults", "funcspec", "text",
                   cfg_fids, [if_doc], fs_date, topic=f"the configuration parameters and defaults of {name}")
            funcspecs[eid] = {"fault_codes": fcodes,
                              "modes": [{"mode": m, "description": d} for m, d in modes],
                              "interfaces": [{"name": nm, "category": c, "rate": r, "use": u}
                                             for nm, c, r, u in ifaces],
                              "config": cfg_items}

    world = {
        "_meta": {"oracle_version": "world-v2", "company": "Orveon Robotics", "seed": SEED},
        "company": {"name": "Orveon Robotics", "tagline": "Autonomy that moves your floor.",
                    "hq": "Voss Harbor, Cascadia", "founded": "2019"},
        "brand": _BRAND, "assets": _ASSETS, "people": _PEOPLE,
        "entities": entities, "facts": facts, "knowledge_items": kis,
        "documents": [{**d, "produced_by": "narrative", "is_distractor": d.get("is_distractor", False),
                       "depends_on": d.get("depends_on", []), "introduced_at": d["date"]}
                      for d in documents] + [{**_BRAND_DOC, "produced_by": "narrative",
                                              "is_distractor": False, "depends_on": [],
                                              "introduced_at": _BRAND_DOC["date"]}],
        "functional_specs": funcspecs,
    }
    return world


# --------------------------------------------------------------------------- #
# brand / people / assets (shared with v1)
# --------------------------------------------------------------------------- #
_BRAND = {
    "primary_hex": "#1F6F6B", "secondary_hex": "#E8743B", "neutral_hex": "#15131F",
    "surface_hex": "#F4F1EA", "forbidden_hex": ["#C0392B", "#2D9CDB"],
    "heading_font": "Sora", "body_font": "Inter", "logo_asset": "orveon_logo_primary.svg",
    "voice": "confident, plainspoken, metric-led; no hype adjectives",
}
_BRAND_DOC = {"doc_id": "doc_brand_guide", "type": "brand_guide", "title": "Orveon brand guidelines",
              "date": "2024-08-01", "path": "kb/brand/Orveon brand guidelines.md"}
_PEOPLE = [
    {"person_id": "p_vance", "name": "Mara Vance", "title": "CEO", "org": "Executive"},
    {"person_id": "p_okafor", "name": "Idris Okafor", "title": "VP Engineering", "org": "Engineering"},
    {"person_id": "p_lindqvist", "name": "Saga Lindqvist", "title": "Head of Fleet Reliability", "org": "Operations"},
    {"person_id": "p_reyes", "name": "Nora Reyes", "title": "Director of Customer Success", "org": "Customer"},
]
_ASSETS = [
    {"asset_id": "logo_primary", "path": "assets/orveon_logo_primary.svg", "kind": "logo",
     "description": "primary teal wordmark on transparent"},
    {"asset_id": "logo_mono", "path": "assets/orveon_logo_mono.svg", "kind": "logo",
     "description": "single-color ink wordmark"},
]


if __name__ == "__main__":
    import json
    w = build_world2()
    print("entities:", len(w["entities"]), "facts:", len(w["facts"]),
          "KIs:", len(w["knowledge_items"]), "docs:", len(w["documents"]),
          "funcspec entities:", len(w["functional_specs"]))
    # quick sanity: docs sourcing many facts (substantial)
    from collections import Counter
    src = Counter()
    for f in w["facts"].values():
        for p in f["timeline"]:
            src[p["source_doc_id"]] += 1
    top = src.most_common(5)
    print("facts-per-doc (top):", top)
    print(json.dumps(w["functional_specs"].get("drift6", {}), indent=1)[:600])
