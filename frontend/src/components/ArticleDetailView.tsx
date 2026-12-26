import Link from "next/link";
import { notFound } from "next/navigation";
import { Clock, Flame } from "lucide-react";
import { ArticleDTO, fetchServerJson } from "@/lib/api";
import { articleTypeLabel, formatDateTimeVN } from "@/lib/format";
import { ProductCard } from "@/components/ProductCard";

function renderInlineBold(text: string) {
  const parts = text.split(/(\*\*.*?\*\*)/g);
  return parts.map((part, idx) =>
    part.startsWith("**") && part.endsWith("**") ? (
      <strong key={idx} className="font-bold text-[#202124]">
        {part.slice(2, -2)}
      </strong>
    ) : (
      part
    )
  );
}

function renderSimpleMarkdown(md: string) {
  const blocks = md.split(/\n\n+/);
  return blocks.map((block, i) => {
    const trimmed = block.trim();
    if (!trimmed) return null;
    const imgMatch = trimmed.match(/^!\[([^\]]*)\]\(([^)]+)\)$/);
    if (imgMatch) {
      return (
        <figure key={i} className="my-6 overflow-hidden rounded-2xl border border-stone-200 bg-[#FAFAF8]">
          <img
            src={imgMatch[2]}
            alt={imgMatch[1] || "Hình minh họa AirFryer Việt"}
            loading="lazy"
            className="aspect-[16/9] w-full object-cover"
          />
          {imgMatch[1] && (
            <figcaption className="px-4 py-2.5 text-center text-xs font-medium text-stone-500">
              {imgMatch[1]}
            </figcaption>
          )}
        </figure>
      );
    }
    if (trimmed.startsWith("## ")) {
      return (
        <h2 key={i} className="mt-8 mb-3 text-xl font-extrabold text-[#202124]">
          {trimmed.slice(3)}
        </h2>
      );
    }
    if (trimmed.startsWith("### ")) {
      return (
        <h3 key={i} className="mt-6 mb-2 text-lg font-bold text-[#202124]">
          {trimmed.slice(4)}
        </h3>
      );
    }
    if (trimmed.startsWith("- ") || trimmed.startsWith("1. ")) {
      const lines = trimmed.split("\n");
      const isOrdered = trimmed.startsWith("1. ");
      const ListTag = isOrdered ? "ol" : "ul";
      return (
        <ListTag
          key={i}
          className={`my-3 space-y-2 pl-5 text-stone-700 ${isOrdered ? "list-decimal" : "list-disc"}`}
        >
          {lines.map((ln, li) => (
            <li key={li} className="leading-relaxed">
              {renderInlineBold(ln.replace(/^(-|\d+\.)\s+/, ""))}
            </li>
          ))}
        </ListTag>
      );
    }
    if (trimmed.startsWith("|")) {
      const rows = trimmed
        .split("\n")
        .filter((r) => !r.includes("---"))
        .map((r) =>
          r
            .split("|")
            .map((c) => c.trim())
            .filter(Boolean)
        );
      if (rows.length >= 2) {
        return (
          <div key={i} className="my-5 overflow-x-auto rounded-xl border border-stone-200">
            <table className="w-full text-left text-sm">
              <thead className="bg-stone-100 font-bold text-[#202124]">
                <tr>
                  {rows[0].map((h, hi) => (
                    <th key={hi} className="p-3">{renderInlineBold(h)}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-stone-200">
                {rows.slice(1).map((r, ri) => (
                  <tr key={ri} className="hover:bg-stone-50/70">
                    {r.map((c, ci) => (
                      <td key={ci} className="p-3 text-stone-700">{renderInlineBold(c)}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        );
      }
    }
    return (
      <p key={i} className="my-3 leading-relaxed text-stone-700">
        {renderInlineBold(trimmed)}
      </p>
    );
  });
}

export async function ArticleDetailView({ slug }: { slug: string }) {
  const article = await fetchServerJson<ArticleDTO>(`/api/v1/public/articles/${slug}`);
  if (!article) notFound();

  return (
    <main className="mx-auto max-w-4xl px-4 py-8">
      {article.seo?.schema_json && (
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(article.seo.schema_json) }} />
      )}
      {article.seo?.faq_schema_json && (
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(article.seo.faq_schema_json) }} />
      )}

      <nav aria-label="Breadcrumb" className="mb-5 text-xs font-medium text-stone-500">
        <ol className="flex flex-wrap items-center gap-1.5">
          <li><Link href="/" className="hover:text-[#F97316]">Trang chủ</Link></li>
          <li>›</li>
          <li><Link href="/blog" className="hover:text-[#F97316]">Bài viết</Link></li>
          {article.category && (
            <>
              <li>›</li>
              <li>
                <Link href={`/blog?category=${article.category.slug}`} className="hover:text-[#F97316]">
                  {article.category.name}
                </Link>
              </li>
            </>
          )}
        </ol>
      </nav>

      <article className="rounded-3xl border border-stone-200 bg-white p-6 shadow-sm sm:p-10">
        <header className="mb-6 border-b border-stone-100 pb-6">
          <div className="mb-3 flex flex-wrap items-center gap-2 text-xs font-bold text-[#F97316]">
            <span>{article.category?.name || articleTypeLabel(article.article_type)}</span>
            {article.is_demo && (
              <span className="rounded bg-amber-100 px-2 py-0.5 text-amber-900">BÀI VIẾT DEMO</span>
            )}
          </div>
          <h1 className="text-2xl font-extrabold leading-tight text-[#202124] sm:text-3xl">{article.title}</h1>
          <p className="mt-3 text-base text-stone-600">{article.excerpt}</p>

          <div className="mt-4 flex flex-wrap items-center gap-4 text-xs text-stone-500">
            <span>Biên tập: <strong>{article.author_name}</strong></span>
            {article.published_at && (
              <span className="inline-flex items-center gap-1">
                <Clock className="h-3.5 w-3.5" />
                {formatDateTimeVN(article.published_at)}
              </span>
            )}
          </div>

          {/* Recipe quick bar if recipe */}
          {article.recipe_meta && Object.keys(article.recipe_meta).length > 0 && (
            <div className="mt-5 flex flex-wrap gap-3 rounded-2xl bg-[#FFF7ED] p-4 text-xs font-bold text-[#C2410C]">
              {article.recipe_meta.temperature && (
                <span className="inline-flex items-center gap-1">
                  <Flame className="h-4 w-4" />
                  Nhiệt độ: {article.recipe_meta.temperature}
                </span>
              )}
              {article.recipe_meta.prep_minutes && <span>• Sơ chế: {article.recipe_meta.prep_minutes} phút</span>}
              {article.recipe_meta.cook_minutes && <span>• Nướng: {article.recipe_meta.cook_minutes} phút</span>}
              {article.recipe_meta.servings && <span>• Khẩu phần: {article.recipe_meta.servings}</span>}
            </div>
          )}
        </header>

        <div className="text-base">{renderSimpleMarkdown(article.content_markdown || "")}</div>

        {/* FAQ inside article */}
        {article.faq_items && article.faq_items.length > 0 && (
          <section className="mt-8 border-t border-stone-100 pt-6">
            <h2 className="mb-4 text-lg font-extrabold text-[#202124]">Câu hỏi thường gặp</h2>
            <div className="space-y-2.5">
              {article.faq_items.map((fq, idx) => (
                <details key={idx} className="rounded-xl border border-stone-200 p-4">
                  <summary className="cursor-pointer font-bold text-[#202124]">{fq.question}</summary>
                  <p className="mt-2 text-sm text-stone-600">{fq.answer}</p>
                </details>
              ))}
            </div>
          </section>
        )}
      </article>

      {/* Related Products Internal Linking */}
      {article.related_products && article.related_products.length > 0 && (
        <section className="mt-12">
          <h2 className="mb-5 text-xl font-extrabold text-[#202124]">Sản phẩm liên quan trong bài</h2>
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {article.related_products.map((p) => (
              <ProductCard key={p.id} product={p} ctaPosition="article_related" />
            ))}
          </div>
        </section>
      )}
    </main>
  );
}
