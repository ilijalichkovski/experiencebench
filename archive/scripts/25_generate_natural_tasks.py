"""CP4 (v2): generate thousands of NATURAL, diverse deck tasks over the oracle KIs.

Fixes the mode collapse of `21_generate_tasks.py` (one hardcoded sentence template). Each task's
structured spec — KIs, required/forbidden values, slide count, audience, **as-of date** — is built
deterministically and remains the GROUND TRUTH for reward. The cheap generator (Qwen3-235B) then
rewrites ONLY the ask into a natural message, with diversity axes (format / persona / tone /
verbosity / brand-mention / path / date-style / cover-style) **rotated systematically** so each is
uniformly covered. The model sees value-free TOPICS only → no answer leak (required_insights, which
contain values, are NEVER sent). A coverage check guarantees no topic is silently dropped.

Splits for the retention experiment: ~8 KIs are reserved CONTROL-only (never in train); train tasks
draw from the other ~62 KIs; eval = retention probes (train KIs → recall) + controls (reserved KIs →
baseline). RL is the admission — no paid per-task filtering.

Usage:  uv run python scripts/25_generate_natural_tasks.py --n-tasks 3000 --concurrency 20
        ...        --preview 10     # build 10, write to data/tasks_preview/, print, no overwrite
"""
from __future__ import annotations

import argparse
import asyncio
import json
import random
import re
import shutil
import sys
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from kb_world import oracle as O
from kb_world.inference import Ledger, MODELS, BASE_URL  # noqa: E402

DATA = REPO / "environments" / "kb_presentation" / "kb_presentation" / "data"
TASKS = DATA / "tasks"
GEN_MODEL = MODELS["generator"]
_UNIT = re.compile(r"_(kg|h|usd|ms|min|km|m|fps|pct|version)$")

# ---- structured slots -------------------------------------------------------
AUDIENCES = ["warehouse-ops buyers", "the leadership team", "an enterprise customer", "the board",
             "field-reliability engineers", "regional sales", "the exec staff", "the product team",
             "prospective customers", "the support org"]
PERSONAS = [("Dana", "VP of Sales"), ("Priya", "Engineering Manager"), ("Marcus", "Chief of Staff"),
            ("Lena", "Product Manager"), ("Sol", "CEO"), ("Reggie", "Operations Lead"),
            ("Tom", "Marketing Lead"), ("Yara", "CFO"), ("Nina", "Customer Success Lead"),
            ("Owen", "Field Reliability Lead"), ("Mei", "Chief Revenue Officer"), ("Ravi", "RevOps")]

# ---- diversity axes (rotated systematically) --------------------------------
FORMATS = ["email", "slack message", "jira-style ticket", "transcribed verbal ask", "formal memo",
           "quick sticky note", "manager DM", "meeting-prep note", "handoff note"]
VERBOSITY = ["terse", "medium", "verbose"]
TONES = ["brisk", "friendly", "formal", "urgent", "casual", "neutral", "appreciative"]
BRAND_MODE = ["explicit_guidelines", "named_guide", "onbrand_short", "implicit_brand"]
PATH_MODE = ["explicit_path", "explicit_path", "implicit_path"]            # 2:1 explicit:implicit
COVER_STYLE = ["numbered", "bullets", "inline"]
DATE_STYLE = ["iso", "verbal_month", "us_long"]

_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
           "October", "November", "December"]


def humanize(attr: str) -> str:
    return _UNIT.sub("", attr).replace("_", " ")


def ki_topic(world: dict, ki_id: str) -> str:
    ki = world["knowledge_items"][ki_id]
    if ki.get("topic"):
        return ki["topic"]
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
    if ki.get("kind") == "narrative":
        return {"required_values": list(ki["required_values"]),
                "forbidden_values": list(ki.get("forbidden_values", [])), "insight": None}
    key = O.ki_answer_key(world, ki_id, as_of)
    return {"required_values": [it["value"] for it in key["required"]],
            "forbidden_values": list(key["forbidden_values"]), "insight": None}


