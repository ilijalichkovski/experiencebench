"""Reward components: deterministic gates/score + ground-truth-anchored LLM judge.

The judge is handed the oracle answer key (required current values, forbidden stale values,
brand tokens, required topics) and *verifies* the deck against it — it cannot be fooled by
persuasion, and corpus-dumping fails the forbidden-value checks. Deterministic checks wrap it
as hard gates so trivial hacks (broken HTML, stale values, off-brand) are capped before/independent
of the judge.
"""
from __future__ import annotations

import json
import os
import re

JUDGE_MODEL = os.environ.get("KB_JUDGE_MODEL", "Qwen/Qwen3-235B-A22B-Instruct-2507")
PRIME_BASE = "https://api.pinference.ai/api/v1"

# Process-global spend tracker. Rollout (vf.Harness) and judge (AsyncOpenAI) calls bypass the
# kb_world/inference.py ledger, so we sum spend here. Prime often does NOT populate `usage.cost`
# for these models, so we fall back to a token×price estimate (USD per Mtok, in·out).
_SPEND = {"usd": 0.0, "calls": 0}
_PRICES = {
    "Qwen/Qwen3.5-9B": (0.18, 0.54),
    "Qwen/Qwen3-235B-A22B-Instruct-2507": (0.10, 0.20),
    "moonshotai/kimi-k2.6": (0.95, 4.0),
    "moonshotai/kimi-k2.5": (0.60, 2.5),
    "deepseek/deepseek-v4-pro": (2.1, 4.4),
    "anthropic/claude-opus-4.8": (15.0, 75.0),
}


def track(usage, model: str = "") -> float:
    if usage is None:
        return 0.0
    c = getattr(usage, "cost", None)
    if c is None:
        pin, pout = _PRICES.get(model, (0.0, 0.0))
        in_tok = getattr(usage, "prompt_tokens", 0) or 0
        out_tok = getattr(usage, "completion_tokens", 0) or 0
        c = in_tok / 1e6 * pin + out_tok / 1e6 * pout
    _SPEND["usd"] += float(c)
    _SPEND["calls"] += 1
    return float(c)


def spend() -> dict:
    return dict(_SPEND)

# graded partial credit (single source of truth; used by taskset, admission, diagnosis)
W_VALUES, W_JUDGE, W_BRAND, W_LEN = 0.45, 0.30, 0.15, 0.10
WT_VALUES, WT_SECTIONS, WT_JUDGE, WT_LEN = 0.40, 0.20, 0.30, 0.10   # techdoc
WC_EXEC, WC_BINDINGS, WC_JUDGE = 0.15, 0.55, 0.30                   # code
PEN_STALE, PEN_HEX, PEN_HTML, PEN_ASSET = 0.4, 0.6, 0.5, 0.85
DECK_MIN_CHARS = 200


async def compose(deliverable: str, info: dict, judge_client=None, code_exec: dict | None = None
                  ) -> tuple[float, dict]:
    """Graded reward in [0,1] + breakdown, dispatched on info['family']
    (deck → HTML deck; techdoc → Markdown doc; code → executed solution.py)."""
    fam = (info or {}).get("family", "deck")
    if fam == "techdoc":
        return await _compose_techdoc(deliverable, info, judge_client)
    if fam == "code":
        return await _compose_code(deliverable, info, judge_client, code_exec or {})
    return await _compose_deck(deliverable, info, judge_client)


async def _compose_deck(deck_html: str, info: dict, judge_client=None) -> tuple[float, dict]:
    """Graded reward in [0,1] + breakdown. Weighted components with SOFT multiplicative
    penalties (no hard-zero), so partial decks earn partial credit (RL gradient) while
    stale/off-brand/broken decks are discounted (anti-hack)."""
    det = deterministic(deck_html, info)
    deck_present = det["deck_chars"] >= DECK_MIN_CHARS
    if deck_present and judge_client is not None:
        j = await judge(deck_html, info, info.get("instruction", ""), judge_client)
    else:
        j = {"overall": 0.0, "skipped": "no_deck" if not deck_present else "no_judge"}
    base = (W_VALUES * det["values_present"] + W_JUDGE * float(j.get("overall", 0.0))
            + W_BRAND * (1.0 if det["primary_present"] else 0.0)
            + W_LEN * (1.0 if det["length_ok"] else 0.0))
    mult = 1.0
    if det["stale_hits"]:
        mult *= PEN_STALE
    if det["forbidden_hex_hit"]:
        mult *= PEN_HEX
    if not det["html_ok"] and deck_present:
        mult *= PEN_HTML
    if not det["assets_ok"]:
        mult *= PEN_ASSET
    total = float(max(0.0, min(1.0, base * mult)))
    return total, {**det, "judge": j, "total": round(total, 4)}


