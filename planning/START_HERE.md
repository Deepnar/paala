# START HERE: Paala (Winter Hacks 2026)

Everything a new Claude session (or you) needs, in one file. Then read the two planning docs next to it
(`PAALA_RESEARCH.md`, `PAALA_PLAN.md`). This file is `~/Programs/paala/planning/START_HERE.md`.

## Who and why

- **Deepesh Sonar**, 3rd-year B.E. Computer Engineering, TCET Mumbai, **graduating 2028** (eligible for the Amazon
  fast-track: up to 10 students from top projects skip Amazon's screening round for a 6-month internship or
  full-time interview; not guaranteed).
- Strongest language: **Python**. TypeScript/React: limited (keep the frontend simple). Linux (CachyOS), Docker,
  FastAPI, PostgreSQL, PyTorch. **New to AWS.** Built ICE (LLM memory system) and LSREP (an evaluation protocol,
  arXiv:2609.16730), so evaluation and honest measurement are his strengths.
- Goal for this event: a working, explainable project + a strong 3-minute video, good enough for the fast-track list.
  He must be able to explain every design choice in an Amazon interview.

## The event (official rules, read 6 Dec)

- **Winter Hacks**, WeMakeDevs × AWS Builder Center (Bharat Builds tour, event 03). Online.
  **Thu 17 Dec 08:00 IST → Sun 20 Dec 23:59 IST.** Rules: https://www.wemakedevs.org/aws/winter/rules
- **Open theme**, must use **AWS services or an AWS open-source project**, and the **video must show it**.
- **Project must be started during the event.** Old projects (even rewritten) are disqualified; the repo history is
  checked. Planning, learning and practice before are fine. Libraries/APIs allowed with credit.
