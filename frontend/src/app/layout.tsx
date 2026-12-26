import type { Metadata } from "next";
import { Be_Vietnam_Pro } from "next/font/google";
import "./globals.css";
import { SiteHeader } from "@/components/SiteHeader";
import { SiteFooter } from "@/components/SiteFooter";
import { CompareFloatingBar } from "@/components/CompareFloatingBar";

const beVietnamPro = Be_Vietnam_Pro({
  subsets: ["vietnamese", "latin"],
  weight: ["400", "500", "600", "700", "800"],
  variable: "--font-be-vietnam",
  display: "swap",
});

export const metadata: Metadata = {
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000"),
  title: {
    default: "AirFryer Việt — Chuyên Trang Đánh Giá, So Sánh & Tư Vấn Nồi Chiên Không Dầu",
    template: "%s | AirFryer Việt",
  },
  description:
    "Nền tảng đánh giá độc lập, đối chiếu thông số kỹ thuật, chia sẻ công thức nấu ăn và cập nhật mức giá nồi chiên không dầu chính hãng tại Việt Nam.",
  openGraph: {
    type: "website",
    locale: "vi_VN",
    siteName: "AirFryer Việt",
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="vi" className={beVietnamPro.variable}>
      <body className="min-h-dvh bg-[#FAFAF8] font-sans text-[#202124] antialiased">
        <SiteHeader />
        {children}
        <CompareFloatingBar />
        <SiteFooter />
      </body>
    </html>
  );
}
