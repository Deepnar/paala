import { OUTCOME_LABEL } from "../format";
import type { LocationResult, Outcome } from "../types";

export const OUTCOMES: Outcome[] = ["hit", "miss", "false_alarm", "correct_negative"];
const WEEKDAYS = ["M", "T", "W", "T", "F", "S", "S"];

type Cell = Outcome | "no_data";
type Day = { date: string; outcome: Cell };

const NO_DATA_LABEL = "No data that night";
const label = (c: Cell) => (c === "no_data" ? NO_DATA_LABEL : OUTCOME_LABEL[c]);

function isoDays(start: string, end: string): string[] {
  const out: string[] = [];
  const [ys, ms, ds] = start.split("-").map(Number);
  const [ye, me, de] = end.split("-").map(Number);
  const last = Date.UTC(ye, me - 1, de);
  for (let t = Date.UTC(ys, ms - 1, ds); t <= last; t += 86_400_000) {
    out.push(new Date(t).toISOString().slice(0, 10));
  }
  return out;
}

// Every night in the seasons, so nights without an observation or forecast show as "no data", not a gap.
function allNights(loc: LocationResult, seasons: [string, string][]): Day[] {
  const scored = new Map(loc.calendar.map((d) => [d.date, d.outcome]));
  const dates = seasons.flatMap(([s, e]) => isoDays(s, e));
  return dates.map((date) => ({ date, outcome: scored.get(date) ?? "no_data" }));
}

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
              title={`${d.date}: ${label(d.outcome)}`}
            >
              <span className="sr-only">
                {d.date}: {label(d.outcome)}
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
      <li>
        <i className="swatch no_data" aria-hidden="true" /> {NO_DATA_LABEL}
      </li>
    </ul>
  );
}

export function CalendarStrip({ loc, seasons }: { loc: LocationResult; seasons: [string, string][] }) {
  const days = allNights(loc, seasons);
  const count = (c: Cell) => days.filter((d) => d.outcome === c).length;
  const missing = count("no_data");
  return (
    <article className="loc">
      <header className="loc-head">
        <h3>{loc.name}</h3>
        <p className="muted small">checked against {loc.truth_source}</p>
      </header>
      <div className="months">
        {byMonth(days).map(([key, days]) => (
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
        {missing > 0 && (
          <div>
            <dt>
              <i className="swatch no_data" aria-hidden="true" /> No data
            </dt>
            <dd>{missing}</dd>
          </div>
        )}
      </dl>
    </article>
  );
}
