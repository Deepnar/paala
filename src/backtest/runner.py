"""Backtest: run Paala's rules over past winters using only forecasts that existed at 16:30 IST.

Forecasts come from Open-Meteo's Previous Runs API (`*_previous_day1`, made at least 24 h before each hour), so no
hindsight leaks in. Results are a little pessimistic compared with live use (24-30 h lead vs 20-27 h).

Splits: thresholds are tuned on `tune` only. `test` (winter 2025-26) is held out and should be run once, after the
thresholds are frozen; the runner refuses to run it without `--final`.

Usage (needs internet; run on a laptop, not in Lambda):
    python -m backtest.runner --split tune --out results/tune.json
    python -m backtest.runner --split test --final --out results/test.json
    python -m backtest.runner --split tune --truth-dir data/stations   # station CSVs from scripts/fetch_gsod.py
    python -m backtest.runner --split tune --out results/tune.json --dump-nights results/tune_nights.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from backtest import metrics
from backtest.gsod import coverage
from backtest.metrics import Night
from backtest.truth import MIN_STATION_COVERAGE, Truth, load_station_csv
from common import config, openmeteo
from common.crops import get_crop
from common.messages import frost_alert
from common.openmeteo import CellForecast, GetJson, Point
from common.risk import (
    DEFAULT_RULES,
    Assessment,
    HourlySeries,
    Level,
    ModelFeatures,
    assess,
    ground_estimate,
    model_features,
)

FROST_RISK_TMIN_C = 2.0  # observed screen minimum at or below this = "frost-risk night" (stated definition)
FROST_TMIN_C = 0.0  # reported separately
BASELINE_TMIN_C = 4.0  # baseline method: any model's Tmin at or below this
DEFAULT_CROP = "mustard"


@dataclass(frozen=True)
class Location:
    key: str
    name: str
    lat: float  # approximate town centre
    lon: float


LOCATIONS: tuple[Location, ...] = (
    Location("sri_ganganagar", "Sri Ganganagar", 29.91, 73.88),
    Location("churu", "Churu", 28.30, 74.95),
    Location("bikaner", "Bikaner", 28.02, 73.31),
    Location("hisar", "Hisar", 29.15, 75.72),
    Location("bathinda", "Bathinda", 30.21, 74.95),
    Location("amritsar", "Amritsar", 31.63, 74.87),
    Location("agra", "Agra", 27.18, 78.01),
    Location("gwalior", "Gwalior", 26.22, 78.18),
    Location("bharatpur", "Bharatpur", 27.22, 77.49),
)

# Winters inside the Previous Runs archive. Checked 17 Dec 2026: the day-1 columns start on 19 Jan 2024 at 17:00 IST
# for GFS and ICON, and ECMWF IFS 0.25° has none in Jan 2024 (present by Dec 2024). Results list nights per model.
SPLITS: dict[str, tuple[tuple[date, date], ...]] = {
    "tune": ((date(2024, 1, 19), date(2024, 2, 28)), (date(2024, 12, 1), date(2025, 2, 28))),
    "test": ((date(2025, 12, 1), date(2026, 2, 28)),),
}


@dataclass(frozen=True)
class NightResult:
    night_date: date
    observed_tmin: float
    assessment: Assessment
    any_model_tmin: float
    persistence_tmin: float | None
    models: tuple[str, ...] = ()
    features: Mapping[str, ModelFeatures] = field(default_factory=dict)


def nights_between(start: date, end: date) -> list[date]:
    return [start + timedelta(days=i) for i in range((end - start).days + 1)]


def evaluate(forecast: CellForecast, truth: Truth, nights: Sequence[date], crit_c: float) -> list[NightResult]:
    """Score every night that has both a forecast and an observation."""
    out: list[NightResult] = []
    for d in nights:
        obs = truth.for_night(d)
        if obs is None:
            continue
        feats = {m: f for m, s in forecast.series.items() if (f := model_features(m, s, d)) is not None}
        if not feats:
            continue
        out.append(
            NightResult(
                night_date=d,
                observed_tmin=obs,
                assessment=assess(feats, crit_c=crit_c),
                any_model_tmin=min(f.tmin for f in feats.values()),
                persistence_tmin=truth.for_night(d - timedelta(days=1)),
                models=tuple(sorted(feats)),
                features=feats,
            )
        )
    return out


def model_nights(results: Sequence[NightResult]) -> dict[str, int]:
    """How many scored nights each model contributed to, so gaps in the forecast archive stay visible."""
    counts = {m: 0 for m in config.MODELS}
    for r in results:
        for m in r.models:
            counts[m] = counts.get(m, 0) + 1
    return counts


def night_rows(loc: Location, forecast: CellForecast, truth: Truth, nights: Sequence[date]) -> list[dict]:
    """Per-night inputs for offline tuning: observed Tmin, last night's Tmin and each model's features.

    Nights without an observation or without any model are left out, as in `evaluate`.
    """
    rows: list[dict] = []
    for d in nights:
        obs = truth.for_night(d)
        if obs is None:
            continue
        feats = {m: f for m, s in forecast.series.items() if (f := model_features(m, s, d)) is not None}
        if not feats:
            continue
        rows.append(
            {
                "location": loc.key,
                "night": d.isoformat(),
                "truth_source": truth.source,
                "observed_tmin": obs,
                "persistence_tmin": truth.for_night(d - timedelta(days=1)),
                "models": {
                    m: {
                        "tmin": round(f.tmin, 2),
                        "tmin_time": f.tmin_time.isoformat(timespec="minutes"),
                        "cloud": round(f.cloud, 1),
                        "wind": round(f.wind, 2),
                        "dewgap": None if f.dewgap != f.dewgap else round(f.dewgap, 2),
                        "rain_24h": None if f.rain_24h is None else round(f.rain_24h, 2),
                    }
                    for m, f in sorted(feats.items())
                },
            }
        )
    return rows


def warned(a: Assessment) -> bool:
    """Paala's yes/no for verification: MEDIUM or HIGH, and not "not sure"."""
    return a.level >= Level.MEDIUM and not a.not_sure


