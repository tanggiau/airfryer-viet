import Link from "next/link";
import {
  ArrowUpRight,
  Award,
  BookOpen,
  ChefHat,
  CheckCircle2,
  ChevronRight,
  Clock,
  Columns2,
  Crown,
  ExternalLink,
  Flame,
  Gauge,
  Maximize2,
  Scale,
  ShieldCheck,
  Users,
  Wallet,
} from "lucide-react";
import { ArticleDTO, BrandDTO, CategoryDTO, ProductCardDTO, fetchServerJson } from "@/lib/api";
import { formatDateTimeVN, formatVND, productTypeLabel } from "@/lib/format";
import { ProductCard } from "@/components/ProductCard";

export const dynamic = "force-dynamic";

interface HomePayload {
  banners: Array<{
    id: number;
    title: string;
    subtitle: string;
    badge_text: string;
    image_url: string;
    cta_primary_label: string;
    cta_primary_url: string;
    cta_secondary_label: string;
    cta_secondary_url: string;
  }>;
  categories: CategoryDTO[];
  brands: BrandDTO[];
  featured_products: ProductCardDTO[];
  top_rated_products: ProductCardDTO[];
  comparison_products: ProductCardDTO[];
  buying_guides: ArticleDTO[];
  recipes: ArticleDTO[];
  faqs: Array<{ question: string; answer: string }>;
  affiliate_disclosure: string;
}

function getCategoryIcon(slug: string, name: string) {
  const key = `${slug} ${name}`.toLowerCase();
  if (key.includes("duoi-1") || key.includes("dưới 1")) {
    return { Icon: Wallet, bg: "bg-emerald-50 text-emerald-600 group-hover:bg-emerald-600 group-hover:text-white" };
  }
  if (key.includes("1-2") || key.includes("1–2")) {
    return { Icon: Users, bg: "bg-orange-50 text-[#F97316] group-hover:bg-[#F97316] group-hover:text-white" };
  }
  if (key.includes("2-3") || key.includes("2–3")) {
    return { Icon: Gauge, bg: "bg-amber-50 text-amber-600 group-hover:bg-amber-600 group-hover:text-white" };
  }
  if (key.includes("cao-cap") || key.includes("cao cấp")) {
    return { Icon: Crown, bg: "bg-yellow-50 text-amber-700 group-hover:bg-amber-600 group-hover:text-white" };
  }
  if (key.includes("dung-tich-lon") || key.includes("dung tích lớn")) {
    return { Icon: Maximize2, bg: "bg-sky-50 text-sky-600 group-hover:bg-sky-600 group-hover:text-white" };
  }
  if (key.includes("hai-ngan") || key.includes("hai ngăn")) {
    return { Icon: Columns2, bg: "bg-violet-50 text-violet-600 group-hover:bg-violet-600 group-hover:text-white" };
  }
  return { Icon: Flame, bg: "bg-[#FFF7ED] text-[#F97316] group-hover:bg-[#F97316] group-hover:text-white" };
}