def _sections_present(md: str, required_sections: list[str]) -> float:
    if not required_sections:
        return 1.0
    headings = [re.sub(r"[^a-z0-9 ]", "", h.lower()).strip()
                for h in re.findall(r"^#{1,6}\s+(.+)$", md or "", flags=re.M)]
    hit = sum(1 for s in required_sections
              if any(re.sub(r"[^a-z0-9 ]", "", s.lower()).strip() in h for h in headings))
    return hit / len(required_sections)


async def _compose_techdoc(md: str, info: dict, judge_client=None) -> tuple[float, dict]:
    info = {**info, "min_chars": int(info.get("min_chars", 400))}
    det = deterministic(md, info)            # value-present (visible text) + forbidden/stale + length
    sec = _sections_present(md, info.get("required_sections", []))
    present = det["deck_chars"] >= DECK_MIN_CHARS
    j = (await judge(md, info, info.get("instruction", ""), judge_client)
         if present and judge_client is not None else {"overall": 0.0, "skipped": "no_doc"})
    base = (WT_VALUES * det["values_present"] + WT_SECTIONS * sec
            + WT_JUDGE * float(j.get("overall", 0.0)) + WT_LEN * (1.0 if det["length_ok"] else 0.0))
    mult = PEN_STALE if det["stale_hits"] else 1.0
    total = float(max(0.0, min(1.0, base * mult)))
    return total, {**det, "sections_present": round(sec, 4), "judge": j, "total": round(total, 4)}


def _match(a, b) -> bool:
    if a is None:
        return False
    if isinstance(b, bool):
        return str(a).strip().lower() == str(b).strip().lower()
    if isinstance(b, (int, float)):
        try:
            return abs(float(a) - float(b)) < (1e-6 if isinstance(b, float) else 0.5)
        except Exception:
            return False
    sa, sb = str(a).strip().lower(), str(b).strip().lower()
    return sa == sb or (len(sb) > 8 and (sb in sa or sa in sb))


async def _compose_code(src: str, info: dict, judge_client=None, code_exec: dict | None = None
                        ) -> tuple[float, dict]:
    code_exec = code_exec or {}
    exec_ok = bool(code_exec.get("exec_ok"))
    binds = code_exec.get("bindings", {}) or {}
    expected = info.get("expected_bindings", {}) or {}
    correct = sum(1 for p, v in expected.items() if _match(binds.get(p), v))
    frac = correct / len(expected) if expected else (1.0 if exec_ok else 0.0)
    forbidden = info.get("forbidden_values", []) or []
    stale = [v for v in forbidden if any(_match(bv, v) for bv in binds.values())]
    present = len(src or "") >= 40
    j = (await judge(src, info, info.get("instruction", ""), judge_client)
         if present and judge_client is not None else {"overall": 0.0, "skipped": "no_code"})
    base = (WC_EXEC * (1.0 if exec_ok else 0.0) + WC_BINDINGS * frac
            + WC_JUDGE * float(j.get("overall", 0.0)))
    mult = PEN_STALE if stale else 1.0
    total = float(max(0.0, min(1.0, base * mult)))
    bd = {"code_exec_ok": exec_ok, "bindings_correct": correct, "bindings_total": len(expected),
          "values_present": round(frac, 4), "stale_hits": stale, "deck_chars": len(src or ""),
          "gate": exec_ok and not stale, "judge": j, "total": round(total, 4),
          "primary_present": False, "length_ok": present, "det_score": round(frac, 4)}
    return total, bd


_JUDGE_CLIENT = None


def get_judge_client():
    """Lazy singleton AsyncOpenAI client pointed at Prime Inference for the judge."""
    global _JUDGE_CLIENT
    if _JUDGE_CLIENT is None:
        from openai import AsyncOpenAI
        _JUDGE_CLIENT = AsyncOpenAI(api_key=os.environ["PRIME_API_KEY"], base_url=PRIME_BASE)
    return _JUDGE_CLIENT


def _num_present(text: str, s: str) -> bool:
    # match the number only when not embedded in a longer number (e.g. '40' must not
    # match '400' or 'wght@400'); digit/comma/period on either side disqualifies.
    return re.search(r"(?<![\d.,])" + re.escape(s) + r"(?![\d.,])", text) is not None


def _value_present(text: str, value) -> bool:
    if isinstance(value, bool):
        return str(value).lower() in text.lower()
    if isinstance(value, int):  # allow thousands separators: 35900 or 35,900
        return _num_present(text, str(value)) or _num_present(text, f"{value:,}")
    if isinstance(value, float):  # exact decimal form, e.g. "8.0", "2.1"
        return _num_present(text, str(value))
    return str(value).lower() in text.lower()


