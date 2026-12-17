# How the backtest works, and what it found

Paala's claim is simple: on past winters, how often would tonight's warning have been right? This page explains how
that number is made and gives the results as they came out, including the parts that do not flatter Paala.

## The question each night answers

For a town and a night D, Paala reads the forecasts that existed at 16:30 IST on D and decides whether to warn. The
answer is checked against the lowest temperature measured on the morning of D+1.

- **Forecasts:** Open-Meteo Previous Runs, `*_previous_day1` fields, for ECMWF IFS, GFS and ICON. Each hour's value
  is the one forecast at least 24 hours earlier, so the backtest never sees a forecast that did not exist yet.
- **Frost-risk night (the event):** measured screen minimum at or below 2 °C. Frost on a crop starts a few degrees
  above the screen reading on clear, calm nights, so 2 °C at the screen is the usual stand-in.
- **Paala warns** when its level is MEDIUM or HIGH and it is not "not sure".
- **Baseline:** warn when any model's raw forecast minimum is at or below 4 °C. No bias correction, no cloud or wind.
- **Persistence:** warn when last night's measured minimum was at or below 2 °C.

Scores are hits, misses and false alarms, with POD (share of frost-risk nights caught), FAR (share of warnings that
were wrong) and CSI (hits divided by hits plus misses plus false alarms). Each comes with a bootstrap 95 % interval,
because the number of frost-risk nights is small.

## Splits

| Split | Nights | Used for |
|---|---|---|
| tune | 19 Jan to 28 Feb 2024, and 1 Dec 2024 to 28 Feb 2025 | fitting each model's warm bias and the clear-night thresholds |
| test | 1 Dec 2025 to 28 Feb 2026 | scored once, with the rules frozen; the runner refuses it without `--final` |

## Truth: stations where possible, reanalysis where not

Station minima come from NOAA GSOD, the nearest station with good coverage for each of the 9 towns. Bathinda and
Bharatpur have no usable station, so their nights are scored against ERA5 reanalysis.

Every GSOD file for these towns ends on 24 Aug 2025, so **the whole test season is scored against ERA5**. That
matters, as the next sections show.

## Tune results (station truth, 848 nights, 7 towns)

| Method | Caught | Missed | False alarms | CSI |
|---|---|---|---|---|
| Paala (tuned rules) | 5 of 10 | 5 | 27 | 0.14 |
| Baseline, any model ≤ 4 °C | 1 of 10 | 9 | 9 | 0.05 |

All 10 frost-risk station nights fell in winter 2024-25. Jan to Feb 2024 had none, so the leave-one-winter-out check
cannot really test the fit: fitted on the 2024 winter alone (with the planning defaults as the tie-break), the rules
caught 1 of 10 in 2024-25.

## Test results (ERA5 truth, 810 nights, 9 towns), scored once

| Method | Caught | Missed | False alarms | CSI |
|---|---|---|---|---|
| Paala | 2 of 4 | 2 | 34 | 0.05 |
| Baseline, any model ≤ 4 °C | 4 of 4 | 0 | 29 | 0.12 |
| Persistence | 0 of 4 | 4 | 4 | 0 |

On the held-out winter, the plain baseline did better than Paala. This result stays on the scorecard as it is.

By town: both of Paala's misses were in Sri Ganganagar, and 14 of its 34 false alarms were in Amritsar (the baseline
had 8 there). Gwalior had no warnings from either method.

## Why the two splits disagree

The rules were not changed after the test season was scored. Looking back at the tune nights, two things explain
most of the gap.

1. **Different truth.** Against stations, the models run warm on cold nights: their minimum is higher than the
   measured one by a median of 0.8 °C (ECMWF), 3.1 °C (GFS) and 1.4 °C (ICON). Against ERA5 the same models are
   much closer: −0.1, 1.5 and 0.4 °C. ERA5 is itself a model, smooth over a 30 km box, so it misses the cold pooling
   a station in an open field records. Paala subtracts the station bias, then lowers the estimate further on clear,
   calm nights. Against ERA5, that correction is aimed at a colder target than the one being scored.
2. **Very few events.** Four frost-risk nights in the test season, ten in tune. One night moves POD by 25 points.

So the test result says how well each method agrees with ERA5. It does not say which one warns a farmer better. The
tune result, which is against real thermometers, says Paala does, but it is fitted on those same nights.

## Trying to beat the baseline (tune winters only)

After the test score, several rule variants were compared on the tune nights alone, the way the tuning was done:

- Paala, or the baseline as a floor (warn if either fires): no extra frost-risk night caught, one more false alarm.
- The baseline with a looser limit: at 5 °C it still caught fewer than Paala (4 of 10, 38 false alarms); at 6 °C it
  caught 7 of 10 with 96 false alarms.
- Any model at or below 5 °C on a clear, calm night: CSI 0.14, the same as Paala, on a single winter of events.

None of them is clearly better than the current rule on station truth, so the rule was left as it is. Scoring any
of them on 2025-26 now would be a post-hoc check, not a held-out result, and would be labelled that way.

## What would settle it

- A winter of station data for the test season (GSOD may backfill; the India Meteorological Department's own
  station data would be better).
- The farmers' yes and no answers each morning. That is the track record Paala builds as it runs, and it is the one
  that measures frost on a crop rather than at a screen.

## Reproduce

```bash
PYTHONPATH=src python scripts/fetch_gsod.py
PYTHONPATH=src python -m backtest.runner --split tune --truth-dir data/stations --out results/tune.json \
  --dump-nights results/tune_nights.json
PYTHONPATH=src python -m backtest.tune results/tune_nights.json --out results/tune_fit.json
PYTHONPATH=src python -m backtest.runner --split test --final --truth-dir data/stations --out results/test.json
```

`tune_fit.json` holds the baseline scores, the frost-risk nights per winter and the model bias against each kind of
truth, so the numbers above can be checked.