export default async function HomePage() {
  const data = await fetchServerJson<HomePayload>("/api/v1/public/home");

  const hero = data?.banners?.[0] || {
    title: "Chọn Đúng Nồi Chiên Không Dầu Cho Căn Bếp Hiện Đại.",
    subtitle:
      "Đánh giá biên tập độc lập, đối chiếu thông số kỹ thuật minh bạch và cập nhật giá chính hãng trên Shopee Mall cho gia đình Việt.",
    badge_text: "CHUYÊN TRANG NỒI CHIÊN KHÔNG DẦU VIỆT NAM",
    image_url: "/images/hero-airfryer-editorial.svg",
    cta_primary_label: "Khám phá sản phẩm",
    cta_primary_url: "/noi-chien-khong-dau",
    cta_secondary_label: "Xem đánh giá",
    cta_secondary_url: "/blog?category=review-san-pham",
  };

  const categories = data?.categories || [];
  const brands = data?.brands || [];
  const featured = data?.featured_products || [];
  const topRated = data?.top_rated_products || [];
  const compareItems = data?.comparison_products || [];
  const guides = data?.buying_guides || [];
  const recipes = data?.recipes || [];
  const faqs = data?.faqs || [];

  const websiteJsonLd = {
    "@context": "https://schema.org",
    "@type": "WebSite",
    name: "AirFryer Việt",
    url: process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000",
    potentialAction: {
      "@type": "SearchAction",
      target: `${process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000"}/noi-chien-khong-dau?q={search_term_string}`,
      "query-input": "required name=search_term_string",
    },
  };

  const heroBannerImage =
    hero.image_url &&
    hero.image_url !== "/images/hero-airfryer-editorial.svg" &&
    !hero.image_url.endsWith(".svg")
      ? hero.image_url
      : "/images/hero-airfryer-banner.jpg";

  return (
    <main>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(websiteJsonLd) }} />

      {/* 1. FULL-BLEED CINEMATIC EDITORIAL HERO BANNER */}
      <section className="relative overflow-hidden bg-[#18191B] text-white">
        <div className="relative min-h-[480px] sm:min-h-[540px] lg:min-h-[600px]">
          {/* Full-bleed background kitchen photography */}
          <img
            src={heroBannerImage}
            alt="Nồi chiên không dầu cao cấp trong không gian bếp hiện đại AirFryer Việt"
            width={1600}
            height={900}
            fetchPriority="high"
            className="absolute inset-0 h-full w-full object-cover object-left md:object-center"
          />

          {/* Directional scrim overlay: keeps air fryer on left crisp, ensures text legibility on right */}
          <div
            aria-hidden="true"
            className="absolute inset-0 bg-gradient-to-t from-[#18191B]/95 via-[#18191B]/70 to-[#18191B]/45 md:bg-gradient-to-r md:from-[#18191B]/20 md:via-[#18191B]/70 md:to-[#18191B]/92"
          />

          <div className="relative mx-auto grid min-h-[480px] max-w-7xl items-end px-4 py-12 sm:min-h-[540px] md:grid-cols-12 md:items-center md:py-16 lg:min-h-[600px] lg:py-20">
            {/* Left spacer so the photorealistic air fryer stays unobstructed on desktop */}
            <div className="hidden md:col-span-5 md:block" aria-hidden="true" />

            {/* Right Editorial Copy */}
            <div className="space-y-6 md:col-span-7 md:pl-8 lg:pl-12">
              <p className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-black/35 px-3.5 py-1.5 text-xs font-bold tracking-wider text-[#F97316] backdrop-blur-md">
                <Flame className="h-3.5 w-3.5" aria-hidden="true" />
                {hero.badge_text}
              </p>

              <h1 className="text-3xl font-extrabold leading-[1.14] tracking-tight text-white drop-shadow-sm sm:text-4xl lg:text-5xl">
                Nơi Thiết Bị Bếp Tin Cậy{" "}
                <span className="text-[#F97316]">Đồng Hành Chuẩn Sống Lành Mạnh.</span>
              </h1>

              <p className="max-w-xl text-base leading-relaxed text-stone-200 sm:text-lg">
                {hero.subtitle}
              </p>

              <div className="flex flex-wrap items-center gap-4 pt-2">
                <Link
                  href={hero.cta_primary_url}
                  className="inline-flex items-center gap-2 rounded-xl bg-[#F97316] px-6 py-3.5 text-sm font-bold text-white shadow-lg shadow-orange-500/25 transition hover:bg-[#EA580C]"
                >
                  {hero.cta_primary_label}
                  <ChevronRight className="h-4 w-4" aria-hidden="true" />
                </Link>
                <Link
                  href={hero.cta_secondary_url}
                  className="inline-flex items-center gap-2 rounded-xl border border-white/25 bg-white/10 px-6 py-3.5 text-sm font-bold text-white backdrop-blur-md transition hover:bg-white/20"
                >
                  {hero.cta_secondary_label}
                  <ArrowUpRight className="h-4 w-4 text-[#F97316]" aria-hidden="true" />
                </Link>
              </div>

              <ul className="flex flex-wrap gap-x-6 gap-y-2 pt-2 text-xs font-medium text-stone-300">
                <li className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-[#65A66F]" aria-hidden="true" />
                  Phân tách rõ thông số hãng &amp; nhận định biên tập
                </li>
                <li className="inline-flex items-center gap-1.5">
                  <ShieldCheck className="h-4 w-4 text-[#65A66F]" aria-hidden="true" />
                  Hiển thị minh bạch thời điểm cập nhật giá
                </li>
              </ul>
            </div>
          </div>
        </div>

        {/* Sleek Dark Brand Strip */}
        {brands.length > 0 && (
          <div className="border-t border-white/10 bg-[#141517] py-5">
            <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4">
              <span className="text-xs font-bold uppercase tracking-widest text-stone-400">
                Thương hiệu nổi bật:
              </span>
              <div className="flex flex-wrap items-center gap-3 sm:gap-6">
                {brands.map((b) => (
                  <Link
                    key={b.id}
                    href={`/noi-chien-khong-dau/${b.slug}`}
                    className="rounded-lg px-2.5 py-1 text-sm font-extrabold tracking-wide text-stone-300 transition hover:bg-white/5 hover:text-[#F97316]"
                  >
                    {b.name}
                  </Link>
                ))}
              </div>
            </div>
          </div>
        )}
      </section>

      {/* 2. DANH MỤC SẢN PHẨM THEO NGÂN SÁCH & NHU CẦU */}
      <section className="mx-auto max-w-7xl px-4 py-14">
        <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-[#F97316]">Chọn theo phân khúc</p>
            <h2 className="mt-1 text-2xl font-extrabold text-[#202124] sm:text-3xl">
              Danh mục nồi chiên theo ngân sách &amp; nhu cầu gia đình
            </h2>
          </div>
          <Link
            href="/noi-chien-khong-dau"
            className="inline-flex items-center gap-1 text-sm font-bold text-[#202124] hover:text-[#F97316]"
          >
            Xem toàn bộ danh mục
            <ArrowUpRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {categories.slice(0, 6).map((cat) => {
            const { Icon, bg } = getCategoryIcon(cat.slug, cat.name);
            return (
              <Link
                key={cat.id}
                href={`/noi-chien-khong-dau?category=${cat.slug}`}
                className="group flex flex-col justify-between rounded-2xl border border-stone-200 bg-white p-6 transition hover:border-[#F97316] hover:shadow-md"
              >
                <div>
                  <span
                    className={`mb-3 inline-flex h-11 w-11 items-center justify-center rounded-xl transition-colors ${bg}`}
                  >
                    <Icon className="h-5 w-5" aria-hidden="true" />
                  </span>
                  <h3 className="text-lg font-extrabold text-[#202124] group-hover:text-[#F97316]">{cat.name}</h3>
                  <p className="mt-1.5 text-sm text-stone-600">{cat.description}</p>
                </div>
                <span className="mt-4 inline-flex items-center gap-1 text-xs font-bold text-[#F97316]">
                  Khám phá phân khúc
                  <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                </span>
              </Link>
            );
          })}
        </div>
      </section>

      {/* 3. SẢN PHẨM NỔI BẬT */}
      <section className="border-y border-stone-200/80 bg-white py-14">
        <div className="mx-auto max-w-7xl px-4">
          <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-[#F97316]">Tuyển chọn biên tập</p>
              <h2 className="mt-1 text-2xl font-extrabold text-[#202124] sm:text-3xl">Sản phẩm nổi bật</h2>
            </div>
            <Link
              href="/noi-chien-khong-dau"
              className="rounded-xl border border-stone-300 px-4 py-2 text-sm font-bold text-[#202124] hover:border-[#F97316] hover:text-[#F97316]"
            >
              Lọc theo thông số
            </Link>
          </div>

          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {featured.slice(0, 6).map((p) => (
              <ProductCard key={p.id} product={p} ctaPosition="home_featured" />
            ))}
          </div>
        </div>
      </section>

      {/* 4. SẢN PHẨM ĐƯỢC ĐÁNH GIÁ CAO */}
      {topRated.length > 0 && (
        <section className="mx-auto max-w-7xl px-4 py-14">
          <div className="mb-8">
            <p className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#65A66F]">
              <Award className="h-4 w-4" aria-hidden="true" />
              Điểm biên tập cao nhất
            </p>
            <h2 className="mt-1 text-2xl font-extrabold text-[#202124] sm:text-3xl">
              Sản phẩm được đánh giá cao theo hiệu năng &amp; độ bền
            </h2>
          </div>

          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {topRated.map((p) => (
              <ProductCard key={p.id} product={p} ctaPosition="home_top_rated" />
            ))}
          </div>
        </section>
      )}

      {/* 5. BẢNG SO SÁNH SẢN PHẨM TRỰC QUAN */}
      {compareItems.length >= 2 && (
        <section className="border-y border-stone-200/80 bg-white py-14">
          <div className="mx-auto max-w-7xl px-4">
            <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
              <div>
                <p className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#F97316]">
                  <Scale className="h-4 w-4" aria-hidden="true" />
                  Đối chiếu nhanh
                </p>
                <h2 className="mt-1 text-2xl font-extrabold text-[#202124] sm:text-3xl">
                  Bảng so sánh thông số các dòng nồi tiêu biểu
                </h2>
              </div>
              <Link
                href={`/so-sanh?ids=${compareItems.map((c) => c.id).join(",")}`}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#202124] px-4 py-2.5 text-sm font-bold text-white hover:bg-stone-800"
              >
                Mở công cụ so sánh 2–4 nồi
                <ArrowUpRight className="h-4 w-4" aria-hidden="true" />
              </Link>
            </div>

            <div className="overflow-x-auto rounded-2xl border border-stone-200">
              <table className="w-full min-w-[760px] border-collapse text-left text-sm">
                <thead className="bg-[#202124] text-xs uppercase tracking-wider text-white">
                  <tr>
                    <th scope="col" className="px-4 py-3.5">Model</th>
                    <th scope="col" className="px-4 py-3.5">Thương hiệu</th>
                    <th scope="col" className="px-4 py-3.5">Dung tích</th>
                    <th scope="col" className="px-4 py-3.5">Công suất</th>
                    <th scope="col" className="px-4 py-3.5">Kiểu nồi</th>
                    <th scope="col" className="px-4 py-3.5">Giá đồng bộ</th>
                    <th scope="col" className="px-4 py-3.5">Mua chính hãng</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-stone-200 bg-white">
                  {compareItems.map((p) => (
                    <tr key={p.id} className="hover:bg-[#FAFAF8]">
                      <td className="px-4 py-3.5 font-bold text-[#202124]">
                        <Link href={`/san-pham/${p.slug}`} className="hover:text-[#F97316]">
                          {p.name}
                        </Link>
                      </td>
                      <td className="px-4 py-3.5 text-stone-600">{p.brand?.name || "—"}</td>
                      <td className="px-4 py-3.5 font-semibold">{p.capacity_liters ? `${p.capacity_liters}L` : "—"}</td>
                      <td className="px-4 py-3.5">{p.power_watts ? `${p.power_watts}W` : "—"}</td>
                      <td className="px-4 py-3.5">{productTypeLabel(p.product_type)}</td>
                      <td className="px-4 py-3.5">
                        <span className="font-extrabold text-[#EA580C]">{formatVND(p.current_price)}</span>
                        {p.price_updated_at && (
                          <small className="block text-[11px] text-stone-400">
                            {formatDateTimeVN(p.price_updated_at)}
                          </small>
                        )}
                      </td>
                      <td className="px-4 py-3.5">
                        <a
                          href={`${p.go_url}?pos=home_compare_table`}
                          target="_blank"
                          rel="sponsored nofollow noopener"
                          className="inline-flex items-center gap-1 rounded-lg bg-[#F97316] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#EA580C]"
                        >
                          Xem tại Shopee
                          <ExternalLink className="h-3 w-3" aria-hidden="true" />
                        </a>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </section>
      )}

      {/* 6. BÀI VIẾT TƯ VẤN MUA HÀNG & KINH NGHIỆM */}
      <section className="mx-auto max-w-7xl px-4 py-14">
        <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#F97316]">
              <BookOpen className="h-4 w-4" aria-hidden="true" />
              Editorial Content
            </p>
            <h2 className="mt-1 text-2xl font-extrabold text-[#202124] sm:text-3xl">
              Tư vấn chọn mua &amp; Kinh nghiệm sử dụng bền lâu
            </h2>
          </div>
          <Link href="/blog" className="text-sm font-bold text-[#202124] hover:text-[#F97316]">
            Xem tất cả bài viết →
          </Link>
        </div>

        <div className="grid gap-6 md:grid-cols-2">
          {guides.map((art) => (
            <article
              key={art.id}
              className="flex flex-col justify-between rounded-2xl border border-stone-200 bg-white p-6 shadow-sm transition hover:border-stone-300"
            >
              <div>
                <div className="mb-2 flex items-center gap-2 text-xs font-bold text-[#F97316]">
                  <span>{art.category?.name || "Cẩm nang"}</span>
                  {art.is_demo && (
                    <span className="rounded bg-stone-100 px-2 py-0.5 text-[10px] text-stone-500">DEMO</span>
                  )}
                </div>
                <h3 className="mb-2 text-lg font-extrabold text-[#202124]">
                  <Link href={art.url_path} className="hover:text-[#F97316]">
                    {art.title}
                  </Link>
                </h3>
                <p className="line-clamp-3 text-sm leading-relaxed text-stone-600">{art.excerpt}</p>
              </div>
              <div className="mt-4 flex items-center justify-between border-t border-stone-100 pt-3 text-xs text-stone-500">
                <span>{art.author_name}</span>
                <Link href={art.url_path} className="font-bold text-[#202124] hover:text-[#F97316]">
                  Đọc chi tiết →
                </Link>
              </div>
            </article>
          ))}
        </div>
      </section>

      {/* 7. CÔNG THỨC NẤU ĂN BẰNG NỒI CHIÊN KHÔNG DẦU */}
      {recipes.length > 0 && (
        <section className="border-y border-stone-200/80 bg-[#FFF7ED]/50 py-14">
          <div className="mx-auto max-w-7xl px-4">
            <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
              <div>
                <p className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#65A66F]">
                  <ChefHat className="h-4 w-4" aria-hidden="true" />
                  Bếp ngon ít dầu mỡ
                </p>
                <h2 className="mt-1 text-2xl font-extrabold text-[#202124] sm:text-3xl">
                  Công thức nấu ăn chuẩn nhiệt độ bằng nồi chiên không dầu
                </h2>
              </div>
              <Link
                href="/blog?category=cong-thuc-nau-an"
                className="text-sm font-bold text-[#202124] hover:text-[#F97316]"
              >
                Xem kho công thức →
              </Link>
            </div>

            <div className="grid gap-6 md:grid-cols-2">
              {recipes.map((rc) => (
                <article
                  key={rc.id}
                  className="rounded-2xl border border-orange-200/70 bg-white p-6 shadow-sm transition hover:shadow-md"
                >
                  <div className="mb-3 flex flex-wrap items-center gap-2 text-xs font-semibold text-stone-600">
                    {rc.recipe_meta?.temperature && (
                      <span className="rounded-full bg-[#FFF7ED] px-3 py-1 font-bold text-[#EA580C]">
                        Nhiệt độ: {rc.recipe_meta.temperature}
                      </span>
                    )}
                    {rc.recipe_meta?.cook_minutes && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-stone-100 px-3 py-1">
                        <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                        {rc.recipe_meta.cook_minutes} phút
                      </span>
                    )}
                  </div>
                  <h3 className="mb-2 text-lg font-extrabold text-[#202124]">
                    <Link href={rc.url_path} className="hover:text-[#F97316]">
                      {rc.title}
                    </Link>
                  </h3>
                  <p className="mb-4 text-sm text-stone-600">{rc.excerpt}</p>
                  <Link href={rc.url_path} className="text-sm font-bold text-[#F97316] hover:underline">
                    Xem hướng dẫn từng bước →
                  </Link>
                </article>
              ))}
            </div>
          </div>
        </section>
      )}

      {/* 8. KHU VỰC FAQ (Native <details name="home-faq">) */}
      <section aria-labelledby="home-faq-heading" className="mx-auto max-w-4xl px-4 py-14">
        <div className="mb-8 text-center">
          <p className="text-xs font-bold uppercase tracking-wider text-[#F97316]">Giải đáp nhanh</p>
          <h2 id="home-faq-heading" className="mt-1 text-2xl font-extrabold text-[#202124] sm:text-3xl">
            Câu hỏi thường gặp trước khi chọn mua
          </h2>
        </div>

        <div className="space-y-3">
          {faqs.map((f, idx) => (
            <details
              key={idx}
              name="home-faq"
              className="group rounded-2xl border border-stone-200 bg-white px-5 py-4 open:border-[#F97316]"
            >
              <summary className="cursor-pointer font-bold text-[#202124] group-open:text-[#EA580C]">
                {f.question}
              </summary>
              <p className="mt-3 text-sm leading-relaxed text-stone-600">{f.answer}</p>
            </details>
          ))}
        </div>
      </section>
    </main>
  );
}
