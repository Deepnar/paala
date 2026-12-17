# Paala: architecture and build plan

**Written 6 Dec 2026, revised 7 Dec after a second review (research §8). Read `PAALA_RESEARCH.md` first.**
Nothing here is code. `git init` happens in `~/Programs/paala/` at **08:00 IST on 17 Dec**, with `planning/`
excluded (see `README.md`). Values marked *(tune)* are starting points to be fixed on the training seasons of the backtest.
Values marked *(verify)* must be checked before or at the start of the event.

---

## 0. The product in one paragraph

A farmer shares their field location and crop with the Paala Telegram bot once. Every evening at ~16:30 IST, a
scheduled AWS workflow pulls tonight's forecast for every registered field, scores the frost risk with fixed,
explainable rules, and — only when risk is real — sends a **Hindi voice note by 17:00**: what is coming, when, and
the IMD-recommended action ("give light irrigation this evening"). Next morning it asks "did frost come?" and stores
the answer. A public dashboard shows **how often Paala was right on past winters** (forecasts as they were known at
16:30, never later ones), a labelled **replay** of a real past frost night, and tonight's risk.

**Product principles (say these in the video and README):**
- **Most nights Paala says nothing.** An alert is rare, so it is believed.
- **Every alert shows its evidence and its uncertainty:** clear sky, calm wind, forecast minimum, whether the
  weather models agree, and this area's track record.
- **Paala only uses what it could have known at 16:30.** The backtest and the replay obey the same rule (§5a).
- **It warns about your area (≈ 25 km forecast grid), not your exact field.** Never say "field-level prediction".

## 1. Must / should / could

| Priority | Feature |
|---|---|
| **Must** | Telegram onboarding (language, location, crop, sowing month, consent) |
| **Must** | Nightly pipeline: forecast → risk score → alert decision → Hindi voice + text |
| **Must** | Guardrails: max alerts, "not sure" mode, opt-out, not-official disclaimer |
| **Must** | Backtest with correct forecast vintage (§5a): ≥ 6 frost-belt locations, tune seasons + 1 held-out winter, vs baselines |
| **Must** | Replay: one real past frost night run through the same code, clearly labelled "historical replay", with a "why did Paala alert?" card |
| **Must** | Dashboard: backtest page + replay + about/limits page (simple; map is Should) |
| Should | Tonight's risk map (Amplify + Amazon Location) |
| Should | Morning follow-up ("frost seen?"), **stored only** (answers feed the track record) |
| Could | Per-farm offset learned from morning replies (needs many replies; deferred after 7 Dec review) |
| Should | `/why` explanation of tonight's score (Bedrock, constrained to the computed numbers) |
| Should | Area track record inside each alert ("last 10 alerts here: 7 right") |
| Could | Ensemble probability (51 ECMWF members) shown next to the multi-model score |
| Could | Marathi/Punjabi text via Amazon Translate; **WhatsApp via Meta Cloud API test number** (utility template + "🔊 सुनें" button that opens the 24 h window, then the voice note) — see START_HERE |
| Could | Cold-wave note for livestock and elderly in the same message |

## 1b. What kind of app (and which phone features we use)

Paala is **not an app the farmer installs**. It is two things:
1. **A chat bot** inside an app farmers already have. Demo: **Telegram** (free bot API, voice notes, location
   sharing). Production path: **WhatsApp** (Business API / Twilio) and an **IVR voice call** for feature phones
   (Amazon Connect). Same backend for all three; only `telegram.py` changes.
2. **A website** (dashboard) for judges, KVK/FPO staff and agronomists: tonight's risk map, backtest, about/limits.

Phone hardware every budget Android phone has, and how Paala uses it:

