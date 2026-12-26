"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Flame, ShieldCheck } from "lucide-react";

export function SiteFooter() {
  const pathname = usePathname();
  if (pathname?.startsWith("/admin")) return null;

  return (
    <footer className="border-t border-stone-200 bg-[#202124] pb-24 pt-14 text-stone-300">
      <div className="mx-auto max-w-7xl px-4">
        {/* Transparent Affiliate Disclosure Box */}
        <div className="mb-10 flex flex-col gap-3 rounded-2xl border border-white/10 bg-white/5 p-5 sm:flex-row sm:items-center">
          <ShieldCheck className="h-6 w-6 shrink-0 text-[#65A66F]" aria-hidden="true" />
          <p className="text-xs leading-relaxed text-stone-300">
            <strong className="text-white">Công bố tiếp thị liên kết (Affiliate Disclosure):</strong> AirFryer Việt là
            nền tảng thương mại nội dung &amp; đánh giá độc lập. Website sử dụng liên kết tiếp thị liên kết Shopee
            Affiliate; khi bạn mua sản phẩm qua liên kết, chúng tôi có thể nhận một khoản hoa hồng từ sàn mà{" "}
            <span className="text-white underline">không làm thay đổi mức giá bạn thanh toán</span>. Chúng tôi không tự
            bịa thông số kỹ thuật, lượt mua hay đánh giá người dùng.
          </p>
        </div>

        <div className="grid gap-10 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <div className="mb-3 flex items-center gap-2 text-white">
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#F97316] text-white">
                <Flame className="h-5 w-5" aria-hidden="true" />
              </span>
              <strong className="text-lg font-extrabold">AIRFRYER VIỆT</strong>
            </div>
            <p className="text-sm leading-relaxed text-stone-400">
              Chuyên trang đánh giá, đối chiếu thông số kỹ thuật, chia sẻ công thức nấu ăn và cập nhật ưu đãi nồi chiên
              không dầu chính hãng tại Việt Nam.
            </p>
          </div>

          <div>
            <h2 className="mb-3 text-sm font-bold uppercase tracking-wider text-white">Danh mục nổi bật</h2>
            <ul className="space-y-2 text-sm text-stone-400">
              <li><Link href="/noi-chien-khong-dau?category=noi-chien-duoi-1-trieu" className="hover:text-[#F97316]">Nồi chiên dưới 1 triệu</Link></li>
              <li><Link href="/noi-chien-khong-dau?category=noi-chien-tu-1-2-trieu" className="hover:text-[#F97316]">Nồi chiên từ 1–2 triệu</Link></li>
              <li><Link href="/noi-chien-khong-dau?category=noi-chien-tu-2-3-trieu" className="hover:text-[#F97316]">Nồi chiên từ 2–3 triệu</Link></li>
              <li><Link href="/noi-chien-khong-dau?category=noi-chien-hai-ngan" className="hover:text-[#F97316]">Nồi chiên hai ngăn độc lập</Link></li>
              <li><Link href="/noi-chien-khong-dau?category=noi-chien-dung-tich-lon" className="hover:text-[#F97316]">Nồi chiên dung tích lớn</Link></li>
            </ul>
          </div>

          <div>
            <h2 className="mb-3 text-sm font-bold uppercase tracking-wider text-white">Chuyên mục nội dung</h2>
            <ul className="space-y-2 text-sm text-stone-400">
              <li><Link href="/blog?category=kinh-nghiem-chon-noi" className="hover:text-[#F97316]">Kinh nghiệm chọn nồi</Link></li>
              <li><Link href="/blog?category=review-san-pham" className="hover:text-[#F97316]">Review sản phẩm</Link></li>
              <li><Link href="/blog?category=so-sanh-thuong-hieu" className="hover:text-[#F97316]">So sánh thương hiệu</Link></li>
              <li><Link href="/blog?category=cong-thuc-nau-an" className="hover:text-[#F97316]">Công thức nấu ăn</Link></li>
              <li><Link href="/blog?category=huong-dan-ve-sinh" className="hover:text-[#F97316]">Hướng dẫn vệ sinh &amp; bảo quản</Link></li>
            </ul>
          </div>

          <div>
            <h2 className="mb-3 text-sm font-bold uppercase tracking-wider text-white">Thông tin &amp; Chính sách</h2>
            <ul className="space-y-2 text-sm text-stone-400">
              <li><Link href="/gioi-thieu" className="hover:text-[#F97316]">Giới thiệu AirFryer Việt</Link></li>
              <li><Link href="/lien-he" className="hover:text-[#F97316]">Liên hệ hợp tác</Link></li>
              <li><Link href="/chinh-sach-bao-mat" className="hover:text-[#F97316]">Chính sách bảo mật</Link></li>
              <li><Link href="/dieu-khoan-su-dung" className="hover:text-[#F97316]">Điều khoản sử dụng</Link></li>
              <li><Link href="/cong-bo-tiep-thi-lien-ket" className="hover:text-[#F97316]">Công bố tiếp thị liên kết</Link></li>
              <li><Link href="/admin" className="text-stone-500 hover:text-stone-300">Quản trị hệ thống (/admin)</Link></li>
            </ul>
          </div>
        </div>

        <div className="mt-10 border-t border-white/10 pt-6 text-xs text-stone-500">
          © {new Date().getFullYear()} AirFryer Việt. Mức giá sản phẩm được đồng bộ định kỳ và có thể thay đổi theo
          chương trình khuyến mãi thực tế trên Shopee.
        </div>
      </div>
    </footer>
  );
}
