"""Fit Paala's tunable numbers on the tune split, from a per-night dump (`runner --dump-nights`).

Two steps, both on tune nights only:
1. Each model's warm bias: the median of (model Tmin minus observed Tmin) over nights checked against a station.
2. A small grid over the clear-night offset, the clear-sky cloud and wind limits, the HIGH margin and the
   "models disagree" spread, scored by CSI on frost-risk nights (observed Tmin <= 2 °C). Ties go to the setting
   closest to the planning defaults, so the grid does not chase single nights.

A leave-one-winter-out check fits on one tune winter and scores the other, to show how much of the gain survives on
nights the fit never saw. The held-out test winter is not touched here.

Usage:
    python -m backtest.tune results/tune_nights.json --out results/tune_fit.json
"""

from __future__ import annotations

import argparse
import itertools
import json
import statistics
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime
from pathlib import Path

from backtest import metrics
from backtest.metrics import Night
from backtest.runner import BASELINE_TMIN_C, FROST_RISK_TMIN_C, SPLITS, warned
from common.crops import get_crop
from common.risk import DEFAULT_RULES, ModelFeatures, Rules, assess

GRID = {
    "offset_clear_c": (2.0, 3.0, 4.0, 5.0),
    "clear_cloud_pct": (20.0, 30.0, 40.0),
    "clear_wind_ms": (1.5, 2.0, 3.0),
    "high_margin_c": (0.5, 1.0),
    "not_sure_spread_c": (4.0, 6.0),
}


@dataclass(frozen=True)
class TuneNight:
    location: str
    night_date: date
    station: bool  # truth from a weather station, not reanalysis
    observed_tmin: float
    models: Mapping[str, ModelFeatures]


def load_nights(doc: Mapping) -> list[TuneNight]:
    out: list[TuneNight] = []
    for row in doc["nights"]:
        feats = {
            m: ModelFeatures(
                model=m,
                tmin=f["tmin"],
                tmin_time=datetime.fromisoformat(f["tmin_time"]),
                cloud=f["cloud"],
                wind=f["wind"],
                dewgap=f["dewgap"] if f["dewgap"] is not None else float("nan"),
                rain_24h=f["rain_24h"],
            )
            for m, f in row["models"].items()
        }
        out.append(
            TuneNight(
                location=row["location"],
                night_date=date.fromisoformat(row["night"]),
                station=row["truth_source"].startswith("station"),
                observed_tmin=row["observed_tmin"],
                models=feats,
            )
        )
    return out


def fit_bias(nights: Iterable[TuneNight], station: bool = True) -> dict[str, float]:
    """Median warm bias per model (forecast minus observed Tmin), station nights only, rounded to 0.1 °C.

    `station=False` gives the same number against reanalysis nights instead. It is never used for fitting; the report
    shows it so the gap between the two kinds of truth is visible.
    """
    errs: dict[str, list[float]] = {}
    for n in nights:
        if n.station != station:
            continue
        for m, f in n.models.items():
            errs.setdefault(m, []).append(f.tmin - n.observed_tmin)
    return {m: round(statistics.median(e), 1) for m, e in sorted(errs.items()) if e}


def score_nights(nights: Sequence[TuneNight], rules: Rules, crit_c: float) -> list[Night]:
    return [
        Night(n.night_date, warned(assess(n.models, crit_c=crit_c, rules=rules)), n.observed_tmin <= FROST_RISK_TMIN_C)
        for n in nights
    ]


def baseline_nights(nights: Sequence[TuneNight]) -> list[Night]:
    """The plain comparison method: warn when any model's raw Tmin is at or below 4 °C."""
    out = []
    for n in nights:
        coldest = min(f.tmin for f in n.models.values())
        out.append(Night(n.night_date, coldest <= BASELINE_TMIN_C, n.observed_tmin <= FROST_RISK_TMIN_C))
    return out


def scores(nights: Sequence[Night]) -> dict:
    t = metrics.table(nights)
    return {
        "events": t.events,
        "warnings": t.warnings,
        "hits": t.hits,
        "pod": metrics.pod(t),
        "far": metrics.far(t),
        "csi": metrics.csi(t),
    }


