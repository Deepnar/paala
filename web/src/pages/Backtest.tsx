import { CalendarLegend, CalendarStrip } from "../components/CalendarStrip";
import { CompareBars } from "../components/CompareBars";
import { ReplayCard } from "../components/ReplayCard";
import { ScoreTable } from "../components/ScoreTable";
import { StatTiles } from "../components/StatTiles";
import type { EventKind, Results } from "../types";

const EVENTS: { key: EventKind; label: string }[] = [
  { key: "frost_risk", label: "Frost-risk nights (≤ 2 °C)" },
  { key: "frost", label: "Frost nights (≤ 0 °C)" },
];

type Props = { results: Results; event: EventKind; setEvent: (e: EventKind) => void };

export function Backtest({ results, event, setEvent }: Props) {
  const { meta } = results;
  const rows = results.pooled[event];
  const reanalysis = meta.truth_kinds.includes("reanalysis");

  return (
    <>
      <section aria-labelledby="scores-title" className="block">
        <div className="block-head">
          <div>
            <h2 id="scores-title">Did the warnings come true?</h2>
            <p className="muted">
              Every night scored against what was later observed. {rows.paala.events} events in {rows.paala.nights}{" "}
              nights.
            </p>
          </div>
          <fieldset className="segmented">
            <legend className="sr-only">Which nights count as an event</legend>
            {EVENTS.map((e) => (
              <label key={e.key}>
                <input
                  type="radio"
                  name="event"
                  value={e.key}
                  checked={event === e.key}
                  onChange={() => setEvent(e.key)}
                />
                <span>{e.label}</span>
              </label>
            ))}
          </fieldset>
        </div>

        <StatTiles s={rows.paala} />

        <h3 className="sub">Against two simple baselines</h3>
        <CompareBars rows={rows} />
        <p className="muted small">Bars show the score; the thin line over each bar is its 95% range from resampling whole weeks.</p>

        <details className="table-view">
          <summary>Show as a table</summary>
          <ScoreTable results={results} event={event} rows={rows} />
        </details>

        {reanalysis && <p className="note">{meta.reanalysis_note}</p>}
        <p className="muted small">Forecast used: {meta.forecast_vintage}.</p>
      </section>

      {results.replay && (
        <section aria-labelledby="replay-section" className="block">
          <h2 id="replay-section">The coldest night, replayed</h2>
          <ReplayCard replay={results.replay} crit={meta.crit_c} crop={meta.crop} />
        </section>
      )}

      <section aria-labelledby="cal-title" className="block">
        <div className="block-head">
          <div>
            <h2 id="cal-title">Night by night</h2>
            <p className="muted">One square per night: the Paala rule on frost-risk nights (≤ 2 °C).</p>
          </div>
          <CalendarLegend />
        </div>
        <div className="locs">
          {Object.entries(results.locations).map(([key, loc]) => (
            <CalendarStrip key={key} loc={loc} />
          ))}
        </div>
      </section>
    </>
  );
}
