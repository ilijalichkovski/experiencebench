"""Render the v2 KB (substantial datasheets via LLM + deterministic functional-spec docs).

Kept separate from kb_render.py so the working v1 path is untouched. Reuses kb_render's helpers
(_value_present, _humanize_attr, write_assets, validate, _render_brand_guide) and the PrimeClient.
"""
from __future__ import annotations

from pathlib import Path

from . import kb_render as R
from . import oracle as O
from .inference import PrimeClient

DATA = R.DATA

SYSTEM = R.SYSTEM

# (max_tokens, word_target, structure_hint) by doc type — substantial, type-appropriate docs.
_BRIEF = {
    "datasheet": (2200, "700-1000 words",
        "Structure: a short ## Overview paragraph; a ## Specifications section as a Markdown table "
        "(every spec as a row: attribute | value | unit); a ## Operating notes paragraph; a "
        "## Deployment paragraph. Be concrete and realistic for a hardware datasheet."),
    "release_notes": (1800, "500-800 words",
        "Structure: ## Summary; ## What changed (bullets, each stating the new value verbatim); "
        "## Affected models; ## Upgrade notes."),
    "announcement": (1400, "350-600 words", "A realistic internal announcement; state every value verbatim."),
    "recall": (1400, "350-600 words", "A service bulletin: ## Issue; ## Affected; ## Action; state values verbatim."),
}


def _doc_brief(doc_type: str, n_facts: int) -> tuple[int, str, str]:
    return _BRIEF.get(doc_type, (1400, "350-600 words", "Write concrete, realistic prose; state every value verbatim."))


def _render_funcspec_doc(world: dict, d: dict) -> str:
    """Deterministic Markdown for fault_code_reference / interface_reference (exact + assertable)."""
    fs = world.get("functional_specs", {}).get(d.get("entity"), {})
    ent = next((e["name"] for e in world["entities"] if e["entity_id"] == d.get("entity")), d.get("entity"))
    out = [f"# {d['title']}", "", f"_Reference for {ent}. Effective {d['date']}._", ""]
    if d["type"] == "fault_code_reference":
        out += [f"This document lists the diagnostic fault codes emitted by {ent}, their meaning, "
                f"severity, and the recommended operator action.", "",
                "## Fault Codes", "", "| Code | Severity | Meaning | Recommended action |",
                "|---|---|---|---|"]
        for fc in fs.get("fault_codes", []):
            out.append(f"| {fc['code']} | {fc['severity']} | {fc['meaning']} | {fc['action']} |")
        out += ["", "## Recommended Actions",
                "Operators should triage `critical` codes immediately (vehicle halts), address `warn` "
                "codes at the next safe stop, and log `info` codes for trend review."]
    else:  # interface_reference
        out += [f"Integration and configuration reference for {ent}.", "",
                "## Interfaces", "", "| Interface | Category | Rate | Use |", "|---|---|---|---|"]
        for it in fs.get("interfaces", []):
            out.append(f"| {it['name']} | {it['category']} | {it['rate']} | {it['use']} |")
        out += ["", "## Operating Modes", "", "| Mode | Description |", "|---|---|"]
        for m in fs.get("modes", []):
            out.append(f"| {m['mode']} | {m['description']} |")
        out += ["", "## Configuration Parameters", "", "| Parameter | Default | Range |", "|---|---|---|"]
        for c in fs.get("config", []):
            unit = f" {c['unit']}" if c.get("unit") else ""
            out.append(f"| {c['param']} | {c['default']}{unit} | {c['range']} |")
        out += ["", "## Integration Steps",
                "1. Mount and power the unit per the datasheet envelope.",
                "2. Connect the primary bus interface and confirm link.",
                "3. Set the configuration parameters above for your site.",
                "4. Run a supervised commissioning cycle before autonomous operation."]
    return "\n".join(out) + "\n"


def render_world2(world: dict, client: PrimeClient, force: bool = False) -> list[dict]:
    results = []
    name_of = {e["entity_id"]: e["name"] for e in world["entities"]}
    for d in world["documents"]:
        out_path = DATA / d["path"]
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if d["type"] == "brand_guide":
            R._render_brand_guide(world, d)
            results.append({"doc_id": d["doc_id"], "status": "templated"}); continue
        if d["type"] in ("fault_code_reference", "interface_reference"):
            out_path.write_text(_render_funcspec_doc(world, d))
            results.append({"doc_id": d["doc_id"], "status": "funcspec", "chars": out_path.stat().st_size}); continue

        points = O.points_introduced_by(world, d["doc_id"])
        required = [(p["value"], p["unit"]) for p in points if p["value"] is not None]
        if out_path.exists() and not force:
            txt = out_path.read_text()
            if all(R._value_present(txt, v, u) for v, u in required):
                results.append({"doc_id": d["doc_id"], "status": "skip"}); continue

        deps = O.dependency_essence(world, d["doc_id"])
        max_tok, words, hint = _doc_brief(d["type"], len(points))
        fact_lines = [f"- {name_of.get(p['subject'], p['subject'])} {R._humanize_attr(p['attribute'])}: "
                      f"{p['value']}{(' ' + p['unit']) if p['unit'] else ''}"
                      for p in points if p["value"] is not None]
        dep_lines = [f"- (from \"{O.doc_by_id(world, e['dep_doc'])['title']}\") "
                     f"{R._humanize_attr(e['attribute'])}: {e['value']}" for e in deps]
        user = "\n".join([
            f"Document type: {d['type']}", f"Title: {d['title']}", f"Date: {d['date']}", "",
            "State these facts EXACTLY (verbatim values, correct units):",
            *(fact_lines or ["- (no hard specs; write a coherent narrative consistent with the title)"]),
            *(["", "You may reference (do not restate other numbers):", *dep_lines] if dep_lines else []),
            "", f"Write {words}. {hint}",
        ])
        reply = client.chat(role="generator", max_tokens=max_tok, temperature=0.4,
                            messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}])
        txt = reply.content.strip()
        missing = [(v, u) for v, u in required if not R._value_present(txt, v, u)]
        if missing:
            fix = f"Your draft was missing these exact values: {missing}. Rewrite the full document and include every one verbatim."
            reply = client.chat(role="generator", max_tokens=max_tok, temperature=0.2,
                                messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": user},
                                          {"role": "assistant", "content": txt}, {"role": "user", "content": fix}])
            txt = reply.content.strip()
            missing = [(v, u) for v, u in required if not R._value_present(txt, v, u)]
        out_path.write_text(txt)
        results.append({"doc_id": d["doc_id"], "status": "ok" if not missing else "MISSING",
                        "missing": missing, "chars": len(txt)})
    return results
