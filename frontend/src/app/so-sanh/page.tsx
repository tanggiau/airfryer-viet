import Link from "next/link";
import type { Metadata } from "next";
import { Check, ExternalLink, Scale, XCircle } from "lucide-react";
import { ProductCardDTO, ProductDetailDTO, fetchServerJson } from "@/lib/api";
import { formatDateTimeVN, formatVND, productTypeLabel } from "@/lib/format";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "So Sánh Nồi Chiên Không Dầu Trực Quan (2 – 4 Sản Phẩm)",
  description:
    "Đặt 2 đến 4 mẫu nồi chiên không dầu lên bàn cân: đối chiếu giá đồng bộ, dung tích, công suất, công nghệ, bảo hành và ưu nhược điểm thực tế.",
  alternates: { canonical: "/so-sanh" },
};

export default async function ComparePage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const sp = await searchParams;
  const rawIds = Array.isArray(sp.ids) ? sp.ids[0] || "" : sp.ids || "";

  const [compareRes, allRes] = await Promise.all([
    fetchServerJson<{ items: ProductDetailDTO[] }>(`/api/v1/public/compare?ids=${encodeURIComponent(rawIds)}`),
    fetchServerJson<{ items: ProductCardDTO[] }>("/api/v1/public/products?limit=40"),
  ]);

  const items = compareRes?.items || [];
  const allProducts = allRes?.items || [];
  const selectedIds = new Set(items.map((i) => i.id));

  return (
    <main className="mx-auto max-w-7xl px-4 py-8">
      <nav aria-label="Breadcrumb" className="mb-4 text-xs font-medium text-stone-500">
        <ol className="flex items-center gap-1.5">
          <li><Link href="/" className="hover:text-[#F97316]">Trang chủ</Link></li>
          <li>›</li>
          <li className="font-bold text-[#202124]">So sánh sản phẩm</li>
        </ol>
      </nav>

      <div className="mb-6">
        <p className="inline-flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-wider text-[#F97316]">
          <Scale className="h-4 w-4" aria-hidden="true" />
          Công cụ đối chiếu thông số
        </p>
        <h1 className="mt-1 text-3xl font-extrabold text-[#202124]">So sánh nồi chiên không dầu (2 – 4 sản phẩm)</h1>
        <p className="mt-1 text-sm text-stone-600">
          Chọn hoặc bỏ chọn các model dưới đây để đối chiếu trực tiếp thông số kỹ thuật, ưu nhược điểm và mức giá.
        </p>
      </div>

      {/* Product Selector Pills */}
      <div className="mb-8 rounded-2xl border border-stone-200 bg-white p-4">
        <p className="mb-2.5 text-xs font-bold uppercase tracking-wider text-stone-500">
          Chọn sản phẩm đưa vào bảng (Tối đa 4):
        </p>
        <div className="flex flex-wrap gap-2">
          {allProducts.map((p) => {
            const isSelected = selectedIds.has(p.id);
            let nextIds: number[];
            if (isSelected) {
              nextIds = items.filter((x) => x.id !== p.id).map((x) => x.id);
            } else {
              nextIds = [...items.map((x) => x.id).slice(-3), p.id];
            }
            return (
              <Link
                key={p.id}
                href={nextIds.length ? `/so-sanh?ids=${nextIds.join(",")}` : "/so-sanh"}
                className={`rounded-xl border px-3 py-1.5 text-xs font-bold transition ${
                  isSelected
                    ? "border-[#F97316] bg-[#FFF7ED] text-[#EA580C]"
                    : "border-stone-200 bg-[#FAFAF8] text-stone-700 hover:border-stone-300"
                }`}
              >
                {isSelected ? "✓ " : "+ "}
                {p.name}
              </Link>
            );
          })}
        </div>
      </div>

      {items.length < 2 ? (
        <div className="rounded-2xl border border-stone-200 bg-white p-10 text-center">
          <p className="font-bold text-[#202124]">Hãy chọn ít nhất 2 sản phẩm phía trên để xem bảng đối chiếu cạnh nhau.</p>
        </div>
      ) : (
        <div className="overflow-x-auto rounded-2xl border border-stone-200 bg-white shadow-sm">
          <table className="w-full min-w-[780px] border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-stone-200 bg-[#FAFAF8]">
                <th scope="col" className="w-44 p-4 text-xs font-extrabold uppercase tracking-wider text-stone-500">
                  Tiêu chí so sánh
                </th>
                {items.map((item) => (
                  <th key={item.id} scope="col" className="min-w-[210px] p-4 align-top">
                    <Link href={`/san-pham/${item.slug}`} className="block">
                      <img
                        src={item.primary_image}
                        alt={item.name}
                        width={180}
                        height={180}
                        className="mx-auto mb-3 h-36 w-36 rounded-xl bg-[#F5F5F2] object-contain p-2"
                      />
                      <span className="line-clamp-2 text-sm font-extrabold text-[#202124] hover:text-[#F97316]">
                        {item.name}
                      </span>
                    </Link>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-200">
              <tr>
                <th scope="row" className="bg-[#FAFAF8] p-4 font-bold text-stone-700">Thương hiệu</th>
                {items.map((i) => (
                  <td key={i.id} className="p-4 font-semibold">{i.brand?.name || "—"}</td>
                ))}
              </tr>
              <tr>
                <th scope="row" className="bg-[#FAFAF8] p-4 font-bold text-stone-700">Giá đồng bộ</th>
                {items.map((i) => (
                  <td key={i.id} className="p-4">
                    <span className="text-lg font-extrabold text-[#EA580C]">{formatVND(i.current_price)}</span>
                    {i.original_price && i.current_price && i.original_price > i.current_price ? (
                      <span className="ml-2 text-xs text-stone-400 line-through">{formatVND(i.original_price)}</span>
                    ) : null}
                    {i.price_updated_at && (
                      <small className="block text-[11px] text-stone-400">
                        Cập nhật: {formatDateTimeVN(i.price_updated_at)}
                      </small>
                    )}
                  </td>
                ))}
              </tr>
              <tr>
                <th scope="row" className="bg-[#FAFAF8] p-4 font-bold text-stone-700">Dung tích</th>
                {items.map((i) => (
                  <td key={i.id} className="p-4 font-bold">{i.capacity_liters ? `${i.capacity_liters} Lít` : "—"}</td>
                ))}
              </tr>
              <tr>
                <th scope="row" className="bg-[#FAFAF8] p-4 font-bold text-stone-700">Công suất</th>
                {items.map((i) => (
                  <td key={i.id} className="p-4 font-semibold">{i.power_watts ? `${i.power_watts}W` : "—"}</td>
                ))}
              </tr>
              <tr>
                <th scope="row" className="bg-[#FAFAF8] p-4 font-bold text-stone-700">Kiểu thiết kế</th>
                {items.map((i) => (
                  <td key={i.id} className="p-4">{productTypeLabel(i.product_type)}</td>
                ))}
              </tr>
              <tr>
                <th scope="row" className="bg-[#FAFAF8] p-4 font-bold text-stone-700">Công nghệ</th>
                {items.map((i) => (
                  <td key={i.id} className="p-4 text-stone-700">{i.technology || "—"}</td>
                ))}
              </tr>
              <tr>
                <th scope="row" className="bg-[#FAFAF8] p-4 font-bold text-stone-700">Bảo hành</th>
                {items.map((i) => (
                  <td key={i.id} className="p-4">{i.warranty_months ? `${i.warranty_months} tháng` : "Theo gian hàng"}</td>
                ))}
              </tr>
              <tr>
                <th scope="row" className="bg-[#FAFAF8] p-4 font-bold text-stone-700">Ưu điểm</th>
                {items.map((i) => (
                  <td key={i.id} className="p-4 align-top">
                    <ul className="space-y-1.5 text-xs text-stone-700">
                      {i.pros.map((pr, idx) => (
                        <li key={idx} className="flex items-start gap-1.5">
                          <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#65A66F]" />
                          <span>{pr}</span>
                        </li>
                      ))}
                    </ul>
                  </td>
                ))}
              </tr>
              <tr>
                <th scope="row" className="bg-[#FAFAF8] p-4 font-bold text-stone-700">Nhược điểm</th>
                {items.map((i) => (
                  <td key={i.id} className="p-4 align-top">
                    <ul className="space-y-1.5 text-xs text-stone-700">
                      {i.cons.map((cn, idx) => (
                        <li key={idx} className="flex items-start gap-1.5">
                          <XCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#F97316]" />
                          <span>{cn}</span>
                        </li>
                      ))}
                    </ul>
                  </td>
                ))}
              </tr>
              <tr>
                <th scope="row" className="bg-[#FAFAF8] p-4 font-bold text-stone-700">Mua tại Shopee</th>
                {items.map((i) => (
                  <td key={i.id} className="p-4">
                    <a
                      href={`${i.go_url}?pos=compare_page_cta`}
                      target="_blank"
                      rel="sponsored nofollow noopener"
                      className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-[#F97316] px-4 py-2.5 text-xs font-extrabold text-white hover:bg-[#EA580C]"
                    >
                      Mua tại Shopee
                      <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                    </a>
                  </td>
                ))}
              </tr>
            </tbody>
          </table>
        </div>
      )}
    </main>
  );
}
