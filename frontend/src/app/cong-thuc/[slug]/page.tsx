import type { Metadata } from "next";
import { ArticleDTO, fetchServerJson } from "@/lib/api";
import { ArticleDetailView } from "@/components/ArticleDetailView";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params;
  const art = await fetchServerJson<ArticleDTO>(`/api/v1/public/articles/${slug}`);
  if (!art) return { title: "Công thức nồi chiên không dầu" };
  return {
    title: art.seo?.meta_title || art.title,
    description: art.seo?.meta_description || art.excerpt,
    alternates: { canonical: art.seo?.canonical_url },
  };
}

export default async function RecipeArticlePage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  return <ArticleDetailView slug={slug} />;
}
