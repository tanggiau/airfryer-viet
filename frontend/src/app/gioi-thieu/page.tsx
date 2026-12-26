import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Giới Thiệu AirFryer Việt — Chuyên Trang Nồi Chiên Không Dầu",
};

export default function AboutPage() {
  return (
    <main className="mx-auto max-w-3xl px-4 py-12">
      <div className="rounded-3xl border border-stone-200 bg-white p-8">
        <h1 className="mb-4 text-3xl font-extrabold text-[#202124]">Giới thiệu AirFryer Việt</h1>
        <p className="mb-4 leading-relaxed text-stone-700">
          <strong>AirFryer Việt</strong> là nền tảng thương mại nội dung (Content Commerce) chuyên biệt về nồi chiên
          không dầu tại thị trường Việt Nam. Chúng tôi tập trung phân tích khách quan thông số kỹ thuật, ưu nhược điểm,
          công thức chế biến lành mạnh và cách vệ sinh bảo dưỡng thiết bị.
        </p>
        <h2 className="mt-6 mb-2 text-xl font-bold text-[#202124]">Nguyên tắc biên tập</h2>
        <ul className="list-disc space-y-2 pl-5 text-stone-700">
          <li>Phân biệt minh bạch giữa thông số do nhà sản xuất công bố và nhận định biên tập độc lập.</li>
          <li>Không tự bịa thông số kỹ thuật, chứng nhận an toàn hay đánh giá giả mạo.</li>
          <li>Hiển thị rõ thời điểm cập nhật giá gần nhất cho từng sản phẩm đồng bộ từ Shopee.</li>
        </ul>
      </div>
    </main>
  );
}
