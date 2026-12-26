import Link from "next/link";
import type { Metadata } from "next";
import { BrandDTO, CategoryDTO, ProductCardDTO, fetchServerJson } from "@/lib/api";
import { ProductCard } from "@/components/ProductCard";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Danh Mục Nồi Chiên Không Dầu — Lọc Theo Thương Hiệu, Dung Tích & Giá",
  description:
    "Khám phá và lọc nồi chiên không dầu theo thương hiệu, mức giá, dung tích lít, công suất và kiểu nồi giỏ kéo, hai ngăn hoặc lò cửa kính.",
  alternates: { canonical: "/noi-chien-khong-dau" },
};

interface ProductListResponse {
  total: number;
  page: number;
  limit: number;
  active_category: CategoryDTO | null;
  active_brand: BrandDTO | null;
  items: ProductCardDTO[];
}

export async function CatalogView({
  searchParams,
  fixedBrandSlug,
}: {
  searchParams: Record<string, string | string[] | undefined>;
  fixedBrandSlug?: string;
}) {
  const sp = (k: string) => {
    const v = searchParams[k];
    return Array.isArray(v) ? v[0] || "" : v || "";
  };

  const brand = fixedBrandSlug || sp("brand");
  const category = sp("category");
  const product_type = sp("product_type");
  const min_price = sp("min_price");
  const max_price = sp("max_price");
  const min_capacity = sp("min_capacity");
  const max_capacity = sp("max_capacity");
  const min_power = sp("min_power");
  const q = sp("q");
  const sort = sp("sort") || "featured";

  const qs = new URLSearchParams();
  if (brand) qs.set("brand", brand);
  if (category) qs.set("category", category);
  if (product_type) qs.set("product_type", product_type);
  if (min_price) qs.set("min_price", min_price);
  if (max_price) qs.set("max_price", max_price);
  if (min_capacity) qs.set("min_capacity", min_capacity);
  if (max_capacity) qs.set("max_capacity", max_capacity);
  if (min_power) qs.set("min_power", min_power);
  if (q) qs.set("q", q);
  if (sort) qs.set("sort", sort);

  const [listData, brandsRes, catsRes] = await Promise.all([
    fetchServerJson<ProductListResponse>(`/api/v1/public/products?${qs.toString()}`),
    fetchServerJson<{ items: BrandDTO[] }>("/api/v1/public/brands"),
    fetchServerJson<{ items: CategoryDTO[] }>("/api/v1/public/categories"),
  ]);

  const products = listData?.items || [];
  const total = listData?.total || 0;
  const brands = brandsRes?.items || [];
  const categories = catsRes?.items || [];
  const activeBrand = listData?.active_brand;
  const activeCategory = listData?.active_category;

  const headingTitle = activeBrand
    ? `Nồi chiên không dầu ${activeBrand.name}`
    : activeCategory
      ? activeCategory.name
      : "Nồi chiên không dầu";

  const headingDesc =
    activeBrand?.description ||
    activeCategory?.description ||
    "Lựa chọn thiết kế hiện đại, đối chiếu thông số minh bạch theo dung tích, công suất và ngân sách gia đình bạn.";

  const baseAction = fixedBrandSlug ? `/noi-chien-khong-dau/${fixedBrandSlug}` : "/noi-chien-khong-dau";

  return (
    <main className="mx-auto max-w-7xl px-4 py-8">
      {/* Breadcrumb */}
      <nav aria-label="Breadcrumb" className="mb-4 text-xs font-medium text-stone-500">
        <ol className="flex flex-wrap items-center gap-1.5">
          <li><Link href="/" className="hover:text-[#F97316]">Trang chủ</Link></li>
          <li>/</li>
          <li><Link href="/noi-chien-khong-dau" className="hover:text-[#F97316]">Nồi chiên không dầu</Link></li>
          {activeBrand && (
            <>
              <li>/</li>
              <li className="font-bold text-[#202124]">{activeBrand.name}</li>
            </>
          )}
          {activeCategory && !activeBrand && (
            <>
              <li>/</li>
              <li className="font-bold text-[#202124]">{activeCategory.name}</li>
            </>
          )}
        </ol>
      </nav>

      {/* Editorial Header (Inspired by Ref Image 3) */}
      <div className="mb-8 grid gap-4 border-b border-stone-200 pb-6 lg:grid-cols-12 lg:items-end">
        <div className="lg:col-span-5">
          <h1 className="text-3xl font-extrabold tracking-tight text-[#202124]">{headingTitle}</h1>
        </div>
        <div className="lg:col-span-7">
          <p className="text-sm leading-relaxed text-stone-600">{headingDesc}</p>
        </div>
      </div>

      <div className="grid gap-8 lg:grid-cols-12">
        {/* LEFT SIDEBAR FILTERS */}
        <aside aria-label="Bộ lọc sản phẩm" className="lg:col-span-3">
          <form action={baseAction} method="GET" className="space-y-5 rounded-2xl border border-stone-200 bg-white p-5">
            <div className="flex items-center justify-between border-b border-stone-100 pb-3">
              <strong className="text-xs font-extrabold uppercase tracking-wider text-[#202124]">BỘ LỌC</strong>
              <Link
                href={baseAction}
                className="rounded-lg border border-stone-200 px-2.5 py-1 text-[11px] font-bold text-stone-600 hover:border-[#F97316] hover:text-[#F97316]"
              >
                XÓA TẤT CẢ
              </Link>
            </div>

            <div>
              <label htmlFor="filter-q" className="mb-1.5 block text-xs font-bold text-stone-700">
                Tìm theo tên / mã
              </label>
              <input
                id="filter-q"
                name="q"
                type="search"
                defaultValue={q}
                placeholder="VD: HD9280, DualZone..."
                className="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm focus:border-[#F97316] focus:outline-none"
              />
            </div>

            {!fixedBrandSlug && (
              <details open className="border-t border-stone-100 pt-3">
                <summary className="cursor-pointer text-xs font-extrabold uppercase tracking-wider text-[#202124]">
                  Thương hiệu
                </summary>
                <div className="mt-2.5 space-y-1.5 text-sm">
                  <label className="flex items-center gap-2">
                    <input type="radio" name="brand" value="" defaultChecked={!brand} className="accent-[#F97316]" />
                    <span>Tất cả thương hiệu</span>
                  </label>
                  {brands.map((b) => (
                    <label key={b.id} className="flex items-center gap-2">
                      <input
                        type="radio"
                        name="brand"
                        value={b.slug}
                        defaultChecked={brand === b.slug}
                        className="accent-[#F97316]"
                      />
                      <span>{b.name}</span>
                    </label>
                  ))}
                </div>
              </details>
            )}

            <details open className="border-t border-stone-100 pt-3">
              <summary className="cursor-pointer text-xs font-extrabold uppercase tracking-wider text-[#202124]">
                Phân khúc danh mục
              </summary>
              <select
                name="category"
                defaultValue={category}
                aria-label="Chọn phân khúc danh mục"
                className="mt-2.5 w-full rounded-xl border border-stone-300 bg-white px-3 py-2 text-sm"
              >
                <option value="">Tất cả phân khúc</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.slug}>{c.name}</option>
                ))}
              </select>
            </details>

            <details open className="border-t border-stone-100 pt-3">
              <summary className="cursor-pointer text-xs font-extrabold uppercase tracking-wider text-[#202124]">
                Khoảng giá (VNĐ)
              </summary>
              <div className="mt-2.5 grid grid-cols-2 gap-2">
                <input
                  name="min_price"
                  type="number"
                  min={0}
                  step={100000}
                  defaultValue={min_price}
                  placeholder="Từ (đ)"
                  aria-label="Giá tối thiểu"
                  className="w-full rounded-xl border border-stone-300 px-2.5 py-2 text-xs"
                />
                <input
                  name="max_price"
                  type="number"
                  min={0}
                  step={100000}
                  defaultValue={max_price}
                  placeholder="Đến (đ)"
                  aria-label="Giá tối đa"
                  className="w-full rounded-xl border border-stone-300 px-2.5 py-2 text-xs"
                />
              </div>
            </details>

            <details open className="border-t border-stone-100 pt-3">
              <summary className="cursor-pointer text-xs font-extrabold uppercase tracking-wider text-[#202124]">
                Dung tích (Lít) &amp; Công suất
              </summary>
              <div className="mt-2.5 grid grid-cols-2 gap-2">
                <input
                  name="min_capacity"
                  type="number"
                  min={0}
                  step={0.5}
                  defaultValue={min_capacity}
                  placeholder="Từ Lít"
                  aria-label="Dung tích tối thiểu"
                  className="w-full rounded-xl border border-stone-300 px-2.5 py-2 text-xs"
                />
                <input
                  name="max_capacity"
                  type="number"
                  min={0}
                  step={0.5}
                  defaultValue={max_capacity}
                  placeholder="Đến Lít"
                  aria-label="Dung tích tối đa"
                  className="w-full rounded-xl border border-stone-300 px-2.5 py-2 text-xs"
                />
              </div>
              <input
                name="min_power"
                type="number"
                min={0}
                step={100}
                defaultValue={min_power}
                placeholder="Công suất tối thiểu (VD: 1700W)"
                aria-label="Công suất tối thiểu"
                className="mt-2 w-full rounded-xl border border-stone-300 px-2.5 py-2 text-xs"
              />
            </details>

            <details open className="border-t border-stone-100 pt-3">
              <summary className="cursor-pointer text-xs font-extrabold uppercase tracking-wider text-[#202124]">
                Loại nồi chiên
              </summary>
              <select
                name="product_type"
                defaultValue={product_type}
                aria-label="Loại nồi chiên"
                className="mt-2.5 w-full rounded-xl border border-stone-300 bg-white px-3 py-2 text-sm"
              >
                <option value="">Tất cả kiểu thiết kế</option>
                <option value="single_basket">Nồi chiên giỏ kéo đơn</option>
                <option value="dual_basket">Nồi chiên hai ngăn độc lập</option>
                <option value="oven_glass">Lò chiên cửa kính</option>
                <option value="steam_fryer">Nồi chiên kết hợp hấp</option>
                <option value="accessory">Phụ kiện nồi chiên</option>
              </select>
            </details>

            <div>
              <label htmlFor="filter-sort" className="mb-1.5 block text-xs font-extrabold uppercase tracking-wider text-[#202124]">
                Sắp xếp theo
              </label>
              <select
                id="filter-sort"
                name="sort"
                defaultValue={sort}
                className="w-full rounded-xl border border-stone-300 bg-white px-3 py-2 text-sm font-semibold"
              >
                <option value="featured">Đề xuất nổi bật</option>
                <option value="price_asc">Giá tăng dần</option>
                <option value="price_desc">Giá giảm dần</option>
                <option value="newest">Sản phẩm mới nhất</option>
              </select>
            </div>

            <button
              type="submit"
              className="w-full rounded-xl bg-[#202124] py-2.5 text-sm font-bold text-white transition hover:bg-[#F97316]"
            >
              Áp dụng bộ lọc
            </button>
          </form>
        </aside>

        {/* RIGHT PRODUCT GRID */}
        <section className="lg:col-span-9">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <p className="text-xs font-extrabold uppercase tracking-wider text-stone-600">
              {total} SẢN PHẨM PHÙ HỢP
            </p>
            <div className="flex flex-wrap gap-2 text-xs font-semibold">
              {[
                { key: "featured", label: "Nổi bật" },
                { key: "price_asc", label: "Giá thấp → cao" },
                { key: "price_desc", label: "Giá cao → thấp" },
                { key: "newest", label: "Mới nhất" },
              ].map((s) => {
                const nextQs = new URLSearchParams(qs.toString());
                nextQs.set("sort", s.key);
                return (
                  <Link
                    key={s.key}
                    href={`${baseAction}?${nextQs.toString()}`}
                    className={`rounded-full px-3 py-1.5 transition ${
                      sort === s.key
                        ? "bg-[#202124] text-white"
                        : "border border-stone-200 bg-white text-stone-600 hover:border-[#F97316]"
                    }`}
                  >
                    {s.label}
                  </Link>
                );
              })}
            </div>
          </div>

          {products.length === 0 ? (
            <div className="rounded-2xl border border-stone-200 bg-white p-12 text-center">
              <p className="text-base font-bold text-[#202124]">Không tìm thấy sản phẩm khớp bộ lọc hiện tại.</p>
              <p className="mt-1 text-sm text-stone-500">Bạn hãy thử mở rộng khoảng giá hoặc xóa bớt điều kiện lọc.</p>
              <Link
                href={baseAction}
                className="mt-4 inline-block rounded-xl bg-[#F97316] px-5 py-2.5 text-sm font-bold text-white"
              >
                Xem lại tất cả sản phẩm
              </Link>
            </div>
          ) : (
            <div className="grid gap-6 sm:grid-cols-2 xl:grid-cols-3">
              {products.map((p, idx) => (
                <ProductCard key={p.id} product={p} ctaPosition="category_listing" priority={idx < 2} />
              ))}
            </div>
          )}
        </section>
      </div>
    </main>
  );
}

export default async function CatalogPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const sp = await searchParams;
  return <CatalogView searchParams={sp} />;
}
