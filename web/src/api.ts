import type { Results } from "./types";

// Real results are served as /results.json (or from VITE_RESULTS_URL once the API exists).
// Until then the synthetic sample file is shown, with a banner saying so.
const RESULTS_URL = import.meta.env.VITE_RESULTS_URL ?? "/results.json";
const SAMPLE_URL = "/sample-results.json";

async function getJson(url: string): Promise<Results | null> {
  const res = await fetch(url);
  if (!res.ok || !res.headers.get("content-type")?.includes("json")) return null;
  return (await res.json()) as Results;
}

export async function loadResults(): Promise<Results> {
  const real = await getJson(RESULTS_URL).catch(() => null);
  if (real) return real;
  const sample = await getJson(SAMPLE_URL);
  if (!sample) throw new Error("No backtest results found.");
  return { ...sample, meta: { ...sample.meta, sample: true } };
}
