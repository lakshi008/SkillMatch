"use client";

import { X } from "lucide-react";
import { useId, useMemo, useRef, useState } from "react";
import { useApi } from "@/lib/use-api";
import type { TaxonomySkill } from "@/lib/types";
import { cn } from "@/lib/utils";

/** Chip input with keyboard-accessible autocomplete over the skill taxonomy. */
export function SkillInput({
  value,
  onChange,
  placeholder = "Type a skill, e.g. Python",
  className,
  label = "Your skills",
}: {
  value: string[];
  onChange: (skills: string[]) => void;
  placeholder?: string;
  className?: string;
  label?: string;
}) {
  const { data: taxonomy } = useApi<TaxonomySkill[]>("/skills");
  const [text, setText] = useState("");
  const [active, setActive] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const listId = useId();

  const suggestions = useMemo(() => {
    const q = text.trim().toLowerCase();
    if (!q || !taxonomy) return [];
    return taxonomy
      .filter(
        (s) =>
          !value.includes(s.name) &&
          (s.name.toLowerCase().includes(q) ||
            s.aliases.some((a) => a.toLowerCase().startsWith(q))),
      )
      .sort(
        (a, b) =>
          Number(!a.name.toLowerCase().startsWith(q)) - Number(!b.name.toLowerCase().startsWith(q)),
      )
      .slice(0, 7);
  }, [text, taxonomy, value]);

  const add = (name: string) => {
    const clean = name.trim();
    if (clean && !value.includes(clean)) onChange([...value, clean]);
    setText("");
    setActive(0);
    inputRef.current?.focus();
  };

  return (
    <div className={cn("relative", className)}>
      <label htmlFor={`${listId}-input`} className="mb-1.5 block text-sm font-medium">
        {label}
      </label>
      <div
        className="flex min-h-11 flex-wrap items-center gap-1.5 rounded-xl border border-line bg-ink-2/80 px-2 py-1.5 focus-within:border-have/60"
        onClick={() => inputRef.current?.focus()}
      >
        {value.map((s) => (
          <span
            key={s}
            className="inline-flex items-center gap-1 rounded-full border border-have/35 bg-have-soft py-0.5 pl-2.5 pr-1 text-xs font-medium text-have"
          >
            {s}
            <button
              type="button"
              onClick={() => onChange(value.filter((v) => v !== s))}
              className="rounded-full p-0.5 hover:bg-have/20"
              aria-label={`Remove ${s}`}
            >
              <X className="size-3" aria-hidden />
            </button>
          </span>
        ))}
        <input
          id={`${listId}-input`}
          ref={inputRef}
          value={text}
          onChange={(e) => {
            setText(e.target.value);
            setActive(0);
          }}
          onKeyDown={(e) => {
            if (e.key === "ArrowDown") {
              e.preventDefault();
              setActive((a) => Math.min(a + 1, suggestions.length - 1));
            } else if (e.key === "ArrowUp") {
              e.preventDefault();
              setActive((a) => Math.max(a - 1, 0));
            } else if (e.key === "Enter" || e.key === ",") {
              if (text.trim()) {
                e.preventDefault();
                add(suggestions[active]?.name ?? text);
              }
            } else if (e.key === "Backspace" && !text && value.length) {
              onChange(value.slice(0, -1));
            }
          }}
          placeholder={value.length ? "" : placeholder}
          className="h-7 min-w-[10ch] flex-1 bg-transparent px-1 text-sm outline-none placeholder:text-fg-faint focus-visible:outline-none"
          role="combobox"
          aria-expanded={suggestions.length > 0}
          aria-controls={listId}
          aria-autocomplete="list"
          aria-activedescendant={suggestions.length ? `${listId}-${active}` : undefined}
        />
      </div>
      {suggestions.length > 0 && (
        <ul
          id={listId}
          role="listbox"
          className="absolute z-20 mt-1 w-full overflow-hidden rounded-xl border border-line bg-ink-3 py-1 shadow-2xl"
        >
          {suggestions.map((s, i) => (
            <li
              key={s.name}
              id={`${listId}-${i}`}
              role="option"
              aria-selected={i === active}
              onMouseDown={(e) => {
                e.preventDefault();
                add(s.name);
              }}
              onMouseEnter={() => setActive(i)}
              className={cn(
                "flex cursor-pointer items-center justify-between px-3 py-1.5 text-sm",
                i === active && "bg-ink-4",
              )}
            >
              <span>{s.name}</span>
              <span className="text-xs text-fg-faint">{s.category.replace("_", " ")}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