def method_nights(results: Sequence[NightResult], event_tmin: float) -> dict[str, list[Night]]:
    """Yes/no warnings per method against the observed event. "Not sure" counts as no warning."""

    def obs(r: NightResult) -> bool:
        return r.observed_tmin <= event_tmin

    paala = [Night(r.night_date, warned(r.assessment), obs(r)) for r in results]
    baseline = [Night(r.night_date, r.any_model_tmin <= BASELINE_TMIN_C, obs(r)) for r in results]
    persistence = [
        Night(r.night_date, r.persistence_tmin <= FROST_RISK_TMIN_C, obs(r))
        for r in results
        if r.persistence_tmin is not None
    ]
    return {"paala": paala, "baseline_tmin4": baseline, "persistence": persistence}


REPLAY_ROLES = {
    "warned_and_frost": "A night Paala warned about, and frost came",
    "coldest": "The coldest night of the period",
}


def replay_card(loc: Location, r: NightResult, truth: Truth, crop_key: str = "mustard", role: str = "coldest") -> dict:
    """One past night as the dashboard and video show it, always labelled a historical replay.

    It carries each model's numbers (the same breakdown /why gives) and, when Paala would have warned, the exact
    Hindi and English alert it would have sent, built by the live message code.
    """
    a = r.assessment
    did_warn = warned(a)
    observed = r.observed_tmin <= FROST_RISK_TMIN_C
    per_model = [
        {
            "model": m,
            "tmin_c": round(DEFAULT_RULES.tmin(f), 1),
            "cloud_pct": round(f.cloud),
            "wind_ms": round(f.wind, 1),
            "ground_c": round(ground_estimate(f), 1),
            "frost": ground_estimate(f) <= a.crit_c,
        }
        for m, f in sorted(r.features.items())
    ]
    alert = None
    if did_warn and a.tmin_median is not None and a.coldest_time is not None:
        crop = get_crop(crop_key)
        alert = {lang: frost_alert(a, crop, lang).text for lang in ("hi", "en")}
    return {
        "label": "historical replay",
        "role": role,
        "title": REPLAY_ROLES[role],
        "location": loc.name,
        "night": r.night_date.isoformat(),
        "forecast_vintage": "forecast made at least 24 h before each hour (Open-Meteo Previous Runs, day 1)",
        "level": a.level.name,
        "not_sure": a.not_sure,
        "models_agreeing": a.agreeing,
        "models": a.n_models,
        "forecast_tmin_median_c": round(a.tmin_median, 1) if a.tmin_median is not None else None,
        "ground_estimate_median_c": round(a.severity, 1) if a.severity is not None else None,
        "clear_calm": a.clear_calm,
        "coldest_hour": a.coldest_time.isoformat() if a.coldest_time else None,
        "observed_tmin_c": round(r.observed_tmin, 1),
        "truth_source": truth.source,
        "outcome": "hit" if did_warn and observed else "miss" if observed else "false_alarm" if did_warn else "quiet",
        "per_model": per_model,
        "alert_text": alert,
    }


