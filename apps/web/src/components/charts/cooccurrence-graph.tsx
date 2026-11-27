"use client";

import { forceCenter, forceCollide, forceLink, forceManyBody, forceSimulation } from "d3-force";
import type { SimulationLinkDatum, SimulationNodeDatum } from "d3-force";
import { useMemo, useState } from "react";
import type { Cooccurrence } from "@/lib/types";
import { PALETTE } from "./theme";

type N = SimulationNodeDatum & { id: string; jobs: number; category: string };
type L = SimulationLinkDatum<N> & { count: number; lift: number };

const W = 860;
const H = 560;

/** Force layout computed once (synchronously), then rendered as static, accessible SVG. */
export function CooccurrenceGraph({ data }: { data: Cooccurrence }) {
  const [hover, setHover] = useState<string | null>(null);
  const { nodes, links, categories } = useMemo(() => {
    const nodes: N[] = data.nodes.map((n) => ({ ...n }));
    const links: L[] = data.edges.map((e) => ({ ...e }));
    const maxJobs = Math.max(1, ...nodes.map((n) => n.jobs));
    const r = (n: N) => 5 + 16 * Math.sqrt(n.jobs / maxJobs);
    forceSimulation(nodes)
      .force(
        "link",
        forceLink<N, L>(links)
          .id((d) => d.id)
          .distance(70)
          .strength((l) => Math.min(1, 0.15 + l.count / 60)),
      )
      .force("charge", forceManyBody().strength(-160))
      .force("center", forceCenter(W / 2, H / 2))
      .force(
        "collide",
        forceCollide<N>().radius((n) => r(n) + 14),
      )
      .stop()
      .tick(300);
    for (const n of nodes) {
      n.x = Math.max(30, Math.min(W - 30, n.x ?? 0));
      n.y = Math.max(20, Math.min(H - 20, n.y ?? 0));
    }
    const categories = Array.from(new Set(nodes.map((n) => n.category)));
    return { nodes: nodes.map((n) => ({ ...n, r: r(n) })), links, categories };
  }, [data]);

  const color = (cat: string) => PALETTE[categories.indexOf(cat) % PALETTE.length];
  const maxCount = Math.max(1, ...links.map((l) => l.count));
  const neighbours = new Set(
    hover
      ? links.flatMap((l) => {
          const s = (l.source as N).id;
          const t = (l.target as N).id;
          return s === hover ? [t] : t === hover ? [s] : [];
        })
      : [],
  );

  return (
    <figure>
      <div className="overflow-x-auto">
        <svg
          viewBox={`0 0 ${W} ${H}`}
          className="h-auto w-full min-w-[640px]"
          role="img"
          aria-label="Graph of skills that appear together in job postings"
        >
          {links.map((l, i) => {
            const s = l.source as N;
            const t = l.target as N;
            const on = hover && (s.id === hover || t.id === hover);
            return (
              <line
                key={i}
                x1={s.x}
                y1={s.y}
                x2={t.x}
                y2={t.y}
                stroke={on ? "#3ED8C3" : "rgba(160,176,220,0.22)"}
                strokeWidth={0.6 + (2.6 * l.count) / maxCount}
                opacity={hover && !on ? 0.15 : 1}
              />
            );
          })}
          {nodes.map((n) => {
            const dim = hover && n.id !== hover && !neighbours.has(n.id);
            return (
              <g
                key={n.id}
                transform={`translate(${n.x},${n.y})`}
                opacity={dim ? 0.25 : 1}
                onMouseEnter={() => setHover(n.id)}
                onMouseLeave={() => setHover(null)}
                onFocus={() => setHover(n.id)}
                onBlur={() => setHover(null)}
                tabIndex={0}
                role="button"
                aria-label={`${n.id}: in ${n.jobs} jobs`}
                className="cursor-pointer outline-none"
              >
                <circle
                  r={n.r}
                  fill={color(n.category)}
                  fillOpacity={0.85}
                  stroke="#0E1427"
                  strokeWidth={1.5}
                />
                <text
                  y={n.r + 12}
                  textAnchor="middle"
                  fontSize={11}
                  fill="#E8ECF7"
                  style={{ paintOrder: "stroke", stroke: "#0E1427", strokeWidth: 3 }}
                >
                  {n.id}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
      <figcaption className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-fg-muted">
        {categories.map((c) => (
          <span key={c} className="inline-flex items-center gap-1.5">
            <span className="size-2 rounded-full" style={{ background: color(c) }} aria-hidden />
            {c.replace("_", " ")}
          </span>
        ))}
      </figcaption>
    </figure>
  );
}
