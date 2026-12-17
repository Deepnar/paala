import { OUTCOME_LABEL } from "../format";
import type { LocationResult, Outcome } from "../types";

const ORDER: Outcome[] = ["hit", "miss", "false_alarm", "correct_negative"];

export function CalendarStrip({ loc }: { loc: LocationResult }) {
  const counts = Object.fromEntries(ORDER.map((o) => [o, loc.calendar.filter((d) => d.outcome === o).length]));
  return (
    <figure className="strip">
      <figcaption>
        <strong>{loc.name}</strong> <span className="muted">· truth: {loc.truth_source}</span>
      </figcaption>
      <ol className="days" aria-label={`${loc.name}, one square per night`}>
        {loc.calendar.map((d) => (
          <li key={d.date} className={`day ${d.outcome}`} title={`${d.date}: ${OUTCOME_LABEL[d.outcome]}`}>
            <span className="sr-only">
              {d.date}: {OUTCOME_LABEL[d.outcome]}
            </span>
          </li>
        ))}
      </ol>
      <p className="tally">
        {ORDER.map((o) => (
          <span key={o}>
            <i className={`swatch ${o}`} aria-hidden="true" /> {OUTCOME_LABEL[o]} {counts[o]}
          </span>
        ))}
      </p>
    </figure>
  );
}
