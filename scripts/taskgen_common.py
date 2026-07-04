"""Shared task-generation library for all three families (deck / techdoc / code).

Lifts the reusable pieces from the v1 generator (archive/scripts/25_generate_natural_tasks.py:
diversity axes, LLM natural-language rewrite, coverage
guard, answer-key assembly) and adds the temporal KI-selection that makes the benchmark non-stationary:
KIs are only available once `introduced_at <= as_of`, and `select_kis` mixes recently-introduced with
long-ago KIs so tasks probe long-term memory. Each family generator imports from here.
"""
from __future__ import annotations

import asyncio
import random
import re
from datetime import date, timedelta

from kb_world import oracle as O
from kb_world.inference import MODELS

GEN_MODEL = MODELS["generator"]
_UNIT = re.compile(r"_(kg|h|usd|ms|min|km|m|fps|pct|version|mb|kw|kwh|w|deg|g|mp)$")

# ---- diversity axes (rotated systematically) --------------------------------
AUDIENCES = ["warehouse-ops buyers", "the leadership team", "an enterprise customer", "the board",
             "field-reliability engineers", "regional sales", "the exec staff", "the product team",
             "prospective customers", "the support org", "the integrations team", "a systems integrator"]
PERSONAS = [("Dana", "VP of Sales"), ("Priya", "Engineering Manager"), ("Marcus", "Chief of Staff"),
            ("Lena", "Product Manager"), ("Sol", "CEO"), ("Reggie", "Operations Lead"),
            ("Tom", "Marketing Lead"), ("Yara", "CFO"), ("Nina", "Customer Success Lead"),
            ("Owen", "Field Reliability Lead"), ("Mei", "Chief Revenue Officer"), ("Ravi", "RevOps"),
            ("Ko", "Staff Firmware Engineer"), ("Bea", "Technical Writer"), ("Idris", "VP Engineering")]
FORMATS = ["email", "slack message", "jira-style ticket", "transcribed verbal ask", "formal memo",
           "quick sticky note", "manager DM", "meeting-prep note", "handoff note"]
VERBOSITY = ["terse", "medium", "verbose"]
TONES = ["brisk", "friendly", "formal", "urgent", "casual", "neutral", "appreciative"]
DATE_STYLE = ["iso", "verbal_month", "us_long"]
_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
           "October", "November", "December"]


def humanize(attr: str) -> str:
    a = attr
    for pre in ("fault_", "mode_", "iface_", "cfg_"):
        if a.startswith(pre):
            return pre[:-1] + " " + a[len(pre):]
    return _UNIT.sub("", a).replace("_", " ")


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
    """required/forbidden values for a KI as-of a date (handles gist/narrative/funcspec/spec)."""
    ki = world["knowledge_items"][ki_id]
    if ki.get("kind") == "gist":
        return {"required_values": list(ki["required_values"]), "forbidden_values": [],
                "insight": ki.get("statement")}
    if ki.get("kind") == "narrative":
        return {"required_values": list(ki["required_values"]),
                "forbidden_values": list(ki.get("forbidden_values", [])), "insight": None}
    key = O.ki_answer_key(world, ki_id, as_of)
    return {"required_values": [it["value"] for it in key["required"]],
            "forbidden_values": list(key["forbidden_values"]), "insight": None}


# ---- temporal KI selection (the non-stationary core) ------------------------
def ki_introduced_at(world: dict, ki_id: str) -> str:
    ki = world["knowledge_items"][ki_id]
    if ki.get("introduced_at"):
        return ki["introduced_at"]
    # fallback: earliest source-doc date
    dates = [d["date"] for d in world["documents"] if d["doc_id"] in ki.get("doc_ids", [])]
    return min(dates) if dates else "2024-01-01"


def available_kis(world: dict, as_of: str) -> list[str]:
    """KIs whose introduction date <= as_of AND that have a current (non-None) value as-of as_of."""
    out = []
    for ki_id in world["knowledge_items"]:
        if ki_introduced_at(world, ki_id) > as_of:
            continue
        a = ki_answer(world, ki_id, as_of)
        if a["required_values"]:
            out.append(ki_id)
    return out


def select_kis(world: dict, as_of: str, rng: random.Random, *, k: int, recent_frac: float = 0.5,
               pool: list[str] | None = None) -> list[str]:
    """Pick k available KIs mixing RECENT (introduced within ~60d of as_of) + OLD (long ago)."""
    avail = pool if pool is not None else available_kis(world, as_of)
    if not avail:
        return []
    cutoff = (date.fromisoformat(as_of) - timedelta(days=60)).isoformat()
    recent = [k_ for k_ in avail if ki_introduced_at(world, k_) >= cutoff]
    old = [k_ for k_ in avail if ki_introduced_at(world, k_) < cutoff]
    rng.shuffle(recent); rng.shuffle(old)
    n_recent = min(len(recent), round(k * recent_frac))
    chosen = recent[:n_recent] + old[: k - n_recent]
    if len(chosen) < k:  # backfill from whatever's available
        rest = [k_ for k_ in avail if k_ not in chosen]
        rng.shuffle(rest)
        chosen += rest[: k - len(chosen)]
    return chosen[:k]


