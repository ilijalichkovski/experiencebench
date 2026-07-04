"""CP3: author a few HTML-deck tasks with oracle-derived answer keys.

Stubs specify the human bits (instruction, as_of, which KIs it needs); the answer key
(required current values + forbidden superseded values) is computed from the oracle so it
is correct by construction. Writes environments/kb_presentation/kb_presentation/data/tasks/*.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from kb_world import oracle as O  # noqa: E402
TASKS = REPO / "environments" / "kb_presentation" / "kb_presentation" / "data" / "tasks"

STUBS = [
    {
        "task_name": "drift6_sales_onepager",
        "split": "train",
        "as_of": "2026-05-01",
        "requires_kis": ["ki_drift6_payload", "ki_drift6_runtime", "ki_drift6_speed",
                          "ki_drift6_price", "ki_cortex_version"],
        "required_topics": ["Drift-6 specifications", "list price", "Cortex OS version"],
        "min_chars": 900,
        "instruction": (
            "Build a 4-slide HTML sales one-pager for the **Drift-6** warehouse AMR, current as of "
            "2026-05-01, aimed at warehouse-operations buyers. Cover: (1) a title slide, (2) current "
            "key specs (payload, safe runtime, top speed), (3) the current list price and the Cortex OS "
            "version it ships with, (4) a closing call-to-action. Use Orveon brand guidelines (read them "
            "in the knowledge base). Write the deck to /app/deck.html as one self-contained HTML file."
        ),
    },
    {
        "task_name": "q1_incident_review",
        "split": "train",
        "as_of": "2026-07-01",
        "requires_kis": ["ki_q1_incident", "ki_q1_worstsite", "ki_q2_uptime"],
        "required_topics": ["Q1 dock-collision count", "leading cause", "worst site",
                            "Q2 fleet uptime leader"],
        "min_chars": 900,
        "instruction": (
            "Build a 5-slide internal incident-review HTML deck on the Q1 2026 dock-collision regression, "
            "as of 2026-07-01. Determine and present: the total number of dock-collision events fleet-wide "
            "in Q1, the leading root cause, and the worst-affected site (all derivable from the fleet "
            "telemetry log in the knowledge base), plus which model led Q2 fleet uptime (from the uptime "
            "chart). Follow Orveon brand guidelines. Write the deck to /app/deck.html."
        ),
    },
    {
        "task_name": "drift6_eval_holdout",
        "split": "eval",
        "as_of": "2026-05-01",
        "requires_kis": ["ki_drift6_payload", "ki_drift6_price", "ki_cortex_version", "ki_sable_flight"],
        "required_topics": ["Drift-6 vs Sable-X2", "current specs"],
        "min_chars": 900,
        "instruction": (
            "Build a 4-slide HTML comparison deck contrasting the **Drift-6** AMR and the **Sable-X2** "
            "drone for a logistics customer, current as of 2026-05-01: include Drift-6 current payload and "
            "price, the current Cortex OS version, and the Sable-X2 current flight time. Follow Orveon "
            "brand guidelines. Write the deck to /app/deck.html."
        ),
    },
]


def main() -> None:
    world = O.load_world()
    brand = world["brand"]
    known_assets = [a["path"].rsplit("/", 1)[-1] for a in world["assets"]]
    brand_key = {
        "primary_hex": brand["primary_hex"], "secondary_hex": brand["secondary_hex"],
        "forbidden_hex": brand["forbidden_hex"], "heading_font": brand["heading_font"],
        "body_font": brand["body_font"], "logo_asset": brand["logo_asset"], "voice": brand["voice"],
    }
    TASKS.mkdir(parents=True, exist_ok=True)
    for stub in STUBS:
        req_vals, forb_vals = [], []
        for ki in stub["requires_kis"]:
            key = O.ki_answer_key(world, ki, stub["as_of"])
            for item in key["required"]:
                if item["value"] not in req_vals:
                    req_vals.append(item["value"])
            for v in key["forbidden_values"]:
                if v not in forb_vals:
                    forb_vals.append(v)
        spec = {
            "task_name": stub["task_name"], "split": stub["split"], "instruction": stub["instruction"],
            "info": {
                "as_of": stub["as_of"], "requires_kis": stub["requires_kis"],
                "required_values": req_vals, "forbidden_values": forb_vals,
                "required_topics": stub["required_topics"], "brand": brand_key,
                "known_assets": known_assets, "min_chars": stub["min_chars"],
            },
        }
        (TASKS / f"{stub['task_name']}.json").write_text(json.dumps(spec, indent=2))
        print(f"wrote {stub['task_name']}.json  required={req_vals}  forbidden={forb_vals}")


if __name__ == "__main__":
    main()
