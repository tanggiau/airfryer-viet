export function formatVND(price?: number | null): string {
  if (price === null || price === undefined) return "Xem giá tại Shopee";
  return `${Number(price).toLocaleString("vi-VN")}đ`;
}

export function formatDateTimeVN(iso?: string | null): string {
  if (!iso) return "Chưa ghi nhận";
  try {
    const d = new Date(iso);
    return d.toLocaleString("vi-VN", {
      hour: "2-digit",
      minute: "2-digit",
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    });
  } catch {
    return iso;
  }
}

export function productTypeLabel(type?: string): string {
  const map: Record<string, string> = {
    single_basket: "Nồi chiên giỏ kéo",
    dual_basket: "Nồi chiên hai ngăn",
    oven_glass: "Lò chiên cửa kính",
    steam_fryer: "Nồi chiên hấp",
    accessory: "Phụ kiện nồi chiên",
  };
  return (type && map[type]) || "Nồi chiên không dầu";
}

export function articleTypeLabel(type?: string): string {
  const map: Record<string, string> = {
    guide: "Kinh nghiệm chọn nồi",
    review: "Review sản phẩm",
    brand_comparison: "So sánh thương hiệu",
    recipe: "Công thức nấu ăn",
    tips: "Mẹo sử dụng",
    cleaning: "Hướng dẫn vệ sinh",
  };
  return (type && map[type]) || "Bài viết chuyên sâu";
}