def date_pool() -> list[str]:
    """Dates from 2025-12-01 to 2026-12-15 (every base KI has a current value from 2025-12 on)."""
    start, end = date(2025, 12, 1), date(2026, 12, 15)
    out, d = [], start
    while d <= end:
        out.append(d.isoformat())
        d += timedelta(days=7)
    return out


def style_date(iso: str, style: str) -> str:
    y, m, dd = (int(x) for x in iso.split("-"))
    if style == "iso":
        return iso
    if style == "us_long":
        return f"{_MONTHS[m-1]} {dd}, {y}"
    part = "early" if dd <= 10 else "mid" if dd <= 20 else "late"
    return f"{part} {_MONTHS[m-1]} {y}"


def schedule(values: list, n: int, seed: int) -> list:
    """Deterministic ~uniform assignment of `values` across n items (shuffled rotation)."""
    base = (values * (n // len(values) + 1))[:n]
    random.Random(seed).shuffle(base)
    return base


# ---- coverage guard (no topic silently dropped) -----------------------------
_STOP = {"the", "a", "an", "of", "how", "many", "much", "which", "from", "to", "in", "on", "by",
         "is", "are", "was", "were", "and", "or", "for", "with", "per", "vs", "over", "at", "as",
         "that", "this", "its", "their", "more", "most", "than", "change", "changed", "changes",
         "relationship", "between", "number", "rate", "across", "did", "does", "what", "when",
         "often", "into", "out", "up", "down", "during", "within"}


def salient(topic: str) -> list[str]:
    toks = re.findall(r"[A-Za-z0-9][A-Za-z0-9\-]+", topic)
    out = [t.lower() for t in toks if t[0].isupper() or (len(t) >= 4 and t.lower() not in _STOP)]
    return out[:6] or [t.lower() for t in toks[:2]]


def uncovered(text: str, topics: list[str]) -> list[str]:
    tl = text.lower()
    return [tp for tp in topics if (s := salient(tp)) and not any(tok in tl for tok in s)]


# ---- rewrite ----------------------------------------------------------------
REWRITE_SYS = """You turn a structured request for an internal HTML slide deck into ONE natural,
realistic message, as if a real colleague wrote it. Write ONLY the message text — no preamble,
no sign-off boilerplate unless the format calls for it, no slide-by-slide content, no markdown
fences.

Hard rules:
- Keep it the requested FORMAT, PERSONA voice, TONE, and LENGTH.
- The message MUST ask the recipient to build a slide deck (about the given number of slides) for
  the given audience.
- The message MUST mention EVERY coverage point listed (you may paraphrase naturally, but do not
  drop any and do not add new ones).
- State the as-of date so the recipient uses current figures.
- Make clear the facts must come ONLY from the internal knowledge base (/kb), and the deck must
  follow the company's brand (per the brand-mention style given).
- NEVER invent specific numbers, prices, versions, or names — you are only writing the ask.
- Sound human and vary your phrasing; avoid boilerplate like "following the brand guidelines (read
  them in the knowledge base)"."""


def build_user(*, fmt, persona, tone, verb, aud, nsl, date_str, brand_mode, path_mode, cover_style,
               topics) -> str:
    bm = {"explicit_guidelines": "ask them to follow the Orveon brand guidelines (in the KB)",
          "named_guide": "tell them to use the Orveon brand guide",
          "onbrand_short": "just say it must be on-brand",
          "implicit_brand": "mention the Orveon look/branding casually"}[brand_mode]
    pm = ("tell them to save it to /app/deck.html" if path_mode == "explicit_path"
          else "do not specify a file path")
    cs = {"numbered": "as a numbered list", "bullets": "as bullet points",
          "inline": "woven into prose"}[cover_style]
    name, role = persona
    cover = "\n".join(f"  - {t}" for t in topics)
    return (
        f"FORMAT: {fmt}\nFROM: {name}, {role}\nTONE: {tone}\nLENGTH: {verb}\n"
        f"DECK AUDIENCE: {aud}\nAPPROX SLIDES: {nsl}\nAS-OF DATE (state this): {date_str}\n"
        f"BRAND: {bm}\nFILE PATH: {pm}\nPRESENT THE COVERAGE POINTS: {cs}\n"
        f"COVERAGE POINTS (mention every one, paraphrased naturally):\n{cover}\n\n"
        f"Write the {fmt} now.")


def cleanup(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?|\n?```$", "", text).strip()
    return text


async def rewrite(client, ledger, sem, *, topics, **axes) -> str:
    user = build_user(topics=topics, **axes)
    async with sem:
        ledger.precheck()
        last = ""
        for attempt in range(4):
            try:
                r = await client.chat.completions.create(
                    model=GEN_MODEL, max_tokens=600, temperature=0.95,
                    messages=[{"role": "system", "content": REWRITE_SYS},
                              {"role": "user", "content": user}])
            except Exception:
                await asyncio.sleep(3 * (attempt + 1))
                continue
            ledger.record(GEN_MODEL, getattr(r, "usage", None))
            text = cleanup(r.choices[0].message.content or "")
            last = text or last
            if len(text) >= 40 and not uncovered(text, topics):
                return text
        # guaranteed-coverage fallback: append any topics the prose missed
        miss = uncovered(last, topics)
        if miss:
            last = (last + " Also make sure to cover: " + "; ".join(miss) + ".").strip()
        return last or ("Please build a deck covering: " + "; ".join(topics) + ".")


# ---- main -------------------------------------------------------------------
def build_info(world, kis, as_of):
    req, forb, insights, topics = [], [], [], []
    for ki in kis:
        a = ki_answer(world, ki, as_of)
        for v in a["required_values"]:
            if v not in req:
                req.append(v)
        for v in a["forbidden_values"]:
            if v not in forb:
                forb.append(v)
        if a["insight"]:
            insights.append(a["insight"])
        topics.append(ki_topic(world, ki))
    brand = world["brand"]
    info = {"as_of": as_of, "requires_kis": list(kis), "required_values": req,
            "forbidden_values": forb, "required_topics": topics, "required_insights": insights,
            "brand": {"primary_hex": brand["primary_hex"], "secondary_hex": brand["secondary_hex"],
                      "forbidden_hex": brand["forbidden_hex"], "heading_font": brand["heading_font"],
                      "body_font": brand["body_font"], "logo_asset": brand["logo_asset"],
                      "voice": brand["voice"]},
            "known_assets": [a["path"].rsplit("/", 1)[-1] for a in world["assets"]], "min_chars": 800}
    return info, topics


def plan_specs(world, n_tasks, rng, n_eval_ret, n_eval_ctrl, n_control_kis):
    all_kis = list(world["knowledge_items"])
    rng.shuffle(all_kis)
    control_kis, train_kis = all_kis[:n_control_kis], all_kis[n_control_kis:]
    specs = [{"kis": [k], "split": "train"} for k in train_kis]      # cover every train KI once
    n_train = max(len(specs), n_tasks - n_eval_ret - n_eval_ctrl)
    while len(specs) < n_train:
        k = rng.choice([1, 2, 2, 3])
        specs.append({"kis": rng.sample(train_kis, k), "split": "train"})
    specs = specs[:n_train]
    for _ in range(n_eval_ret):
        specs.append({"kis": [rng.choice(train_kis)], "split": "eval_retention"})
    for _ in range(n_eval_ctrl):
        k = rng.choice([1, 1, 2])
        specs.append({"kis": rng.sample(control_kis, min(k, len(control_kis))), "split": "eval_control"})
    rng.shuffle(specs)
    return specs, control_kis, train_kis


async def main(n_tasks, conc, seed, max_usd, preview) -> int:
    from openai import AsyncOpenAI
    import os
    world = O.load_world()
    rng = random.Random(seed)
    n_eval_ret, n_eval_ctrl = (3, 3) if preview else (150, 150)
    specs, control_kis, train_kis = plan_specs(world, n_tasks, rng, n_eval_ret, n_eval_ctrl, 8)
    N = len(specs)

    sch = {
        "aud": schedule(AUDIENCES, N, 11), "persona": schedule(PERSONAS, N, 13),
        "fmt": schedule(FORMATS, N, 17), "verb": schedule(VERBOSITY, N, 19),
        "tone": schedule(TONES, N, 23), "brand": schedule(BRAND_MODE, N, 29),
        "path": schedule(PATH_MODE, N, 31), "cover": schedule(COVER_STYLE, N, 37),
        "dstyle": schedule(DATE_STYLE, N, 41), "date": schedule(date_pool(), N, 43),
        "nsl": schedule([3, 4, 4, 5, 5, 6, 7], N, 47),
    }

    client = AsyncOpenAI(api_key=os.environ["PRIME_API_KEY"], base_url=BASE_URL)
    ledger = Ledger.load(max_usd=max_usd)
    sem = asyncio.Semaphore(conc)
    out: list = [None] * N

    async def work(i):
        spec = specs[i]
        as_of = sch["date"][i]
        info, topics = build_info(world, spec["kis"], as_of)
        persona = sch["persona"][i]
        axes = dict(fmt=sch["fmt"][i], persona=persona, tone=sch["tone"][i], verb=sch["verb"][i],
                    aud=sch["aud"][i], nsl=sch["nsl"][i],
                    date_str=style_date(as_of, sch["dstyle"][i]), brand_mode=sch["brand"][i],
                    path_mode=sch["path"][i], cover_style=sch["cover"][i])
        instruction = await rewrite(client, ledger, sem, topics=topics, **axes)
        out[i] = {"task_name": f"task_{i:04d}", "instruction": instruction, "info": info,
                  "split": spec["split"],
                  "meta": {"format": axes["fmt"], "persona": persona[1], "tone": axes["tone"],
                           "verbosity": axes["verb"], "n_slides": axes["nsl"], "as_of": as_of}}

    try:
        await asyncio.gather(*(work(i) for i in range(N)))
    except Exception as e:  # noqa: BLE001  (e.g. BudgetExceeded) — keep whatever finished
        print(f"!! halted early: {type(e).__name__}: {e}")
    rows = [r for r in out if r]

    target = (DATA / "tasks_preview") if preview else TASKS
    if not preview and TASKS.exists():
        bak = DATA / "tasks_v1_backup"
        if not bak.exists():
            shutil.copytree(TASKS, bak)
        for p in TASKS.glob("*.json"):
            p.unlink()
    target.mkdir(parents=True, exist_ok=True)
    if preview:
        for p in target.glob("*.json"):
            p.unlink()
    for r in rows:
        (target / f"{r['task_name']}.json").write_text(json.dumps(r, indent=2))

    from collections import Counter
    print(f"\n=== generated {len(rows)}/{N} tasks → {target.relative_to(REPO)} ===")
    sp = Counter(r["split"] for r in rows)
    print(f"  splits: {dict(sp)}")
    print(f"  formats: {dict(Counter(r['meta']['format'] for r in rows))}")
    print(f"  distinct as_of dates: {len(set(r['meta']['as_of'] for r in rows))}")
    print(f"  SPEND: ${ledger.spent_usd:.3f} total ledger ({ledger.calls} calls); "
          f"this model {ledger.by_model.get(GEN_MODEL, {}).get('calls', 0)} calls")
    if preview:
        print("\n--- sample instructions ---")
        for r in rows[:min(len(rows), 10)]:
            m = r["meta"]
            print(f"\n[{m['format']} | {m['persona']} | {m['tone']} | {m['verbosity']} | "
                  f"{m['n_slides']}sl | {m['as_of']} | {r['split']}]")
            print("  " + r["instruction"].replace("\n", "\n  "))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-tasks", type=int, default=3000)
    ap.add_argument("--concurrency", type=int, default=20)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--max-usd", type=float, default=100.0)
    ap.add_argument("--preview", type=int, default=0, help="build N preview tasks, print, no overwrite")
    a = ap.parse_args()
    n = a.preview if a.preview else a.n_tasks
    raise SystemExit(asyncio.run(main(n, a.concurrency, a.seed, a.max_usd, bool(a.preview))))
