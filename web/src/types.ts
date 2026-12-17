// Shape of the backtest results written by src/backtest/runner.py.

export type Counts = {
  hits: number;
  misses: number;
  false_alarms: number;
  correct_negatives: number;
};

export type Score = { value: number | null; ci95: [number, number] | null };

export type MethodSummary = {
  counts: Counts;
  events: number;
  warnings: number;
  nights: number;
  pod: Score;
  far: Score;
  csi: Score;
};

export type Method = "paala" | "baseline_tmin4" | "persistence";
export type EventKind = "frost_risk" | "frost";
export type Outcome = "hit" | "miss" | "false_alarm" | "correct_negative";

export type LocationResult = {
  name: string;
  truth_source: string;
  nights_scored: number;
  frost_risk: Record<Method, MethodSummary>;
  frost: Record<Method, MethodSummary>;
  calendar: { date: string; outcome: Outcome }[];
};

export type Replay = {
  label: string;
  location: string;
  night: string;
  forecast_vintage: string;
  level: "NONE" | "MEDIUM" | "HIGH";
  not_sure: boolean;
  models_agreeing: number;
  models: number;
  forecast_tmin_median_c: number | null;
  ground_estimate_median_c: number | null;
  clear_calm: boolean;
  coldest_hour: string | null;
  observed_tmin_c: number;
  truth_source: string;
  outcome: "hit" | "miss" | "false_alarm" | "quiet";
  role?: "warned_and_frost" | "coldest";
  title?: string;
  per_model?: ReplayModel[];
  alert_text?: { hi: string; en: string } | null;
};

export type ReplayModel = {
  model: string;
  tmin_c: number;
  cloud_pct: number;
  wind_ms: number;
  ground_c: number;
  frost: boolean;
};

export type Results = {
  meta: {
    split: string;
    seasons: [string, string][];
    crop: string;
    crit_c: number;
    event_definitions: Record<EventKind, string>;
    methods: Record<Method, string>;
    forecast_vintage: string;
    truth_kinds: string[];
    reanalysis_note: string;
    models: string[];
    generated_at: string;
    attribution: string;
    sample?: boolean;
    note?: string;
  };
  pooled: Record<EventKind, Record<Method, MethodSummary>>;
  locations: Record<string, LocationResult>;
  replay: Replay | null;
  replays?: Replay[];
};

export type RiskLevel = "none" | "medium" | "high";

export type TonightCell = {
  cell_id: string;
  lat: number;
  lon: number;
  level: RiskLevel;
  not_sure: boolean;
  agreeing: number;
  n_models: number;
  tmin_c: number | null;
  ground_c: number | null;
  clear_calm: boolean;
  coldest_time: string | null;
};

export type Tonight = {
  meta: {
    night: string;
    crop: string;
    crit_c: number;
    grid_deg: number;
    note: string;
    attribution: string;
    sample?: boolean;
  };
  cells: TonightCell[];
  towns?: { name: string; lat: number; lon: number; cell_id: string }[];
};
