# Architecture

Everything runs in one AWS SAM stack in ap-south-1 (Mumbai). Nothing here is deployed by default.

```mermaid
flowchart LR
    farmer([Farmer on Telegram])
    tg[Telegram Bot API]
    om[(Open-Meteo<br/>ECMWF, GFS, ICON)]

    subgraph aws [AWS, ap-south-1]
        api[HTTP API]
        bot[Bot function<br/>sign-up, /why, /stop]
        apifn[API function<br/>tonight, backtest]
        sched1[[EventBridge Scheduler<br/>16:30 IST]]
        sched2[[EventBridge Scheduler<br/>07:30 IST]]
        subgraph sfn [Step Functions: nightly run]
            plan[List cells] --> fetch[Fetch and score<br/>one per forecast cell] --> notify[Notify] --> sum[Summarise]
        end
        morning[Morning follow-up]
        polly[Amazon Polly<br/>Kajal, Hindi]
        ddb[(DynamoDB<br/>farms, forecasts,<br/>alerts, feedback)]
        s3[(S3<br/>voice notes,<br/>tonight and backtest JSON)]
        ssm[(SSM Parameter Store<br/>bot token, webhook secret)]
    end

    web[Dashboard<br/>Vite + React]

    farmer <--> tg
    tg -- webhook --> api --> bot
    bot --> ddb
    sched1 --> plan
    fetch --> om
    fetch --> ddb
    notify --> polly --> s3
    notify --> tg
    notify --> ddb
    sum --> s3
    sched2 --> morning --> tg
    morning --> ddb
    bot -. reads .-> ssm
    notify -. reads .-> ssm
    web --> api --> apifn --> s3
```

## One night, step by step

1. **16:30 IST.** The scheduler starts the nightly run. *List cells* finds every forecast grid cell (about 25 km)
   with at least one signed-up farm, so each area is fetched once however many farms it has.
2. **Fetch and score** reads the three models from Open-Meteo for each cell and applies the rules in
   `src/common/risk.py`: each model's warm bias off, colder on clear and calm nights, then the agreement count.
3. **Notify** decides per farm: is the crop in a frost-sensitive stage, has it had an alert tonight or three this
   week. When it sends, it builds the message in the farm's language, adds the area's track record, makes the voice
   note with Polly (cached in S3 by its text, so one area's identical notes are made once) and sends both.
4. **Summarise** writes tonight's map and counts to S3 for the dashboard.
5. **07:30 IST.** The morning follow-up asks each farm that was warned whether it saw frost. The yes and no answers
   become the area's track record line in the next alert.

## Where the code is

| Piece | File |
|---|---|
| Rules | `src/common/risk.py`, `src/common/config.py` |
| Messages (hi, pa, en) | `src/common/messages.py`, `src/common/bot_text.py`, `src/common/why.py` |
| Alert caps | `src/common/alerts.py` |
| Lambda handlers | `src/handlers/` |
| State machine | `statemachine/nightly.asl.json` |
| Stack | `template.yaml` |
| Backtest | `src/backtest/` (see [backtest.md](backtest.md)) |
| Dashboard | `web/` |
