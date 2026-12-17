import type { Results, Tonight } from "./types";

// Real results are served as /results.json (or from VITE_RESULTS_URL once the API exists).
// Until then the synthetic sample file is shown, with a banner saying so.
const RESULTS_URL = import.meta.env.VITE_RESULTS_URL ?? "/results.json";
const SAMPLE_URL = "/sample-results.json";

async function getJson<T>(url: string): Promise<T | null> {
  const res = await fetch(url);
  if (!res.ok || !res.headers.get("content-type")?.includes("json")) return null;
  return (await res.json()) as T;
}

export async function loadResults(): Promise<Results> {
  const real = await getJson<Results>(RESULTS_URL).catch(() => null);
  if (real) return real;
  const sample = await getJson<Results>(SAMPLE_URL);
  if (!sample) throw new Error("No backtest results found.");
  return { ...sample, meta: { ...sample.meta, sample: true } };
}

// Tonight's map comes from the nightly run (/tonight.json, later the API); until then a synthetic night is shown.
const TONIGHT_URL = import.meta.env.VITE_TONIGHT_URL ?? "/tonight.json";
const SAMPLE_TONIGHT_URL = "/sample-tonight.json";

export async function loadTonight(): Promise<Tonight> {
  const real = await getJson<Tonight>(TONIGHT_URL).catch(() => null);
  if (real) return real;
  const sample = await getJson<Tonight>(SAMPLE_TONIGHT_URL);
  if (!sample) throw new Error("No map for tonight yet.");
  return { ...sample, meta: { ...sample.meta, sample: true } };
}
