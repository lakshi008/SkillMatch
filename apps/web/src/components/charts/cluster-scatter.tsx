"use client";

import { ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis, ZAxis } from "recharts";
import type { Clusters } from "@/lib/types";
import { PALETTE, TOOLTIP_STYLE } from "./theme";

export function ClusterScatter({ data }: { data: Clusters }) {
  return (
    <div
      className="h-[380px]"
      role="img"
      aria-label="Jobs projected to two dimensions, coloured by cluster"
    >
      <ResponsiveContainer width="100%" height="100%">
        <ScatterChart margin={{ top: 8, right: 8, bottom: 8, left: 8 }}>
          <XAxis type="number" dataKey="x" hide />
          <YAxis type="number" dataKey="y" hide />
          <ZAxis range={[18, 18]} />
          <Tooltip
            {...TOOLTIP_STYLE}
            content={({ payload }) => {
              const p = payload?.[0]?.payload as Clusters["points"][number] | undefined;
              if (!p) return null;
              const c = data.clusters.find((cl) => cl.id === p.cluster);
              return (
                <div className="rounded-xl border border-line bg-ink-3 px-3 py-2 text-xs">
                  <div className="font-medium text-fg">{p.title}</div>
                  <div className="text-fg-muted">{c?.label}</div>
                </div>
              );
            }}
          />
          {data.clusters.map((c, i) => (
            <Scatter
              key={c.id}
              name={c.label}
              data={data.points.filter((p) => p.cluster === c.id)}
              fill={PALETTE[i % PALETTE.length]}
              fillOpacity={0.75}
              isAnimationActive={false}
            />
          ))}
        </ScatterChart>
      </ResponsiveContainer>
    </div>
  );
}
