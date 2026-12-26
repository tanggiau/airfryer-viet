import Link from "next/link";
import { notFound } from "next/navigation";
import type { Metadata } from "next";
import { Check, Clock, ExternalLink, Info, ShieldCheck, Star, XCircle } from "lucide-react";
import { ProductDetailDTO, fetchServerJson } from "@/lib/api";
import { formatDateTimeVN, formatVND, productTypeLabel } from "@/lib/format";
import { ProductGallery } from "@/components/ProductGallery";
import { ProductCard } from "@/components/ProductCard";
import { CompareToggleButton } from "@/components/CompareFloatingBar";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params;
  const prod = await fetchServerJson<ProductDetailDTO>(`/api/v1/public/products/${slug}`);
  if (!prod) return { title: "Không tìm thấy sản phẩm" };
  return {
    title: prod.seo.meta_title,
    description: prod.seo.meta_description,
    alternates: { canonical: prod.seo.canonical_url },
    openGraph: {
      title: prod.seo.og_title,
      description: prod.seo.og_description,
      images: prod.seo.og_image ? [prod.seo.og_image] : [],
    },
  };
}

export default async function ProductDetailPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const product = await fetchServerJson<ProductDetailDTO>(`/api/v1/public/products/${slug}`);
  if (!product) notFound();

  const breadcrumbSchema = {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: [
      { "@type": "ListItem", position: 1, name: "Trang chủ", item: `${process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000"}/` },
      { "@type": "ListItem", position: 2, name: "Nồi chiên không dầu", item: `${process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000"}/noi-chien-khong-dau` },
      { "@type": "ListItem", position: 3, name: product.name },
    ],
  };

  return (
    <main className="mx-auto max-w-7xl px-4 pb-24 pt-6">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(product.seo.schema_json) }} />
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(breadcrumbSchema) }} />

      {/* Breadcrumb */}
      <nav aria-label="Breadcrumb" className="mb-6 text-xs font-medium text-stone-500">
        <ol className="flex flex-wrap items-center gap-1.5">
          <li><Link href="/" className="hover:text-[#F97316]">Trang chủ</Link></li>
          <li>›</li>
          <li><Link href="/noi-chien-khong-dau" className="hover:text-[#F97316]">Nồi chiên không dầu</Link></li>
          {product.brand && (
            <>
              <li>›</li>
              <li>
                <Link href={`/noi-chien-khong-dau/${product.brand.slug}`} className="hover:text-[#F97316]">
                  {product.brand.name}
                </Link>
              </li>
            </>
          )}
          <li>›</li>
          <li className="font-bold text-[#202124]">{product.name}</li>
        </ol>
      </nav>

      {/* TOP 2-COLUMN EDITORIAL SHOWCASE (Inspired by Ref Image 2 Myer) */}
      <div className="grid gap-10 lg:grid-cols-12">
        {/* Left Gallery */}
        <div className="lg:col-span-6">
          <ProductGallery images={product.images} productName={product.name} />
        </div>

        {/* Right Info & Conversion Panel */}
        <div className="space-y-5 lg:col-span-6">
          <div className="flex flex-wrap items-center gap-2.5">
            {product.brand && (
              <Link
                href={`/noi-chien-khong-dau/${product.brand.slug}`}
                className="text-sm font-extrabold uppercase tracking-wider text-[#202124] underline decoration-2 underline-offset-4 hover:text-[#F97316]"
              >
                {product.brand.name}
              </Link>
            )}
            <span className="rounded-md bg-stone-100 px-2 py-0.5 text-xs font-bold text-stone-600">
              Mã: {product.code}
            </span>
            {product.is_demo && (
              <span className="rounded-md bg-amber-100 px-2.5 py-0.5 text-xs font-extrabold text-amber-900">
                DỮ LIỆU DEMO
              </span>
            )}
          </div>

          <h1 className="text-2xl font-extrabold leading-snug text-[#202124] sm:text-3xl">{product.name}</h1>

          {/* Price Block with transparent sync timestamp */}
          <div className="rounded-2xl border border-stone-200 bg-white p-5">
            <div className="flex flex-wrap items-baseline gap-3">
              <span className="text-3xl font-extrabold text-[#EA580C]">{formatVND(product.current_price)}</span>
              {product.original_price && product.current_price && product.original_price > product.current_price ? (
                <>
                  <span className="text-base text-stone-400 line-through">{formatVND(product.original_price)}</span>
                  <span className="rounded-lg bg-[#FFF7ED] px-2.5 py-1 text-xs font-extrabold text-[#EA580C]">
                    Tiết kiệm {product.discount_percent}%
                  </span>
                </>
              ) : null}
            </div>

            <p className="mt-2 flex items-center gap-1.5 text-xs text-stone-500">
              <Clock className="h-3.5 w-3.5 text-stone-400" aria-hidden="true" />
              Giá ghi nhận lần cuối: <strong>{formatDateTimeVN(product.price_updated_at)}</strong>
              {product.shopee_shop_name ? ` • Gian hàng: ${product.shopee_shop_name}` : ""}
            </p>

            {/* Verified Rating ONLY if real source exists */}
            <div className="mt-3 flex flex-wrap items-center gap-3">
              {product.official_rating ? (
                <span className="inline-flex items-center gap-1 text-sm font-bold text-amber-600">
                  <Star className="h-4 w-4 fill-amber-500 text-amber-500" aria-hidden="true" />
                  {product.official_rating}/5 (Nguồn Shopee API)
                </span>
              ) : null}
              {product.editorial_score ? (
                <span className="rounded-lg bg-[#ECFDF3] px-3 py-1 text-xs font-extrabold text-[#2F6B39]">
                  Đánh giá biên tập AirFryer Việt: {product.editorial_score}/10
                </span>
              ) : null}
              <CompareToggleButton item={{ id: product.id, slug: product.slug, name: product.name }} />
            </div>

            {/* Primary CTA */}
            <div className="mt-5">
              <a
                href={`${product.go_url}?pos=product_detail_primary`}
                target="_blank"
                rel="sponsored nofollow noopener"
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#F97316] px-6 py-4 text-base font-extrabold uppercase tracking-wide text-white shadow-lg shadow-orange-500/20 transition hover:bg-[#EA580C]"
              >
                Mua tại Shopee — Xem giá &amp; Voucher hiện tại
                <ExternalLink className="h-4 w-4" aria-hidden="true" />
              </a>
              <p className="mt-2 flex items-center gap-1.5 text-[11px] text-stone-500">
                <ShieldCheck className="h-3.5 w-3.5 shrink-0 text-[#65A66F]" aria-hidden="true" />
                Liên kết tiếp thị liên kết minh bạch: bạn mua trực tiếp trên Shopee không phát sinh phụ phí.
              </p>
            </div>
          </div>

          {/* Core Quick Specs Grid — Adapts cleanly between Air Fryers & Accessories */}
          {product.product_type === "accessory" ? (
            <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div className="rounded-xl border border-stone-200 bg-white p-3">
                <dt className="text-[11px] font-semibold text-stone-500">Phân loại</dt>
                <dd className="mt-0.5 text-sm font-extrabold text-[#202124]">Phụ kiện nồi chiên</dd>
              </div>
              <div className="rounded-xl border border-stone-200 bg-white p-3">
                <dt className="text-[11px] font-semibold text-stone-500">
                  {product.attributes[1]?.attr_label || "Chất liệu"}
                </dt>
                <dd className="mt-0.5 line-clamp-2 text-xs font-extrabold text-[#202124]">
                  {product.attributes[1]?.attr_value || "Chịu nhiệt an toàn"}
                </dd>
              </div>
              <div className="rounded-xl border border-stone-200 bg-white p-3">
                <dt className="text-[11px] font-semibold text-stone-500">
                  {product.attributes[2]?.attr_label || "Đặc tính"}
                </dt>
                <dd className="mt-0.5 line-clamp-2 text-xs font-extrabold text-[#202124]">
                  {product.attributes[2]?.attr_value || "Dễ vệ sinh, tái sử dụng"}
                </dd>
              </div>
              <div className="rounded-xl border border-stone-200 bg-white p-3">
                <dt className="text-[11px] font-semibold text-stone-500">Gian hàng / Bảo hành</dt>
                <dd className="mt-0.5 truncate text-xs font-extrabold text-[#202124]">
                  {product.shopee_shop_name || "Theo chính sách Shopee"}
                </dd>
              </div>
            </dl>
          ) : (
            <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div className="rounded-xl border border-stone-200 bg-white p-3">
                <dt className="text-[11px] font-semibold text-stone-500">Dung tích</dt>
                <dd className="mt-0.5 text-sm font-extrabold text-[#202124]">
                  {product.capacity_liters ? `${product.capacity_liters} Lít` : "Theo phiên bản"}
                </dd>
              </div>
              <div className="rounded-xl border border-stone-200 bg-white p-3">
                <dt className="text-[11px] font-semibold text-stone-500">Công suất</dt>
                <dd className="mt-0.5 text-sm font-extrabold text-[#202124]">
                  {product.power_watts ? `${product.power_watts}W` : "Theo công bố hãng"}
                </dd>
              </div>
              <div className="rounded-xl border border-stone-200 bg-white p-3">
                <dt className="text-[11px] font-semibold text-stone-500">Thiết kế</dt>
                <dd className="mt-0.5 text-sm font-extrabold text-[#202124]">{productTypeLabel(product.product_type)}</dd>
              </div>
              <div className="rounded-xl border border-stone-200 bg-white p-3">
                <dt className="text-[11px] font-semibold text-stone-500">Bảo hành</dt>
                <dd className="mt-0.5 text-sm font-extrabold text-[#202124]">
                  {product.warranty_months ? `${product.warranty_months} tháng` : "Theo gian hàng"}
                </dd>
              </div>
            </dl>
          )}

          {product.technology && (
            <p className="rounded-xl bg-stone-100 px-4 py-2.5 text-xs font-semibold text-stone-700">
              <strong>{product.product_type === "accessory" ? "Đặc điểm thiết kế:" : "Công nghệ gia nhiệt:"}</strong>{" "}
              {product.technology}
            </p>
          )}

          {product.short_description && (
            <p className="text-sm leading-relaxed text-stone-700">{product.short_description}</p>
          )}

          {/* Accordion Disclosures (Myer style) */}
          <div className="divide-y divide-stone-200 rounded-2xl border border-stone-200 bg-white">
            <details open className="p-4">
              <summary className="cursor-pointer text-sm font-extrabold text-[#202124]">
                Thông số kỹ thuật chi tiết
              </summary>
              <dl className="mt-3 divide-y divide-stone-100 text-sm">
                {product.brand?.name && (
                  <div className="flex justify-between py-2">
                    <dt className="text-stone-500">Thương hiệu</dt>
                    <dd className="font-semibold">{product.brand.name}</dd>
                  </div>
                )}
                {product.shopee_shop_name && (
                  <div className="flex justify-between py-2">
                    <dt className="text-stone-500">Gian hàng phân phối</dt>
                    <dd className="font-semibold">{product.shopee_shop_name}</dd>
                  </div>
                )}
                {product.technology && (
                  <div className="flex justify-between gap-4 py-2">
                    <dt className="text-stone-500">
                      {product.product_type === "accessory" ? "Đặc tính kỹ thuật" : "Công nghệ"}
                    </dt>
                    <dd className="text-right font-semibold">{product.technology}</dd>
                  </div>
                )}
                {product.attributes.map((a) => (
                  <div key={a.id} className="flex justify-between gap-4 py-2">
                    <dt className="text-stone-500">{a.attr_label}</dt>
                    <dd className="text-right font-semibold">
                      {a.attr_value} {a.attr_unit}
                    </dd>
                  </div>
                ))}
                <div className="flex justify-between gap-4 py-2 text-xs">
                  <dt className="text-stone-400">Nguồn chuẩn hóa dữ liệu</dt>
                  <dd className="font-semibold text-stone-500">
                    {product.data_source === "shopee_api"
                      ? "Shopee Affiliate Open API"
                      : product.data_source === "csv"
                        ? "Dữ liệu CSV Shopee đã đối chiếu"
                        : product.data_source === "external_api"
                          ? "Đối tác External Data API"
                          : "Biên tập viên nhập & kiểm chứng"}
                    {product.data_verified_at ? ` • Xác minh: ${formatDateTimeVN(product.data_verified_at)}` : ""}
                  </dd>
                </div>
              </dl>
            </details>

            {product.supplier_description && (
              <details className="p-4">
                <summary className="cursor-pointer text-sm font-extrabold text-[#202124]">
                  Thông tin công bố từ nhà cung cấp
                </summary>
                <p className="mt-3 whitespace-pre-line text-sm leading-relaxed text-stone-600">
                  {product.supplier_description}
                </p>
              </details>
            )}
          </div>
        </div>
      </div>

      {/* PROS & CONS + EDITORIAL REVIEW SECTION */}
      <section className="mt-12 grid gap-8 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-7">
          <div className="rounded-2xl border border-stone-200 bg-white p-6">
            <div className="mb-3 flex items-center gap-2 text-xs font-extrabold uppercase tracking-wider text-[#F97316]">
              <Info className="h-4 w-4" aria-hidden="true" />
              Nhận xét độc lập của AirFryer Việt
            </div>
            <h2 className="mb-3 text-xl font-extrabold text-[#202124]">Đánh giá biên tập</h2>
            <p className="whitespace-pre-line text-sm leading-relaxed text-stone-700">
              {product.editorial_review ||
                "Đội ngũ biên tập đang tổng hợp bản phân tích chi tiết cho sản phẩm này dựa trên tài liệu kỹ thuật chính thức."}
            </p>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:col-span-5">
          <div className="rounded-2xl border border-[#65A66F]/30 bg-[#ECFDF3]/60 p-5">
            <h3 className="mb-3 text-sm font-extrabold uppercase tracking-wider text-[#2F6B39]">Ưu điểm nổi bật</h3>
            <ul className="space-y-2 text-sm text-stone-800">
              {(product.pros.length ? product.pros : ["Đang cập nhật ưu điểm xác thực"]).map((pr, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <Check className="mt-0.5 h-4 w-4 shrink-0 text-[#65A66F]" aria-hidden="true" />
                  <span>{pr}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="rounded-2xl border border-orange-200 bg-[#FFF7ED]/70 p-5">
            <h3 className="mb-3 text-sm font-extrabold uppercase tracking-wider text-[#C2410C]">Nhược điểm &amp; Lưu ý</h3>
            <ul className="space-y-2 text-sm text-stone-800">
              {(product.cons.length ? product.cons : ["Cần kiểm tra kích thước bàn bếp trước khi đặt"]).map((cn, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#F97316]" aria-hidden="true" />
                  <span>{cn}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {/* SIMILAR PRODUCTS */}
      {product.similar_products && product.similar_products.length > 0 && (
        <section className="mt-14">
          <h2 className="mb-6 text-2xl font-extrabold text-[#202124]">Sản phẩm tương tự</h2>
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {product.similar_products.map((sp) => (
              <ProductCard key={sp.id} product={sp} ctaPosition="detail_similar" />
            ))}
          </div>
        </section>
      )}

      {/* SAME PRICE SEGMENT PRODUCTS */}
      {product.same_segment_products && product.same_segment_products.length > 0 && (
        <section className="mt-14">
          <h2 className="mb-6 text-2xl font-extrabold text-[#202124]">Sản phẩm cùng phân khúc tầm giá</h2>
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {product.same_segment_products.map((sp) => (
              <ProductCard key={sp.id} product={sp} ctaPosition="detail_same_segment" />
            ))}
          </div>
        </section>
      )}

      {/* STICKY MOBILE CTA BAR */}
      <div className="fixed inset-x-0 bottom-0 z-30 flex items-center justify-between gap-3 border-t border-stone-200 bg-white/95 px-4 py-3 shadow-xl backdrop-blur md:hidden">
        <div className="min-w-0">
          <p className="truncate text-xs font-bold text-[#202124]">{product.name}</p>
          <p className="text-base font-extrabold text-[#EA580C]">{formatVND(product.current_price)}</p>
        </div>
        <a
          href={`${product.go_url}?pos=mobile_sticky_cta`}
          target="_blank"
          rel="sponsored nofollow noopener"
          className="shrink-0 rounded-xl bg-[#F97316] px-5 py-3 text-sm font-extrabold text-white shadow"
        >
          Mua tại Shopee ↗
        </a>
      </div>
    </main>
  );
}
