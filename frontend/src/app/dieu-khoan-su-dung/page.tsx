import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Điều Khoản Sử Dụng",
};

export default function TermsPage() {
  return (
    <main className="mx-auto max-w-3xl px-4 py-12">
      <div className="rounded-3xl border border-stone-200 bg-white p-8">
        <h1 className="mb-4 text-3xl font-extrabold text-[#202124]">Điều khoản sử dụng</h1>
        <p className="mb-4 leading-relaxed text-stone-700">
          Nội dung trên AirFryer Việt phục vụ mục đích tham khảo thông tin và so sánh sản phẩm tiêu dùng. Giao dịch mua
          bán, thanh toán, vận chuyển và bảo hành được thực hiện trực tiếp giữa người mua và gian hàng trên sàn thương
          mại điện tử Shopee.
        </p>
        <p className="leading-relaxed text-stone-700">
          Mức giá hiển thị trên website là mức giá tại thời điểm đồng bộ gần nhất; vui lòng kiểm tra lại giá thực tế và
          điều kiện bảo hành trên trang sản phẩm Shopee trước khi hoàn tất đặt hàng.
        </p>
      </div>
    </main>
  );
}
