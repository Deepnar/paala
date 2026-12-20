# Paala (पाला)

Nightly frost warnings for rabi farmers in North India, delivered as a Hindi voice note before 5 PM, with an
honest record of how often the warning was right on past winters.

> Built for Winter Hacks 2026 (WeMakeDevs × AWS Builder Center, 17–20 Dec 2026).

## Try it

- Demo video (under 3 minutes): <https://youtu.be/LLIlSYhJDvk>
- Telegram bot: [@paala_frost_alert_bot](https://t.me/paala_frost_alert_bot). Send `/start` and share your field's
  location. It only speaks on risky nights, so most evenings you will hear nothing.
- Dashboard: <https://main.dtv9fvj1udkoy.amplifyapp.com>. The track record, tonight's map and how it works.
- Live since 19 Dec 2026 on AWS (ap-south-1). The stack may be taken down after judging to save credits.

## What it does

1. A farmer shares their field location and crop once.
2. Every evening at about 16:30 IST, Paala reads tonight's forecast for the farmer's area (≈ 25 km forecast grid,
   not the exact field) from several weather models.
3. Fixed, explainable rules score the frost risk. Most nights Paala says nothing. When the risk is real, it sends a
   short Hindi voice note with the expected time and temperature and the IMD-recommended action.
4. A backtest replays past winters using only the forecasts that existed at 16:30 IST that day, and reports hits,
   misses and false alarms against a simple baseline.

Paala is not an official IMD warning. It complements IMD's agromet advisories.

## Status

| Part | State |
|---|---|
| Risk rules, forecast client, alert decision and caps (`src/common/`) | done, tested |
| Messages in Hindi, Punjabi (Gurmukhi) and English | done, tested; a Punjabi alert is spoken in Hindi (Polly has no Punjabi voice); Hindi and Punjabi still need a native reader |
| Backtest (`src/backtest/`) | tuned on station data; held-out test season scored once (see [docs/backtest.md](docs/backtest.md)) |
| AWS stack (`template.yaml`, `statemachine/`) | deployed with SAM on 19 Dec 2026; nightly run at 16:30 IST and morning follow-up at 07:30 IST scheduled |
| Bot (`src/handlers/`) | live on Telegram: sign-up, `/status`, `/why`, `/stop`, `/delete`, morning answers |
| Dashboard (`web/`) | hosted on Amplify; reads the live API (`/api/backtest`, `/api/tonight`) |
| Live checks | recent nights compared with airport station reports (see [docs/live-check.md](docs/live-check.md)) |

## How Paala decides

For each weather model (ECMWF IFS, GFS, ICON) Paala takes tonight's minimum 2 m temperature between 18:00 and 09:00
and the cloud and wind over the coldest six hours. On a clear, calm night the crop surface runs colder than the
screen, so the estimate is lowered by up to 4 °C. Each model's typical warm bias is subtracted first (see Tuning). A model "sees frost" when that estimate reaches the crop's
threshold. The level is HIGH when at least two of three models agree and the median estimate is a degree below the
threshold, MEDIUM when at least one agrees. That is model agreement, not a probability. When models disagree by
more than 6 °C or the forecast run is stale, Paala says it is not sure instead.

Each alert also says how often farmers nearby saw frost after recent warnings, once at least three have answered,
and on nights at or below 2 °C (IMD's severe cold wave level) it adds a line about animals and elderly people.
`/why` shows each model's numbers for tonight.

An alert goes out only if the crop is in a frost-sensitive stage (from the sowing month), at most once a night and
three times a week (a HIGH night overrides the weekly cap). Most nights Paala says nothing.

## Forecast vintage

The evening decision uses the 00 UTC run of the same day, which is ready by about 10:30 IST. The backtest uses
Open-Meteo's Previous Runs data (each hour's value as forecast at least 24 hours earlier), so it never sees a
forecast that did not exist at 16:30 IST. The Historical Forecast API is not used for scoring, because it is
stitched from later runs.

## Development

```bash
uv sync
uv run pytest
uv run ruff check .

# score tonight for one place (needs internet)
PYTHONPATH=src python -m tonight --lat 29.91 --lon 73.88 --crop mustard --sow 10

# station minima from NOAA GSOD for the backtest towns (prints the station picked for each town)
PYTHONPATH=src python scripts/fetch_gsod.py   # one station file per town, covering tune and test

# backtest on the training seasons against those stations; the held-out winter needs --final
PYTHONPATH=src python -m backtest.runner --split tune --truth-dir data/stations --out results/tune.json

# same, plus every night's per-model features for tuning thresholds offline
PYTHONPATH=src python -m backtest.runner --split tune --truth-dir data/stations --out results/tune.json \
  --dump-nights results/tune_nights.json

# fit each model's warm bias and the clear-night thresholds on those tune nights, with a leave-one-winter-out check
PYTHONPATH=src python -m backtest.tune results/tune_nights.json --out results/tune_fit.json

# regenerate the synthetic sample the dashboard shows until real results exist
PYTHONPATH=src python scripts/make_sample_results.py web/public/sample-results.json
PYTHONPATH=src python scripts/make_sample_tonight.py web/public/sample-tonight.json

# tonight's nightly run against made-up farms in the backtest towns: prints what would be sent, sends nothing
PYTHONPATH=src python scripts/dry_run_night.py --lang en --map-out web/public/tonight.json
```

Dashboard (Vite + React):

```bash
cd web
npm install
npm run dev     # loads /results.json, falls back to /sample-results.json with a SAMPLE banner
npm run build
```

## Tuning (tune split only)

Fitted on 17 Dec from 848 station nights in 7 towns (Jan to Feb 2024 and winter 2024-25; the 2025-26 test season was
not opened). Bathinda and Bharatpur have no station record, so they were left out of the fit.

- Warm bias subtracted from each model's forecast minimum: ECMWF 0.8 °C, GFS 3.1 °C, ICON 1.4 °C.
- Clear and calm now means wind under 1.5 m/s (was 2.0); the ground runs 4 °C below the screen on such nights
  (was 3); models may disagree by up to 6 °C before Paala says "not sure" (was 4).
- On those nights, frost-risk nights caught went from 0 of 10 to 5 of 10, with 27 false alarms out of 32 warnings.
- Leave one winter out: fitted on Jan to Feb 2024 alone, it caught 1 of 10 in winter 2024-25. That winter had no
  frost-risk station nights at all, so this check says little.

## Results

The held-out winter (Dec 2025 to Feb 2026) was scored once, with the rules frozen. NOAA's station files end in
August 2025, so it is scored against ERA5 reanalysis in all 9 towns.

| Method | Frost-risk nights caught | False alarms |
|---|---|---|
| Paala | 2 of 4 | 34 |
| Any model ≤ 4 °C (baseline) | 4 of 4 | 29 |
| Last night was cold (persistence) | 0 of 4 | 4 |

The plain baseline did better on that winter. On the tune winters, against real stations, Paala caught 5 of 10 and
the baseline 1 of 10. [docs/backtest.md](docs/backtest.md) explains the gap (mostly the switch from station to
reanalysis truth, and only 4 events) and the variants tried afterwards on tune data only. The rules were not changed.

## Deploying (AWS SAM)

With the `paala` profile signed in (`aws login --profile paala`). The bot token and webhook secret are created by
hand and never stored in git:

```bash
aws ssm put-parameter --name /paala/telegram-token --type SecureString --value "<bot token>" --profile paala
aws ssm put-parameter --name /paala/webhook-secret --type SecureString --value "<random string>" --profile paala
sam build && sam deploy   # samconfig.toml: stack paala, ap-south-1, tag project=paala

# point Telegram at the API (token and secret read from SSM, never printed)
TOK=$(aws ssm get-parameter --name /paala/telegram-token --with-decryption --query Parameter.Value --output text --profile paala)
SEC=$(aws ssm get-parameter --name /paala/webhook-secret --with-decryption --query Parameter.Value --output text --profile paala)
curl -s "https://api.telegram.org/bot$TOK/setWebhook" --data-urlencode "url=<WebhookUrl output>" \
  --data-urlencode "secret_token=$SEC" --data-urlencode 'allowed_updates=["message","callback_query"]'
unset TOK SEC

# the dashboard's backtest JSON, then a manual nightly run
aws s3 cp web/public/results.json s3://<DataBucketName>/public/backtest.json --content-type application/json --profile paala
aws stepfunctions start-execution --state-machine-arn <NightlyRunArn> --profile paala
```

The dashboard is built with `web/.env.production` (the API URLs) and uploaded to an Amplify app as a zip
(`aws amplify create-deployment` / `start-deployment`).

Teardown after judging, in one command (asks once, prints no secrets):

```bash
AWS_PROFILE=paala scripts/teardown.sh
```

It removes the Telegram webhook, empties the data bucket, deletes the SAM stack, the Amplify app and the two SSM
parameters. If the Amplify app isn't found by name, pass `APP_ID=<app id>`.

[docs/architecture.md](docs/architecture.md) has a diagram of the stack and one night step by step. The stack: an HTTP API (`POST /telegram/webhook`, `GET /api/tonight`, `GET /api/backtest`), seven Lambda functions,
four on-demand DynamoDB tables, a private S3 bucket, a Step Functions state machine run by EventBridge Scheduler at
16:30 IST, and the 07:30 IST morning follow-up.

## Data

Weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0).

## License

MIT
