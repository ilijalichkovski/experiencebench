"""Shared, dependency-free rendering helpers used by the v2 KB build (`world2.py` + `render2.py`
+ `scripts/30_build_world2.py`).

These were extracted verbatim from the (removed) v1 `kb_render.py` so the v2 pipeline no longer
drags in the v1 narrative/gist rendering chain (`world.py`, `procedural/*`). Everything here is
standalone: path/prompt constants, the verbatim value-presence check, the deterministic brand-guide
renderer, placeholder-asset writer, and the world validator.
"""
from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA = REPO_ROOT / "environments" / "kb_presentation" / "kb_presentation" / "data"
KB = DATA / "kb"
ASSETS = DATA / "assets"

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
# brand guide (deterministic, exact tokens)
# --------------------------------------------------------------------------- #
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
