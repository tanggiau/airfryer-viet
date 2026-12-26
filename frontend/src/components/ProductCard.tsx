import Link from "next/link";
import { ExternalLink, Sparkles, Star } from "lucide-react";
import { ProductCardDTO } from "@/lib/api";
import { formatDateTimeVN, formatVND, productTypeLabel } from "@/lib/format";
import { CompareToggleButton } from "@/components/CompareFloatingBar";

export function ProductCard({
  product,
  ctaPosition = "product_card",
  priority = false,
}: {
  product: ProductCardDTO;
  ctaPosition?: string;
  priority?: boolean;
}) {
  return (
    <article className="product-card-container group flex flex-col justify-between rounded-2xl border border-stone-200/90 bg-white p-4 shadow-sm transition hover:-translate-y-0.5 hover:border-stone-300 hover:shadow-md">
      <div>
        {/* Media Frame */}
        <div className="relative mb-4 overflow-hidden rounded-xl bg-[#F5F5F2]">
          <Link href={`/san-pham/${product.slug}`} className="block">
            <img
              src={product.primary_image || "/images/airfryer-placeholder.svg"}
              alt={product.name}
              width={400}
              height={400}
              {...(priority ? { fetchPriority: "high" } : { loading: "lazy" })}
              className="aspect-square w-full object-contain p-3 transition duration-300 group-hover:scale-105"
            />
          </Link>

          {/* Badges */}
          <div className="pointer-events-none absolute left-2.5 top-2.5 flex flex-wrap gap-1.5">
            {product.badge_label && (
              <span className="inline-flex items-center gap-1 rounded-full bg-[#202124]/90 px-2.5 py-1 text-[11px] font-bold text-white">
                <Sparkles className="h-3 w-3 text-[#F97316]" aria-hidden="true" />
                {product.badge_label}
              </span>
            )}
            {product.discount_percent && product.discount_percent > 0 ? (
              <span className="rounded-full bg-[#F97316] px-2.5 py-1 text-[11px] font-extrabold text-white">
                -{product.discount_percent}%
              </span>
            ) : null}
          </div>
        </div>

        {/* Brand & Specs Pill */}
        <div className="mb-1.5 flex items-center justify-between gap-2 text-xs">
          {product.brand ? (
            <Link
              href={`/noi-chien-khong-dau/${product.brand.slug}`}
              className="font-bold uppercase tracking-wider text-stone-500 underline-offset-4 hover:text-[#F97316] hover:underline"
            >
              {product.brand.name}
            </Link>
          ) : (
            <span className="font-semibold text-stone-400">{productTypeLabel(product.product_type)}</span>
          )}

          {/* Only render rating if verified official_rating or editorial_score exists */}
          {product.official_rating ? (
            <span className="inline-flex items-center gap-1 font-bold text-amber-600">
              <Star className="h-3.5 w-3.5 fill-amber-500 text-amber-500" aria-hidden="true" />
              {product.official_rating}
            </span>
          ) : product.editorial_score ? (
            <span className="rounded-md bg-[#ECFDF3] px-2 py-0.5 text-[11px] font-bold text-[#2F6B39]">
              Điểm biên tập: {product.editorial_score}/10
            </span>
          ) : null}
        </div>

        {/* Title */}
        <h3 className="mb-2 text-base font-bold leading-snug text-[#202124]">
          <Link href={`/san-pham/${product.slug}`} className="line-clamp-2 hover:text-[#F97316]">
            {product.name}
          </Link>
        </h3>

        {/* Technical quick tags */}
        <ul className="mb-3 flex flex-wrap gap-1.5 text-[11px] font-semibold text-stone-600">
          {product.capacity_liters ? (
            <li className="rounded-md bg-[#FAFAF8] px-2 py-1 ring-1 ring-stone-200">{product.capacity_liters} Lít</li>
          ) : null}
          {product.power_watts ? (
            <li className="rounded-md bg-[#FAFAF8] px-2 py-1 ring-1 ring-stone-200">{product.power_watts}W</li>
          ) : null}
          <li className="rounded-md bg-[#FAFAF8] px-2 py-1 ring-1 ring-stone-200">
            {productTypeLabel(product.product_type)}
          </li>
        </ul>
      </div>

      {/* Price + Actions */}
      <footer className="border-t border-stone-100 pt-3">
        <div className="mb-2.5">
          <div className="flex flex-wrap items-baseline gap-2">
            <span className="text-lg font-extrabold text-[#EA580C]">{formatVND(product.current_price)}</span>
            {product.original_price && product.current_price && product.original_price > product.current_price ? (
              <span className="text-xs text-stone-400 line-through">{formatVND(product.original_price)}</span>
            ) : null}
          </div>
          {product.price_updated_at && (
            <p className="text-[11px] text-stone-400">Cập nhật: {formatDateTimeVN(product.price_updated_at)}</p>
          )}
        </div>

        <div className="mb-2 flex items-center justify-between gap-2">
          <CompareToggleButton item={{ id: product.id, slug: product.slug, name: product.name }} />
          <Link
            href={`/san-pham/${product.slug}`}
            className="text-xs font-bold text-[#202124] underline-offset-4 hover:text-[#F97316] hover:underline"
          >
            Xem chi tiết
          </Link>
        </div>

        <a
          href={`${product.go_url}?pos=${encodeURIComponent(ctaPosition)}`}
          target="_blank"
          rel="sponsored nofollow noopener"
          className="flex w-full items-center justify-center gap-1.5 rounded-xl bg-[#F97316] px-4 py-2.5 text-sm font-bold text-white shadow-sm transition hover:bg-[#EA580C]"
        >
          Mua tại Shopee
          <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
        </a>
      </footer>
    </article>
  );
}
