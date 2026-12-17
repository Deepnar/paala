import { type KeyboardEvent, useEffect, useRef, useState } from "react";
import { loadResults } from "./api";
import { About } from "./pages/About";
import { Backtest } from "./pages/Backtest";
import { Tonight } from "./pages/Tonight";
import type { EventKind, Results } from "./types";

const TABS = [
  { id: "backtest", label: "Track record" },
  { id: "tonight", label: "Tonight" },
  { id: "about", label: "How it works" },
] as const;
type TabId = (typeof TABS)[number]["id"];

export function App() {
  const [results, setResults] = useState<Results | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<TabId>("backtest");
  const [event, setEvent] = useState<EventKind>("frost_risk");
  const refs = useRef<Record<string, HTMLButtonElement | null>>({});

  useEffect(() => {
    loadResults().then(setResults, (e: Error) => setError(e.message));
  }, []);

  // Arrow keys move between tabs, as the ARIA tabs pattern expects.
  const onKey = (e: KeyboardEvent) => {
    const i = TABS.findIndex((t) => t.id === tab);
    const step = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
    if (!step) return;
    const next = TABS[(i + step + TABS.length) % TABS.length].id;
    setTab(next);
    refs.current[next]?.focus();
  };

  return (
    <>
      <header className="hero">
        <p className="eyebrow">Winter frost warnings · North India</p>
        <h1>
          Paala <span lang="hi">पाला</span>
        </h1>
        <p className="lede">A nightly frost warning for rabi farmers, with every past warning scored in public.</p>
        {results && tab === "backtest" && (
          <ul className="chips" aria-label="About this score">
            <li>
              Season{results.meta.seasons.length > 1 ? "s" : ""}{" "}
              {results.meta.seasons.map(([a, b]) => `${a} to ${b}`).join(", ")}
            </li>
            <li>Split: {results.meta.split}</li>
            <li>Crop: {results.meta.crop}</li>
            <li>{Object.keys(results.locations).length} locations</li>
          </ul>
        )}
      </header>

      {results?.meta.sample && tab === "backtest" && (
        <p className="banner" role="status">
          <strong>Sample data</strong>
          <span>{results.meta.note ?? "Not real results."}</span>
        </p>
      )}

      <div role="tablist" aria-label="Sections" onKeyDown={onKey}>
        {TABS.map((t) => (
          <button
            key={t.id}
            ref={(el) => {
              refs.current[t.id] = el;
            }}
            role="tab"
            id={`tab-${t.id}`}
            aria-selected={tab === t.id}
            aria-controls={`panel-${t.id}`}
            tabIndex={tab === t.id ? 0 : -1}
            onClick={() => setTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </div>

      <main id={`panel-${tab}`} role="tabpanel" aria-labelledby={`tab-${tab}`} tabIndex={0}>
        {tab === "backtest" && error && <p className="note">Could not load results: {error}</p>}
        {tab === "backtest" && !error && !results && <p className="muted">Loading…</p>}
        {results && tab === "backtest" && <Backtest results={results} event={event} setEvent={setEvent} />}
        {tab === "tonight" && <Tonight />}
        {tab === "about" && <About attribution={results?.meta.attribution ?? "Weather data by Open-Meteo.com (CC BY 4.0)"} />}
      </main>

      <footer className="muted small">
        Not an official IMD warning. Weather data by <a href="https://open-meteo.com/">Open-Meteo.com</a>.
      </footer>
    </>
  );
}
