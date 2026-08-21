import { useMemo, useState } from "react";
import type { HourlyStat } from "../../api/dashboard";

interface HourlyBarChartProps {
  data: HourlyStat[];
}

const COLOR_IN = "#2D3A31";
const COLOR_OUT = "#8C9A84";
const TEXT_SECONDARY = "#6B7A6E";
const TEXT_MUTED = "#9aaa9d";
const GRIDLINE = "#E6E2DA";

const WIDTH = 800;
const HEIGHT = 260;
const MARGIN = { top: 24, right: 16, bottom: 28, left: 40 };
const BAR_MAX_WIDTH = 12;
const BAR_GAP = 2;

function niceMax(value: number): number {
  if (value <= 0) return 4;
  const magnitude = 10 ** Math.floor(Math.log10(value));
  const normalized = value / magnitude;
  const step = normalized <= 1 ? 1 : normalized <= 2 ? 2 : normalized <= 5 ? 5 : 10;
  return step * magnitude;
}

export default function HourlyBarChart({ data }: HourlyBarChartProps) {
  const [hoverIndex, setHoverIndex] = useState<number | null>(null);

  const plotWidth = WIDTH - MARGIN.left - MARGIN.right;
  const plotHeight = HEIGHT - MARGIN.top - MARGIN.bottom;
  const maxValue = useMemo(() => niceMax(Math.max(1, ...data.map((d) => Math.max(d.in, d.out)))), [data]);

  const tickStep = Math.max(1, Math.ceil(maxValue / 4));
  const yTicks: number[] = [];
  for (let t = 0; t <= maxValue; t += tickStep) yTicks.push(t);
  
  const slotWidth = data.length > 0 ? plotWidth / data.length : plotWidth;
  const barWidth = Math.min(BAR_MAX_WIDTH, (slotWidth - BAR_GAP) / 2);

  if (data.length === 0) {
    return (
      <div style={{ padding: 24, textAlign: "center", color: TEXT_MUTED }}>Không có dữ liệu.</div>
    );
  }

  const hovered = hoverIndex !== null ? data[hoverIndex] : null;
  const tooltipIndex = hoverIndex ?? 0;

  return (
    <div style={{ position: "relative" }}>
      <div style={{ display: "flex", gap: 16, marginBottom: 8, fontSize: 13, color: TEXT_SECONDARY, justifyContent: "flex-end" }}>
        <span>
          <span style={{ display: "inline-block", width: 10, height: 10, borderRadius: 2, background: COLOR_IN, marginRight: 6 }} />
          Vào (IN)
        </span>
        <span>
          <span style={{ display: "inline-block", width: 10, height: 10, borderRadius: 2, background: COLOR_OUT, marginRight: 6 }} />
          Ra (OUT)
        </span>
      </div>

      <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} width="100%" role="img" aria-label="Biểu đồ số lượt vào/ra theo giờ">
        <g transform={`translate(${MARGIN.left},${MARGIN.top})`}>
          {yTicks.map((tick) => {
            const y = plotHeight - (tick / maxValue) * plotHeight;
            return (
              <g key={tick}>
                <line x1={0} x2={plotWidth} y1={y} y2={y} stroke={GRIDLINE} strokeWidth={1} />
                <text x={-8} y={y} textAnchor="end" dominantBaseline="middle" fontSize={11} fill={TEXT_MUTED}>
                  {tick}
                </text>
              </g>
            );
          })}

          {data.map((d, i) => {
            const slotX = i * slotWidth;
            const inHeight = (d.in / maxValue) * plotHeight;
            const outHeight = (d.out / maxValue) * plotHeight;
            const centerX = slotX + slotWidth / 2;
            const inX = centerX - barWidth - BAR_GAP / 2;
            const outX = centerX + BAR_GAP / 2;

            return (
              <g
                key={d.hour}
                onMouseEnter={() => setHoverIndex(i)}
                onMouseLeave={() => setHoverIndex((cur) => (cur === i ? null : cur))}
              >
                <rect x={slotX} y={0} width={slotWidth} height={plotHeight} fill="transparent" />
                <rect x={inX} y={plotHeight - inHeight} width={barWidth} height={inHeight} rx={2} fill={COLOR_IN} opacity={hoverIndex === null || hoverIndex === i ? 1 : 0.35} />
                <rect x={outX} y={plotHeight - outHeight} width={barWidth} height={outHeight} rx={2} fill={COLOR_OUT} opacity={hoverIndex === null || hoverIndex === i ? 1 : 0.35} />
                {/* Chỉ hiện nhãn một số giờ cho đỡ rối */}
                {i % 2 === 0 && (
                  <text x={centerX} y={plotHeight + 16} textAnchor="middle" fontSize={10} fill={TEXT_MUTED}>
                    {d.hour}:00
                  </text>
                )}
              </g>
            );
          })}
        </g>
      </svg>

      {hovered && (
        <div
          style={{
            position: "absolute",
            top: 4,
            left: MARGIN.left + tooltipIndex * slotWidth > WIDTH / 2 ? undefined : MARGIN.left + tooltipIndex * slotWidth + slotWidth,
            right: MARGIN.left + tooltipIndex * slotWidth > WIDTH / 2 ? WIDTH - (MARGIN.left + tooltipIndex * slotWidth) + 10 : undefined,
            background: "#fff",
            border: "1px solid rgba(11,11,11,0.10)",
            borderRadius: 6,
            padding: "6px 10px",
            fontSize: 12,
            boxShadow: "0 2px 8px rgba(0,0,0,0.08)",
            pointerEvents: "none",
            zIndex: 10,
          }}
        >
          <div style={{ color: TEXT_SECONDARY, fontWeight: 600 }}>{hovered.hour}:00 - {hovered.hour}:59</div>
          <div>
            <span style={{ color: COLOR_IN }}>●</span> Vào: {hovered.in}
          </div>
          <div>
            <span style={{ color: COLOR_OUT }}>●</span> Ra: {hovered.out}
          </div>
        </div>
      )}
    </div>
  );
}
