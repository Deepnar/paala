import { deg, OUTCOME_LABEL } from "../format";
import type { Replay } from "../types";

const LEVEL_TEXT = { NONE: "No warning", MEDIUM: "Frost risk: MEDIUM", HIGH: "Frost risk: HIGH" };

export function ReplayCard({ replay }: { replay: Replay }) {
  const coldest = replay.coldest_hour ? replay.coldest_hour.slice(11, 16) : null;
  const level = replay.not_sure ? "Not sure tonight" : LEVEL_TEXT[replay.level];
  return (
    <article className="replay" aria-labelledby="replay-title">
      <p className="badge">{replay.label}</p>
      <h3 id="replay-title">
        {replay.location}, night of {replay.night}
      </h3>
      <dl>
        <dt>What Paala would have said</dt>
        <dd className={`level ${replay.not_sure ? "unsure" : replay.level.toLowerCase()}`}>{level}</dd>
        <dt>Models agreeing</dt>
        <dd>
          {replay.models_agreeing} of {replay.models} forecast models
        </dd>
        <dt>Forecast low (air, median)</dt>
        <dd>{deg(replay.forecast_tmin_median_c)}</dd>
        <dt>Estimated crop-level low</dt>
        <dd>
          {deg(replay.ground_estimate_median_c)}
          {replay.clear_calm ? " (clear, calm night)" : ""}
        </dd>
        {coldest && (
          <>
            <dt>Coldest hour</dt>
            <dd>{coldest}</dd>
          </>
        )}
        <dt>What happened</dt>
        <dd>
          {deg(replay.observed_tmin_c)} observed ({replay.truth_source}): <strong>{OUTCOME_LABEL[replay.outcome]}</strong>
        </dd>
      </dl>
      <p className="muted small">Forecast used: {replay.forecast_vintage}.</p>
    </article>
  );
}
