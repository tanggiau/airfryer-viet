import type { Metadata } from "next";
import { BrandDTO, fetchServerJson } from "@/lib/api";
import { CatalogView } from "../page";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ brand: string }> }): Promise<Metadata> {
  const { brand } = await params;
  const brandsRes = await fetchServerJson<{ items: BrandDTO[] }>("/api/v1/public/brands");
  const found = brandsRes?.items.find((b) => b.slug === brand);
  const bName = found?.name || brand.toUpperCase();
  return {
    title: `Nồi Chiên Không Dầu ${bName} — Đánh Giá, Thông Số & Giá Chính Hãng`,
    description: `Tổng hợp các mẫu nồi chiên không dầu ${bName} chính hãng, so sánh dung tích, công suất, ưu nhược điểm và cập nhật giá trên Shopee Mall.`,
    alternates: { canonical: `/noi-chien-khong-dau/${brand}` },
  };
}

export default async function BrandCatalogPage({
  params,
  searchParams,
}: {
  params: Promise<{ brand: string }>;
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const [{ brand }, sp] = await Promise.all([params, searchParams]);
  return <CatalogView searchParams={sp} fixedBrandSlug={brand} />;
}