def pick_replays(scored: Sequence[tuple[Location, NightResult, Truth]], crop_key: str) -> list[dict]:
    """Two honest examples: the coldest hit (if Paala caught any) and the coldest night overall, hit or not."""
    if not scored:
        return []
    out = []
    hits = [x for x in scored if warned(x[1].assessment) and x[1].observed_tmin <= FROST_RISK_TMIN_C]
    best = min(hits, key=lambda x: x[1].observed_tmin) if hits else None
    if best:
        out.append(replay_card(best[0], best[1], best[2], crop_key, "warned_and_frost"))
    coldest = min(scored, key=lambda x: x[1].observed_tmin)
    if best is None or coldest[1] is not best[1]:
        out.append(replay_card(coldest[0], coldest[1], coldest[2], crop_key, "coldest"))
    return out


def run(
    split: str,
    locations: Sequence[Location],
    truths: dict[str, Truth],
    forecasts: dict[str, CellForecast],
    crop_key: str = DEFAULT_CROP,
    n_boot: int = 2000,
) -> dict:
    crit = get_crop(crop_key).crit_c
    nights = [d for start, end in SPLITS[split] for d in nights_between(start, end)]
    per_loc: dict[str, dict] = {}
    pooled: dict[str, dict[str, list[Night]]] = {"frost_risk": {}, "frost": {}}
    scored: list[tuple[Location, NightResult, Truth]] = []

    for loc in locations:
        if loc.key not in forecasts or loc.key not in truths:
            continue
        results = evaluate(forecasts[loc.key], truths[loc.key], nights, crit)
        if not results:
            continue
        entry: dict = {
            "name": loc.name,
            "truth_source": truths[loc.key].source,
            "nights_scored": len(results),
            "model_nights": model_nights(results),
        }
        for label, threshold in (("frost_risk", FROST_RISK_TMIN_C), ("frost", FROST_TMIN_C)):
            by_method = method_nights(results, threshold)
            entry[label] = {m: metrics.summarise(ns, n_boot=n_boot) for m, ns in by_method.items()}
            for m, ns in by_method.items():
                pooled[label].setdefault(m, []).extend(ns)
        entry["calendar"] = metrics.calendar_strip(method_nights(results, FROST_RISK_TMIN_C)["paala"])
        per_loc[loc.key] = entry
        scored.extend((loc, r, truths[loc.key]) for r in results)

    replays = pick_replays(scored, crop_key)
    pooled_summary = {
        label: {m: metrics.summarise(ns, n_boot=n_boot) for m, ns in by_m.items()} for label, by_m in pooled.items()
    }
    sources = {t.source.split(":")[0] for k, t in truths.items() if k in per_loc}
    return {
        "meta": {
            "split": split,
            "seasons": [[s.isoformat(), e.isoformat()] for s, e in SPLITS[split]],
            "crop": crop_key,
            "crit_c": crit,
            "event_definitions": {
                "frost_risk": f"observed screen Tmin <= {FROST_RISK_TMIN_C} °C",
                "frost": f"observed screen Tmin <= {FROST_TMIN_C} °C",
            },
            "methods": {
                "paala": "Paala rule: MEDIUM or HIGH and not 'not sure'",
                "baseline_tmin4": f"any model Tmin <= {BASELINE_TMIN_C} °C",
                "persistence": f"last night's observed Tmin <= {FROST_RISK_TMIN_C} °C",
            },
            "forecast_vintage": "Open-Meteo Previous Runs *_previous_day1 (>= 24 h before each hour)",
            "truth_kinds": sorted(sources),
            "reanalysis_note": "Where truth is ERA5 reanalysis, scores show agreement with reanalysis, not skill.",
            "models": list(config.MODELS),
            "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "attribution": openmeteo.ATTRIBUTION,
        },
        "pooled": pooled_summary,
        "locations": per_loc,
        "replay": replays[0] if replays else None,
        "replays": replays,
    }


# --- I/O (network and files), kept out of the scoring code ----------------------------------------------------


