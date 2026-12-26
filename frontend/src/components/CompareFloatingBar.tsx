"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Scale, X } from "lucide-react";

const COMPARE_KEY = "afv_compare_items";

export interface CompareMiniItem {
  id: number;
  slug: string;
  name: string;
}

export function getStoredCompareItems(): CompareMiniItem[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = localStorage.getItem(COMPARE_KEY);
    return raw ? (JSON.parse(raw) as CompareMiniItem[]) : [];
  } catch {
    return [];
  }
}

export function toggleStoredCompareItem(item: CompareMiniItem): { items: CompareMiniItem[]; limitReached: boolean } {
  const current = getStoredCompareItems();
  const exists = current.some((x) => x.id === item.id);
  let next: CompareMiniItem[];
  if (exists) {
    next = current.filter((x) => x.id !== item.id);
  } else {
    if (current.length >= 4) {
      return { items: current, limitReached: true };
    }
    next = [...current, item];
  }
  localStorage.setItem(COMPARE_KEY, JSON.stringify(next));
  window.dispatchEvent(new CustomEvent("afv-compare-change"));
  return { items: next, limitReached: false };
}

export function clearStoredCompareItems(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem(COMPARE_KEY);
  window.dispatchEvent(new CustomEvent("afv-compare-change"));
}

export function CompareToggleButton({ item }: { item: CompareMiniItem }) {
  const [selected, setSelected] = useState(false);
  const [warn, setWarn] = useState(false);

  useEffect(() => {
    const sync = () => setSelected(getStoredCompareItems().some((x) => x.id === item.id));
    sync();
    window.addEventListener("afv-compare-change", sync);
    return () => window.removeEventListener("afv-compare-change", sync);
  }, [item.id]);

  return (
    <button
      type="button"
      onClick={() => {
        const res = toggleStoredCompareItem(item);
        if (res.limitReached) {
          setWarn(true);
          setTimeout(() => setWarn(false), 2200);
        }
      }}
      className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition ${
        selected
          ? "border-[#65A66F] bg-[#ECFDF3] text-[#2F6B39]"
          : "border-stone-200 bg-white text-stone-600 hover:border-stone-300"
      }`}
    >
      <Scale className="h-3.5 w-3.5" aria-hidden="true" />
      {warn ? "Tối đa 4 SP" : selected ? "Đã chọn so sánh" : "+ So sánh"}
    </button>
  );
}

export function CompareFloatingBar() {
  const [items, setItems] = useState<CompareMiniItem[]>([]);

  useEffect(() => {
    const sync = () => setItems(getStoredCompareItems());
    sync();
    window.addEventListener("afv-compare-change", sync);
    return () => window.removeEventListener("afv-compare-change", sync);
  }, []);

  if (items.length === 0) return null;

  const idsParam = items.map((i) => i.id).join(",");

  return (
    <aside
      aria-label="Thanh so sánh sản phẩm đã chọn"
      className="fixed inset-x-0 bottom-0 z-40 border-t border-stone-200 bg-[#202124]/95 px-4 py-3 text-white shadow-2xl backdrop-blur"
    >
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2 text-sm">
          <span className="inline-flex items-center gap-1.5 font-bold text-[#F97316]">
            <Scale className="h-4 w-4" aria-hidden="true" />
            So sánh ({items.length}/4):
          </span>
          {items.map((it) => (
            <span
              key={it.id}
              className="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-3 py-1 text-xs font-medium"
            >
              <span className="max-w-[160px] truncate">{it.name}</span>
              <button
                type="button"
                aria-label={`Bỏ ${it.name} khỏi danh sách so sánh`}
                onClick={() => toggleStoredCompareItem(it)}
                className="text-stone-300 hover:text-white"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </span>
          ))}
        </div>
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={clearStoredCompareItems}
            className="text-xs font-medium text-stone-300 underline hover:text-white"
          >
            Bỏ chọn tất cả
          </button>
          <Link
            href={`/so-sanh?ids=${idsParam}`}
            className="rounded-xl bg-[#F97316] px-4 py-2 text-xs font-bold text-white transition hover:bg-[#EA580C]"
          >
            {items.length < 2 ? "Mở bảng so sánh" : `So sánh ${items.length} sản phẩm`}
          </Link>
        </div>
      </div>
    </aside>
  );
}
