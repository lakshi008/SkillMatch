"use client";

import { useApi } from "@/lib/use-api";
import type { Evaluation } from "@/lib/types";
import { fmtDateTime } from "@/lib/format";
import { CardSkeleton, ErrorState } from "@/components/states";

const fmt = (v: unknown) => (typeof v === "number" ? v.toFixed(3) : "–");

export function EvaluationView() {
  const { data, error, loading, reload } = useApi<Evaluation>("/evaluation");
  if (loading) return <CardSkeleton rows={5} />;
  if (error) return <ErrorState message={error} onRetry={reload} />;
  if (!data) return null;
  const s = data.skills;
  const m = data.matching;
  return (
    <div className="space-y-6">
      <p className="text-sm text-fg-muted">Last evaluated: {fmtDateTime(data.generated_at)}</p>
      <div className="glass p-5">
        <h3 className="text-lg font-semibold">Skill extraction</h3>
        {s.status !== "ok" ? (
          <p className="mt-2 text-fg-muted">
            <strong className="text-need">Not yet evaluated.</strong> Scores appear after about 300
            postings have been hand-labelled with the gold-set tool.
          </p>
        ) : (
          <div className="mt-3 overflow-x-auto">
            <p className="mb-2 text-sm text-fg-muted">{s.n_documents} hand-labelled postings.</p>
            <table className="w-full text-sm">
              <thead className="text-left text-xs text-fg-faint">
                <tr>
                  <th className="py-2 font-medium">Method</th>
                  <th className="py-2 text-right font-medium">Precision</th>
                  <th className="py-2 text-right font-medium">Recall</th>
                  <th className="py-2 text-right font-medium">F1 (micro)</th>
                  <th className="py-2 text-right font-medium">F1 (macro)</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(s.methods ?? {}).map(([k, v]) => (
                  <tr key={k} className="border-t border-line">
                    <td className="py-2">{k}</td>
                    <td className="py-2 text-right tabular-nums">{fmt(v.micro_precision)}</td>
                    <td className="py-2 text-right tabular-nums">{fmt(v.micro_recall)}</td>
                    <td className="py-2 text-right tabular-nums">{fmt(v.micro_f1)}</td>
                    <td className="py-2 text-right tabular-nums">{fmt(v.macro_f1)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
      <div className="glass p-5">
        <h3 className="text-lg font-semibold">Matching</h3>
        {m.status !== "ok" ? (
          <p className="mt-2 text-fg-muted">
            <strong className="text-need">Not yet evaluated.</strong> Scores appear after consenting
            raters have scored pooled resume–job pairs as 0, 1 or 2.
          </p>
        ) : (
          <div className="mt-3 overflow-x-auto">
            <p className="mb-2 text-sm text-fg-muted">
              {m.n_queries} profiles, {m.n_judgements} human judgements.
            </p>
            <table className="w-full text-sm">
              <thead className="text-left text-xs text-fg-faint">
                <tr>
                  <th className="py-2 font-medium">Method</th>
                  <th className="py-2 text-right font-medium">NDCG@10</th>
                  <th className="py-2 text-right font-medium">MRR</th>
                  <th className="py-2 text-right font-medium">P@5</th>
                  <th className="py-2 text-right font-medium">P@10</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(m.methods ?? {}).map(([k, v]) => (
                  <tr key={k} className="border-t border-line">
                    <td className="py-2">{k}</td>
                    {"ndcg@10" in v ? (
                      <>
                        <td className="py-2 text-right tabular-nums">{fmt(v["ndcg@10"])}</td>
                        <td className="py-2 text-right tabular-nums">{fmt(v.mrr)}</td>
                        <td className="py-2 text-right tabular-nums">{fmt(v["p@5"])}</td>
                        <td className="py-2 text-right tabular-nums">{fmt(v["p@10"])}</td>
                      </>
                    ) : (
                      <td colSpan={4} className="py-2 text-right text-fg-muted">
                        {String(v.status ?? "not available")}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