def cached(get_json: GetJson, cache_dir: Path) -> GetJson:
    cache_dir.mkdir(parents=True, exist_ok=True)

    def get(url: str) -> object:
        path = cache_dir / (hashlib.sha256(url.encode()).hexdigest()[:24] + ".json")
        if path.exists():
            return json.loads(path.read_text())
        doc = get_json(url)
        path.write_text(json.dumps(doc))
        return doc

    return get


def merge_forecasts(parts: Sequence[CellForecast]) -> CellForecast:
    """Join one location's per-season fetches into one long series per model."""
    first = parts[0]
    series: dict[str, HourlySeries] = {}
    for m in {m for p in parts for m in p.series}:
        chunks = [p.series[m] for p in parts if m in p.series]
        precip = None if any(c.precipitation is None for c in chunks) else [x for c in chunks for x in c.precipitation]
        series[m] = HourlySeries(
            times=[x for c in chunks for x in c.times],
            temperature=[x for c in chunks for x in c.temperature],
            dew_point=[x for c in chunks for x in c.dew_point],
            cloud_cover=[x for c in chunks for x in c.cloud_cover],
            wind_speed=[x for c in chunks for x in c.wind_speed],
            precipitation=precip,
        )
    return CellForecast(first.lat, first.lon, first.elevation, None, first.source, series)


def fetch_inputs(
    split: str, locations: Sequence[Location], get_json: GetJson, truth_dir: Path | None
) -> tuple[dict[str, CellForecast], dict[str, Truth]]:
    forecasts: dict[str, CellForecast] = {}
    truths: dict[str, Truth] = {}
    for loc in locations:
        p = Point(loc.lat, loc.lon)
        parts = [
            openmeteo.fetch_previous_day1([p], s, e + timedelta(days=1), get_json=get_json)[0] for s, e in SPLITS[split]
        ]
        forecasts[loc.key] = merge_forecasts(parts)
        station = truth_dir / f"{loc.key}.csv" if truth_dir else None
        nights = [d for s, e in SPLITS[split] for d in nights_between(s, e)]
        if station and station.exists():
            t = load_station_csv(station)
            cov = coverage(t.tmin, nights)
            if cov >= MIN_STATION_COVERAGE:
                truths[loc.key] = t
                continue
            print(f"{loc.name}: {station.name} covers {cov:.0%} of the {split} nights; using ERA5", file=sys.stderr)
        tmin: dict[date, float] = {}
        for s, e in SPLITS[split]:
            tmin |= openmeteo.fetch_era5_tmin(p, s, e + timedelta(days=1), get_json=get_json)
        truths[loc.key] = Truth("reanalysis:ERA5", tmin)
    return forecasts, truths


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--split", choices=sorted(SPLITS), required=True)
    ap.add_argument("--final", action="store_true", help="required for the held-out test split")
    ap.add_argument("--locations", nargs="*", help="location keys (default: all)")
    ap.add_argument("--truth-dir", type=Path, help="folder of station CSVs named <key>.csv")
    ap.add_argument("--cache", type=Path, default=Path("data/cache"))
    ap.add_argument("--crop", default=DEFAULT_CROP)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--dump-nights", type=Path, help="also write per-night model features here, for tuning")
    args = ap.parse_args(argv)

    if args.split == "test" and not args.final:
        print("Refusing to score the held-out season without --final. Freeze thresholds first.", file=sys.stderr)
        return 2
    locs = [loc for loc in LOCATIONS if not args.locations or loc.key in args.locations]
    get = cached(openmeteo.http_get_json, args.cache)
    forecasts, truths = fetch_inputs(args.split, locs, get, args.truth_dir)
    result = run(args.split, locs, truths, forecasts, crop_key=args.crop)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=1, ensure_ascii=False))
    print(f"wrote {args.out}: {len(result['locations'])} locations")
    for loc in locs:
        if loc.key not in result["locations"]:
            print(f"{loc.name}: no night with both a forecast and an observation; left out", file=sys.stderr)
    if args.dump_nights:
        nights = [d for start, end in SPLITS[args.split] for d in nights_between(start, end)]
        rows = [
            row
            for loc in locs
            if loc.key in forecasts and loc.key in truths
            for row in night_rows(loc, forecasts[loc.key], truths[loc.key], nights)
        ]
        args.dump_nights.parent.mkdir(parents=True, exist_ok=True)
        args.dump_nights.write_text(json.dumps({"split": args.split, "nights": rows}, ensure_ascii=False))
        print(f"wrote {args.dump_nights}: {len(rows)} nights")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
