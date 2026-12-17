import { EVENT_NOUN, METHOD_LABEL, pct } from "../format";
import type { EventKind, Method, MethodSummary } from "../types";

const METHODS: Method[] = ["paala", "baseline_tmin4", "persistence"];
const METRICS = [
  { key: "pod", title: "caught", hint: "higher is better" },
  { key: "far", title: "False alarms", hint: "lower is better" },
  { key: "csi", title: "Overall score (CSI)", hint: "higher is better" },
] as const;

// One small panel per score. Paala is the accent bar, the two baselines are grey for context.
// Every value is printed beside its bar; the whisker is the 95% week-block range.
export function CompareBars({ rows, event }: { rows: Record<Method, MethodSummary>; event: EventKind }) {
  const noun = EVENT_NOUN[event];
  return (
    <div className="compare">
      {METRICS.map((m) => (
        <figure key={m.key} className="panel">
          <figcaption>
            <span className="panel-title">
              {m.key === "pod" ? `${noun[0].toUpperCase()}${noun.slice(1)} caught` : m.title}
            </span> <span className="muted small">{m.hint}</span>
          </figcaption>
          <ul className="bars">
            {METHODS.map((meth) => {
              const sc = rows[meth][m.key];
              const v = sc.value ?? 0;
              const label = `${METHOD_LABEL[meth]}: ${pct(sc.value)}${
                sc.ci95 ? `, 95% range ${pct(sc.ci95[0])} to ${pct(sc.ci95[1])}` : ""
              }`;
              return (
                <li key={meth} className={meth === "paala" ? "bar-row ours" : "bar-row"} aria-label={label}>
                  <span className="bar-name" aria-hidden="true">
                    {METHOD_LABEL[meth]}
                  </span>
                  <span className="bar-track" aria-hidden="true" title={label}>
                    {sc.value != null && <span className="bar-fill" style={{ width: `${v * 100}%` }} />}
                    {sc.ci95 && (
                      <span
                        className="bar-ci"
                        style={{ left: `${sc.ci95[0] * 100}%`, width: `${(sc.ci95[1] - sc.ci95[0]) * 100}%` }}
                      />
                    )}
                  </span>
                  <span className="bar-value" aria-hidden="true">
                    {pct(sc.value)}
                  </span>
                </li>
              );
            })}
          </ul>
        </figure>
      ))}
    </div>
  );
}
