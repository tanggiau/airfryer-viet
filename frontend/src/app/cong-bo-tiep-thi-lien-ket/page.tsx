import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Công Bố Tiếp Thị Liên Kết (Affiliate Disclosure)",
};

export default function DisclosurePage() {
  return (
    <main className="mx-auto max-w-3xl px-4 py-12">
      <div className="rounded-3xl border border-stone-200 bg-white p-8">
        <h1 className="mb-4 text-3xl font-extrabold text-[#202124]">Công bố tiếp thị liên kết</h1>
        <p className="mb-4 leading-relaxed text-stone-700">
          Để duy trì đội ngũ biên tập nội dung độc lập và hệ thống máy chủ đồng bộ dữ liệu mà không thu phí độc giả,
          <strong> AirFryer Việt</strong> tham gia chương trình Tiếp thị liên kết <strong>Shopee Affiliate</strong>.
        </p>
        <ul className="list-disc space-y-2 pl-5 text-stone-700">
          <li>Khi bạn nhấp vào các nút <em>&ldquo;Mua tại Shopee&rdquo;</em> trên website và hoàn tất đơn hàng hợp lệ, chúng tôi có thể nhận một khoản hoa hồng nhỏ từ sàn.</li>
          <li>Khoản hoa hồng này do sàn chi trả từ ngân sách tiếp thị và <strong>tuyệt đối không làm tăng giá bán</strong> hay ảnh hưởng đến quyền áp dụng voucher giảm giá của bạn.</li>
          <li>Thứ tự đánh giá và nhận xét ưu nhược điểm luôn dựa trên tiêu chí kỹ thuật độc lập.</li>
        </ul>
      </div>
    </main>
  );
}