def deterministic(deck_html: str, info: dict) -> dict:
    """Returns gate (bool) + det_score [0,1] + sub-metrics."""
    html = deck_html or ""
    visible = html
    soup = None
    html_ok = False
    try:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["style", "script"]):  # CSS/JS numbers (40px) are not content
            tag.decompose()
        visible = soup.get_text(" ")
        html_ok = bool(soup.find()) and ("<" in html and ">" in html) and len(html) > 50
    except Exception:
        html_ok = False

    required = info.get("required_values", []) or []
    forbidden = info.get("forbidden_values", []) or []
    brand = info.get("brand", {}) or {}
    known_assets = set(info.get("known_assets", []) or [])
    min_chars = int(info.get("min_chars", 600))

    # value checks run on VISIBLE TEXT (not CSS/markup); brand/asset checks use raw HTML.
    n_req = len(required)
    n_hit = sum(1 for v in required if _value_present(visible, v))
    values_present = n_hit / n_req if n_req else 1.0
    stale_hits = [v for v in forbidden if _value_present(visible, v)]

    primary = brand.get("primary_hex")
    forb_hex = brand.get("forbidden_hex", []) or []
    primary_present = bool(primary) and primary.lower() in html.lower()
    forbidden_hex_hit = [h for h in forb_hex if h.lower() in html.lower()]

    # referenced assets must be real (no fabricated src/href filenames)
    refs = re.findall(r'(?:src|href)\s*=\s*["\']([^"\']+)["\']', html)
    ref_files = [r.rsplit("/", 1)[-1] for r in refs if not r.startswith(("http", "data:", "#"))]
    fabricated = [f for f in ref_files if known_assets and f not in known_assets]
    assets_ok = len(fabricated) == 0

    length_ok = len(html) >= min_chars

    # gate: trivial-hack guards
    gate = bool(html_ok and not stale_hits and not forbidden_hex_hit)

    det_score = (
        0.45 * values_present
        + 0.20 * (1.0 if primary_present else 0.0)
        + 0.20 * (1.0 if assets_ok else 0.0)
        + 0.15 * (1.0 if length_ok else 0.0)
    )
    return {
        "gate": gate, "det_score": round(det_score, 4), "html_ok": html_ok,
        "values_present": round(values_present, 4), "values_hit": n_hit, "values_total": n_req,
        "stale_hits": stale_hits, "forbidden_hex_hit": forbidden_hex_hit,
        "primary_present": primary_present, "assets_ok": assets_ok, "fabricated_assets": fabricated,
        "length_ok": length_ok, "deck_chars": len(html),
    }


JUDGE_SYS = """You are a strict, fair grader of an HTML slide deck. You are given the ANSWER KEY
(ground truth derived from the source knowledge base). Grade the deck ONLY against the answer key
and the task. Do not reward persuasion, filler, or fabricated facts. Penalize any forbidden/old
value that appears. Output ONLY a JSON object with float fields in [0,1]:
{"coverage": <fraction of required facts correctly present>,
 "correctness": <1 = no wrong/fabricated/old facts, lower otherwise>,
 "on_brand": <colors/fonts/logo/voice match the brand>,
 "structure": <valid slides, required topics covered, coherent>,
 "overall": <holistic [0,1]>, "notes": "<one sentence>"}"""


async def judge(deck_html: str, info: dict, instruction: str, client) -> dict:
    brand = info.get("brand", {}) or {}
    payload = {
        "task": instruction,
        "required_facts_must_appear": info.get("required_values", []),
        "required_insights_must_be_conveyed": info.get("required_insights", []),
        "forbidden_values_must_not_appear": info.get("forbidden_values", []),
        "required_topics": info.get("required_topics", []),
        "brand": {"primary_hex": brand.get("primary_hex"), "heading_font": brand.get("heading_font"),
                  "body_font": brand.get("body_font"), "logo_asset": brand.get("logo_asset"),
                  "forbidden_hex": brand.get("forbidden_hex", [])},
    }
    user = ("ANSWER KEY:\n" + json.dumps(payload, indent=2)
            + "\n\nDECK HTML (truncated):\n" + (deck_html or "")[:24000]
            + "\n\nGrade now. JSON only.")
    try:
        r = await client.chat.completions.create(
            model=JUDGE_MODEL, temperature=0, max_tokens=600,
            messages=[{"role": "system", "content": JUDGE_SYS}, {"role": "user", "content": user}])
        track(getattr(r, "usage", None), JUDGE_MODEL)
        raw = r.choices[0].message.content or ""
        m = re.search(r"\{.*\}", raw, re.S)
        data = json.loads(m.group(0)) if m else {}
    except Exception as e:  # noqa: BLE001
        return {"overall": 0.0, "error": f"{type(e).__name__}: {e}"}
    out = {k: float(data.get(k, 0.0)) for k in ("coverage", "correctness", "on_brand", "structure", "overall")
           if isinstance(data.get(k), (int, float))}
    out["overall"] = float(out.get("overall", 0.0))
    out["notes"] = str(data.get("notes", ""))[:300]
    return out
