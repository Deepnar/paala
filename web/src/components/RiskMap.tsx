import { type PointerEvent, useMemo, useState } from "react";
import { deg } from "../format";
import type { Tonight, TonightCell } from "../types";

export type RiskKey = "high" | "medium" | "unsure" | "none";

export const RISK_LABEL: Record<RiskKey, string> = {
  high: "High risk",
  medium: "Moderate risk",
  unsure: "Not sure: models disagree",
  none: "No risk",
};

export const riskKey = (c: TonightCell): RiskKey => (c.not_sure ? "unsure" : c.level);

const W = 640; // SVG user units across; height follows the area's shape

type Hover = { cell: TonightCell; x: number; y: number; flip: boolean } | null;

export function RiskMap({ data }: { data: Tonight }) {
  const step = data.meta.grid_deg;
  const geo = useMemo(() => {
    const lats = data.cells.map((c) => c.lat);
    const lons = data.cells.map((c) => c.lon);
    const lat0 = Math.min(...lats) - step / 2;
    const lat1 = Math.max(...lats) + step / 2;
    const lon0 = Math.min(...lons) - step / 2;
    const lon1 = Math.max(...lons) + step / 2;
    // Equirectangular, squeezed by cos(latitude) so cells keep roughly their real shape.
    const kx = Math.cos((((lat0 + lat1) / 2) * Math.PI) / 180);
    const scale = W / ((lon1 - lon0) * kx);
    const H = (lat1 - lat0) * scale;
    const x = (lon: number) => (lon - lon0) * kx * scale;
    const y = (lat: number) => (lat1 - lat) * scale;
    return { lat0, lat1, lon0, lon1, kx, scale, H, x, y };
  }, [data, step]);
  const [hover, setHover] = useState<Hover>(null);

  const cw = step * geo.kx * geo.scale;
  const ch = step * geo.scale;
  const gap = 1;

  const onMove = (e: PointerEvent<SVGSVGElement>) => {
    const svg = e.currentTarget;
    const box = svg.getBoundingClientRect();
    const ux = ((e.clientX - box.left) / box.width) * W;
    const uy = ((e.clientY - box.top) / box.height) * geo.H;
    const lon = geo.lon0 + ux / (geo.kx * geo.scale);
    const lat = geo.lat1 - uy / geo.scale;
    let best: TonightCell | null = null;
    let bestD = Infinity;
    for (const c of data.cells) {
      const d = Math.abs(c.lat - lat) + Math.abs(c.lon - lon);
      if (d < bestD) {
        bestD = d;
        best = c;
      }
    }
    if (best && bestD <= step) {
      const x = e.clientX - box.left;
      setHover({ cell: best, x, y: e.clientY - box.top, flip: x > box.width - 220 });
    }
    else setHover(null);
  };

  const ticksLat = range(Math.ceil(geo.lat0), Math.floor(geo.lat1));
  const ticksLon = range(Math.ceil(geo.lon0), Math.floor(geo.lon1));

  return (
    <div className="riskmap">
      <svg
        viewBox={`-28 -6 ${W + 40} ${geo.H + 26}`}
        role="img"
        aria-label={`Frost risk per forecast cell for the night of ${data.meta.night}. The town table below lists the same information.`}
        onPointerMove={onMove}
        onPointerLeave={() => setHover(null)}
      >
        <defs>
          <pattern id="hatch" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <rect width="4" height="4" className="hatch-bg" />
            <line x1="0" y1="0" x2="0" y2="4" className="hatch-line" />
          </pattern>
        </defs>
        {ticksLat.map((la) => (
          <g key={`la${la}`} className="tick">
            <line x1={0} x2={W} y1={geo.y(la)} y2={geo.y(la)} />
            <text x={-6} y={geo.y(la)} dy="0.32em" textAnchor="end">
              {la}°N
            </text>
          </g>
        ))}
        {ticksLon.map((lo) => (
          <g key={`lo${lo}`} className="tick">
            <line x1={geo.x(lo)} x2={geo.x(lo)} y1={0} y2={geo.H} />
            <text x={geo.x(lo)} y={geo.H + 14} textAnchor="middle">
              {lo}°E
            </text>
          </g>
        ))}
        {data.cells.map((c) => {
          const k = riskKey(c);
          return (
            <rect
              key={c.cell_id}
              className={`rc rc-${k}${hover?.cell.cell_id === c.cell_id ? " is-hover" : ""}`}
              x={geo.x(c.lon - step / 2) + gap / 2}
              y={geo.y(c.lat + step / 2) + gap / 2}
              width={cw - gap}
              height={ch - gap}
              rx={1.5}
            />
          );
        })}
        {(data.towns ?? []).map((t) => (
          <g key={t.name} className="town" transform={`translate(${geo.x(t.lon)} ${geo.y(t.lat)})`}>
            <circle r={3.5} />
            <text x={6} dy="0.32em">
              {t.name}
            </text>
          </g>
        ))}
      </svg>
      {hover && <CellTip hover={hover} />}
    </div>
  );
}

function CellTip({ hover }: { hover: NonNullable<Hover> }) {
  const c = hover.cell;
  return (
    <div className={`maptip${hover.flip ? " flip" : ""}`} style={{ left: hover.x, top: hover.y }}>
      <strong>{RISK_LABEL[riskKey(c)]}</strong>
      <span>
        {c.lat.toFixed(2)}°N {c.lon.toFixed(2)}°E
      </span>
      <span>Forecast low {deg(c.tmin_c)}</span>
      <span>Crop level about {deg(c.ground_c)}</span>
      <span>
        {c.agreeing} of {c.n_models} models see frost
      </span>
    </div>
  );
}

function range(a: number, b: number) {
  const out: number[] = [];
  for (let i = a; i <= b; i++) out.push(i);
  return out;
}
