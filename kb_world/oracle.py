"""Read-only accessors over the resolved oracle (world.json).

Used by the renderer, the task generator, the env's answer-key builder, and the judge.
Never exposed to the agent.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
WORLD_PATH = REPO_ROOT / "environments" / "kb_presentation" / "kb_presentation" / "data" / "world.json"


def load_world(path: str | Path = WORLD_PATH) -> dict:
    return json.loads(Path(path).read_text())


def current_value(fact: dict, as_of: str) -> tuple[Any, list]:
    """Value current as-of a date (latest effective_date <= as_of) + superseded values."""
    pts = sorted(fact["timeline"], key=lambda p: p["effective_date"])
    cur, superseded = None, []
    for p in pts:
        if p["value"] is None:
            continue
        if p["effective_date"] <= as_of:
            if cur is not None:
                superseded.append(cur["value"])
            cur = p
    return (cur["value"] if cur else None), superseded


def points_introduced_by(world: dict, doc_id: str) -> list[dict]:
    """The (fact, value) timeline points whose source_doc is this doc — i.e. what the doc announces."""
    out = []
    for fid, f in world["facts"].items():
        for p in f["timeline"]:
            if p["source_doc_id"] == doc_id:
                out.append({"fact_id": fid, "attribute": f["attribute"], "unit": f["unit"],
                            "value": p["value"], "ki_id": f["ki_id"],
                            "subject": f["subject"], "effective_date": p["effective_date"]})
    return out


def doc_by_id(world: dict, doc_id: str) -> dict:
    return next(d for d in world["documents"] if d["doc_id"] == doc_id)


def dependency_essence(world: dict, doc_id: str) -> list[dict]:
    """For each doc this one depends_on, the facts it introduces (with essence) — supplied to the
    renderer so the prose can reference the dependency, and used to assert the dependency edge."""
    out = []
    for dep_id in doc_by_id(world, doc_id).get("depends_on", []):
        for p in points_introduced_by(world, dep_id):
            f = world["facts"][p["fact_id"]]
            pt = next(x for x in f["timeline"] if x["source_doc_id"] == dep_id)
            out.append({"dep_doc": dep_id, "attribute": p["attribute"], "value": p["value"],
                        "unit": p["unit"], "essence": pt.get("essence", "")})
    return out


def ki_answer_key(world: dict, ki_id: str, as_of: str) -> dict:
    """The answer key for a KI as-of a date: current value(s), forbidden (superseded) values,
    label, modality, and which docs source it. This is what anchors the judge."""
    ki = world["knowledge_items"][ki_id]
    items = []
    forbidden = []
    for fid in ki["fact_ids"]:
        f = world["facts"][fid]
        val, sup = current_value(f, as_of)
        if val is not None:
            items.append({"attribute": f["attribute"], "value": val, "unit": f["unit"]})
        forbidden.extend(sup)
    return {"ki_id": ki_id, "label": ki["label"], "modality": ki["modality"],
            "kind": ki["kind"], "source_docs": ki["doc_ids"],
            "required": items, "forbidden_values": forbidden}


def kb_index(world: dict, as_of: str | None = None) -> list[dict]:
    """Agent-facing catalogue of KB docs (optionally only those existing as-of a date)."""
    out = []
    for d in world["documents"]:
        if as_of and d["date"] > as_of:
            continue
        out.append({"doc_id": d["doc_id"], "type": d["type"], "title": d["title"],
                    "date": d["date"], "path": d["path"]})
    return sorted(out, key=lambda x: x["date"])


def facts_by_ki(world: dict, ki_id: str) -> list[dict]:
    return [world["facts"][fid] for fid in world["knowledge_items"][ki_id]["fact_ids"]]
