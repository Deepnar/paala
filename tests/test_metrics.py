from datetime import date, timedelta

import pytest

from backtest.metrics import (
    Night,
    Table,
    block_bootstrap_ci,
    calendar_strip,
    csi,
    far,
    pod,
    summarise,
    table,
    week_blocks,
)

D0 = date(2025, 12, 1)


def nights(pattern):
    """pattern of (forecast, observed) pairs, one per consecutive night."""
    return [Night(D0 + timedelta(days=i), f, o) for i, (f, o) in enumerate(pattern)]


def test_table_and_scores():
    ns = nights([(1, 1), (1, 1), (0, 1), (1, 0), (0, 0), (0, 0)])
    t = table(ns)
    assert t == Table(hits=2, misses=1, false_alarms=1, correct_negatives=2)
    assert pod(t) == pytest.approx(2 / 3)
    assert far(t) == pytest.approx(1 / 3)
    assert csi(t) == pytest.approx(2 / 4)
    assert t.events == 3 and t.warnings == 3 and t.n == 6


def test_scores_undefined_without_events_or_warnings():
    t = table(nights([(0, 0)] * 5))
    assert pod(t) is None and far(t) is None and csi(t) is None


def test_week_blocks_group_by_iso_week():
    ns = nights([(0, 0)] * 14)  # 1 Dec 2025 is a Monday
    blocks = week_blocks(ns)
    assert [len(b) for b in blocks] == [7, 7]


def test_bootstrap_ci_contains_point_estimate_and_is_reproducible():
    pattern = [(1, 1), (0, 1), (1, 0), (0, 0), (1, 1), (0, 0), (0, 0)] * 8
    ns = nights(pattern)
    ci = block_bootstrap_ci(ns, pod, n_boot=500, seed=1)
    assert ci is not None
    lo, hi = ci
    assert lo <= pod(table(ns)) <= hi
    assert ci == block_bootstrap_ci(ns, pod, n_boot=500, seed=1)


def test_bootstrap_none_when_no_events():
    assert block_bootstrap_ci(nights([(0, 0)] * 21), pod, n_boot=200) is None


def test_summarise_is_json_ready():
    s = summarise(nights([(1, 1), (0, 0), (1, 0)] * 7), n_boot=200)
    assert s["events"] == 7
    assert set(s) >= {"counts", "pod", "far", "csi"}
    assert s["pod"]["value"] == 1.0


def test_calendar_strip_sorted():
    ns = list(reversed(nights([(1, 1), (0, 1)])))
    assert calendar_strip(ns) == [
        {"date": "2025-12-01", "outcome": "hit"},
        {"date": "2025-12-02", "outcome": "miss"},
    ]