def _distance(rules: Rules) -> float:
    """How far a setting is from the planning defaults, in grid steps, for breaking ties."""
    d = 0.0
    for key, values in GRID.items():
        d += abs(values.index(getattr(rules, key)) - _nearest_index(values, getattr(DEFAULT_RULES, key)))
    return d


def _nearest_index(values: Sequence[float], x: float) -> int:
    return min(range(len(values)), key=lambda i: abs(values[i] - x))


def fit(nights: Sequence[TuneNight], crit_c: float) -> tuple[Rules, dict]:
    """Bias first, then the grid. Scores use station nights only, so reanalysis towns can't steer the fit."""
    station = [n for n in nights if n.station]
    base = replace(DEFAULT_RULES, model_bias_c=fit_bias(station))
    best: tuple[float, float, Rules] | None = None
    keys = list(GRID)
    for combo in itertools.product(*(GRID[k] for k in keys)):
        rules = replace(base, **dict(zip(keys, combo, strict=True)))
        csi = scores(score_nights(station, rules, crit_c))["csi"] or 0.0
        key = (csi, -_distance(rules))
        if best is None or key > (best[0], best[1]):
            best = (key[0], key[1], rules)
    assert best is not None
    return best[2], scores(score_nights(station, best[2], crit_c))


def season_of(d: date) -> int:
    for i, (start, end) in enumerate(SPLITS["tune"]):
        if start <= d <= end:
            return i
    return -1


def events_by_winter(nights: Sequence[TuneNight]) -> dict[str, int]:
    """Frost-risk nights in each tune winter. A winter with none cannot score a held-out fit."""
    out = {}
    for i, (start, end) in enumerate(SPLITS["tune"]):
        out[f"{start.isoformat()}..{end.isoformat()}"] = sum(
            1 for n in nights if season_of(n.night_date) == i and n.observed_tmin <= FROST_RISK_TMIN_C
        )
    return out


def leave_one_winter_out(nights: Sequence[TuneNight], crit_c: float) -> list[dict]:
    out = []
    for held in range(len(SPLITS["tune"])):
        train = [n for n in nights if season_of(n.night_date) != held]
        test = [n for n in nights if season_of(n.night_date) == held and n.station]
        if not train or not test:
            continue
        rules, _ = fit(train, crit_c)
        start, end = SPLITS["tune"][held]
        out.append(
            {
                "held_out": [start.isoformat(), end.isoformat()],
                "default_rules": scores(score_nights(test, DEFAULT_RULES, crit_c)),
                "fitted_rules": scores(score_nights(test, rules, crit_c)),
                "baseline_tmin4": scores(baseline_nights(test)),
            }
        )
    return out


def report(nights: Sequence[TuneNight], crop_key: str = "mustard") -> dict:
    crit = get_crop(crop_key).crit_c
    station = [n for n in nights if n.station]
    rules, fitted = fit(nights, crit)
    return {
        "crop": crop_key,
        "crit_c": crit,
        "station_nights": len(station),
        "station_towns": sorted({n.location for n in station}),
        "rules": {k: v for k, v in asdict(rules).items()},
        "default_scores": scores(score_nights(station, DEFAULT_RULES, crit)),
        "fitted_scores": fitted,
        "baseline_tmin4_scores": scores(baseline_nights(station)),
        "frost_risk_events_by_winter": events_by_winter(station),
        "model_bias_c": {"vs_station": fit_bias(nights), "vs_reanalysis": fit_bias(nights, station=False)},
        "leave_one_winter_out": leave_one_winter_out(nights, crit),
    }


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("nights", type=Path, help="file written by runner --dump-nights on the tune split")
    ap.add_argument("--crop", default="mustard")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args(argv)
    doc = json.loads(args.nights.read_text())
    if doc.get("split") != "tune":
        print("Refusing: tuning reads the tune split only.")
        return 2
    rep = report(load_nights(doc), args.crop)
    text = json.dumps(rep, indent=1)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
