"""Prime Inference client wrapper shared by all generation/judging/validation scripts.

- OpenAI-compatible endpoint (https://api.pinference.ai/api/v1).
- Loads PRIME_API_KEY from the repo-root .env (or the environment).
- Tracks $ spend in a persistent on-disk ledger and HARD-ABORTS at a configurable
  ceiling so an overnight run can never blow the $100 budget.
- Knows the three model roles we picked at CP0 (solver / generator / judge).
- Handles thinking models (Qwen3.5) by returning `.content` (the answer) and,
  optionally, `.reasoning_content`.
- Handles multimodal messages (text + image_url) transparently — callers just pass
  OpenAI-style content lists.

This module is intentionally dependency-light (openai SDK only) and synchronous;
an async batch helper lives in `batch.py` (added at CP1/CP2 when we need throughput).
"""
from __future__ import annotations

import json
import os
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from openai import OpenAI

# --------------------------------------------------------------------------- #
# Config
# --------------------------------------------------------------------------- #
BASE_URL = "https://api.pinference.ai/api/v1"
REPO_ROOT = Path(__file__).resolve().parent.parent
LEDGER_PATH = Path(os.environ.get("KB_COST_LEDGER", REPO_ROOT / "kb_world" / ".cost_ledger.json"))

# Roles -> concrete model IDs (locked at CP0 against the live /models list).
MODELS = {
    "solver": "Qwen/Qwen3.5-9B",                      # multimodal thinking; RL target. $0.18/$0.54 per Mtok
    "generator": "Qwen/Qwen3-235B-A22B-Instruct-2507",  # narrative docs + tasks. $0.10/$0.20 per Mtok
    "judge": "Qwen/Qwen3-235B-A22B-Instruct-2507",   # answer-key-anchored rubric judge. $0.10/$0.20 per Mtok
}

# Fallback price table (USD per Mtok) in case a usage row lacks `cost`.
PRICING = {
    "Qwen/Qwen3.5-9B": (0.18, 0.54),
    "Qwen/Qwen3-235B-A22B-Instruct-2507": (0.10, 0.20),
}


def _load_env() -> None:
    """Load KEY=VALUE pairs from repo-root .env into os.environ if not already set."""
    if os.environ.get("PRIME_API_KEY"):
        return
    env_path = REPO_ROOT / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


# --------------------------------------------------------------------------- #
# Cost ledger (persistent, thread-safe, hard ceiling)
# --------------------------------------------------------------------------- #
class BudgetExceeded(RuntimeError):
    pass


@dataclass
class Ledger:
    max_usd: float = 100.0
    spent_usd: float = 0.0
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    by_model: dict[str, dict[str, float]] = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    @classmethod
    def load(cls, max_usd: float) -> "Ledger":
        led = cls(max_usd=max_usd)
        if LEDGER_PATH.exists():
            try:
                d = json.loads(LEDGER_PATH.read_text())
                led.spent_usd = d.get("spent_usd", 0.0)
                led.calls = d.get("calls", 0)
                led.input_tokens = d.get("input_tokens", 0)
                led.output_tokens = d.get("output_tokens", 0)
                led.by_model = d.get("by_model", {})
            except Exception:
                pass
        return led

    def _save(self) -> None:
        LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
        LEDGER_PATH.write_text(json.dumps({
            "spent_usd": round(self.spent_usd, 6),
            "calls": self.calls,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "by_model": self.by_model,
        }, indent=2))

    def precheck(self) -> None:
        if self.spent_usd >= self.max_usd:
            raise BudgetExceeded(f"spent ${self.spent_usd:.4f} >= cap ${self.max_usd:.2f}")

    def record(self, model: str, usage: Any) -> float:
        in_tok = getattr(usage, "input_tokens", None) or getattr(usage, "prompt_tokens", 0) or 0
        out_tok = getattr(usage, "output_tokens", None) or getattr(usage, "completion_tokens", 0) or 0
        cost = getattr(usage, "cost", None)
        if cost is None:
            pin, pout = PRICING.get(model, (0.0, 0.0))
            cost = in_tok / 1e6 * pin + out_tok / 1e6 * pout
        with self._lock:
            self.spent_usd += cost
            self.calls += 1
            self.input_tokens += in_tok
            self.output_tokens += out_tok
            m = self.by_model.setdefault(model, {"usd": 0.0, "calls": 0, "in": 0, "out": 0})
            m["usd"] += cost; m["calls"] += 1; m["in"] += in_tok; m["out"] += out_tok
            self._save()
        return cost

    def summary(self) -> str:
        lines = [f"spent ${self.spent_usd:.4f} / ${self.max_usd:.2f}  ({self.calls} calls, "
                 f"{self.input_tokens:,} in / {self.output_tokens:,} out tok)"]
        for mid, m in self.by_model.items():
            lines.append(f"  {mid:42s} ${m['usd']:.4f}  ({m['calls']} calls)")
        return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Client
# --------------------------------------------------------------------------- #
@dataclass
class Reply:
    content: str
    reasoning: str | None
    usage: Any
    cost: float
    raw: Any


class PrimeClient:
    def __init__(self, max_usd: float = 100.0):
        _load_env()
        key = os.environ.get("PRIME_API_KEY")
        if not key:
            raise RuntimeError("PRIME_API_KEY not set (checked env and repo-root .env)")
        self.client = OpenAI(api_key=key, base_url=BASE_URL)
        self.ledger = Ledger.load(max_usd=max_usd)

    def chat(
        self,
        messages: list[dict],
        role: str = "generator",
        model: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.4,
        retries: int = 4,
        **kwargs: Any,
    ) -> Reply:
        model = model or MODELS[role]
        self.ledger.precheck()
        last_exc: Exception | None = None
        for attempt in range(retries):
            try:
                r = self.client.chat.completions.create(
                    model=model, messages=messages, max_tokens=max_tokens,
                    temperature=temperature, **kwargs,
                )
                msg = r.choices[0].message
                cost = self.ledger.record(model, r.usage) if r.usage else 0.0
                return Reply(
                    content=(msg.content or ""),
                    reasoning=getattr(msg, "reasoning_content", None),
                    usage=r.usage, cost=cost, raw=r,
                )
            except Exception as e:  # noqa: BLE001
                last_exc = e
                if attempt == retries - 1:
                    break
                time.sleep(3 * (attempt + 1))
        raise RuntimeError(f"chat failed after {retries} attempts: {last_exc}")


def list_models() -> list[dict]:
    _load_env()
    c = OpenAI(api_key=os.environ["PRIME_API_KEY"], base_url=BASE_URL)
    return [m.model_dump() for m in c.models.list().data]
