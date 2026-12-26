"use client";

import { useState } from "react";

export function ProductGallery({
  images,
  productName,
}: {
  images: Array<{ id: number; source_url: string; thumbnail_path: string; alt_text: string }>;
  productName: string;
}) {
  const safeImages = images.length
    ? images
    : [{ id: 0, source_url: "/images/airfryer-placeholder.svg", thumbnail_path: "/images/airfryer-placeholder.svg", alt_text: productName }];

  const [activeIdx, setActiveIdx] = useState(0);
  const active = safeImages[activeIdx] || safeImages[0];

  return (
    <div className="space-y-3">
      <div className="overflow-hidden rounded-2xl border border-stone-200 bg-[#F5F5F2] p-6">
        <img
          src={active.source_url}
          alt={active.alt_text || productName}
          width={600}
          height={600}
          fetchPriority="high"
          onError={(e) => {
            (e.currentTarget as HTMLImageElement).src = "/images/airfryer-placeholder.svg";
          }}
          className="aspect-square w-full object-contain"
        />
      </div>

      {safeImages.length > 1 && (
        <div className="flex gap-2.5 overflow-x-auto pb-1">
          {safeImages.map((img, idx) => (
            <button
              key={img.id || idx}
              type="button"
              aria-label={`Xem ảnh ${idx + 1} của ${productName}`}
              onClick={() => setActiveIdx(idx)}
              className={`h-20 w-20 shrink-0 overflow-hidden rounded-xl border bg-[#F5F5F2] p-1.5 transition ${
                idx === activeIdx ? "border-2 border-[#F97316]" : "border-stone-200 opacity-75 hover:opacity-100"
              }`}
            >
              <img
                src={img.thumbnail_path || img.source_url}
                alt=""
                width={80}
                height={80}
                className="h-full w-full object-contain"
              />
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
