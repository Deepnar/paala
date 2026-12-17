import { OUTCOME_LABEL } from "../format";
import type { LocationResult, Outcome } from "../types";

export const OUTCOMES: Outcome[] = ["hit", "miss", "false_alarm", "correct_negative"];
const WEEKDAYS = ["M", "T", "W", "T", "F", "S", "S"];

type Day = { date: string; outcome: Outcome };

function byMonth(days: Day[]) {
  const months = new Map<string, Day[]>();
  for (const d of days) {
    const key = d.date.slice(0, 7);
    if (!months.has(key)) months.set(key, []);
    months.get(key)!.push(d);
  }
  return [...months.entries()];
}

function monthName(key: string) {
  const [y, m] = key.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, 1)).toLocaleString("en", { month: "short", year: "numeric", timeZone: "UTC" });
}

// Monday = 1 ... Sunday = 7, as grid columns.
function column(date: string) {
  const [y, m, d] = date.split("-").map(Number);
  const dow = new Date(Date.UTC(y, m - 1, d)).getUTCDay();
  return dow === 0 ? 7 : dow;
}

function Month({ name, days }: { name: string; days: Day[] }) {
  const first = days[0].date;
  const [y, m] = first.split("-").map(Number);
  const offset = column(`${y}-${String(m).padStart(2, "0")}-01`) - 1;
  return (
    <div className="month">
      <p className="month-name">{monthName(name)}</p>
      <div className="month-grid" role="list" aria-label={monthName(name)}>
        {WEEKDAYS.map((w, i) => (
          <span key={i} className="weekday" aria-hidden="true">
            {w}
          </span>
        ))}
        {days.map((d) => {
          const dayOfMonth = Number(d.date.slice(8, 10));
          const row = Math.floor((dayOfMonth - 1 + offset) / 7) + 2;
          return (
            <span
              key={d.date}
              role="listitem"
              className={`cell ${d.outcome}`}
              style={{ gridColumn: column(d.date), gridRow: row }}
              title={`${d.date}: ${OUTCOME_LABEL[d.outcome]}`}
            >
              <span className="sr-only">
                {d.date}: {OUTCOME_LABEL[d.outcome]}
              </span>
            </span>
          );
        })}
      </div>
    </div>
  );
}

export function CalendarLegend() {
  return (
    <ul className="legend" aria-label="Legend">
      {OUTCOMES.map((o) => (
        <li key={o}>
          <i className={`swatch ${o}`} aria-hidden="true" /> {OUTCOME_LABEL[o]}
        </li>
      ))}
    </ul>
  );
}

export function CalendarStrip({ loc }: { loc: LocationResult }) {
  const count = (o: Outcome) => loc.calendar.filter((d) => d.outcome === o).length;
  return (
    <article className="loc">
      <header className="loc-head">
        <h3>{loc.name}</h3>
        <p className="muted small">checked against {loc.truth_source}</p>
      </header>
      <div className="months">
        {byMonth(loc.calendar).map(([key, days]) => (
          <Month key={key} name={key} days={days} />
        ))}
      </div>
      <dl className="loc-tally">
        {OUTCOMES.map((o) => (
          <div key={o}>
            <dt>
              <i className={`swatch ${o}`} aria-hidden="true" /> {OUTCOME_LABEL[o]}
            </dt>
            <dd>{count(o)}</dd>
          </div>
        ))}
      </dl>
    </article>
  );
}
