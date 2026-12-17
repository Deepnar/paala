import { ci, pct } from "../format";
import type { MethodSummary } from "../types";

// Paala's three headline scores, each with the counts it is computed from.
export function StatTiles({ s }: { s: MethodSummary }) {
  const c = s.counts;
  const tiles = [
    {
      label: "Frost nights caught",
      value: pct(s.pod.value),
      range: ci(s.pod.ci95),
      detail: `${c.hits} of ${s.events} frost nights had a warning`,
      hint: "Higher is better",
    },
    {
      label: "Warnings that were false alarms",
      value: pct(s.far.value),
      range: ci(s.far.ci95),
      detail: `${c.false_alarms} of ${s.warnings} warnings had no frost`,
      hint: "Lower is better",
    },
    {
      label: "Overall score (CSI)",
      value: pct(s.csi.value),
      range: ci(s.csi.ci95),
      detail: `${c.hits} hits, ${c.misses} misses, ${c.false_alarms} false alarms`,
      hint: "Higher is better",
    },
  ];
  return (
    <ul className="tiles" aria-label="Paala's scores">
      {tiles.map((t) => (
        <li key={t.label} className="tile">
          <p className="tile-label">{t.label}</p>
          <p className="tile-value">{t.value}</p>
          <p className="tile-range">{t.range ? `95% range ${t.range}` : "range not available"}</p>
          <p className="tile-detail">{t.detail}</p>
          <p className="tile-hint">{t.hint}</p>
        </li>
      ))}
    </ul>
  );
}
