import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Liên Hệ AirFryer Việt",
};

export default function ContactPage() {
  return (
    <main className="mx-auto max-w-3xl px-4 py-12">
      <div className="rounded-3xl border border-stone-200 bg-white p-8">
        <h1 className="mb-4 text-3xl font-extrabold text-[#202124]">Liên hệ AirFryer Việt</h1>
        <p className="mb-4 leading-relaxed text-stone-700">
          Mọi đóng góp về dữ liệu thông số kỹ thuật, phản hồi liên kết sản phẩm lỗi hoặc đề xuất hợp tác thương hiệu
          chính hãng, vui lòng liên hệ ban biên tập:
        </p>
        <ul className="space-y-2 text-sm text-stone-700">
          <li><strong>Email biên tập:</strong> bientap@airfryerviet.vn</li>
          <li><strong>Hợp tác thương hiệu:</strong> partner@airfryerviet.vn</li>
          <li><strong>Thời gian phản hồi:</strong> Thứ 2 – Thứ 7 (08:30 – 17:30)</li>
        </ul>
      </div>
    </main>
  );
}
