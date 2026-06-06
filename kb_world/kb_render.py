"""Render the full KB from the authored oracle.

Steps:
  1. build authored world (world.build_world)
  2. run procedural generators -> write raw artifacts into data/kb/, fill procedural fact
     values + essence back into the oracle
  3. render narrative docs via the generator LLM (prompt carries the EXACT values each doc
     must state + the essence of any dependency it references); validate the rendered text
     actually contains the required values (comma-tolerant); retry on miss
  4. render the brand guide deterministically (exact tokens) + write placeholder assets
  5. write resolved world.json + kb_index.json
  6. validate dependency edges + procedural fills; print a report

Procedural raw logs are .gitignored and regenerated from seeds; world.json + narrative docs
are the committed source of truth.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from . import world as world_mod
from . import oracle as O
from .inference import PrimeClient
from .procedural import chart_gen, log_gen, table_gen

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA = REPO_ROOT / "environments" / "kb_presentation" / "kb_presentation" / "data"
KB = DATA / "kb"
ASSETS = DATA / "assets"

GEN = {
    "fleet_log": log_gen.generate_fleet_log,
    "support_tickets": table_gen.generate_support_tickets,
    "bar_uptime": chart_gen.generate_bar_uptime,
    "line_trend": chart_gen.generate_line_trend,
    "pie_share": chart_gen.generate_pie_share,
}

SYSTEM = """You write internal knowledge-base documents for Orveon Robotics, a hardware/robotics company.
Voice: confident, plainspoken, metric-led; no hype adjectives, no marketing fluff.
Write realistic, specific prose in Markdown. You MUST state every provided fact value VERBATIM and
EXACTLY (same number, same units). Do not invent competing specifications. Do not contradict the
provided values. Output ONLY the document body (no preamble, no code fences)."""


# --------------------------------------------------------------------------- #
# value presence check (comma-tolerant for numbers)
# --------------------------------------------------------------------------- #
_UNIT_SUFFIX = re.compile(r"_(kg|h|usd|ms|min|km|m|fps|pct)$")


def _humanize_attr(a: str) -> str:
    return _UNIT_SUFFIX.sub("", a).replace("_", " ")


def _value_present(text: str, value, unit) -> bool:
    s = str(value)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        # accept "35900" or "35,900"; for floats accept the plain form
        digits = re.sub(r"[^\d.]", "", s)
        comma = f"{int(float(digits)):,}" if "." not in digits else None
        candidates = {digits, s}
        if comma:
            candidates.add(comma)
        return any(c in text for c in candidates if c)
    return s.lower() in text.lower()


# --------------------------------------------------------------------------- #
# procedural
# --------------------------------------------------------------------------- #
def run_procedural(world: dict) -> dict:
    for d in world["documents"]:
        if "gen" not in d:
            continue
        fn = GEN[d["gen"]["fn"]]
        art = fn(str(DATA), seed=d["gen"]["seed"])
        derived = {f.fact_id: f for f in art.derived_facts}
        # fill any oracle fact that this procedural doc sources
        for fid, f in world["facts"].items():
            for p in f["timeline"]:
                if p["source_doc_id"] == d["doc_id"] and p["value"] is None:
                    if fid not in derived:
                        raise RuntimeError(f"{d['doc_id']} did not produce required fact {fid}")
                    df = derived[fid]
                    p["value"] = df.value
                    p["essence"] = df.essence
                    p["derivation"] = df.derivation
        d["_gen_stats"] = art.stats
        d["_oracle_paths"] = art.oracle_paths
    return world


# --------------------------------------------------------------------------- #
# narrative
# --------------------------------------------------------------------------- #
def render_narrative(world: dict, client: PrimeClient, force: bool = False) -> list[dict]:
    results = []
    name_of = {e["entity_id"]: e["name"] for e in world["entities"]}
    for d in world["documents"]:
        if d.get("produced_by") == "procedural":
            continue
        if d["type"] == "brand_guide":
            _render_brand_guide(world, d)
            results.append({"doc_id": d["doc_id"], "status": "templated"})
            continue
        out_path = DATA / d["path"]
        points = O.points_introduced_by(world, d["doc_id"])
        deps = O.dependency_essence(world, d["doc_id"])
        required = [(p["value"], p["unit"]) for p in points if p["value"] is not None]

        if out_path.exists() and not force:
            txt = out_path.read_text()
            if all(_value_present(txt, v, u) for v, u in required):
                results.append({"doc_id": d["doc_id"], "status": "skip"})
                continue

        fact_lines = [f"- {name_of.get(p['subject'], p['subject'])} {_humanize_attr(p['attribute'])}: "
                      f"{p['value']}{(' ' + p['unit']) if p['unit'] else ''}"
                      for p in points if p["value"] is not None]
        dep_lines = [f"- (from \"{O.doc_by_id(world, e['dep_doc'])['title']}\", "
                     f"{O.doc_by_id(world, e['dep_doc'])['date']}) {_humanize_attr(e['attribute'])}: "
                     f"{e['value']}{(' ' + e['unit']) if e['unit'] else ''} :: {e['essence']}" for e in deps]
        is_distractor = d.get("is_distractor")
        user = "\n".join([
            f"Document type: {d['type']}", f"Title: {d['title']}", f"Date: {d['date']}",
            "",
            "State these facts EXACTLY (verbatim values, correct units):",
            *(fact_lines or ["- (no hard specs; write a coherent narrative consistent with the title)"]),
            *(["", "Reference these dependency findings (cite the source naturally; do not restate other numbers):",
               *dep_lines] if dep_lines else []),
            "",
            ("NOTE: this is an ARCHIVED/older document; write it in period and do NOT mention newer values."
             if is_distractor else
             "Write 250-500 words. Be concrete and realistic for this document type."),
        ])
        reply = client.chat(role="generator", max_tokens=1400, temperature=0.4,
                            messages=[{"role": "system", "content": SYSTEM},
                                      {"role": "user", "content": user}])
        txt = reply.content.strip()
        missing = [(v, u) for v, u in required if not _value_present(txt, v, u)]
        if missing:  # one corrective retry
            fix = (f"Your draft was missing these exact values: {missing}. Rewrite the full document "
                   f"and include every one verbatim.")
            reply = client.chat(role="generator", max_tokens=1400, temperature=0.2,
                                messages=[{"role": "system", "content": SYSTEM},
                                          {"role": "user", "content": user},
                                          {"role": "assistant", "content": txt},
                                          {"role": "user", "content": fix}])
            txt = reply.content.strip()
            missing = [(v, u) for v, u in required if not _value_present(txt, v, u)]
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(txt)
        results.append({"doc_id": d["doc_id"], "status": "ok" if not missing else "MISSING_VALUES",
                        "missing": missing, "chars": len(txt)})
    return results


def _render_brand_guide(world: dict, d: dict) -> None:
    b = world["brand"]
    md = f"""# Orveon brand guidelines

