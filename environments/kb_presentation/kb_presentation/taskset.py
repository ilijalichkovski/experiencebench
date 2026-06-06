"""KbDeck taskset (verifiers 0.1.14 function API): loads HTML-deck tasks + scores them.

reward = gate ? (W_DET*deterministic + W_JUDGE*anchored_judge) : GATE_FAIL_CREDIT*deterministic
(small partial credit when a hard gate fails, to keep an RL gradient).
"""
from __future__ import annotations

import json
from pathlib import Path

import verifiers as vf

from . import reward as R

TASKS_DIR = Path(__file__).resolve().parent / "data" / "tasks"
W_DET, W_JUDGE, GATE_FAIL_CREDIT = 0.4, 0.6, 0.15


class KbDeckTasksetConfig(vf.TasksetConfig):
    tasks_dir: str | None = None


def _load_rows(tasks_dir: Path, split: str) -> list[dict]:
    rows = []
    for p in sorted(tasks_dir.glob("*.json")):
        spec = json.loads(p.read_text())
        if spec.get("split", "train") != split:
            continue
        info = dict(spec["info"])
        info.setdefault("instruction", spec["instruction"])
        rows.append({
            "task_id": spec["task_name"],
            "prompt": [{"role": "user", "content": spec["instruction"]}],
            "info": info,
            "answer": "",
        })
    return rows


@vf.reward(weight=1.0)
async def deck_reward(task, state) -> float:
    deck = state.get("deck_html") or ""
    info = dict(task["info"])
    det = R.deterministic(deck, info)
    if det["gate"]:
        j = await R.judge(deck, info, info.get("instruction", ""), R.get_judge_client())
        total = W_DET * det["det_score"] + W_JUDGE * float(j.get("overall", 0.0))
    else:
        j = {"overall": 0.0, "skipped": "gate_failed"}
        total = GATE_FAIL_CREDIT * det["det_score"]
    state["kb_breakdown"] = {**det, "judge": j, "total": round(total, 4)}
    return float(max(0.0, min(1.0, total)))


def _bd(state) -> dict:
    return state.get("kb_breakdown") or {}


@vf.metric
async def judge_overall(task, state) -> float:
    return float(_bd(state).get("judge", {}).get("overall", 0.0))


@vf.metric
async def det_score(task, state) -> float:
    return float(_bd(state).get("det_score", 0.0))


@vf.metric
async def values_present(task, state) -> float:
    return float(_bd(state).get("values_present", 0.0))


@vf.metric
async def gate_passed(task, state) -> float:
    return 1.0 if _bd(state).get("gate") else 0.0


@vf.metric
async def stale_hit(task, state) -> float:
    return 1.0 if _bd(state).get("stale_hits") else 0.0


@vf.metric
async def deck_fill(task, state) -> float:
    # normalized [0,1] (raw char count is kept in state['kb_breakdown']['deck_chars']);
    # verifiers zeroes metric values outside [0,1], so report a ratio.
    return min(1.0, float(_bd(state).get("deck_chars", 0)) / 4000.0)


METRICS = [judge_overall, det_score, values_present, gate_passed, stale_hit, deck_fill]


def load_taskset(config: vf.TasksetConfig | None = None) -> vf.Taskset:
    cfg = config if isinstance(config, KbDeckTasksetConfig) else KbDeckTasksetConfig(config) \
        if config is not None else KbDeckTasksetConfig()
    tdir = Path(cfg.tasks_dir) if cfg.tasks_dir else TASKS_DIR

    def source():
        return _load_rows(tdir, "train")

    def eval_source():
        return _load_rows(tdir, "eval")

    return vf.Taskset(source=source, eval_source=eval_source,
                      rewards=[deck_reward], metrics=METRICS, config=cfg)
