"use client";

import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Flame, Menu, Search, X } from "lucide-react";

const NAV_ITEMS = [
  { href: "/", label: "Trang chủ", cat: "" },
  { href: "/noi-chien-khong-dau", label: "Nồi chiên không dầu", cat: "" },
  { href: "/so-sanh", label: "So sánh sản phẩm", cat: "" },
  { href: "/blog?category=review-san-pham", label: "Đánh giá", cat: "review-san-pham" },
  { href: "/blog?category=cong-thuc-nau-an", label: "Công thức", cat: "cong-thuc-nau-an" },
  { href: "/blog?category=kinh-nghiem-chon-noi", label: "Kinh nghiệm", cat: "kinh-nghiem-chon-noi" },
];

function DesktopNav({ pathname }: { pathname: string | null }) {
  const searchParams = useSearchParams();
  const activeCat = searchParams.get("category") || "";
  return (
    <nav aria-label="Điều hướng chính" className="hidden items-center gap-1 lg:flex">
      {NAV_ITEMS.map((item) => {
        const active = item.cat
          ? pathname === "/blog" && activeCat === item.cat
          : item.href === "/"
            ? pathname === "/"
            : Boolean(pathname?.startsWith(item.href));
        return (
          <Link
            key={item.href}
            href={item.href}
            prefetch={true}
            className={`rounded-xl px-3 py-2 text-sm font-semibold transition ${
              active
                ? "bg-[#FFF7ED] text-[#EA580C]"
                : "text-stone-700 hover:bg-stone-100 hover:text-[#202124]"
            }`}
          >
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}

export function SiteHeader() {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  if (pathname?.startsWith("/admin")) return null;

  return (
    <header className="sticky top-0 z-30 border-b border-stone-200/80 bg-[#FAFAF8]/95 backdrop-blur-md">
      {/* Top Disclosure Bar */}
      <div className="bg-[#202124] px-4 py-1.5 text-center text-[11px] font-medium text-stone-300">
        Chuyên trang đánh giá độc lập Nồi Chiên Không Dầu Việt Nam • Minh bạch liên kết Shopee Affiliate
      </div>

      <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3.5">
        {/* Logo */}
        <Link href="/" className="flex items-center gap-2.5 text-[#202124]">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#202124] text-[#F97316] shadow-sm">
            <Flame className="h-5 w-5" aria-hidden="true" />
          </span>
          <span className="leading-tight">
            <strong className="block text-base font-extrabold tracking-tight">
              AIRFRYER <span className="text-[#F97316]">VIỆT</span>
            </strong>
            <small className="block text-[11px] font-medium text-stone-500">Chuẩn bếp lành mạnh</small>
          </span>
        </Link>

        {/* Desktop Nav */}
        <Suspense
          fallback={
            <nav aria-label="Điều hướng chính" className="hidden items-center gap-1 lg:flex">
              {NAV_ITEMS.map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                  className="rounded-xl px-3 py-2 text-sm font-semibold text-stone-700"
                >
                  {item.label}
                </Link>
              ))}
            </nav>
          }
        >
          <DesktopNav pathname={pathname} />
        </Suspense>

        {/* Search Box using native <search> */}
        <div className="hidden items-center gap-3 md:flex">
          <search>
            <form action="/noi-chien-khong-dau" method="GET" className="relative">
              <label htmlFor="header-search" className="sr-only">
                Tìm kiếm nồi chiên không dầu
              </label>
              <input
                id="header-search"
                name="q"
                type="search"
                placeholder="Tìm Philips, 6L, hai ngăn..."
                className="w-56 rounded-full border border-stone-300 bg-white py-2 pl-4 pr-9 text-sm text-[#202124] placeholder:text-stone-400 focus:border-[#F97316] focus:outline-none xl:w-64"
              />
              <button
                type="submit"
                aria-label="Tìm kiếm"
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-stone-500 hover:text-[#F97316]"
              >
                <Search className="h-4 w-4" aria-hidden="true" />
              </button>
            </form>
          </search>
        </div>

        {/* Mobile menu trigger */}
        <button
          type="button"
          aria-label={mobileOpen ? "Đóng menu" : "Mở menu điều hướng"}
          aria-expanded={mobileOpen}
          onClick={() => setMobileOpen((v) => !v)}
          className="rounded-xl border border-stone-200 bg-white p-2.5 text-[#202124] lg:hidden"
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="border-t border-stone-200 bg-[#FAFAF8] px-4 py-4 lg:hidden">
          <search className="mb-3 block">
            <form action="/noi-chien-khong-dau" method="GET" className="flex gap-2">
              <label htmlFor="mobile-search" className="sr-only">
                Tìm kiếm nồi chiên không dầu
              </label>
              <input
                id="mobile-search"
                name="q"
                type="search"
                placeholder="Tìm tên nồi, thương hiệu..."
                className="flex-1 rounded-xl border border-stone-300 bg-white px-3.5 py-2.5 text-sm focus:border-[#F97316] focus:outline-none"
              />
              <button
                type="submit"
                className="rounded-xl bg-[#F97316] px-4 py-2.5 text-sm font-bold text-white"
              >
                Tìm
              </button>
            </form>
          </search>
          <nav aria-label="Menu di động" className="grid gap-1">
            {NAV_ITEMS.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className="rounded-xl px-3 py-2.5 text-sm font-semibold text-stone-800 hover:bg-[#FFF7ED] hover:text-[#F97316]"
              >
                {item.label}
              </Link>
            ))}
          </nav>
        </div>
      )}
    </header>
  );
}
