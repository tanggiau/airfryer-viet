import Link from "next/link";
import type { Metadata } from "next";
import { Clock } from "lucide-react";
import { ArticleDTO, fetchServerJson } from "@/lib/api";
import { articleTypeLabel, formatDateTimeVN } from "@/lib/format";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Cẩm Nang, Đánh Giá & Công Thức Nồi Chiên Không Dầu",
  description:
    "Kinh nghiệm chọn nồi chiên không dầu, bài đánh giá chuyên sâu, so sánh thương hiệu, công thức nấu ăn chuẩn nhiệt và hướng dẫn vệ sinh.",
  alternates: { canonical: "/blog" },
};

interface ArticleListResponse {
  categories: Array<{ id: number; name: string; slug: string; description: string }>;
  items: ArticleDTO[];
}

export default async function BlogIndexPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const sp = await searchParams;
  const category = Array.isArray(sp.category) ? sp.category[0] || "" : sp.category || "";
  const q = Array.isArray(sp.q) ? sp.q[0] || "" : sp.q || "";

  const qs = new URLSearchParams();
  if (category) qs.set("category", category);
  if (q) qs.set("q", q);

  const data = await fetchServerJson<ArticleListResponse>(`/api/v1/public/articles?${qs.toString()}`);
  const categories = data?.categories || [];
  const items = data?.items || [];
  const activeCat = categories.find((c) => c.slug === category);

  return (
    <main className="mx-auto max-w-7xl px-4 py-8">
      <nav aria-label="Breadcrumb" className="mb-4 text-xs font-medium text-stone-500">
        <ol className="flex items-center gap-1.5">
          <li><Link href="/" className="hover:text-[#F97316]">Trang chủ</Link></li>
          <li>›</li>
          <li><Link href="/blog" className="hover:text-[#F97316]">Chuyên mục nội dung</Link></li>
          {activeCat && (
            <>
              <li>›</li>
              <li className="font-bold text-[#202124]">{activeCat.name}</li>
            </>
          )}
        </ol>
      </nav>

      <div className="mb-8">
        <h1 className="text-3xl font-extrabold text-[#202124]">
          {activeCat ? activeCat.name : "Kinh Nghiệm, Review & Công Thức Nồi Chiên"}
        </h1>
        <p className="mt-1.5 max-w-2xl text-sm text-stone-600">
          {activeCat?.description ||
            "Nội dung được biên tập độc lập giúp bạn chọn đúng thiết bị, nấu ngon chuẩn nhiệt và vệ sinh nồi bền bỉ theo năm tháng."}
        </p>
      </div>

      {/* Category Filter Tabs */}
      <div className="mb-8 flex flex-wrap gap-2">
        <Link
          href="/blog"
          className={`rounded-full px-4 py-2 text-xs font-bold transition ${
            !category ? "bg-[#202124] text-white" : "border border-stone-200 bg-white text-stone-700 hover:border-[#F97316]"
          }`}
        >
          Tất cả chuyên mục
        </Link>
        {categories.map((c) => (
          <Link
            key={c.id}
            href={`/blog?category=${c.slug}`}
            className={`rounded-full px-4 py-2 text-xs font-bold transition ${
              category === c.slug
                ? "bg-[#F97316] text-white"
                : "border border-stone-200 bg-white text-stone-700 hover:border-[#F97316]"
            }`}
          >
            {c.name}
          </Link>
        ))}
      </div>

      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
        {items.map((art) => (
          <article
            key={art.id}
            className="flex flex-col justify-between overflow-hidden rounded-2xl border border-stone-200 bg-white shadow-sm transition hover:shadow-md"
          >
            <div>
              <Link href={art.url_path} className="block bg-[#FFF7ED]">
                <img
                  src={art.cover_image || "/images/article-placeholder.svg"}
                  alt={art.title}
                  width={640}
                  height={360}
                  loading="lazy"
                  className="aspect-video w-full object-cover"
                />
              </Link>
              <div className="p-5">
                <div className="mb-2 flex flex-wrap items-center gap-2 text-xs font-bold text-[#F97316]">
                  <span>{art.category?.name || articleTypeLabel(art.article_type)}</span>
                  {art.recipe_meta?.temperature && (
                    <span className="rounded bg-orange-50 px-2 py-0.5 text-[#EA580C]">
                      {art.recipe_meta.temperature}
                    </span>
                  )}
                </div>
                <h2 className="mb-2 text-lg font-extrabold leading-snug text-[#202124]">
                  <Link href={art.url_path} className="hover:text-[#F97316]">
                    {art.title}
                  </Link>
                </h2>
                <p className="line-clamp-3 text-sm text-stone-600">{art.excerpt}</p>
              </div>
            </div>
            <footer className="flex items-center justify-between border-t border-stone-100 px-5 py-3 text-xs text-stone-500">
              <span className="inline-flex items-center gap-1">
                <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                {art.published_at ? formatDateTimeVN(art.published_at).split(" ")[1] || formatDateTimeVN(art.published_at) : "Mới"}
              </span>
              <Link href={art.url_path} className="font-bold text-[#202124] hover:text-[#F97316]">
                Đọc bài →
              </Link>
            </footer>
          </article>
        ))}
      </div>
    </main>
  );
}
