"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, X } from "lucide-react";
import { useState } from "react";
import { cn } from "@/lib/utils";
import { Button } from "./ui/button";
import { Logo } from "./logo";

const LINKS = [
  { href: "/app", label: "Dashboard" },
  { href: "/app/match", label: "Match" },
  { href: "/app/skill-gap", label: "Skill gap" },
  { href: "/app/trends", label: "Trends" },
  { href: "/app/jobs", label: "Jobs" },
  { href: "/about", label: "Method" },
];

export function SiteNav() {
  const path = usePathname();
  const [open, setOpen] = useState(false);
  const isActive = (href: string) => (href === "/app" ? path === "/app" : path.startsWith(href));
  return (
    <header className="sticky top-0 z-40 border-b border-line bg-ink/75 backdrop-blur-xl">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-3 focus:z-50 focus:rounded-lg focus:bg-ink-4 focus:px-3 focus:py-2"
      >
        Skip to content
      </a>
      <nav className="container flex h-16 items-center justify-between gap-4" aria-label="Main">
        <Link
          prefetch={false}
          href="/"
          className="flex items-center gap-2"
          aria-label="SkillMatch home"
        >
          <Logo />
        </Link>
        <ul className="hidden items-center gap-1 md:flex">
          {LINKS.map((l) => (
            <li key={l.href}>
              <Link
                prefetch={false}
                href={l.href}
                aria-current={isActive(l.href) ? "page" : undefined}
                className={cn(
                  "rounded-lg px-3 py-2 text-sm font-medium text-fg-muted transition-colors hover:text-fg",
                  isActive(l.href) && "bg-ink-4/70 text-fg",
                )}
              >
                {l.label}
              </Link>
            </li>
          ))}
        </ul>
        <div className="hidden md:block">
          <Button asChild size="sm">
            <Link prefetch={false} href="/app/match">
              Match my skills
            </Link>
          </Button>
        </div>
        <Button
          variant="ghost"
          size="icon"
          className="md:hidden"
          onClick={() => setOpen((o) => !o)}
          aria-expanded={open}
          aria-controls="mobile-nav"
          aria-label={open ? "Close menu" : "Open menu"}
        >
          {open ? <X /> : <Menu />}
        </Button>
      </nav>
      {open && (
        <ul id="mobile-nav" className="container space-y-1 pb-4 md:hidden">
          {LINKS.map((l) => (
            <li key={l.href}>
              <Link
                prefetch={false}
                href={l.href}
                onClick={() => setOpen(false)}
                aria-current={isActive(l.href) ? "page" : undefined}
                className="block rounded-lg px-3 py-2 text-fg-muted hover:bg-ink-4 hover:text-fg"
              >
                {l.label}
              </Link>
            </li>
          ))}
        </ul>
      )}
    </header>
  );
}
