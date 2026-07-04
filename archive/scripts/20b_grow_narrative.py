"""CP4: grow the narrative half of the oracle.

Authors synthetic narrative facts (arbitrary/unguessable values, some with a superseded prior
value for temporal/retention) and LLM-renders each as a short dated KB doc that states the
value(s) verbatim (validated). Adds fact + KI (kind="narrative") + doc. Idempotent (strips
prior ki_ngen_* / doc_ngen_*).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from kb_world import naming
from kb_world import oracle as O
from kb_world.inference import PrimeClient
from kb_world.procedural.common import rng as _rng

DATA = REPO / "environments" / "kb_presentation" / "kb_presentation" / "data"

# (ki_slug, doc_type, date, subject, attribute, unit, [(eff_date, value), ...])
FACTS = [
    ("drift8_payload", "announcement", "2026-05-12", "Drift-8 AMR", "max payload", "kg", [("2026-05-12", 62)]),
    ("drift8_runtime", "datasheet", "2026-05-12", "Drift-8 AMR", "rated runtime", "h", [("2026-05-12", 11.0)]),
    ("drift8_price", "announcement", "2026-05-12", "Drift-8 AMR", "list price", "USD",
        [("2026-05-12", 49900), ("2026-07-01", 47900)]),
    ("drift8_speed", "datasheet", "2026-05-12", "Drift-8 AMR", "top speed", "m/s", [("2026-05-12", 2.4)]),
    ("sable_x3_flight", "announcement", "2026-06-03", "Sable-X3 drone", "max flight time", "min", [("2026-06-03", 52)]),
    ("sable_x3_range", "datasheet", "2026-06-03", "Sable-X3 drone", "control range", "km", [("2026-06-03", 9.2)]),
    ("sable_x3_price", "announcement", "2026-06-03", "Sable-X3 drone", "list price", "USD", [("2026-06-03", 15400)]),
    ("lumen_l3_range", "spec", "2026-04-18", "Lumen L3 LiDAR", "max range", "m", [("2026-04-18", 140)]),
    ("lumen_l3_rate", "spec", "2026-04-18", "Lumen L3 LiDAR", "point rate", "points/s", [("2026-04-18", 320000)]),
    ("cortex43_version", "release_notes", "2026-06-20", "Cortex OS", "latest version", "", [("2026-06-20", "4.3")]),
    ("warranty_standard", "policy", "2026-01-15", "Orveon standard warranty", "coverage period", "months",
        [("2024-01-01", 18), ("2026-01-15", 24)]),
    ("warranty_extended", "policy", "2026-01-15", "Orveon extended warranty", "coverage period", "months", [("2026-01-15", 60)]),
    ("return_window", "policy", "2026-01-15", "Orveon hardware return policy", "return window", "days", [("2026-01-15", 45)]),
    ("data_retention", "policy", "2026-02-10", "Orveon fleet data retention policy", "retention period", "days", [("2026-02-10", 540)]),
    ("sla_gold", "policy", "2026-03-01", "Orveon Gold SLA", "uptime commitment", "%", [("2026-03-01", 99.5)]),
    ("sla_silver", "policy", "2026-03-01", "Orveon Silver SLA", "uptime commitment", "%", [("2026-03-01", 98.0)]),
    ("partner_harborline", "announcement", "2026-05-28", "Harborline Freight partnership", "fleet commitment", "units", [("2026-05-28", 240)]),
    ("cert_soc2", "announcement", "2026-02-22", "Orveon SOC 2 Type II", "audit window", "months", [("2026-02-22", 12)]),
]

SYSTEM = ("You write a short internal Orveon Robotics knowledge-base document (80-160 words, "
          "Markdown). State the given fact value(s) VERBATIM and exactly. Plain, metric-led; no "
          "marketing. Output only the document body.")


def _present(text, v):
    s = str(v)
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return s in text or (isinstance(v, int) and f"{v:,}" in text)
    return s.lower() in text.lower()


def main() -> int:
    world = O.load_world()
    kis = world["knowledge_items"]
    for kid in [k for k in kis if k.startswith("ki_ngen_")]:
        del kis[kid]
    world["documents"] = [d for d in world["documents"] if not d["doc_id"].startswith("doc_ngen_")]
    client = PrimeClient()
    rng = _rng(20260607)
    taken = {d["path"] for d in world["documents"]}
    added = 0
    for slug, dtype, date, subject, attr, unit, timeline in FACTS:
        cur = timeline[-1][1]
        forbidden = [v for _, v in timeline[:-1]]
        ulab = f" {unit}" if unit else ""
        statement = f"{subject} {attr} is {cur}{ulab}."
        path = naming.dedupe(naming.narrative_path(rng, dtype, f"{subject} {attr}", date), taken)
        user = (f"Document type: {dtype}. Date: {date}. Subject: {subject}.\n"
                f"State this fact exactly: {subject} {attr} = {cur}{ulab}."
                + (f" (This supersedes the earlier value of {forbidden[-1]}{ulab}; you MAY mention "
                   f"the change.)" if forbidden else ""))
        reply = client.chat(role="generator", max_tokens=500, temperature=0.4,
                            messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}])
        txt = reply.content.strip()
        if not _present(txt, cur):
            reply = client.chat(role="generator", max_tokens=500, temperature=0.2, messages=[
                {"role": "system", "content": SYSTEM}, {"role": "user", "content": user},
                {"role": "assistant", "content": txt},
                {"role": "user", "content": f"You omitted the exact value {cur}. Rewrite including it verbatim."}])
            txt = reply.content.strip()
        (DATA / path).parent.mkdir(parents=True, exist_ok=True)
        (DATA / path).write_text(txt)
        doc_id, ki_id = f"doc_ngen_{slug}", f"ki_ngen_{slug}"
        world["documents"].append({"doc_id": doc_id, "type": dtype, "title": f"{subject} — {attr}",
                                   "date": date, "produced_by": "narrative", "ki_ids": [ki_id],
                                   "is_distractor": False, "depends_on": [], "path": path, "modality": "text"})
        kis[ki_id] = {"label": statement, "kind": "narrative", "modality": "text", "doc_ids": [doc_id],
                      "statement": statement, "topic": f"{subject} {attr}", "required_values": [cur],
                      "forbidden_values": forbidden, "as_of": date}
        added += 1
        print(f"  {slug}: {statement}" + (f"  (forbid {forbidden})" if forbidden else ""))
    (DATA / "world.json").write_text(json.dumps(world, indent=2))
    (DATA / "kb_index.json").write_text(json.dumps(O.kb_index(world), indent=2))
    n_narr = sum(1 for v in kis.values() if v.get("kind") != "gist")
    n_gist = sum(1 for v in kis.values() if v.get("kind") == "gist")
    print(f"\nadded {added} narrative KIs | oracle: narrative={n_narr} gist={n_gist} total={len(kis)} "
          f"| cost ${client.ledger.spent_usd:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
