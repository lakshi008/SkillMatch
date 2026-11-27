"use client";

import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { Trends } from "@/lib/types";
import { AXIS, GRID, PALETTE, TOOLTIP_STYLE } from "./theme";

export function TrendLines({ data, skills }: { data: Trends; skills: string[] }) {
  const rows = data.days.map((day) => {
    const row: Record<string, string | number> = { day };
    for (const s of data.series) {
      if (!skills.includes(s.skill)) continue;
      const p = s.points.find((pt) => pt.day === day);
      row[s.skill] = p ? +(p.share * 100).toFixed(2) : 0;
    }
    return row;
  });
  return (
    <div className="h-[380px]" role="img" aria-label="Share of jobs mentioning each skill, by day">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={rows} margin={{ left: 0, right: 16, top: 8, bottom: 0 }}>
          <CartesianGrid stroke={GRID} vertical={false} />
          <XAxis dataKey="day" {...AXIS} />
          <YAxis {...AXIS} unit="%" width={48} />
          <Tooltip {...TOOLTIP_STYLE} formatter={(v: number, n: string) => [`${v}% of jobs`, n]} />
          <Legend wrapperStyle={{ fontSize: 12, color: "#8F9BB9" }} />
          {skills.map((s, i) => (
            <Line
              key={s}
              type="monotone"
              dataKey={s}
              stroke={PALETTE[i % PALETTE.length]}
              strokeWidth={2}
              dot={data.days.length < 15}
              isAnimationActive={false}
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
