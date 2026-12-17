import RULES from "../rules.json";

const STEPS = [
  {
    title: "Three forecasts",
    text: "Each evening Paala takes the latest run of three forecast models (ECMWF, GFS, ICON) for your area.",
  },
  {
    title: "The coldest hours",
    text: `It looks at the ${RULES.cold_hours} coldest hours of the night, and whether the sky is clear and the wind calm (under ${RULES.clear_wind_ms} m/s).`,
  },
  {
    title: "Down to the crop",
    text: `First it takes off each model's usual warm bias. On clear, calm nights the crop can get about ${RULES.offset_clear_c} °C colder than the air the forecast describes, so Paala lowers its estimate by that much, and by half as much on partly clear nights.`,
  },
  {
    title: "Agree or say so",
    text: `If most models put your crop below its damage point, it sends a HIGH warning. If one does, MEDIUM. If the models disagree by more than ${RULES.not_sure_spread_c} °C or the only forecast run is more than ${RULES.max_run_lag_h} hours older than that day's usual one, it says it is not sure.`,
  },
  {
    title: "Few messages",
    text: `At most ${RULES.max_alerts_per_night} message a night and ${RULES.max_alerts_per_week} a week (a HIGH night can go over the weekly limit), so the warnings stay worth reading.`,
  },
];

export function About({ attribution }: { attribution: string }) {
  return (
    <>
      <section aria-labelledby="how" className="block">
        <h2 id="how">How Paala decides</h2>
        <ol className="steps">
          {STEPS.map((s) => (
            <li key={s.title}>
              <h3>{s.title}</h3>
              <p>{s.text}</p>
            </li>
          ))}
        </ol>
        <p className="note calm">
          The advice is the IMD guidance for frost nights: a light irrigation in the evening. If rain is expected, it says
          to skip irrigation.
        </p>
      </section>

      <div className="two-col">
        <section aria-labelledby="limits" className="card">
          <h2 id="limits">What it can't do</h2>
          <ul>
            <li>It is not an official IMD warning.</li>
            <li>"3 of 3 models agree" is agreement, not a probability.</li>
            <li>The forecast grid is about 25 km wide, so a low patch of a farm can be colder than Paala thinks.</li>
            <li>
              Where the check uses reanalysis (ERA5) instead of a weather station, the score shows agreement with
              reanalysis, not true skill.
            </li>
          </ul>
        </section>

        <section aria-labelledby="related" className="card">
          <h2 id="related">Related work</h2>
          <ul>
            <li>IMD and the Gramin Krishi Mausam Sewa, with its Meghdoot app, publish district-level agro-advisories.</li>
            <li>helada-app sends frost alerts to maize farmers in Mexico.</li>
            <li>FasalAlert and other commercial apps send crop weather alerts in India.</li>
          </ul>
          <p>
            Paala's difference is a frost call for each night and each area (a forecast cell about 25 km wide), a
            voice message in Hindi, and a public, honest score of every past warning.
          </p>
        </section>
      </div>

      <section aria-labelledby="data" className="block">
        <h2 id="data">Data</h2>
        <p>{attribution}. Forecasts from ECMWF, NOAA GFS and DWD ICON through Open-Meteo.</p>
      </section>
    </>
  );
}
