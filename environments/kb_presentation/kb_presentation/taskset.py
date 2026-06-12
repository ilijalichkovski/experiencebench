"""KbDeck taskset (verifiers v1 class API): loads HTML-deck tasks from HF + scores them.

Tasks live in the private HF dataset `ilijalichkovski/expbench-0` (not packaged). `load_tasks`
returns serializable records; the deck reward / metrics are module-level @vf.reward/@vf.metric
callables referenced by name in the config. The graded reward logic lives in `reward.compose`.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import verifiers as vf

from . import reward as R

DATA_DIR = Path(__file__).resolve().parent / "data"
TASKS_DIR = DATA_DIR / "tasks"                                   # legacy single-family dir
HF_DATASET = "ilijalichkovski/expbench-1"
FAMILY_DIRS = {"deck": "tasks_deck", "techdoc": "tasks_techdoc", "code": "tasks_code"}


class KbDeckTasksetConfig(vf.TasksetConfig):
    hf_dataset: str = HF_DATASET
    tasks_dir: str | None = None
    families: list = ["deck", "techdoc", "code"]   # curriculum phase filter (one per training phase)
    rewards: list = ["deck_reward"]
    metrics: list = ["judge_overall", "values_present", "gate_passed", "deck_fill",
                     "sections_present", "code_exec_ok"]


def _spec_to_record(spec: dict, split: str) -> dict | None:
    """`split` matches by prefix: "eval" → eval_retention + eval_control; sub-split kept in info."""
    s = spec.get("split", "train")
    if not (s == split or s.startswith(split + "_")):
        return None
    info = dict(spec["info"])
    info.setdefault("instruction", spec["instruction"])
    info["split"] = s
    info.setdefault("family", "deck")
    return {"task_id": spec["task_name"], "id": spec["task_name"],
            "prompt": [{"role": "user", "content": spec["instruction"]}],
            "info": info, "answer": ""}


def _records_local(tasks_dir: Path, split: str) -> list[dict]:
    rows = [_spec_to_record(json.loads(p.read_text()), split) for p in sorted(tasks_dir.glob("*.json"))]
    return [r for r in rows if r]


def _records_local_families(families: list[str], split: str) -> list[dict] | None:
    """Load per-family dirs (data/tasks_<family>/), keeping each family's ascending-as_of order
    contiguous. Returns None if no family dirs exist (fall back to HF)."""
    rows, found = [], False
    for fam in families:
        d = DATA_DIR / FAMILY_DIRS.get(fam, f"tasks_{fam}")
        if d.exists() and any(d.glob("*.json")):
            found = True
            rows.extend(_records_local(d, split))
    return rows if found else None


def _records_hf(repo: str, split: str, families: list[str]) -> list[dict]:
    from datasets import load_dataset
    hf_split = "train" if split == "train" else "eval"
    ds = load_dataset(repo, split=hf_split, token=os.environ.get("HF_TOKEN"))
    fam = set(families)
    if "family" in ds.column_names:          # cheap pre-filter on the flat column
        ds = ds.filter(lambda r: r.get("family", "deck") in fam)
    rows = [_spec_to_record(json.loads(r["data"]), split) for r in ds]
    return [r for r in rows if r and r["info"].get("family", "deck") in fam]


# --------------------------------------------------------------------------- #
# reward + metrics (module-level callables, referenced by name in the config)
# --------------------------------------------------------------------------- #
@vf.reward(weight=1.0)
async def deck_reward(task: vf.Task, state: vf.State) -> float:
    deck = state.get("deck_html") or ""
    info = dict(task["info"])
    total, bd = await R.compose(deck, info, R.get_judge_client(), code_exec=state.get("code_exec"))
    # keep state JSON-serializable (training asserts this); force any odd types to JSON
    state["kb_breakdown"] = json.loads(json.dumps(bd, default=str))
    return float(total)


def _bd(state) -> dict:
    return state.get("kb_breakdown") or {}


@vf.metric
async def judge_overall(task: vf.Task, state: vf.State) -> float:
    return float(_bd(state).get("judge", {}).get("overall", 0.0))


@vf.metric
async def values_present(task: vf.Task, state: vf.State) -> float:
    return float(_bd(state).get("values_present", 0.0))


@vf.metric
async def gate_passed(task: vf.Task, state: vf.State) -> float:
    return 1.0 if _bd(state).get("gate") else 0.0


@vf.metric
async def deck_fill(task: vf.Task, state: vf.State) -> float:
    return min(1.0, float(_bd(state).get("deck_chars", 0)) / 4000.0)


@vf.metric
async def sections_present(task: vf.Task, state: vf.State) -> float:
    return float(_bd(state).get("sections_present", 0.0))


@vf.metric
async def code_exec_ok(task: vf.Task, state: vf.State) -> float:
    return 1.0 if _bd(state).get("code_exec_ok") else 0.0


class KbDeckTaskset(vf.Taskset):
    # config type is inferred from this annotation (Taskset[...] subscription is unavailable here)
    config: KbDeckTasksetConfig

    def load_tasks(self, split: vf.TaskSplit = "train") -> vf.Tasks:
        cfg = self.config
        fams = list(cfg.families or ["deck", "techdoc", "code"])
        if cfg.tasks_dir:
            return [r for r in _records_local(Path(cfg.tasks_dir), split)
                    if r["info"].get("family", "deck") in set(fams)]
        local = _records_local_families(fams, split)
        if local is not None:
            return local
        if TASKS_DIR.exists() and any(TASKS_DIR.glob("*.json")):   # legacy single dir
            return [r for r in _records_local(TASKS_DIR, split)
                    if r["info"].get("family", "deck") in set(fams)]
        return _records_hf(cfg.hf_dataset, split, fams)


def load_taskset(config: KbDeckTasksetConfig | None = None) -> KbDeckTaskset:
    return KbDeckTaskset(config=config)
