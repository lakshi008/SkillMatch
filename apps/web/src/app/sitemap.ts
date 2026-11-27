import type { MetadataRoute } from "next";

export default function sitemap(): MetadataRoute.Sitemap {
  const site = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";
  return ["", "/app", "/app/match", "/app/skill-gap", "/app/trends", "/app/jobs", "/about"].map(
    (p) => ({ url: `${site}${p}`, changeFrequency: "daily" as const }),
  );
}
