import { Check, Plus } from "lucide-react";
import { cn } from "@/lib/utils";
import type { SkillRef } from "@/lib/types";

/** Teal = you have it. Amber = the job asks for it and you don't. Preferred skills are dashed. */
export function SkillChip({ skill, have }: { skill: SkillRef; have: boolean }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium",
        have ? "border-have/35 bg-have-soft text-have" : "border-need/35 bg-need-soft text-need",
        !skill.required && "border-dashed",
      )}
      title={`${skill.name}: ${have ? "you have this" : "missing"}, ${skill.required ? "required" : "preferred"}`}
    >
      {have ? <Check className="size-3" aria-hidden /> : <Plus className="size-3" aria-hidden />}
      {skill.name}
      <span className="sr-only">
        ({have ? "matched" : "missing"}, {skill.required ? "required" : "preferred"})
      </span>
    </span>
  );
}

export function ChipLegend() {
  return (
    <p className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-fg-muted">
      <span className="inline-flex items-center gap-1.5">
        <span className="size-2 rounded-full bg-have" aria-hidden /> You have it
      </span>
      <span className="inline-flex items-center gap-1.5">
        <span className="size-2 rounded-full bg-need" aria-hidden /> Missing
      </span>
      <span className="inline-flex items-center gap-1.5">
        <span className="h-2 w-4 rounded-full border border-dashed border-fg-muted" aria-hidden />{" "}
        Preferred, not required
      </span>
    </p>
  );
}
