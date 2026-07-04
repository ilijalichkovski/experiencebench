"""CP4: generate HTML-deck tasks over the oracle KIs.

Each task = a deck instruction (built from value-free KI TOPICS so it never leaks answers) +
an oracle-derived answer key (required_values + forbidden_values + required_insights[gist
statements]) + requires_kis. KIs are reused across tasks (retention substrate); a retention-
aware split puts ~15% in eval such that every eval task's KIs also appear in a train task.

Tasks are written to data/tasks/*.json (old tasks cleared). No LLM (templated, leak-free).
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from kb_world import oracle as O

DATA = REPO / "environments" / "kb_presentation" / "kb_presentation" / "data"
TASKS = DATA / "tasks"
AS_OF = "2026-08-15"
_UNIT = re.compile(r"_(kg|h|usd|ms|min|km|m|fps|pct|version)$")

DECK_TYPES = ["sales one-pager", "investor update", "internal review deck", "customer briefing",
              "all-hands summary", "technical brief", "QBR deck", "operations review"]
AUDIENCES = ["warehouse-ops buyers", "the leadership team", "an enterprise customer",
             "the board", "field-reliability engineers", "regional sales", "the exec staff"]


def humanize(attr: str) -> str:
    return _UNIT.sub("", attr).replace("_", " ")


def ki_topic(world: dict, ki_id: str) -> str:
    ki = world["knowledge_items"][ki_id]
    if ki.get("topic"):
        return ki["topic"]
    # base CP2 narrative KI: derive from its first fact (entity name + attribute)
    names = {e["entity_id"]: e["name"] for e in world["entities"]}
    for fid in ki.get("fact_ids", []):
        f = world["facts"][fid]
        return f"{names.get(f['subject'], f['subject'])} {humanize(f['attribute'])}"
    return ki.get("label", ki_id)


def ki_answer(world: dict, ki_id: str, as_of: str) -> dict:
    ki = world["knowledge_items"][ki_id]
    if ki.get("kind") == "gist":
        return {"required_values": list(ki["required_values"]), "forbidden_values": [],
                "insight": ki["statement"]}
    if ki.get("kind") == "narrative":  # generated narrative KI
        return {"required_values": list(ki["required_values"]),
                "forbidden_values": list(ki.get("forbidden_values", [])), "insight": None}
    key = O.ki_answer_key(world, ki_id, as_of)  # base CP2 narrative KI
    return {"required_values": [it["value"] for it in key["required"]],
            "forbidden_values": list(key["forbidden_values"]), "insight": None}


def build_task(world: dict, rng: random.Random, ki_ids: list[str], idx: int) -> dict:
    req, forb, insights, topics = [], [], [], []
    for ki in ki_ids:
        a = ki_answer(world, ki, AS_OF)
        for v in a["required_values"]:
            if v not in req:
                req.append(v)
        for v in a["forbidden_values"]:
            if v not in forb:
                forb.append(v)
        if a["insight"]:
            insights.append(a["insight"])
        topics.append(ki_topic(world, ki))
    deck = rng.choice(DECK_TYPES); aud = rng.choice(AUDIENCES); nsl = rng.randint(3, 6)
    cover = "; ".join(f"({i+1}) {t}" for i, t in enumerate(topics))
    instruction = (
        f"Build a {nsl}-slide HTML {deck} for {aud}, current as of {AS_OF}, following the Orveon "
        f"brand guidelines (read them in the knowledge base). Cover: {cover}. Use ONLY the company "
        f"knowledge base in /kb to find the facts (some require reading logs/tables/charts and "
        f"deriving the insight). Write the deck to /app/deck.html and call submit when done.")
    brand = world["brand"]
    return {
        "task_name": f"task_{idx:03d}",
        "instruction": instruction,
        "info": {
            "as_of": AS_OF, "requires_kis": ki_ids, "required_values": req, "forbidden_values": forb,
            "required_topics": topics, "required_insights": insights,
            "brand": {"primary_hex": brand["primary_hex"], "secondary_hex": brand["secondary_hex"],
                      "forbidden_hex": brand["forbidden_hex"], "heading_font": brand["heading_font"],
                      "body_font": brand["body_font"], "logo_asset": brand["logo_asset"],
                      "voice": brand["voice"]},
            "known_assets": [a["path"].rsplit("/", 1)[-1] for a in world["assets"]],
            "min_chars": 800,
        },
    }


def main(n_tasks: int, eval_frac: float, seed: int) -> int:
    world = O.load_world()
    rng = random.Random(seed)
    all_kis = list(world["knowledge_items"])
    rng.shuffle(all_kis)

    specs: list[list[str]] = [[k] for k in all_kis]            # 1 single-KI task per KI (full coverage)
    while len(specs) < n_tasks:                                 # multi-KI tasks add reuse + multi-hop
        k = rng.choice([2, 2, 3])
        specs.append(rng.sample(all_kis, k))
    specs = specs[:n_tasks]

    tasks = [build_task(world, rng, kis, i) for i, kis in enumerate(specs)]

    # retention-aware split: eval task admitted only if each of its KIs also appears in a train task
    rng.shuffle(tasks)
    n_eval = int(eval_frac * len(tasks))
    eval_set, train_set = [], list(tasks)
    train_ki = {k for t in train_set for k in t["info"]["requires_kis"]}
    for t in list(train_set):
        if len(eval_set) >= n_eval:
            break
        others = [k for tt in train_set if tt is not t for k in tt["info"]["requires_kis"]]
        if all(k in others for k in t["info"]["requires_kis"]):  # KIs still covered by train
            train_set.remove(t); eval_set.append(t)
    for t in train_set:
        t["split"] = "train"
    for t in eval_set:
        t["split"] = "eval"

    if TASKS.exists():
        for p in TASKS.glob("*.json"):
            p.unlink()
    TASKS.mkdir(parents=True, exist_ok=True)
    for t in tasks:
        (TASKS / f"{t['task_name']}.json").write_text(json.dumps(t, indent=2))

    # retention stats
    from collections import Counter
    reuse = Counter(k for t in tasks for k in t["info"]["requires_kis"])
    eval_kis = {k for t in eval_set for k in t["info"]["requires_kis"]}
    probes = sum(1 for k in eval_kis if any(k in tt["info"]["requires_kis"] for tt in train_set))
    print(f"wrote {len(tasks)} tasks: train={len(train_set)} eval={len(eval_set)}")
    print(f"KI reuse: mean={sum(reuse.values())/len(reuse):.2f} per KI, max={max(reuse.values())}, "
          f"KIs used once={sum(1 for v in reuse.values() if v==1)}/{len(reuse)}")
    print(f"retention probes: {probes}/{len(eval_kis)} eval KIs also appear in train")
    multi = sum(1 for t in tasks if len(t["info"]["requires_kis"]) > 1)
    print(f"multi-hop tasks: {multi}/{len(tasks)}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-tasks", type=int, default=120)
    ap.add_argument("--eval-frac", type=float, default=0.15)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    raise SystemExit(main(a.n_tasks, a.eval_frac, a.seed))
