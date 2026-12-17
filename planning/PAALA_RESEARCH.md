# Paala: research review (before any code)

**Written 6 Dec 2026** for Winter Hacks (WeMakeDevs × AWS Builder Center, online, **17 Dec 08:00 – 20 Dec 23:59 IST**).
This file sits in `~/Programs/paala/planning/`. No git until 17 Dec 08:00 IST, and then `planning/` is excluded
(rules: "Old projects do not count… even if you rewrote it"; planning before the event is allowed).

Paala (पाला) = frost. One line: **a nightly frost warning for each farmer's area (≈ 25 km forecast grid) for rabi
farmers in North India, spoken in Hindi, with its accuracy measured on past winters using only forecasts that existed
at alert time.**

---

## 1. The problem, with evidence

- North India's rabi crops (mustard, potato, gram, vegetables) are hit by **ground frost on clear, calm December–
  January nights**. IMD issues ground-frost warnings in its press releases and recommends **light, frequent
  irrigation or sprinkler irrigation in the evening**, and for mustard / rajmah / gram a dilute sulphuric acid or
  **thiourea (500 ppm)** spray. ([IMD press release, 24 Dec 2025](https://mausam.imd.gov.in/Forecast/marquee_data/Press%20Release%2024-12-2025_1766571995.pdf))
- News coverage repeatedly reports frost damage to potato, mustard and winter vegetables in cold waves.
  ([Tribune](https://tribuneindia.com/news/frost-threatens-crops-as-state-faces-severe-cold-wave-conditions), [weather.com India](https://weather.com/en-IN/india/news/news/2019-01-10-frost-risk-rabi-crop))
- **The action has a deadline.** Evening irrigation only helps if it happens *before* the cold night. A warning that
  arrives the next morning, or a twice-weekly bulletin, is too late.

## 2. Frost science we will rely on (and its limits)

| Fact | Source | How we use it |
|---|---|---|
| Radiation frost needs **clear skies and calm wind**; above ~2 m/s wind, mixing usually prevents it | [FAO frost manual](https://www.fao.org/4/y7223e/y7223e0b.htm), [UC Davis biomet](https://biomet.ucdavis.edu/Forecasting_Temperature_Trends_during_a_Radiation_Frost_Night.html) | Cloud and wind terms in the risk rule |
| Met Office rule of thumb: **air 0–4 °C forecast + little cloud + light wind → frost possible** | [Met Office](https://weather.metoffice.gov.uk/learn-about/weather/types-of-weather/frost-and-ice/forecasting-frost) | Base of our rule |
| BoM: **air ≤ 3 °C** is a frost indicator; ground must reach 0 °C; screen 2.2 °C ≈ surface near 0 °C | [BoM](https://www.bom.gov.au/news-and-media/what-is-frost) | Screen-level → ground offset |
| Grass/ground frost counted at **≤ −1 °C (MetService) / < 0 °C (Met Office)** at grass level | [MetService](https://about.metservice.com/our-company/learning-centre/frost) | Why screen temperature alone under-warns |
| Afternoon **dew point ≈ first estimate of the night's minimum** (no air-mass change) | [Met Office PDF](https://metoffice.gov.uk/binaries/content/assets/metofficegovuk/pdf/business/sectors/how-does-frost-form.pdf) | Feature, and a plausibility check |

**Limit we must say out loud:** global forecast models are ~9–25 km. They **cannot see a frost pocket, a valley floor
or a low corner of one field** (FasalAlert says the same about its own engine). Paala warns about *your area tonight*,
and learns a per-farm offset from the farmer's own reports.

## 3. Market and existing services

| Who | What they do | Gap Paala fills |
|---|---|---|
| **IMD GKMS / Meghdoot app** (official) | Block-level agromet advisories for ~3,100 blocks, updated **Tuesday and Friday**; frost alerts appear in advisories; app is pull-based. ([IMD 2022](https://internal.imd.gov.in/press_release/20220824_pr_1790.pdf), [ICRISAT working paper](https://oar.icrisat.org/11917/1/WP370.pdf), [Tribune, Himachal](https://www.tribuneindia.com/news/himachal/from-forecast-to-farm-himachals-agro-advisories-empower-growers)) | **Nightly, pushed, per-location, voice**, with a stated track record. Paala *complements* GKMS and uses IMD's own advice text. |
| **Skymet** (Rajasthan Fasal Salah app) | Weather + agri advisories for Rajasthan. ([Play Store](https://play.google.com/store/apps/details?id=com.skymetweather.agro&hl=en_IN)) | Pull app; no published skill numbers. |
| **Fasal** | IoT sensors on-farm for horticulture (grapes, pomegranate), real-time alerts. ([Decentro](https://decentro.tech/blog/agritech-startups/)) | Needs paid hardware; not for small mustard/potato farmers. |
| **DeHaat, Cropin** | Large agri platforms (advisory, satellite monitoring). ([The Better India](https://thebetterindia.com/farming/dehaat-ai-agritech-platform-indian-farmers-10943764)) | Broad advisory, not a nightly frost alarm. |

**Adoption research (what kills these products):**
- WhatsApp is the dominant channel (72.3 % in a Tamil Nadu survey); **trust, digital literacy and slow/unreliable
  answers** are the top constraints; peer "digital sahayaks" are trusted most.
  ([Nature Sci. Rep. 2026](https://www.nature.com/articles/s41598-026-62983-5), [Tiruvallur study](https://www.researchgate.net/publication/346608318_Impact_Assessment_on_Knowledge_of_Weather_Based_Agro-advisory_Services_among_Farmers_in_Tiruvallur_District_Tamil_Nadu))
- Voice services help with literacy, but **phone information is distrusted** and willingness to pay is low per farmer.
  ([Mobile-izing Agricultural Advice](https://www.researchgate.net/publication/342721559_'Mobile'izing_Agricultural_Advice_Technology_Adoption_Diffusion_and_Sustainability))
- Large awareness-to-adoption gap; low literacy and IT literacy. ([mKRISHI constraints](https://www.researchgate.net/publication/326801094_Constraints_Faced_in_Mobile_Based_Agro-Advisory_Services_and_Strategy_for_Enhancing_the_Effectiveness_of_mKRISHI_R))
- Weather-based irrigation advice is adopted by ~76–85 % when it is trusted and timely. ([Pharma Journal 2023](https://www.thepharmajournal.com/archives/2023/vol12issue2/PartV/12-2-131-596.pdf))

## 4. Similar projects (hackathons and open source)

| Project | What it is | Lesson for us |
|---|---|---|
| **helada-app** (Mexico) — built for the World Bank "Small AI for Development" challenge (Hack-Nation, 3–4 Oct 2026) | Parcel-level frost alerts for maize smallholders; **WhatsApp voice notes** (Spanish), 18:00–20:00, max 2/week, "BAJA" to stop, **"not sure, ask your technician"** when data is thin. LightGBM + terrain + station calibration on **Open-Meteo archived ECMWF**. Runs on **AWS Lambda + DynamoDB + S3**. Backtest on **station observations**: raw forecast caught ~24 % of frost nights at 5 % false alarms; their model ~58 %; their live rule caught **49 % at 3.5 % false alarms**. Claims skill **only near stations**; refuses to claim skill from ERA5. ([repo](https://github.com/frogzdany/helada-app)) | The idea is proven elsewhere and done well. **We must not look like a weaker copy.** Copy their honesty and guardrails, not their code. Cite them in our writeup. |
| **FasalAlert** (Maharashtra) | "Microclimate decision engine… one quantified, voice-readable answer per field per day" (FastAPI + Next.js). Admits it can't see frost pockets. ([repo](https://github.com/Harishisonline/FasalAlert)) | Indian student projects in this space exist. Differentiate on **North-India rabi frost, push voice, measured skill, AWS-native**. |
| **frostwatch** (US) | Wind-machine decisions; 0–100 frost score (min temp 40 %, duration 20 %, radiation 15 %, wind 15 %, wetness 10 %); crop-stage tolerance; **no backtest**. ([repo](https://github.com/aniruddhaadak80/frostwatch)) | Score design reference; their missing backtest is our edge. |
| **CropPulse** — Environmental Hacks (Bharat Builds event 02) submission | Weather-aware irrigation decisions from Open-Meteo. ([search result](https://github.com/MdKaifSardar/bharat-builds-env-hacks-2026)) | **Judges of this very tour have already seen "Open-Meteo + farmer" projects.** Generic farmer-weather dashboards will blend in. |
| **Saans**, **Dhuaan** (Env Hacks, air track) | Farm-fire smoke forecasting/alerts; Dhuaan was a runner-up. ([winners page](https://www.wemakedevs.org/aws/env/projects)) | Agriculture-adjacent alerts can place, when the data → decision chain is real. |
| Others (plant-frost, FrostSow, AgriFarm AgroVision) | Student/hobby frost tools on Open-Meteo. | Crowded genre; nothing in it has a public, honest India backtest. |

**No frost project was found among Bharat Builds winners or in public Bharat Builds repos** (searched 6 Dec; a GitHub
search could miss private or unnamed repos).

## 5. Structural problems we will face, and the fix for each

| # | Problem (certain or very likely) | Fix, decided now |
|---|---|---|
| 1 | **"Seen it before"**: farmer + Open-Meteo is a common hackathon idea; helada-app already did frost alerts well. | Lead with what nobody else has here: **a measured, honest backtest on Indian frost nights**, Hindi voice, crop-stage logic for rabi crops, and a nightly AWS pipeline. Name helada and GKMS in the writeup as related work (judges trust teams that know the field). |
| 2 | **"IMD already does this."** | Position as **last-mile delivery of IMD-grade advice**: GKMS is block-level, twice weekly, pull-based; Paala is nightly, pushed, spoken, per location, and quotes IMD's own recommended actions. |
| 3 | **Forecast grid (9–25 km) can't see a field.** | Say it plainly. Add an **elevation/low-lying adjustment** (Open-Meteo returns elevation) and a **per-farm offset learned from morning feedback** ("did you see frost?"). Word alerts as *risk for your area*. |
| 4 | **Ground truth.** No free IMD station API; ERA5 is not an observation. | Pre-event (allowed: checking data availability): find Indian stations with daily minimum temperature in **NOAA GSOD / Meteostat** for the frost belt. If found → score against **station observations**. If not → score against ERA5 and **label it "agreement with reanalysis, not skill"**, plus a hand table of famous frost nights from IMD bulletins/news. |
| 5 | **Modest accuracy.** Raw forecasts catch roughly a quarter of frost nights at low false-alarm rates (helada's numbers). | Show it honestly: **baseline (forecast min ≤ 4 °C) vs Paala's rule**, hits / misses / false alarms, a held-out season, and the operating point chosen. An honest 45 % beats an unverified "95 % accurate". |
| 6 | **Alert fatigue destroys trust** (the main adoption barrier in the literature). | Max 1 alert/night and 3/week; "not sure" message when forecast models disagree or data is stale; each alert shows **this area's track record** ("last 10 alerts: 7 right"). |
| 7 | **Channel: farmers live on WhatsApp, not Telegram.** WhatsApp Business needs Meta approval; SMS from AWS to India needs **DLT registration**. | Demo on **Telegram** (free bot API, voice notes, location sharing). Writeup states the production path: WhatsApp Business / Twilio and IVR missed-call sign-up. Optional: Twilio WhatsApp sandbox if time allows. |
| 8 | **Literacy and language.** | **Voice-first in Hindi** (Amazon Polly has Hindi voices; Marathi/Punjabi are not in Polly, so those get translated text via Amazon Translate). Buttons, not typing. |
| 9 | **Is the advice doable?** Farm power in Punjab/Haryana is often **night-only** and rationed. ([Tribune](https://www.tribuneindia.com/news/punjab/sufficient-power-supply-farmers-elated-521330)) | Ask the farmer's power/irrigation window at sign-up; send the alert **by 17:00** so it can be acted on; offer non-irrigation options from IMD/ICAR (cover nurseries, spray). **Never recommend burning for smoke** (air pollution). |
| 10 | **Liability.** Crop advice can cause harm. | Only quote IMD/ICAR-published actions with the source; "not an official IMD warning" on every message; no doses beyond the published text. |
| 11 | **Demo: no live demo, ≤ 3-minute video, judges in cities.** | Use the **real forecast during 17–20 Dec** (peak frost season in the north) plus a **replay of a real past frost night** for one district, then the backtest numbers. |
| 12 | **"Who is the real person?"** (criterion 1) and a Mumbai student pitching farmers. | Persona grounded in sources (a mustard farmer near Bharatpur/Sri Ganganagar). If possible, one real conversation with a farmer or a KVK/AMFU person before 17 Dec (talking is research, allowed). |
| 13 | **AWS usage must be visible in the video.** | Show the Step Functions run, DynamoDB items, Polly audio, CloudWatch logs on screen. |
| 14 | **Scope creep** ("one feature that runs beats five"). | Must-have loop: sign up → nightly risk → Hindi voice alert → morning feedback → backtest page. Everything else is stretch. |
| 15 | **Repo history must match event dates**; pre-built code disqualifies the team. | `git init` at 08:00 IST 17 Dec with `planning/` excluded via `.git/info/exclude`, so these notes never enter the history; list AI coding tools in the writeup. |
| 16 | **Open-Meteo terms.** Free for non-commercial use, 10k calls/day, **CC BY 4.0 attribution**. | Batch many points per request, cache per grid cell, attribution on the dashboard and in the writeup. |
| 17 | **Hindsight in the backtest** (found 7 Dec). Open-Meteo's Historical Forecast API stitches the first hours of each new run, so a night's values come from runs started after the 16:30 alert. Scoring on it would overstate skill. | Live uses today's 00 UTC run; backtest uses the **Previous Runs API** (`*_previous_day1`, from Jan 2024); this winter uses the **Single Runs API** (from Apr 2026). Plan §5a. Cost: fewer tuning seasons. |
| 18 | **Model agreement mistaken for probability.** "2 of 3 models" is not "67 % chance". | Call it agreement; show measured hit rates per level from the backtest instead. |
| 19 | **"Field-level" overclaims.** | Say "your area, ≈ 25 km grid" everywhere; show the grid on the dashboard. |
| 20 | **Too many Musts for 4 days.** | Per-farm offset → Could; morning replies only stored; map → Should; `/why`, ensemble, WhatsApp, IVR, Punjabi voice stay stretch. |

## 6. Verdict

Paala is worth building, but **only as the honest, measured, voice-first version**. The idea itself is not new;
the edge is (a) an Indian rabi-frost backtest with real numbers, (b) Hindi voice push at the right hour, (c) a clean
AWS pipeline you can explain line by line, and (d) saying clearly what it cannot do.

## 7. To check before 17 Dec (research only, no project code)

1. NOAA GSOD / Meteostat: which frost-belt stations (Sri Ganganagar, Churu, Bikaner, Hisar, Bathinda, Amritsar,
   Agra, Gwalior, Bharatpur) have daily minimum temperature for Dec–Feb 2022-26.
2. Open-Meteo forecast vintage (plan §5a): exact meaning of `*_previous_day1`; which models (IFS 0.25, GFS, ICON)
   have temperature, dew point, cloud and wind in Previous Runs from Jan 2024; Single Runs 00 UTC availability for
   1–16 Dec 2026 at one frost-belt point; model names for India. Ensemble API variables (stretch only).
3. Polly Hindi voices available in ap-south-1 (expected: Aditi standard, Kajal neural) and the audio format Telegram
   `sendVoice` accepts.
4. AWS account with a **budget alarm**; Builder Center student verification (needed before the event for the
   fast-track); Bharat Builds registration and Winter Hacks check-in.
5. **Talk to one farmer or KVK / AMFU contact** (no longer optional): is a 5 PM alert early enough, is evening
   irrigation possible with their power hours, which crops and stages worry them.
6. Ask someone with farm knowledge to check the crop thresholds (CRIT table) and the Hindi advice text.

## 8. Second review (7 Dec 2026, another AI's assessment, checked where it mattered)

Deepesh pasted an assessment by another AI. What it said, and what we did with it:

**Verdict it gave:** a serious contender, not a sure winner. The idea is good enough; winning depends on showing
that predictions are trustworthy. Its scores (subjective): problem 8.5, originality 6.5, technical potential 9,
scientific readiness 5, 4-day execution readiness 5.5 (out of 10).

**Lessons it drew from earlier Bharat Builds winners** (names and details are from that review; only Suraksha was
confirmed by our own search, as the First Commit "Ship It" track winner,
[Builder Center](https://builder.aws.com/content/3K6LxdJtlqL9aB4rmjHJB0aMses/the-first-commit-of-our-hackathon-game-we-make-devs-aws-winners-of-ship-it-track)):

| Project (as reported) | What made it win | What Paala takes |
|---|---|---|
| Suraksha (elder-care companion) | Resolved a real conflict (parent's privacy vs children's worry); "most days it says nothing"; asks the parent before telling family | "Most nights Paala says nothing"; every alert shows evidence and uncertainty |
| Beacon Night Shift (voice on-call agent) | Narrow scope: a few failure types done fully, with dry run, approval, tests | One frost scenario that works beats many crops/languages that half work |
| CampusEvac (two-player evacuation sim) | The product *is* the demo | Show the farmer's phone getting the voice note, not a diagram |
| Vayu (personal air quality) | Labels each number's source; refuses advice on stale data; replays recorded days | Source labels, stale-data "not sure", labelled replay |
| Dhuaan (smoke arrival forecast, Env Hacks runner-up) | Historical replay using only data available at that time | Forecast vintage rule (§5 row 17, plan §5a) |

Our own search found several Env Hacks smoke-forecast projects on Builder Center (for example
[SmokeGuard](https://builder.aws.com/content/3KXCpxUTlHjekaegysdjIFcjn35/smokeguard-estimating-smoke-related-air-pollution-across-delhi-ncr)
and a ["smoke radar that warns two days early"](https://builder.aws.com/content/3KZ95zP5dqTw3x4QFfWg0Vqb15O/i-got-cooked-by-delhis-air-so-i-built-a-smoke-radar-that-warns-you-two-days-early)),
but none named Dhuaan in the results, so treat that name as unconfirmed.

**Adopted into the plan:**
1. **Forecast vintage** (the most important point, checked on Open-Meteo's docs 7 Dec): problem 17 above, plan §5a.
2. Model agreement ≠ probability (problem 18). 3. No "field-level" wording (problem 19). 4. Scope cuts
   (problem 20). 5. Backtest + labelled replay as the centrepiece, with a "why did Paala alert?" card. 6. Video
   never depends on a real frost night during the event. 7. Farmer/KVK conversation and an agronomy check moved
   from optional to required before 17 Dec (§7).

**Not adopted / already there:** keeping Hindi + Punjabi text (Deepesh asked for native languages; Punjabi voice
stays stretch, as before). The AWS chain it listed matches plan §2 already.

**Competitive position it stressed:** helada-app (closest), CropPulse (same tour: Open-Meteo + FAO-56 + Hindi Polly +
DynamoDB), smoke forecasters (same tour, North India, replay). Paala can't win by assembling "weather + farmer +
Hindi voice + AWS" again; the edge is the **as-issued, honest Indian backtest** and the rabi crop-stage logic.
