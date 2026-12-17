import type { EventKind } from "./types";

export const pct = (v: number | null | undefined) => (v == null ? "n/a" : `${Math.round(v * 100)}%`);

export const ci = (c: [number, number] | null | undefined) => (c ? `${pct(c[0])}–${pct(c[1])}` : "");

export const deg = (v: number | null | undefined) => (v == null ? "n/a" : `${v.toFixed(1)} °C`);

export const METHOD_LABEL: Record<string, string> = {
  paala: "Paala rule",
  baseline_tmin4: "Baseline (any model ≤ 4 °C)",
  persistence: "Persistence (frost last night)",
};

export const OUTCOME_LABEL: Record<string, string> = {
  hit: "Warned, frost came",
  miss: "Frost came, no warning",
  false_alarm: "Warned, no frost",
  correct_negative: "Quiet, no frost",
  quiet: "Quiet, no frost",
};

// What the selected event is called in a sentence: the 2 °C level is "frost-risk", the 0 °C level is "frost".
export const EVENT_NOUN: Record<EventKind, string> = { frost_risk: "frost-risk nights", frost: "frost nights" };
