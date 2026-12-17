"""Verification scores for yes/no frost forecasts, with honest uncertainty.

POD (hit rate), FAR (false alarm ratio) and CSI (critical success index), each with a 95 % block-bootstrap interval
that resamples whole weeks, because cold nights come in spells and are not independent. Always report the number of
observed events next to a rate.
"""

from __future__ import annotations

import random
from collections import defaultdict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import asdict, dataclass
from datetime import date


@dataclass(frozen=True)
class Night:
    night_date: date
    forecast: bool  # did the method warn?
    observed: bool  # was it a frost-risk night?

    @property
    def outcome(self) -> str:
        if self.forecast and self.observed:
            return "hit"
        if self.observed:
            return "miss"
        if self.forecast:
            return "false_alarm"
        return "correct_negative"


@dataclass(frozen=True)
class Table:
    hits: int = 0
    misses: int = 0
    false_alarms: int = 0
    correct_negatives: int = 0

    @property
    def events(self) -> int:
        return self.hits + self.misses

    @property
    def warnings(self) -> int:
        return self.hits + self.false_alarms

    @property
    def n(self) -> int:
        return self.hits + self.misses + self.false_alarms + self.correct_negatives


def table(nights: Iterable[Night]) -> Table:
    c = {"hit": 0, "miss": 0, "false_alarm": 0, "correct_negative": 0}
    for night in nights:
        c[night.outcome] += 1
    return Table(c["hit"], c["miss"], c["false_alarm"], c["correct_negative"])


def _ratio(num: int, den: int) -> float | None:
    return num / den if den else None


def pod(t: Table) -> float | None:
    return _ratio(t.hits, t.hits + t.misses)


def far(t: Table) -> float | None:
    return _ratio(t.false_alarms, t.hits + t.false_alarms)


def csi(t: Table) -> float | None:
    return _ratio(t.hits, t.hits + t.misses + t.false_alarms)


SCORES: dict[str, Callable[[Table], float | None]] = {"pod": pod, "far": far, "csi": csi}


def week_blocks(nights: Sequence[Night]) -> list[list[Night]]:
    """Group nights into ISO weeks (blocks for the bootstrap)."""
    blocks: dict[tuple[int, int], list[Night]] = defaultdict(list)
    for night in nights:
        y, w, _ = night.night_date.isocalendar()
        blocks[(y, w)].append(night)
    return [blocks[k] for k in sorted(blocks)]


def block_bootstrap_ci(
    nights: Sequence[Night],
    score: Callable[[Table], float | None],
    n_boot: int = 2000,
    alpha: float = 0.05,
    seed: int = 7,
) -> tuple[float, float] | None:
    """Percentile interval from resampling weeks with replacement. None if the score is undefined too often."""
    blocks = week_blocks(nights)
    if not blocks:
        return None
    rng = random.Random(seed)
    vals: list[float] = []
    for _ in range(n_boot):
        sample = [night for _ in blocks for night in rng.choice(blocks)]
        v = score(table(sample))
        if v is not None:
            vals.append(v)
    if len(vals) < n_boot // 2:
        return None
    vals.sort()
    lo = vals[int(alpha / 2 * (len(vals) - 1))]
    hi = vals[int((1 - alpha / 2) * (len(vals) - 1))]
    return lo, hi


def summarise(nights: Sequence[Night], n_boot: int = 2000, seed: int = 7) -> dict:
    """Counts, scores and intervals for one method at one place (or pooled), JSON-ready."""
    t = table(nights)
    out: dict = {"counts": asdict(t), "events": t.events, "warnings": t.warnings, "nights": t.n}
    for name, fn in SCORES.items():
        ci = block_bootstrap_ci(nights, fn, n_boot=n_boot, seed=seed)
        out[name] = {"value": fn(t), "ci95": list(ci) if ci else None}
    return out


def calendar_strip(nights: Sequence[Night]) -> list[dict]:
    """One entry per night for the dashboard's hit/miss/false/none strip."""
    return [
        {"date": n.night_date.isoformat(), "outcome": n.outcome} for n in sorted(nights, key=lambda n: n.night_date)
    ]
