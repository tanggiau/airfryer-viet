import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Chính Sách Bảo Mật",
};

export default function PrivacyPage() {
  return (
    <main className="mx-auto max-w-3xl px-4 py-12">
      <div className="rounded-3xl border border-stone-200 bg-white p-8">
        <h1 className="mb-4 text-3xl font-extrabold text-[#202124]">Chính sách bảo mật</h1>
        <p className="mb-4 leading-relaxed text-stone-700">
          AirFryer Việt tôn trọng quyền riêng tư của người đọc. Chúng tôi không yêu cầu người dùng tạo tài khoản cá nhân
           hay cung cấp thông tin thanh toán trên website.
        </p>
        <ul className="list-disc space-y-2 pl-5 text-stone-700">
          <li>Khi bạn nhấp vào liên kết mua hàng (<code>/go/...</code>), hệ thống chỉ ghi nhận thời điểm click, vị trí nút bấm và mã băm ẩn danh một chiều để phục vụ thống kê hiệu quả nội dung.</li>
          <li>Chúng tôi không lưu trữ địa chỉ IP gốc hoặc thông tin định danh cá nhân nhạy cảm của khách truy cập.</li>
        </ul>
      </div>
    </main>
  );
}
