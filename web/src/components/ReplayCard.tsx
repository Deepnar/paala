import { deg, OUTCOME_LABEL } from "../format";
import type { Replay, ReplayModel } from "../types";

const MODEL_LABEL: Record<string, string> = {
  ecmwf_ifs025: "ECMWF (Europe)",
  gfs_seamless: "GFS (USA)",
  icon_seamless: "ICON (Germany)",
};

// The /why breakdown for the replayed night: one row per model, the same numbers the rule used.
function ModelTable({ rows, crit }: { rows: ReplayModel[]; crit: number }) {
  return (
    <table className="scores models">
      <caption>Each forecast model, as Paala scored it (frost at the crop means {deg(crit)} or lower)</caption>
      <thead>
        <tr>
          <th scope="col">Model</th>
          <th scope="col">Air low, bias taken off</th>
          <th scope="col">Cloud</th>
          <th scope="col">Wind</th>
          <th scope="col">Estimated at the crop</th>
          <th scope="col">Frost?</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((m) => (
          <tr key={m.model}>
            <th scope="row">{MODEL_LABEL[m.model] ?? m.model}</th>
            <td>{deg(m.tmin_c)}</td>
            <td>{m.cloud_pct}%</td>
            <td>{m.wind_ms.toFixed(1)} m/s</td>
            <td>{deg(m.ground_c)}</td>
            <td>{m.frost ? "Yes" : "No"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

const LEVEL_TEXT = { NONE: "No warning", MEDIUM: "Frost risk: MEDIUM", HIGH: "Frost risk: HIGH" };

type Point = { label: string; value: number; kind: "forecast" | "ground" | "observed" };

// The three temperatures of the night on one shared °C scale, with the crop's damage point as a reference line.
function TempScale({ points, crit, crop }: { points: Point[]; crit: number; crop: string }) {
  const all = [...points.map((p) => p.value), crit];
  const lo = Math.floor(Math.min(...all)) - 1;
  const hi = Math.ceil(Math.max(...all)) + 1;
  const x = (v: number) => ((v - lo) / (hi - lo)) * 100;
  const step = hi - lo > 8 ? 2 : 1;
  const ticks: number[] = [];
  for (let t = Math.ceil(lo / step) * step; t <= hi; t += step) ticks.push(t);
  return (
    <figure className="tscale" aria-label="Temperatures of the night on one scale">
      <div className="tscale-plot">
        <div className="tscale-overlay" aria-hidden="true">
          <span className="tscale-ref" style={{ left: `${x(crit)}%` }}>
            <span className="tscale-ref-label">
              {crop} damage point {deg(crit)}
            </span>
          </span>
        </div>
        {points.map((p) => (
          <div key={p.kind} className="tscale-row">
            <span className="tscale-name">{p.label}</span>
            <span className="tscale-track">
              <span
                className={`tscale-dot ${p.kind}${x(p.value) > 70 ? " flip" : ""}`}
                style={{ left: `${x(p.value)}%` }}
              >
                <span className="tscale-val">{deg(p.value)}</span>
              </span>
            </span>
          </div>
        ))}
        <div className="tscale-axis" aria-hidden="true">
          <span />
          <span className="tscale-ticks">
            {ticks.map((t) => (
              <span key={t} style={{ left: `${x(t)}%` }}>
                {t}°
              </span>
            ))}
          </span>
        </div>
      </div>
    </figure>
  );
}

export function ReplayCard({ replay, crit, crop }: { replay: Replay; crit: number; crop: string }) {
  const titleId = `replay-title-${replay.role ?? "coldest"}`;
  const coldest = replay.coldest_hour ? replay.coldest_hour.slice(11, 16) : null;
  const level = replay.not_sure ? "Not sure tonight" : LEVEL_TEXT[replay.level];
  const levelClass = replay.not_sure ? "unsure" : replay.level.toLowerCase();
  const points: Point[] = [];
  if (replay.forecast_tmin_median_c != null)
    points.push({ label: "Forecast air low", value: replay.forecast_tmin_median_c, kind: "forecast" });
  if (replay.ground_estimate_median_c != null)
    points.push({ label: "Estimated at crop level", value: replay.ground_estimate_median_c, kind: "ground" });
  points.push({ label: "Observed low", value: replay.observed_tmin_c, kind: "observed" });

  return (
    <article className="replay" aria-labelledby={titleId}>
      <header className="replay-head">
        <p className="badge">{replay.label}</p>
        <h3 id={titleId}>
          {replay.title ? `${replay.title}: ` : ""}
          {replay.location}, night of {replay.night}
        </h3>
      </header>

      <div className="replay-body">
        <div className="verdict">
          <p className="muted small">What Paala would have said</p>
          <p className={`level-chip ${levelClass}`}>{level}</p>
          <p className="agree">
            <strong>
              {replay.models_agreeing} of {replay.models}
            </strong>{" "}
            forecast models agreed
          </p>
          <p className="outcome">
            <i className={`swatch ${replay.outcome === "quiet" ? "correct_negative" : replay.outcome}`} aria-hidden="true" />{" "}
            {OUTCOME_LABEL[replay.outcome]}
          </p>
        </div>
        {points.length > 0 && <TempScale points={points} crit={crit} crop={crop} />}
      </div>

      <dl className="facts">
        <div>
          <dt>Forecast low (air, median)</dt>
          <dd>{deg(replay.forecast_tmin_median_c)}</dd>
        </div>
        <div>
          <dt>Estimated crop-level low</dt>
          <dd>
            {deg(replay.ground_estimate_median_c)}
            {replay.clear_calm ? " (clear, calm night)" : ""}
          </dd>
        </div>
        {coldest && (
          <div>
            <dt>Coldest hour</dt>
            <dd>{coldest}</dd>
          </div>
        )}
        <div>
          <dt>Observed low</dt>
          <dd>
            {deg(replay.observed_tmin_c)} ({replay.truth_source})
          </dd>
        </div>
      </dl>
      {replay.per_model && replay.per_model.length > 0 && <ModelTable rows={replay.per_model} crit={crit} />}
      {replay.alert_text && (
        <div className="alert-text">
          <p className="muted small">The message Paala would have sent that evening</p>
          <blockquote lang="hi">{replay.alert_text.hi}</blockquote>
          <blockquote lang="en">{replay.alert_text.en}</blockquote>
        </div>
      )}
      <p className="muted small">Forecast used: {replay.forecast_vintage}.</p>
    </article>
  );
}
