import { useEffect, useState } from "react";
import { loadTonight } from "../api";
import { RISK_LABEL, type RiskKey, RiskMap, riskKey } from "../components/RiskMap";
import { deg } from "../format";
import type { Tonight as TonightData } from "../types";

const ORDER: RiskKey[] = ["high", "medium", "unsure", "none"];

function nightLabel(iso: string) {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString("en-IN", {
    weekday: "long",
    day: "numeric",
    month: "long",
    timeZone: "UTC",
  });
}

export function Tonight() {
  const [data, setData] = useState<TonightData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadTonight().then(setData, (e: Error) => setError(e.message));
  }, []);

  if (error) return <p className="note">Could not load tonight's map: {error}</p>;
  if (!data) return <p className="muted">Loading…</p>;

  const counts = Object.fromEntries(ORDER.map((k) => [k, data.cells.filter((c) => riskKey(c) === k).length]));
  const byCell = new Map(data.cells.map((c) => [c.cell_id, c]));
  const towns = (data.towns ?? [])
    .map((t) => ({ ...t, cell: byCell.get(t.cell_id) }))
    .filter((t) => t.cell)
    .sort((a, b) => ORDER.indexOf(riskKey(a.cell!)) - ORDER.indexOf(riskKey(b.cell!)) || a.name.localeCompare(b.name));

  return (
    <>
      {data.meta.sample && (
        <p className="banner" role="status">
          <strong>Sample night</strong>
          <span>{data.meta.note}</span>
        </p>
      )}
      <section aria-labelledby="tonight-title" className="block">
        <div className="block-head">
          <div>
            <h2 id="tonight-title">
              {data.meta.sample ? "Sample night (made-up data)" : `Tonight, ${nightLabel(data.meta.night)}`}
            </h2>
            <p className="muted">
              Frost risk for {data.meta.crop} in each forecast cell (about 25 km). Paala warns about an area, never an
              exact field.
            </p>
          </div>
          <ul className="legend" aria-label="Legend">
            {ORDER.map((k) => (
              <li key={k}>
                <i className={`swatch rc-${k}`} aria-hidden="true" /> {RISK_LABEL[k]} <span className="muted">({counts[k]})</span>
              </li>
            ))}
          </ul>
        </div>
        <RiskMap data={data} />
        <p className="muted small">
          Hover a square for its numbers. No farms are shown: the map is built from forecast cells only.
        </p>
      </section>

      {towns.length > 0 && (
        <section aria-labelledby="towns-title" className="block">
          <h2 id="towns-title">Town by town</h2>
          <div className="table-wrap">
            <table className="scores">
              <thead>
                <tr>
                  <th scope="col">Town</th>
                  <th scope="col">Tonight</th>
                  <th scope="col">Forecast low</th>
                  <th scope="col">Crop level</th>
                  <th scope="col">Models seeing frost</th>
                </tr>
              </thead>
              <tbody>
                {towns.map((t) => {
                  const c = t.cell!;
                  const k = riskKey(c);
                  return (
                    <tr key={t.name}>
                      <th scope="row">{t.name}</th>
                      <td>
                        <i className={`swatch rc-${k}`} aria-hidden="true" /> {RISK_LABEL[k]}
                      </td>
                      <td>{deg(c.tmin_c)}</td>
                      <td>{deg(c.ground_c)}</td>
                      <td>
                        {c.agreeing} of {c.n_models}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}
      <p className="muted small">
        {data.meta.sample
          ? "Made-up numbers for showing the map. The live page uses the 00 UTC run of the same day, ready by about 10:30 IST."
          : `Forecast: the 00 UTC run of ${data.meta.night}, ready by about 10:30 IST.`}{" "}
        {data.meta.attribution}.
      </p>
    </>
  );
}
