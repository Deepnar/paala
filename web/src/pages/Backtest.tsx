import { useState } from "react";
import { CalendarStrip } from "../components/CalendarStrip";
import { ReplayCard } from "../components/ReplayCard";
import { ScoreTable } from "../components/ScoreTable";
import type { EventKind, Results } from "../types";

export function Backtest({ results }: { results: Results }) {
  const [event, setEvent] = useState<EventKind>("frost_risk");
  const { meta } = results;
  const seasons = meta.seasons.map(([a, b]) => `${a} to ${b}`).join(", ");
  const reanalysis = meta.truth_kinds.includes("reanalysis");

  return (
    <>
      <section aria-labelledby="scores-title">
        <h2 id="scores-title">Did the warnings come true?</h2>
        <p>
          Every night in {seasons}, scored against what was later observed. Split: <strong>{meta.split}</strong>, crop:{" "}
          {meta.crop}. Ranges are 95% intervals from resampling whole weeks.
        </p>
        <fieldset className="toggle">
          <legend>Event</legend>
          {(["frost_risk", "frost"] as EventKind[]).map((k) => (
            <label key={k}>
              <input type="radio" name="event" value={k} checked={event === k} onChange={() => setEvent(k)} />{" "}
              {k === "frost_risk" ? "Frost-risk night (≤ 2 °C)" : "Frost night (≤ 0 °C)"}
            </label>
          ))}
        </fieldset>
        <ScoreTable results={results} event={event} rows={results.pooled[event]} />
        {reanalysis && <p className="note">{meta.reanalysis_note}</p>}
        <p className="muted small">Forecast used: {meta.forecast_vintage}.</p>
      </section>

      {results.replay && (
        <section aria-labelledby="replay-section">
          <h2 id="replay-section">The coldest night, replayed</h2>
          <ReplayCard replay={results.replay} />
        </section>
      )}

      <section aria-labelledby="cal-title">
        <h2 id="cal-title">Night by night</h2>
        <p className="muted">One square per night for the Paala rule on frost-risk nights.</p>
        {Object.entries(results.locations).map(([key, loc]) => (
          <CalendarStrip key={key} loc={loc} />
        ))}
      </section>
    </>
  );
}
