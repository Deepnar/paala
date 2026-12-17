import { ci, METHOD_LABEL, pct } from "../format";
import type { EventKind, Method, MethodSummary, Results } from "../types";

const METHODS: Method[] = ["paala", "baseline_tmin4", "persistence"];

type Props = { results: Results; event: EventKind; rows: Record<Method, MethodSummary> };

export function ScoreTable({ results, event, rows }: Props) {
  const any = rows.paala;
  return (
    <table className="scores">
      <caption>
        {results.meta.event_definitions[event]} · {any.events} events in {any.nights} nights
      </caption>
      <thead>
        <tr>
          <th scope="col">Method</th>
          <th scope="col" title="Probability of detection: share of frost nights that were warned">
            Caught (POD)
          </th>
          <th scope="col" title="False alarm ratio: share of warnings that were not followed by frost">
            False alarms (FAR)
          </th>
          <th scope="col" title="Critical success index: hits / (hits + misses + false alarms)">
            CSI
          </th>
          <th scope="col">Warnings</th>
        </tr>
      </thead>
      <tbody>
        {METHODS.map((m) => {
          const s = rows[m];
          return (
            <tr key={m} className={m === "paala" ? "ours" : undefined}>
              <th scope="row">{METHOD_LABEL[m]}</th>
              <td>
                <span className="num">{pct(s.pod.value)}</span> <span className="ci">{ci(s.pod.ci95)}</span>
              </td>
              <td>
                <span className="num">{pct(s.far.value)}</span> <span className="ci">{ci(s.far.ci95)}</span>
              </td>
              <td>
                <span className="num">{pct(s.csi.value)}</span> <span className="ci">{ci(s.csi.ci95)}</span>
              </td>
              <td className="num">{s.warnings}</td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