- **AI coding tools allowed; list them in the writeup** (required by the rules).
- Submit: **public repo + demo video ≤ 3 min on YouTube (public/unlisted) + short writeup**. No live demo.
- Judging: idea & impact (real person), built on AWS, design & usability, execution ("one feature that runs beats
  five that almost do"), demo video.
- Team 1–4; Deepesh is solo unless he adds someone.
- New AWS account: up to **$200 free credits**; more on request from organisers.

## Decisions already made

- **Project: Paala (पाला = frost)** — nightly frost warning for each farmer's area (≈ 25 km grid, never "field-level")
  for rabi farmers in North India, Hindi voice, accuracy measured on past winters **using only forecasts that existed
  at 16:30 IST** (plan §5a). Chosen over a commute/weather idea because every piece of Paala's data is free,
  live during the event (frost season), and testable; the commute idea had no real ride/train/social data.
- **Delivery:** Telegram bot (demo) + website dashboard. WhatsApp/IVR = production path in the writeup.
- **Rules decide, AI only explains.** Python 3.12, AWS SAM, region ap-south-1. **No Rust** for this event.
- **One folder: `~/Programs/paala/`.** Planning notes are in `~/Programs/paala/planning/`. **No git until 08:00 IST
  on 17 Dec**; then `git init` there and add `planning/` to `.git/info/exclude`, so the notes never enter the public
  repo `paala` or its history.
- Related work to cite honestly: IMD GKMS/Meghdoot, helada-app (Mexico), FasalAlert.

## Pre-event checklist (before 17 Dec; no project code)

1. Register for the Bharat Builds tour (WeMakeDevs account) and **check in for Winter Hacks**.
2. AWS Builder Center profile + **student verification (SheerID)** — must be done before the event for the fast-track.
3. Create the AWS account (card entry is Deepesh's), set **Budgets alarms ($10, $50)**, install AWS CLI + SAM CLI.
4. Verify data: NOAA GSOD / Meteostat coverage for frost-belt stations; **Open-Meteo forecast vintage** (Previous Runs
   `*_previous_day1` meaning and coverage from Jan 2024; Single Runs 00 UTC for Dec 2026; plan §5a); model names for
   India; Polly Hindi voices in ap-south-1; Telegram `sendVoice` audio format.
5. **Required:** one conversation with a farmer or KVK person (is 5 PM early enough, power hours, crops), and someone
   with farm knowledge checks the crop thresholds and the Hindi advice text.
6. Finish the ETH SSRF application (due 16 Dec 13:00 CET) first.

## Registration and credits (Deepesh does these himself)

1. **WeMakeDevs account** → https://www.wemakedevs.org/aws → register for the **Bharat Builds tour** (once covers all events).
2. **AWS Builder Center profile** (an *AWS Builder ID*: a free community/learning login, **separate from an AWS account**; it can't run anything and costs nothing) → https://builder.aws.com → **verify student status (SheerID)** with TCET ID / fee
   receipt. Required *before* the event for the Amazon fast-track; the event page says it also unlocks Builder Center
   rewards.
3. **Check in for Winter Hacks** on https://www.wemakedevs.org/aws/winter (button "Check in"). Join the WeMakeDevs Discord.
4. **AWS account: Deepesh already has one with about $120–130 in credits (6 Dec) — use it.** Before 17 Dec check
   Billing → Credits (amount and **expiry date**) and whether the account is on the **Free plan** (it ends at 6 months
   or when credits run out; then it must be upgraded to a paid plan or it is closed). If credits expire before 20 Dec,
   upgrade first. For reference, a **new** account: the new sign-up flow (Sept 2026) gives **$100 credits at sign-up + up to $100 more** for
   trying key services, on a 6-month free plan; most new customers don't need a card (if asked, card entry is
   Deepesh's). If more is needed, the **Winter Hacks page has a credit-request form** from the organisers.
   ([AWS announcement](https://aws.amazon.com/about-aws/whats-new/2025/07/aws-free-tier-credits-month-free-plan))

## Giving a Claude session access to AWS (safely)

The session never sees keys. It runs the AWS CLI / SAM CLI on this laptop with whatever credentials Deepesh set up.
1. Root account: turn on **MFA**; don't use root day to day.
2. Create a hackathon admin user (IAM Identity Center is best; an IAM user with access keys is acceptable for 4 days).
3. In a terminal *yourself*: `aws configure sso` (or `aws configure`), region **ap-south-1**. Never paste keys in chat.
4. Install tools: `paru -S aws-cli-v2` and SAM CLI (`paru -S aws-sam-cli`, or `pipx install aws-sam-cli`); Docker is
   already installed.
5. **Budgets**: alarms at $10 and $50 (Billing → Budgets).
6. If `/why` uses Bedrock: request access to one model in the console first.
7. The session checks with `aws sts get-caller-identity` and must ask before any deploy that could cost money.

## WhatsApp (Meta Cloud API) — optional second channel

- Meta's WhatsApp Cloud API gives developers a **test number** that can message a few verified recipient numbers
  without business verification *(verify current limits)*. Needs a Meta developer account + an app.
- **Business-initiated messages (our evening alert) need an approved message template**; free-form text and audio are
  only allowed inside 24 h after the farmer last wrote. Design: send a **utility template** ("Frost risk tonight:
  {level} … [🔊 सुनें]") with a quick-reply button; tapping it opens the window, then the bot sends the Hindi voice note.
- India pricing (vendor sources, from 1 Oct 2026): utility ≈ ₹0.115/message, first 1,000 service replies a month
  free *(verify on Meta's page)*. Fine for a demo.
- **Plan:** Telegram is the build target (no approval risk). WhatsApp only after the Must list works, and only if a
  template gets approved quickly. Either way, say in the writeup that WhatsApp is the production channel.

## What the new session may still need to look up

Most background is in these three files. It should only search to **verify** these (listed in the research doc §7):
NOAA GSOD / Meteostat station coverage, Open-Meteo forecast vintage (Previous Runs / Single Runs, plan §5a), model names, Polly Hindi voices in
ap-south-1, Transcribe Punjabi modes, Bhashini / AI4Bharat Punjabi TTS access, Telegram `sendVoice` formats, WhatsApp test-number/template rules, and any change to the event rules.

## Working style Deepesh wants

- Explain design choices with reasons; he reviews. Be honest about limits; never inflate results.
- Don't publish, push or submit anything without his explicit OK.
- Keep scope tight; demo-ready beats feature-rich.

## Prompts to start a new Claude Code session

**Planning session (any day before 17 Dec), open in `~/Programs/paala/`:**
> Read planning/START_HERE.md, planning/PAALA_RESEARCH.md and planning/PAALA_PLAN.md. We are planning Paala for Winter Hacks
> (17–20 Dec). Do not write any project code and do not create the repo before 17 Dec 08:00 IST. Walk me through
> the plan section by section, ask me where a decision is mine, fix gaps in the plan files, and help me with the
> pre-event checklist (data checks, AWS setup steps). Do not run git init here before 17 Dec.

**Build session (17 Dec, 08:00 IST or later), open in `~/Programs/paala/`:**
> Read planning/START_HERE.md and both planning docs. It is now Winter Hacks time. Run git init here, add
> `planning/` to .git/info/exclude (never commit it), and build Paala following PAALA_PLAN.md, in the order of its
> build schedule. Respect the forecast-vintage rule (plan §5a).
> Must-list first; stretch only after the core loop is demoable. Explain each design choice briefly as we go, keep
> risk.py pure and tested, keep a running list of AI tools used for the writeup, and never push to GitHub or deploy
> anything costly without asking me.
