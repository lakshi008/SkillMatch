import type { Metadata, Viewport } from "next";
import "@fontsource-variable/bricolage-grotesque/wdth.css";
import "@fontsource-variable/figtree";
import "./globals.css";
import { SiteNav } from "@/components/site-nav";
import { SiteFooter } from "@/components/site-footer";
import { WakeBanner } from "@/components/wake-banner";

const siteUrl = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl),
  title: {
    default: "SkillMatch: see which tech jobs fit your skills",
    template: "%s | SkillMatch",
  },
  description:
    "Match your resume or skill list against real tech job postings collected daily from public APIs. See matched and missing skills, which skill to learn next, and how demand is changing.",
  openGraph: {
    title: "SkillMatch",
    description: "Explainable job matching and skill-gap analysis on real tech job postings.",
    type: "website",
  },
  robots: { index: true, follow: true },
};

export const viewport: Viewport = { themeColor: "#0E1427", colorScheme: "dark" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <SiteNav />
        <WakeBanner />
        <main id="main">{children}</main>
        <SiteFooter />
      </body>
    </html>
  );
}
