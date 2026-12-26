import type { MetadataRoute } from "next";
import { fetchServerJson } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const site = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";
  const res = await fetchServerJson<{
    entries: Array<{ url: string; lastmod?: string; changefreq?: string; priority?: number }>;
  }>("/api/v1/public/seo/sitemap-data");

  if (!res?.entries?.length) {
    return [
      { url: `${site}/`, lastModified: new Date(), changeFrequency: "daily", priority: 1 },
      { url: `${site}/noi-chien-khong-dau`, lastModified: new Date(), changeFrequency: "daily", priority: 0.9 },
      { url: `${site}/so-sanh`, lastModified: new Date(), changeFrequency: "weekly", priority: 0.8 },
      { url: `${site}/blog`, lastModified: new Date(), changeFrequency: "daily", priority: 0.8 },
    ];
  }

  return res.entries.map((e) => ({
    url: e.url,
    lastModified: e.lastmod ? new Date(e.lastmod) : new Date(),
    changeFrequency: (e.changefreq as MetadataRoute.Sitemap[number]["changeFrequency"]) || "weekly",
    priority: e.priority ?? 0.7,
  }));
}
