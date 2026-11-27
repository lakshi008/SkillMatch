"use client";

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AXIS, GRID, TOOLTIP_STYLE } from "./theme";

/** Horizontal bar chart for ranked lists (top skills, skills unlocked...). */
export function BarList({
  data,
  valueKey,
  labelKey,
  color = "#3ED8C3",
  valueLabel,
  format,
  height,
}: {
  data: Record<string, unknown>[];
  valueKey: string;
  labelKey: string;
  color?: string;
  valueLabel: string;
  format?: (v: number) => string;
  height?: number;
}) {
  const h = height ?? Math.max(160, data.length * 30 + 30);
  return (
    <div style={{ height: h }} role="img" aria-label={`${valueLabel} chart`}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ left: 8, right: 24, top: 4, bottom: 4 }}>
          <CartesianGrid horizontal={false} stroke={GRID} />
          <XAxis type="number" {...AXIS} tickFormatter={format} allowDecimals={false} />
          <YAxis
            type="category"
            dataKey={labelKey}
            width={140}
            {...AXIS}
            tick={{ fill: "#E8ECF7", fontSize: 12 }}
          />
          <Tooltip
            {...TOOLTIP_STYLE}
            formatter={(v: number) => [format ? format(v) : v, valueLabel]}
          />
          <Bar dataKey={valueKey} fill={color} radius={[0, 6, 6, 0]} barSize={16} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
