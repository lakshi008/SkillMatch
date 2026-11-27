"use client";

import dynamic from "next/dynamic";
import { Skeleton } from "@/components/ui/skeleton";

/**
 * Chart libraries (Recharts ~390 kB, d3-force) are loaded only when a chart is actually
 * rendered, so pages show their content and skeletons without paying for them up front.
 */
const loading = () => <Skeleton className="h-[300px] w-full" />;

export const BarList = dynamic(() => import("./bar-list").then((m) => m.BarList), {
  ssr: false,
  loading,
});
export const TrendLines = dynamic(() => import("./trend-lines").then((m) => m.TrendLines), {
  ssr: false,
  loading,
});
export const CooccurrenceGraph = dynamic(
  () => import("./cooccurrence-graph").then((m) => m.CooccurrenceGraph),
  { ssr: false, loading },
);
export const ClusterScatter = dynamic(
  () => import("./cluster-scatter").then((m) => m.ClusterScatter),
  { ssr: false, loading },
);
export const Histogram = dynamic(() => import("./histogram").then((m) => m.Histogram), {
  ssr: false,
  loading,
});