| Hardware | Use in Paala | Priority |
|---|---|---|
| **GPS** | "Share location" once at sign-up → exact field coordinates (no typing addresses) | Must |
| **Speaker** | Hindi **voice note** alert (works for farmers who don't read) | Must |
| **Microphone** | Reply by voice ("haan, paala pada" / "nahi") → **Amazon Transcribe** (Hindi) → yes/no | Should |
| **Camera** | Morning photo of the leaves after a frost night → stored as evidence (useful for crop-insurance claims, PMFBY) and as ground truth for the per-farm offset | Could |
| Thermometer | **Not available**: phones have no air-temperature sensor (battery temperature is useless). Don't claim this. | — |

Feature phones (no internet): IVR call with the same voice message is the production answer; out of scope for the
4 days, mentioned in the writeup.

## 1c. Other weather in the same message (kept small)

Frost stays the core. Two cheap additions that change the advice:
- **Rain check (should):** if ≥ 5 mm rain is forecast for the next 24 h, don't tell the farmer to irrigate; say
  "rain is expected, skip extra irrigation; frost risk is lower under cloud".
- **Cold wave line (could):** if the forecast is a cold wave (very low Tmin for the area), add one line for
  livestock and elderly family members.
- Hail/thunderstorms from winter western disturbances are real for rabi crops, but forecasting hail at field level
  is unreliable: **out of scope**, listed as future work.

## 1d. Languages (by region) and how each is spoken

Frost belt and what farmers speak:

| Region | Everyday language | Written | What Paala sends |
|---|---|---|---|
| Rajasthan (Sri Ganganagar, Churu, Bikaner, Bharatpur) | Rajasthani dialects (Marwari, Shekhawati, Mewati…) | Devanagari, Hindi widely understood | **Simple rural Hindi voice** + Hindi text |
| Haryana (Hisar, Sirsa, Bhiwani) | Haryanvi (Hindi dialect) | Devanagari | **Simple rural Hindi voice** + Hindi text |
| Punjab (Bathinda, Amritsar, Ludhiana) | **Punjabi** | **Gurmukhi** | **Punjabi text** (Gurmukhi); Punjabi voice as stretch |
| Western UP (Agra, Mathura, Aligarh — potato belt) | Hindi (Braj, Khari Boli) | Devanagari | Hindi voice + text |
| MP (Gwalior, Morena — mustard) | Hindi / Bundeli | Devanagari | Hindi voice + text |
| Bihar (east, also frost-prone) | Bhojpuri / Maithili / Hindi | Devanagari | Hindi voice + text |
| English | — | Latin | English voice + text (judges, agronomists) |

What AWS (and others) can do *(verify before 17 Dec)*:
- **Amazon Polly** speaks **Hindi** (Aditi standard, Kajal neural, and since Oct 2026 Arjun and Kiara on the
  generative engine) and **Indian English**. **No Punjabi, Rajasthani or Haryanvi voice.**
  ([AWS, Oct 2026](https://aws.amazon.com/about-aws/whats-new/2026/10/polly-generative/))
- **Amazon Transcribe** (voice replies) lists **Hindi (hi-IN)** and **Punjabi (pa-IN)**; check batch vs streaming.
  ([Transcribe languages](https://docs.aws.amazon.com/transcribe/latest/dg/supported-languages.html))
- **Amazon Translate** covers Hindi and Punjabi text (and Marathi, Gujarati…), not Rajasthani/Haryanvi.
- **Punjabi voice options (stretch):** AI4Bharat's open models (Indic Parler-TTS lists Punjabi as unofficial;
  a VITS model includes Punjabi) or the government's **Bhashini** speech APIs *(check registration and limits)*.
  Running an open TTS model on AWS needs a GPU endpoint, so for 4 days prefer **pre-generating** the handful of
  Punjabi alert variants (levels × crops) once and caching them in S3.

Rules for the wording:
- **Hand-written templates, not machine-translated paragraphs.** Short sentences, village words: "पाला" not
  "तुषार", "शाम को हल्का पानी लगाएँ" not formal "सिंचाई करें"; numbers spoken plainly ("लगभग एक डिग्री").
- Get one native speaker each for Hindi and Punjabi to read the final templates.
- Ask the language at sign-up with buttons in their own script: **हिन्दी · ਪੰਜਾਬੀ · English** (Marathi optional).
- If a language has no voice yet, send the text in that script **plus** the Hindi voice note.

## 2. Architecture

```
            Farmer (Telegram)                      Judge / visitor (browser)
                 │  ▲ voice note + text                      │
     webhook     ▼  │                                        ▼
  ┌──────────────────────────┐                ┌────────────────────────────┐
  │ API Gateway (HTTP API)   │                │ Amplify Hosting (static     │
  │  POST /telegram/webhook  │                │ React + MapLibre)           │
  │  GET  /api/tonight       │◄───────────────┤ Amazon Location Service     │
  │  GET  /api/backtest      │                │ (map tiles)                 │
  │  GET  /api/farms/{id}    │                └────────────────────────────┘
  └──────────┬───────────────┘
             ▼
  Lambda: bot_handler ──► DynamoDB: Farms, Alerts, Feedback
  Lambda: api_handler ──► DynamoDB: CellForecasts, Backtest (S3 results)

  EventBridge Scheduler (16:30 IST daily) ──► Step Functions: NightlyRun
       1. ListCells        (Lambda planner: group farms by 0.25° grid cell)
       2. Map over cells   (max concurrency 5)
            a. FetchForecast   (Lambda: Open-Meteo, multi-model, cache per cell)
            b. ScoreCell       (Lambda: rules → CellForecasts item)
       3. Map over farms   (Lambda decide_and_notify:
                            alert rules + caps → text → Polly mp3 (S3 cache) → Telegram)
       4. Summarise        (Lambda: run report → CloudWatch metric, S3)

  EventBridge Scheduler (07:30 IST daily) ──► Lambda: morning_followup (asks "frost seen?")

  Backtest (run on demand during the event):
  Lambda/CLI backtest_runner ─► Open-Meteo Historical Forecast + truth source ─► S3 results.json ─► dashboard

  Observability: CloudWatch Logs + a small CloudWatch dashboard (alerts sent, cells scored, API errors).
  IaC: AWS SAM (AWS open-source) — one template, `sam deploy`.
  Region: ap-south-1 (Mumbai). Bedrock (optional /why) via the region where the chosen model is available (verify).
```

**Why these services (and what to say in the video):** Scheduler + Step Functions make the nightly run visible
and retryable; Lambda keeps cost near zero; DynamoDB stores farms and alerts; Polly speaks Hindi; S3 caches audio
and backtest results; API Gateway receives Telegram webhooks; Amplify + Location show the map. All of this fits the
$200 new-account credit with a budget alarm.

## 3. Data sources (exact)

| Use | Source | Notes |
|---|---|---|
| Tonight's forecast | Open-Meteo Forecast API, `hourly=temperature_2m,dew_point_2m,cloud_cover,wind_speed_10m,relative_humidity_2m`, `models=ecmwf_ifs025,gfs_seamless,icon_seamless` *(verify model names for India)*, `timezone=Asia/Kolkata`, `forecast_days=2` | Multiple lat/lon in one call; returns elevation |
| Backtest "forecast" | Open-Meteo **Previous Runs API**: `temperature_2m_previous_day1`, `dew_point_2m_previous_day1`, `cloud_cover_previous_day1`, `wind_speed_10m_previous_day1` (value forecast ≥ 24 h before valid time). Archived from **Jan 2024** for most models (GFS `temperature_2m` from Mar 2021) | **Not** the Historical Forecast API for scoring: it stitches the first hours of each new run, so tonight's values would come from runs made *after* 16:30 (hindsight). See §5a |
| This winter so far (1–16 Dec 2026) | Open-Meteo **Single Runs API** (`single-runs-api.open-meteo.com/v1/forecast?run=2026-12-10T00:00&models=…`), archived from 2 Apr 2026 | The exact 00 UTC run Paala would have used: a true "as issued" replay of this season |
| Backtest "truth" | **Station Tmin** from NOAA GSOD / Meteostat *(verify coverage)*; fallback **Open-Meteo Historical Weather (ERA5/ERA5-Land)**, labelled as reanalysis | See research §5 row 4 |
| Ensemble (could) | Open-Meteo Ensemble API, `models=ecmwf_ifs025` (51 members) | Frost probability = share of members below threshold |
| Advice text | IMD press releases / agromet advisories (frost actions) | Quoted with source; no extra doses |
| Elevation | Returned by Open-Meteo per point | Low-lying adjustment |

Attribution string (dashboard footer + writeup): "Weather data by Open-Meteo.com (CC BY 4.0)".

## 4. The risk model (rules first, AI only explains)

Forecast used: the **00 UTC run of today** (§5a), the same rule live and in replay.
Night window: 18:00 tonight → 09:00 tomorrow, IST. For each model *m* in the set:

```
Tmin_m        = min(temperature_2m over window)
cloud_m       = mean(cloud_cover over the 6 coldest hours)          # %
wind_m        = mean(wind_speed_10m over the 6 coldest hours)       # m/s (request in m/s)
dewgap_m      = Tmin_m - min(dew_point_2m over window)

radiative     = 1.0 if cloud_m < 30 and wind_m < 2.0
                0.5 if cloud_m < 60 and wind_m < 3.5
                0.0 otherwise
ground_est_m  = Tmin_m - OFFSET_CLEAR * radiative - farm.offset      # OFFSET_CLEAR = 3.0 °C (tune)
frost_m       = ground_est_m <= CRIT[crop][stage]                     # see table
```

**Score:** `agreement = share of models with frost_m` (0, 1/3, 2/3, 1) plus `severity = median(ground_est_m)`.
`agreement` is a **model-agreement score, not a probability of frost**: never show "67 % chance". Farmers hear
"2 of 3 weather models agree"; the dashboard shows the backtest hit rate for each level instead (that *is* measured).
**Level:** HIGH if agreement ≥ 2/3 and severity ≤ CRIT − 1; MEDIUM if agreement ≥ 1/3; else NONE. **Not sure:** if the models
disagree by > 4 °C on Tmin, or the forecast run is older than 12 h → send "unclear tonight, check again at 20:00"
only to farms in a sensitive stage.

**Crop/stage table** (starting values from literature *(tune, cite in code comments)*):

| Crop | Sensitive stage (approx. months) | CRIT ground estimate |
|---|---|---|
| Mustard | flowering / pod fill (Dec–Jan) | 0.0 °C |
| Potato | canopy (Dec–Jan) | 0.0 °C |
| Gram (chickpea) | flowering (Jan–Feb) | 0.0 °C |
| Wheat | tillering (Dec–Jan) — tolerant | −2.0 °C |
| Vegetables (tomato, peas) | all | +1.0 °C |

Stage is derived from the sowing month given at onboarding (e.g. mustard sown Oct → flowering Dec–Jan).

**Alert decision** (per farm): alert if level ≥ MEDIUM *and* crop stage is sensitive; **caps**: 1 per night, 3 per
rolling 7 days (HIGH overrides the weekly cap); quiet if the farm said `/stop`.

**Per-farm offset (could, deferred):** after a morning reply, update `farm.offset ← clamp(offset + 0.3·error, −2, +2)` where
`error` = +1 if frost was seen but we said NONE, −1 if we alerted HIGH and nothing came. Shown to the farmer as
"Paala is learning your field".

**Track record per cell:** from Alerts + Feedback (live) and the backtest (history) → "last 10 alerts here: 7 right".

## 5. Backtest design (the centrepiece)

### 5a. Forecast vintage: only use what was known at 16:30 IST

The alert goes out at 16:30 IST = **11:00 UTC**. Open-Meteo says global runs are usable ~4–6 h after their start:
the **00 UTC run** is ready by ~10:30 IST; the 06 UTC run only around 15:30–17:30 IST (too close to the deadline).
So **live Paala always uses today's 00 UTC run** (lead to the cold hours ≈ 20–27 h). Fixed vintage = reproducible.

| Need | API | Why |
|---|---|---|
| Live, every evening | Single Runs (`run=<today>T00:00`) or Forecast API after checking the model-updates metadata (`last_run_initialisation_time`) | Know exactly which run was used; store `run_time` in `CellForecasts` |
| Backtest, Jan 2024 – Feb 2026 | Previous Runs `*_previous_day1` | Forecast made ≥ 24 h before each hour. Slightly **older** than live (≈ 24–30 h lead vs 20–27 h), so results are a little pessimistic; no hindsight |
| This winter (Dec 2026) | Single Runs, 00 UTC | Exact live vintage; small sample, shown as "this season so far" |
| Not used for scoring | Historical Forecast API | Its series is stitched from the first hours of later runs: tonight's values come from runs started after 16:30 |

*(Verify before 17 Dec: what `_previous_day1` means exactly near midnight; which models have cloud/wind/dew point
in Previous Runs from Jan 2024; IFS 0.25 dates.)*

- **Locations:** 6–9 frost-belt points with station truth (target: Sri Ganganagar, Churu, Bikaner, Hisar, Bathinda,
  Amritsar, Agra, Gwalior, Bharatpur — keep those with data).
- **Seasons** (limited by the Previous Runs archive): 1 Dec – 28 Feb. **Tune** on Jan–Feb 2024 + 2024-25;
  **test once** on 2025-26 (held out, never looked at while tuning; numbers reported from this season only).
  Plus "this winter so far" (Dec 2026, Single Runs) as a small live-vintage check. If Open-Meteo reconstructs
  older runs on request, ask; don't count on it. Fewer seasons with correct timestamps beats more with hindsight.
- **Event (truth):** "frost-risk night" = observed screen Tmin ≤ 2.0 °C *(stated definition; screen level, not
  crop level)*. Also report ≤ 0 °C nights separately.
- **Forecasts:** as known at 16:30 IST the same day (§5a), never later runs.
- **Compared methods:** (1) baseline "any model Tmin ≤ 4 °C", (2) Paala rule, (3) persistence ("frost last night").
- **Metrics:** hits, misses, false alarms, correct negatives → **POD**, **FAR**, **CSI**; alerts per season; with
  **bootstrap 95 % CIs** over nights (block bootstrap by week), and the **number of observed events** next to
  every rate (if a location has 4 frost nights, say so).
- **Output:** `results.json` → dashboard page with a table, a per-location calendar strip (hit/miss/false/none), and
  one replayed night (e.g. the coldest night of the test season) with the alert Paala would have sent.
- **Replay card** (the night shown in the video): location, "forecast as of 16:30 IST, run 00 UTC", Paala's
  level, the reasons (cloud, wind, forecast minimum, model agreement), what the station recorded, and hit/miss.
  Label it "historical replay" on screen.
- **Honesty lines on the page:** grid resolution; screen vs crop level; truth source; held-out season; forecast
  vintage (≥ 24 h old in the backtest); what "frost-risk night" means.

## 6. Data model (DynamoDB, on-demand)

| Table | Keys | Main attributes |
|---|---|---|
| `Farms` | PK `farm_id` (Telegram chat id hash) · GSI `cell_id` | chat_id, lang, lat, lon, elevation, cell_id, crop, sow_month, power_window, offset, consent_at, active |
| `CellForecasts` | PK `cell_id` · SK `night_date` | per-model Tmin/cloud/wind, risk, severity, level, not_sure, run_time · TTL 30 days |
| `Alerts` | PK `farm_id` · SK `night_date` | level, text, audio_key, sent_at, telegram_msg_id |
| `Feedback` | PK `farm_id` · SK `night_date` | frost_seen (yes/no/unsure), damage (none/some/heavy), replied_at |

`cell_id` = lat/lon rounded to 0.25° (e.g. `29.25_75.75`). Audio cache key = `audio/{lang}/{level}/{template_hash}.mp3`.

## 7. Telegram bot flows

- `/start` → language (हिन्दी / ਪੰਜਾਬੀ / English; मराठी optional) → **consent** text (what is stored, how to stop) →
  "share field location" (Telegram location button) → crop (buttons) → sowing month (buttons) → irrigation/power time
  (evening / night / morning / none) → summary + "you'll hear from me only on risky nights".
- `/status` → tonight's level for your field + one-line reason.
- `/why` → constrained explanation (should; Bedrock prompt only receives the computed numbers).
- `/stop`, `/start` again to resume, `/delete` removes the farm.
- Morning message (only after an alert or a HIGH night): "Did you see frost this morning?" [Yes] [No] [Not sure].

**Alert message (Hindi, voice + text), template:**
> "पाला चेतावनी (Paala): आज रात आपके इलाके में पाला पड़ने का खतरा **{ज़्यादा/मध्यम}** है। तापमान रात {hh} बजे के
> आसपास लगभग {t}°C तक जा सकता है, आसमान साफ़ और हवा शांत रहेगी। IMD की सलाह: शाम को हल्की सिंचाई करें।
> यह IMD की आधिकारिक चेतावनी नहीं है। रोकने के लिए /stop भेजें।"

(Write the final Hindi yourself and get one native reader to check it.)

## 8. Repo layout (`git init` on 17 Dec in `~/Programs/paala/`, `planning/` excluded; public GitHub repo `paala`)

The rules don't require any repo name; only that it is public and its history starts at the event.

```
paala/
├── README.md                 # problem, demo link, architecture image, AWS services, limits, AI tools used
├── LICENSE                   # MIT
├── template.yaml             # AWS SAM: functions, tables, state machine, schedules, API, S3 bucket
├── samconfig.toml
├── statemachine/
│   └── nightly.asl.json      # Step Functions definition (ListCells → Map Fetch+Score → Map Notify → Summarise)
├── src/
│   ├── common/
│   │   ├── config.py         # thresholds, crop table, caps, region, table names (single source of truth)
│   │   ├── openmeteo.py      # forecast / single-runs / previous-runs / archive clients, run_time, batching, attribution
│   │   ├── risk.py           # pure functions: night window, per-model features, score, level, not-sure
│   │   ├── crops.py          # crop/stage table, stage from sowing month
│   │   ├── messages.py       # templates per language/level; text builder
│   │   ├── voice.py          # Polly synth + S3 cache
│   │   ├── telegram.py       # sendMessage/sendVoice/inline keyboards, webhook secret check
│   │   └── store.py          # DynamoDB access (Farms, CellForecasts, Alerts, Feedback)
│   ├── handlers/
│   │   ├── bot_handler.py    # Telegram webhook: onboarding state machine, commands, feedback buttons
│   │   ├── planner.py        # list active cells
│   │   ├── fetch_score.py    # per cell: fetch + score + write CellForecasts
│   │   ├── notify.py         # per farm: decide (caps, stage), build message, voice, send, write Alerts
│   │   ├── summarise.py      # run summary → CloudWatch metric + S3
│   │   ├── morning.py        # follow-up questions
│   │   └── api.py            # GET /api/tonight, /api/backtest, /api/farms/{id}
│   └── backtest/
│       ├── truth.py          # station Tmin loader (GSOD/Meteostat) + ERA5 fallback
│       ├── runner.py         # loops locations × nights, calls risk.py with archived forecasts
│       └── metrics.py        # POD/FAR/CSI, bootstrap CIs, calendar strips → results.json
├── web/                      # Vite + React + MapLibre (Amazon Location style)
│   ├── src/pages/Tonight.tsx
│   ├── src/pages/Backtest.tsx
│   ├── src/pages/About.tsx   # how it works, limits, data attribution, related work (GKMS, helada-app)
│   └── src/api.ts
├── tests/
│   ├── test_risk.py          # window, radiative factor, levels, not-sure, caps
│   ├── test_crops.py
│   ├── test_messages.py
│   └── test_metrics.py
└── docs/
    ├── architecture.png
    └── backtest.md           # method, definitions, results table, limits
```

`risk.py` stays pure (no AWS calls), so the **same code** runs in Lambda, in the backtest and in the tests.

## 9. Build schedule (17–20 Dec, IST)

| When | Goal (done = demoable) |
|---|---|
| **Thu 17, 08:00–10:00** | Repo + SAM skeleton deployed (hello Lambda, tables, bucket); budget alarm on; Telegram bot created; webhook live |
| 10:00–14:00 | `openmeteo.py` + `risk.py` + `crops.py` with unit tests; fetch a real cell for tonight and print the score |
| 14:00–20:00 | Onboarding flow in `bot_handler.py` (location, crop, sowing month, consent); Farms table writes |
| 20:00–23:00 | Check the truth data source works for 2 stations (GSOD/Meteostat); decide fallback if not |
| **Fri 18, 08:00–13:00** | Step Functions nightly run end to end (planner → fetch_score → notify), text alerts only |
| 13:00–17:00 | Polly Hindi voice + S3 cache; caps; not-sure mode; disclaimer; `/stop` |
| 16:30 | **First real scheduled run** with your own test farm in a frost-belt location → screenshot/record it |
| 17:00–23:00 | Backtest runner + metrics on 2 locations; fix bugs in `risk.py` found by real data |
| **Sat 19, 08:00–13:00** | Backtest on all locations; tune on Jan–Feb 2024 + 2024-25 only; freeze; run held-out 2025-26 once; build the replay card |
| 13:00–19:00 | Dashboard: Backtest page + replay + About first, Tonight map only if time; deploy on Amplify |
| 19:00–23:00 | Morning follow-up (stored); track-record line in alerts; `/why` only if everything else is done |
| **Sun 20, 08:00–12:00** | Feature freeze. Bug fixes, README, architecture diagram, `docs/backtest.md` |
| 12:00–17:00 | Record and edit the demo video (script below); upload unlisted to YouTube; check signed out |
| 17:00–21:00 | Writeup, AI-tools list, final repo check (public, history clean), **submit by 21:00** (3 h buffer) |

## 10. Demo video script (2:45)

| Time | Shot |
|---|---|
| 0:00–0:20 | News clip/photo of frost-hit mustard; "One clear, calm night can kill a crop. The fix — irrigate in the evening — only works if you know by 5 PM." |
| 0:20–0:50 | Phone: farmer onboarding in Hindi (location, crop) — 20 seconds |
| 0:50–1:25 | **Real alert on 17–20 Dec** if a frost-belt cell has risk; if not, show tonight's real "no alert" and play the alert from the labelled **replay** night. Never depend on a frost night happening during the event |
| 1:25–1:55 | AWS: Scheduler → Step Functions graph run, DynamoDB items, Polly audio in S3, CloudWatch |
| 1:55–2:30 | Backtest page: held-out winter, Paala vs baselines (POD/FAR/CSI with CIs and event counts), replay card "why did Paala alert?" |
| 2:30–2:45 | Limits in one line (≈ 25 km grid, screen vs crop, not official) + "complements IMD GKMS" + next steps (WhatsApp/IVR) |

The one thing the judge should remember: **Paala knew only what was known at 16:30, decided, delivered by 17:00,
and can show afterwards whether it was right.**

## 11. Writeup outline (short)

Problem and person · what Paala does · how it decides (rules, crop stage, guardrails) · AWS architecture and why
each service · backtest method and held-out results · limits · related work (IMD GKMS/Meghdoot, helada-app,
FasalAlert) · next steps · data attribution · **AI coding tools used** (list them, as the rules require).

Note on the AI-tools line: Deepesh's general rule is not to volunteer AI-tool authorship in applications. This is
the exception: the Winter Hacks rules **require** listing AI coding tools in the writeup, so list them plainly
(e.g. "Claude Code for implementation help; design, rules and evaluation by me"). Never claim the code is hand-written.

## 12. Cost guardrails

AWS Budgets alarm at $10 and $50. Lambda/DynamoDB/Step Functions/Scheduler within free tier at this scale.
Polly: cache audio by (language, level, text hash), so each distinct message is synthesised once. No always-on
servers. Delete the stack after judging if not continuing.

## 13. Stretch backlog (only after the Must list is demoable)

Per-farm offset from morning replies · Ensemble probability (51 members) on the Tonight page · Marathi/Punjabi text via Translate · Twilio WhatsApp sandbox ·
cold-wave line for livestock/elderly · IVR missed-call sign-up (Amazon Connect, production only) · KVK/FPO admin view
to register many farmers at once.
