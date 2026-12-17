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

function joinNames(names: string[]) {
  return names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`;
}

function reanalysisNote(names: string[], total: number) {
  if (names.length === total) {
    return "Every town here is checked against ERA5 reanalysis, not a weather station, so these scores show agreement with reanalysis rather than forecast skill.";
  }
  const one = names.length === 1;
  return `${joinNames(names)} ${one ? "has" : "have"} no weather station within 40 km, so ${
    one ? "it is" : "they are"
  } checked against ERA5 reanalysis instead. Those scores show agreement with reanalysis rather than forecast skill. The other towns use a station.`;
}

type Props = { results: Results; event: EventKind; setEvent: (e: EventKind) => void };

export function Backtest({ results, event, setEvent }: Props) {
  const { meta } = results;
  const rows = results.pooled[event];
  const locs = Object.values(results.locations);
  const replays = results.replays ?? (results.replay ? [results.replay] : []);
  const period = meta.seasons.map(([a, b]) => `${a} to ${b}`).join(" and ");
  const heldOut = meta.split === "test";
  const onReanalysis = locs.filter((l) => l.truth_source.startsWith("reanalysis")).map((l) => l.name);

  return (
    <>
      <section aria-labelledby="scores-title" className="block">
        <div className="block-head">
          <div>
            <h2 id="scores-title">Did the warnings come true?</h2>
            <p className="muted">
              {heldOut
                ? `Held-out winter, ${period}: scored once, with the rules frozen beforehand. `
                : `Tuning winters, ${period}. `}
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

        <StatTiles s={rows.paala} event={event} />

        <h3 className="sub">Against two simple baselines</h3>
        <CompareBars rows={rows} event={event} />
        <p className="muted small">Bars show the score; the thin line over each bar is its 95% range from resampling whole weeks.</p>

        <details className="table-view">
          <summary>Show as a table</summary>
          <ScoreTable results={results} event={event} rows={rows} />
        </details>

        {onReanalysis.length > 0 && <p className="note">{reanalysisNote(onReanalysis, locs.length)}</p>}
        <p className="muted small">Forecast used: {meta.forecast_vintage}.</p>
      </section>

      {replays.length > 0 && (
        <section aria-labelledby="replay-section" className="block">
          <h2 id="replay-section">Past nights, replayed</h2>
          <p className="muted">
            Run through the same code with only the forecast known by that evening. One night Paala got right and the
            coldest night of the period, whether Paala caught it or not.
          </p>
          {replays.map((r) => (
            <ReplayCard key={`${r.role}-${r.night}`} replay={r} crit={meta.crit_c} crop={meta.crop} />
          ))}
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
            <CalendarStrip key={key} loc={loc} seasons={meta.seasons} />
          ))}
        </div>
      </section>
    </>
  );
}
