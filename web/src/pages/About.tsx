const STEPS = [
  {
    title: "Three forecasts",
    text: "Each evening Paala takes the latest run of three forecast models (ECMWF, GFS, ICON) for your field.",
  },
  {
    title: "The coldest hours",
    text: "It looks at the six coldest hours of the night, and whether the sky is clear and the wind calm.",
  },
  {
    title: "Down to the crop",
    text: "On clear, calm nights the crop gets up to 3 °C colder than the air the forecast describes, so Paala lowers its estimate.",
  },
  {
    title: "Agree or say so",
    text: "If most models put your crop below its damage point, it sends a HIGH warning. If one does, MEDIUM. If the models disagree wildly or the data is old, it says it is not sure.",
  },
  {
    title: "Few messages",
    text: "At most one message a night and three a week, so the warnings stay worth reading.",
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
            <li>helada-app sends frost alerts to farmers in the Andes.</li>
            <li>FasalAlert and other commercial apps send crop weather alerts in India.</li>
          </ul>
          <p>
            Paala's difference is a per-field night forecast, a voice message in Hindi, and a public, honest score of
            every past warning.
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
