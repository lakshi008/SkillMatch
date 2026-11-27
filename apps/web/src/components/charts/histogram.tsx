"use client";

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { fmtMoney } from "@/lib/format";
import { AXIS, GRID, TOOLTIP_STYLE } from "./theme";

export function Histogram({
  bins,
  currency,
}: {
  bins: { from: number; to: number; count: number }[];
  currency: string;
}) {
  const rows = bins.map((b) => ({
    label: fmtMoney((b.from + b.to) / 2, currency),
    range: `${fmtMoney(b.from, currency)} to ${fmtMoney(b.to, currency)}`,
    count: b.count,
  }));
  return (
    <div
      className="h-[300px]"
      role="img"
      aria-label={`Distribution of stated yearly salaries in ${currency}`}
    >
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={rows} margin={{ left: 0, right: 8, top: 8, bottom: 0 }}>
          <CartesianGrid stroke={GRID} vertical={false} />
          <XAxis dataKey="label" {...AXIS} interval="preserveStartEnd" />
          <YAxis {...AXIS} allowDecimals={false} width={36} />
          <Tooltip
            {...TOOLTIP_STYLE}
            labelFormatter={(_, p) =>
              (p?.[0]?.payload as { range: string } | undefined)?.range ?? ""
            }
            formatter={(v: number) => [v, "postings"]}
          />
          <Bar dataKey="count" fill="#7E8CFF" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