# ---- date helpers -----------------------------------------------------------
def date_pool(start="2024-11-01", end="2026-12-15", step_days=5) -> list[str]:
    s, e = date.fromisoformat(start), date.fromisoformat(end)
    out, d = [], s
    while d <= e:
        out.append(d.isoformat()); d += timedelta(days=step_days)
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
    base = (values * (n // len(values) + 1))[:n]
    random.Random(seed).shuffle(base)
    return base


# ---- coverage guard ---------------------------------------------------------
_STOP = {"the", "a", "an", "of", "how", "many", "much", "which", "from", "to", "in", "on", "by", "is",
         "are", "was", "were", "and", "or", "for", "with", "per", "vs", "over", "at", "as", "that",
         "this", "its", "their", "more", "most", "than", "current", "value", "values", "list", "each"}


def salient(topic: str) -> list[str]:
    toks = re.findall(r"[A-Za-z0-9][A-Za-z0-9\-]+", topic)
    out = [t.lower() for t in toks if t[0].isupper() or (len(t) >= 4 and t.lower() not in _STOP)]
    return out[:6] or [t.lower() for t in toks[:2]]


def uncovered(text: str, topics: list[str]) -> list[str]:
    tl = text.lower()
    return [tp for tp in topics if (s := salient(tp)) and not any(tok in tl for tok in s)]


def cleanup(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?|\n?```$", "", text).strip()
    return text


# ---- answer-key assembly ----------------------------------------------------
def build_info(world: dict, kis: list[str], as_of: str, family: str, **extra) -> tuple[dict, list[str]]:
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
    info = {"family": family, "as_of": as_of, "requires_kis": list(kis),
            "required_values": req, "forbidden_values": forb, "required_topics": topics,
            "required_insights": insights,
            "introduced_ats": {k_: ki_introduced_at(world, k_) for k_ in kis},
            "brand": {"primary_hex": brand["primary_hex"], "secondary_hex": brand["secondary_hex"],
                      "forbidden_hex": brand["forbidden_hex"], "heading_font": brand["heading_font"],
                      "body_font": brand["body_font"], "logo_asset": brand["logo_asset"],
                      "voice": brand["voice"]},
            "known_assets": [a["path"].rsplit("/", 1)[-1] for a in world["assets"]], "min_chars": 800}
    info.update(extra)
    return info, topics


# ---- generic LLM rewrite (each family supplies system + user) ---------------
async def rewrite_generic(client, ledger, sem, *, system: str, user: str, topics: list[str]) -> str:
    async with sem:
        ledger.precheck()
        last = ""
        for attempt in range(4):
            try:
                r = await client.chat.completions.create(
                    model=GEN_MODEL, max_tokens=600, temperature=0.95,
                    messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
            except Exception:
                await asyncio.sleep(3 * (attempt + 1)); continue
            ledger.record(GEN_MODEL, getattr(r, "usage", None))
            text = cleanup(r.choices[0].message.content or "")
            last = text or last
            if len(text) >= 40 and not uncovered(text, topics):
                return text
        miss = uncovered(last, topics)
        if miss:
            last = (last + " Also make sure to cover: " + "; ".join(miss) + ".").strip()
        return last or ("Please address: " + "; ".join(topics) + ".")


# ---- shared generation driver (curriculum + async rewrite + split + write) ---
import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "environments" / "kb_presentation" / "kb_presentation" / "data"


def plan_curriculum(world, n_tasks, rng, *, n_control, multi_frac):
    """Plan task specs {kis, as_of, split} ordered by as_of, with a non-stationary KI schedule.
    Reserves n_control early-available KIs as eval-only controls; train/eval_retention use the rest;
    ~multi_frac of tasks are multi-KI (k=2-4) for deep recombination, the rest single/double."""
    pool = date_pool()
    all_kis = list(world["knowledge_items"])
    # reserve controls from KIs available reasonably early (so eval_control tasks can be placed)
    early = [k for k in all_kis if ki_introduced_at(world, k) <= "2025-06-01"]
    rng.shuffle(early)
    control = set(early[:n_control])
    n_eval = max(1, round(n_tasks * 0.15))
    n_ret = n_eval // 2
    n_ctrl = n_eval - n_ret
    n_train = n_tasks - n_eval
    specs = []

    def pick(as_of, allow):
        avail = [k for k in available_kis(world, as_of) if k in allow]
        if not avail:
            return None
        k = rng.choice([2, 3, 4]) if rng.random() < multi_frac else rng.choice([1, 1, 2])
        return select_kis(world, as_of, rng, k=min(k, len(avail)), recent_frac=0.5, pool=avail)

    train_allow = set(all_kis) - control
    for _ in range(n_train):
        as_of = rng.choice(pool)
        kis = pick(as_of, train_allow)
        if kis:
            specs.append({"kis": kis, "as_of": as_of, "split": "train"})
    for _ in range(n_ret):  # retention probes: train KIs, recalled later
        as_of = rng.choice([d for d in pool if d >= "2026-01-01"])
        kis = pick(as_of, train_allow)
        if kis:
            specs.append({"kis": kis, "as_of": as_of, "split": "eval_retention"})
    for _ in range(n_ctrl):  # single-use controls (never in train)
        as_of = rng.choice([d for d in pool if d >= "2026-01-01"])
        kis = pick(as_of, control)
        if kis:
            specs.append({"kis": kis, "as_of": as_of, "split": "eval_control"})
    specs.sort(key=lambda s: s["as_of"])  # curriculum order: ascending as_of
    return specs


async def run_generation(world, family, *, n_tasks, out_dir, spec_fn, n_control=8, multi_frac=0.30,
                         conc=24, seed=7, preview=0):
    """spec_fn(world, kis, as_of, axes) -> (system, user, topics, info_extras).
    Builds the curriculum, rewrites each ask to natural language, writes data/<out_dir>/task_*.json."""
    import os
    from openai import AsyncOpenAI
    from kb_world.inference import Ledger, BASE_URL
    rng = random.Random(seed)
    n = 30 if preview else n_tasks
    specs = plan_curriculum(world, n, rng, n_control=(2 if preview else n_control), multi_frac=multi_frac)
    N = len(specs)
    sch = {"persona": schedule(PERSONAS, N, 13), "fmt": schedule(FORMATS, N, 17),
           "verb": schedule(VERBOSITY, N, 19), "tone": schedule(TONES, N, 23),
           "aud": schedule(AUDIENCES, N, 11), "dstyle": schedule(DATE_STYLE, N, 41)}
    client = AsyncOpenAI(api_key=os.environ["PRIME_API_KEY"], base_url=BASE_URL)
    ledger = Ledger.load(max_usd=100.0)
    sem = asyncio.Semaphore(conc)
    out = [None] * N

    async def work(i):
        s = specs[i]
        axes = {k: sch[k][i] for k in sch}
        axes["date_str"] = style_date(s["as_of"], axes["dstyle"])
        system, user, topics, extra = spec_fn(world, s["kis"], s["as_of"], axes)
        instruction = await rewrite_generic(client, ledger, sem, system=system, user=user, topics=topics)
        info, _ = build_info(world, s["kis"], s["as_of"], family, **extra)
        out[i] = {"task_name": f"task_{i:04d}", "instruction": instruction, "info": info,
                  "split": s["split"], "meta": {**{k: (axes[k] if not isinstance(axes[k], tuple) else axes[k][1])
                                                    for k in ("fmt", "tone", "verb")},
                                                "as_of": s["as_of"], "n_kis": len(s["kis"])}}

    await asyncio.gather(*(work(i) for i in range(N)))
    rows = [r for r in out if r]
    tdir = DATA / out_dir
    if not preview and tdir.exists():
        for p in tdir.glob("*.json"):
            p.unlink()
    tdir = (DATA / (out_dir + "_preview")) if preview else tdir
    tdir.mkdir(parents=True, exist_ok=True)
    for p in tdir.glob("*.json"):
        p.unlink()
    for r in rows:
        (tdir / f"{r['task_name']}.json").write_text(json.dumps(r, indent=2))
    from collections import Counter
    print(f"\n[{family}] wrote {len(rows)}/{N} -> {tdir.relative_to(REPO)}")
    print("  splits:", dict(Counter(r["split"] for r in rows)))
    print("  multi-KI:", sum(1 for r in rows if r["meta"]["n_kis"] > 1), "| distinct as_of:",
          len(set(r["meta"]["as_of"] for r in rows)))
    print(f"  SPEND: ${ledger.spent_usd:.3f}")
    if preview:
        for r in rows[:6]:
            print(f"\n[{r['meta']['fmt']} | {r['split']} | {r['meta']['as_of']} | {r['meta']['n_kis']}KI]")
            print("  " + r["instruction"][:300].replace("\n", "\n  "))
    return rows