_Last updated {d['date']}._

## Logo
Primary mark: `{b['logo_asset']}` (teal wordmark). Mono mark: `orveon_logo_mono.svg`.
Clear space = the height of the "O". Never recolor or stretch the mark.

## Color
| token | hex | use |
|---|---|---|
| Primary (Orveon teal) | `{b['primary_hex']}` | headers, key accents |
| Secondary (signal orange) | `{b['secondary_hex']}` | one highlight per slide, sparingly |
| Ink | `{b['neutral_hex']}` | body text |
| Surface (bone) | `{b['surface_hex']}` | backgrounds |

**Retired (do NOT use):** `{b['forbidden_hex'][0]}`, `{b['forbidden_hex'][1]}` (2023 palette).

## Type
Headings: **{b['heading_font']}**. Body: **{b['body_font']}**.

## Voice
{b['voice']}.
"""
    (DATA / d["path"]).parent.mkdir(parents=True, exist_ok=True)
    (DATA / d["path"]).write_text(md)


# --------------------------------------------------------------------------- #
# assets (placeholders so asset-existence checks pass; logos are real valid SVG)
# --------------------------------------------------------------------------- #
def write_assets(world: dict) -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    b = world["brand"]
    for a in world["assets"]:
        p = DATA / a["path"]
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.suffix == ".svg":
            color = b["primary_hex"] if "primary" in a["asset_id"] else b["neutral_hex"]
            p.write_text(
                f'<svg xmlns="http://www.w3.org/2000/svg" width="240" height="60" viewBox="0 0 240 60">'
                f'<rect width="240" height="60" fill="none"/>'
                f'<text x="12" y="40" font-family="{b["heading_font"]}, sans-serif" font-size="34" '
                f'font-weight="700" fill="{color}">ORVEON</text></svg>')
        elif p.suffix == ".png" and not p.exists():
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            fig, ax = plt.subplots(figsize=(4, 3)); ax.axis("off")
            ax.text(0.5, 0.5, a["description"], ha="center", va="center", wrap=True)
            fig.savefig(p, dpi=90); plt.close(fig)


# --------------------------------------------------------------------------- #
# validate + report
# --------------------------------------------------------------------------- #
def validate(world: dict) -> list[str]:
    problems = []
    doc_ids = {d["doc_id"] for d in world["documents"]}
    for d in world["documents"]:
        for dep in d.get("depends_on", []):
            if dep not in doc_ids:
                problems.append(f"{d['doc_id']}: depends_on missing doc {dep}")
        if d.get("produced_by") == "narrative" and d["type"] != "brand_guide":
            if not (DATA / d["path"]).exists():
                problems.append(f"{d['doc_id']}: rendered file missing")
    for fid, f in world["facts"].items():
        for p in f["timeline"]:
            if p["value"] is None:
                problems.append(f"fact {fid}: unfilled timeline point @ {p['effective_date']}")
    return problems


def main(force: bool, limit: int | None) -> int:
    KB.mkdir(parents=True, exist_ok=True)
    world = world_mod.build_world()
    print(f"authored: {len(world['entities'])} entities, {len(world['facts'])} facts, "
          f"{len(world['knowledge_items'])} KIs, {len(world['documents'])} docs")

    print("\n[1/3] procedural generators...")
    world = run_procedural(world)
    for d in world["documents"]:
        if "_gen_stats" in d:
            print(f"  {d['doc_id']:28s} {d['_gen_stats']}")

    print("\n[2/3] narrative rendering...")
    client = PrimeClient()
    docs = [d for d in world["documents"] if d.get("produced_by") != "procedural"]
    if limit:
        keep = {d["doc_id"] for d in docs[:limit]}
        # temporarily filter render set
        saved = world["documents"]
        world["documents"] = [d for d in saved if d.get("produced_by") == "procedural" or d["doc_id"] in keep]
        results = render_narrative(world, client, force=force)
        world["documents"] = saved
    else:
        results = render_narrative(world, client, force=force)
    for r in results:
        print(f"  {r['doc_id']:28s} {r['status']}" + (f"  missing={r['missing']}" if r.get("missing") else ""))

    write_assets(world)

    print("\n[3/3] write world.json + index, validate...")
    # strip transient gen stats from the persisted oracle
    for d in world["documents"]:
        d.pop("_gen_stats", None)
    (DATA / "world.json").write_text(json.dumps(world, indent=2))
    (DATA / "kb_index.json").write_text(json.dumps(O.kb_index(world), indent=2))
    problems = validate(world)
    print(f"  wrote world.json ({len(world['documents'])} docs)")
    print("  validation:", "OK" if not problems else f"{len(problems)} PROBLEMS")
    for p in problems:
        print("   -", p)
    print("\ncost:", client.ledger.summary().splitlines()[0])
    return 1 if problems else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--limit", type=int, default=None, help="cap narrative docs (debug)")
    args = ap.parse_args()
    raise SystemExit(main(args.force, args.limit))
