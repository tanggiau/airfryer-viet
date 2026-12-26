"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  BarChart3,
  Box,
  CheckCircle2,
  ExternalLink,
  FileSpreadsheet,
  FileText,
  Flame,
  Globe,
  History,
  LayoutDashboard,
  Link2,
  LogOut,
  Plus,
  PlusCircle,
  RefreshCw,
  ShoppingBag,
  Trash2,
  TrendingDown,
} from "lucide-react";
import { BrandDTO, CategoryDTO, ProductDetailDTO, adminFetch } from "@/lib/api";
import { formatDateTimeVN, formatVND } from "@/lib/format";
import {
  AffiliateManagementPanel,
  ContentAndAIPanel,
  ShopeeIntegrationPanel,
  SyncManagementPanel,
} from "@/components/admin/AdminSubPanels";
import {
  AddProductManualPanel,
  ExcelCsvImportPanel,
  ExternalDataApiPanel,
  PriceHistoryPanel,
} from "@/components/admin/MultiSourcePanels";

type AdminTab =
  | "overview"
  | "all_products"
  | "add_product"
  | "shopee_import"
  | "csv_import"
  | "external_api"
  | "product_sync"
  | "sync_logs"
  | "affiliate_links"
  | "price_history"
  | "content";

interface UserSession {
  id: number;
  email: string;
  full_name: string;
  role_name: string;
}

interface DashboardOverview {
  products: {
    total: number;
    active: number;
    needs_update: number;
    unverified: number;
    by_source: { shopee_api: number; manual: number; csv: number; external_api: number };
  };
  articles: { total: number; published: number; draft: number };
  clicks: {
    total: number;
    today: number;
    last_7_days: number;
    last_30_days: number;
    daily_series: Array<{ date: string; clicks: number }>;
  };
  top_clicked_products: Array<{
    id: number;
    code: string;
    name: string;
    slug: string;
    current_price: number | null;
    clicks: number;
  }>;
  shopee_api: { has_credentials: boolean; connection_status: string; conversion_note: string };
  sync: {
    paused: boolean;
    last_sync_at: string | null;
    last_job_status: string;
    last_sync_success_count: number;
    last_sync_failed_count: number;
    error_jobs_count: number;
    broken_links_count: number;
  };
}

export default function AdminDashboardPage() {
  const [user, setUser] = useState<UserSession | null>(null);
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loginError, setLoginError] = useState("");

  const [tab, setTab] = useState<AdminTab>("overview");
  const [toast, setToast] = useState("");

  const [overview, setOverview] = useState<DashboardOverview | null>(null);
  const [products, setProducts] = useState<ProductDetailDTO[]>([]);
  const [categories, setCategories] = useState<CategoryDTO[]>([]);
  const [brands, setBrands] = useState<BrandDTO[]>([]);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [bulkAction, setBulkAction] = useState("activate");
  const [quickImages, setQuickImages] = useState<Record<number, string>>({});
  const [savingImgId, setSavingImgId] = useState<number | null>(null);
  const [hideDemoInList, setHideDemoInList] = useState(true);
  const [sourceFilter, setSourceFilter] = useState<string>("all");

  const productDialogRef = useRef<HTMLDialogElement | null>(null);
  const [formState, setFormState] = useState({
    id: 0,
    name: "",
    brand_id: "",
    category_id: "",
    product_type: "single_basket",
    status: "active",
    current_price: "",
    original_price: "",
    capacity_liters: "",
    power_watts: "",
    technology: "",
    warranty_months: "12",
    badge_label: "",
    image_url: "",
    original_url: "",
    affiliate_url: "",
    short_description: "",
    editorial_review: "",
    pros_text: "",
    cons_text: "",
    is_featured: true,
    is_demo: false,
  });

  const notify = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(""), 3800);
  };

  const loadWorkspaceData = async () => {
    const [ov, pRes, cRes, bRes] = await Promise.all([
      adminFetch<DashboardOverview>("/api/v1/admin/dashboard"),
      adminFetch<{ items: ProductDetailDTO[] }>("/api/v1/admin/products"),
      adminFetch<{ items: CategoryDTO[] }>("/api/v1/public/categories"),
      adminFetch<{ items: BrandDTO[] }>("/api/v1/public/brands"),
    ]);
    setOverview(ov);
    setProducts(pRes.items || []);
    setCategories(cRes.items || []);
    setBrands(bRes.items || []);
  };

  useEffect(() => {
    adminFetch<UserSession>("/api/v1/auth/me")
      .then((u) => {
        setUser(u);
        return loadWorkspaceData();
      })
      .catch(() => setUser(null))
      .finally(() => setCheckingAuth(false));
  }, []);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoginError("");
    try {
      const res = await adminFetch<{ access_token: string; user: UserSession }>("/api/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      localStorage.setItem("afv_token", res.access_token);
      setUser(res.user);
      await loadWorkspaceData();
    } catch (err) {
      setLoginError((err as Error).message);
    }
  };

  const handleLogout = async () => {
    await adminFetch("/api/v1/auth/logout", { method: "POST" }).catch(() => null);
    localStorage.removeItem("afv_token");
    setUser(null);
  };

  const openProductModal = (prod?: ProductDetailDTO) => {
    if (prod) {
      setFormState({
        id: prod.id,
        name: prod.name,
        brand_id: prod.brand ? String(prod.brand.id) : "",
        category_id: prod.category ? String(prod.category.id) : "",
        product_type: prod.product_type,
        status: prod.status,
        current_price: prod.current_price !== null ? String(prod.current_price) : "",
        original_price: prod.original_price !== null ? String(prod.original_price) : "",
        capacity_liters: prod.capacity_liters !== null ? String(prod.capacity_liters) : "",
        power_watts: prod.power_watts !== null ? String(prod.power_watts) : "",
        technology: prod.technology || "",
        warranty_months: prod.warranty_months !== null ? String(prod.warranty_months) : "",
        badge_label: prod.badge_label || "",
        image_url: prod.images?.[0]?.source_url || "",
        original_url: prod.affiliate_link?.original_url || "",
        affiliate_url: prod.affiliate_link?.affiliate_url || "",
        short_description: prod.short_description || "",
        editorial_review: prod.editorial_review || "",
        pros_text: (prod.pros || []).join("\n"),
        cons_text: (prod.cons || []).join("\n"),
        is_featured: prod.is_featured,
        is_demo: prod.is_demo,
      });
    }
    productDialogRef.current?.showModal();
  };

  const handleUploadImage = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    try {
      const res = await adminFetch<{ source_url: string }>("/api/v1/admin/media/upload", {
        method: "POST",
        body: fd,
      });
      setFormState((s) => ({ ...s, image_url: res.source_url }));
      notify("Đã tối ưu ảnh sang WebP và tạo thumbnail thành công!");
    } catch (err) {
      notify((err as Error).message);
    } finally {
      e.target.value = "";
    }
  };

  const handleSaveProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const payload = {
        name: formState.name,
        brand_id: formState.brand_id ? Number(formState.brand_id) : null,
        category_id: formState.category_id ? Number(formState.category_id) : null,
        product_type: formState.product_type,
        status: formState.status,
        current_price: formState.current_price ? Number(formState.current_price) : null,
        original_price: formState.original_price ? Number(formState.original_price) : null,
        capacity_liters: formState.capacity_liters ? Number(formState.capacity_liters) : null,
        power_watts: formState.power_watts ? Number(formState.power_watts) : null,
        technology: formState.technology,
        warranty_months: formState.warranty_months ? Number(formState.warranty_months) : null,
        badge_label: formState.badge_label,
        short_description: formState.short_description,
        editorial_review: formState.editorial_review,
        pros: formState.pros_text.split("\n").map((s) => s.trim()).filter(Boolean),
        cons: formState.cons_text.split("\n").map((s) => s.trim()).filter(Boolean),
        is_featured: formState.is_featured,
        is_demo: formState.is_demo,
        original_url: formState.original_url,
        affiliate_url: formState.affiliate_url,
        images: formState.image_url
          ? [{ source_url: formState.image_url, alt_text: formState.name, is_primary: true, is_manual_override: true }]
          : [],
      };

      await adminFetch(`/api/v1/admin/products/${formState.id}`, { method: "PUT", body: JSON.stringify(payload) });
      notify("Đã cập nhật sản phẩm!");
      productDialogRef.current?.close();
      await loadWorkspaceData();
    } catch (err) {
      notify((err as Error).message);
    }
  };

  const handleSaveQuickImage = async (productId: number, rawUrl: string) => {
    const url = rawUrl.trim();
    if (!url) return;
    setSavingImgId(productId);
    try {
      await adminFetch(`/api/v1/admin/products/${productId}/quick-image`, {
        method: "PUT",
        body: JSON.stringify({ image_url: url }),
      });
      setProducts((prev) =>
        prev.map((item) =>
          item.id === productId
            ? {
                ...item,
                primary_image: url,
                images: item.images.length
                  ? [{ ...item.images[0], source_url: url, thumbnail_path: url }, ...item.images.slice(1)]
                  : [
                      {
                        id: 0,
                        source_url: url,
                        thumbnail_path: url,
                        alt_text: item.name,
                        is_primary: true,
                        sort_order: 0,
                        is_manual_override: true,
                        status: "ok",
                      },
                    ],
              }
            : item
        )
      );
      setQuickImages((prev) => ({ ...prev, [productId]: url }));
      notify("Đã lưu hình ảnh nhanh thành công!");
    } catch (err) {
      notify((err as Error).message);
    } finally {
      setSavingImgId(null);
    }
  };

  const handleVerifyProduct = async (productId: number) => {
    try {
      await adminFetch(`/api/v1/admin/products/${productId}/verify`, { method: "POST" });
      notify("Đã đánh dấu xác minh dữ liệu sản phẩm!");
      await loadWorkspaceData();
    } catch (err) {
      notify((err as Error).message);
    }
  };

  const handleBulkExecute = async () => {
    if (!selectedIds.length) return;
    if (bulkAction === "delete") {
      if (!window.confirm(`Xác nhận XÓA VĨNH VIỄN ${selectedIds.length} sản phẩm đã chọn?`)) return;
    }
    try {
      await adminFetch("/api/v1/admin/products/bulk", {
        method: "POST",
        body: JSON.stringify({
          product_ids: selectedIds,
          action: bulkAction,
          confirm_delete: bulkAction === "delete",
        }),
      });
      setSelectedIds([]);
      notify("Đã thực thi thao tác hàng loạt!");
      await loadWorkspaceData();
    } catch (err) {
      notify((err as Error).message);
    }
  };

  if (checkingAuth) {
    return (
      <main className="flex min-h-dvh items-center justify-center bg-[#FAFAF8]">
        <p className="text-sm font-bold text-stone-500">Đang kiểm tra phiên quản trị...</p>
      </main>
    );
  }

  if (!user) {
    return (
      <main className="flex min-h-dvh items-center justify-center bg-[#202124] px-4">
        <div className="w-full max-w-md rounded-3xl bg-white p-8 shadow-2xl">
          <div className="mb-6 flex items-center gap-3">
            <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#202124] text-[#F97316]">
              <Flame className="h-6 w-6" />
            </span>
            <div>
              <h1 className="text-xl font-extrabold text-[#202124]">AIRFRYER VIỆT ADMIN</h1>
              <p className="text-xs text-stone-500">Multi-Source Product Sync &amp; SEO Commerce</p>
            </div>
          </div>

          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <label htmlFor="admin-email" className="mb-1 block text-xs font-bold text-stone-700">
                Email quản trị
              </label>
              <input
                id="admin-email"
                type="email"
                inputMode="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="admin@airfryerviet.vn"
                className="w-full rounded-xl border border-stone-300 px-3.5 py-2.5 text-sm focus:border-[#F97316] focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="admin-password" className="mb-1 block text-xs font-bold text-stone-700">
                Mật khẩu
              </label>
              <input
                id="admin-password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded-xl border border-stone-300 px-3.5 py-2.5 text-sm focus:border-[#F97316] focus:outline-none"
              />
            </div>

            {loginError && <p className="rounded-xl bg-red-50 p-3 text-xs font-bold text-red-600">{loginError}</p>}

            <button
              type="submit"
              className="w-full rounded-xl bg-[#F97316] py-3 text-sm font-extrabold text-white shadow hover:bg-[#EA580C]"
            >
              Đăng nhập Quản trị
            </button>
          </form>

          <div className="mt-6 border-t border-stone-100 pt-4 text-center">
            <Link href="/" className="text-xs font-semibold text-stone-500 hover:text-[#F97316]">
              ← Quay về trang chủ AirFryer Việt
            </Link>
          </div>
        </div>
      </main>
    );
  }

  const dailySeries = overview?.clicks.daily_series || [];
  const maxDailyClick = Math.max(1, ...dailySeries.map((d) => d.clicks));
  const bySource = overview?.products.by_source || { shopee_api: 0, manual: 0, csv: 0, external_api: 0 };

  const visibleProducts = products.filter(
    (p) => (!hideDemoInList || !p.is_demo) && (sourceFilter === "all" || (p.data_source || "manual") === sourceFilter)
  );

  const PRODUCT_MENU_ITEMS: Array<{ id: AdminTab; label: string; icon: typeof Box }> = [
    { id: "all_products", label: "All Products", icon: Box },
    { id: "add_product", label: "Add Product", icon: PlusCircle },
    { id: "shopee_import", label: "Shopee Import", icon: ShoppingBag },
    { id: "csv_import", label: "CSV Import (Excel/CSV)", icon: FileSpreadsheet },
    { id: "external_api", label: "External API", icon: Globe },
    { id: "product_sync", label: "Product Sync", icon: RefreshCw },
    { id: "sync_logs", label: "Sync Logs", icon: History },
    { id: "affiliate_links", label: "Affiliate Links", icon: Link2 },
    { id: "price_history", label: "Price History", icon: TrendingDown },
  ];

  return (
    <div className="flex min-h-dvh bg-[#F4F5F7]">
      {/* Left Sidebar with exact PRODUCT MANAGEMENT 9-item navigation */}
      <aside className="flex w-64 shrink-0 flex-col justify-between bg-[#142421] p-4 text-stone-300">
        <div className="space-y-5">
          <div className="flex items-center gap-2.5 px-2 pt-2 text-white">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#F97316] text-white">
              <Flame className="h-5 w-5" />
            </span>
            <div>
              <strong className="block text-sm font-extrabold">AIRFRYER VIỆT</strong>
              <small className="text-[11px] text-emerald-300/80">Multi-Source Sync Engine</small>
            </div>
          </div>

          <nav aria-label="Menu quản trị" className="space-y-4">
            <div>
              <p className="mb-1.5 px-3 text-[10px] font-extrabold uppercase tracking-widest text-stone-400">
                DASHBOARD
              </p>
              <button
                type="button"
                onClick={() => setTab("overview")}
                className={`flex w-full items-center gap-3 rounded-xl px-3.5 py-2 text-left text-xs font-bold transition ${
                  tab === "overview" ? "bg-[#65A66F] text-white shadow" : "text-stone-300 hover:bg-white/10 hover:text-white"
                }`}
              >
                <LayoutDashboard className="h-4 w-4" />
                Tổng quan hệ thống
              </button>
            </div>

            <div>
              <p className="mb-1.5 px-3 text-[10px] font-extrabold uppercase tracking-widest text-stone-400">
                PRODUCT MANAGEMENT
              </p>
              <div className="space-y-0.5">
                {PRODUCT_MENU_ITEMS.map((item) => {
                  const Icon = item.icon;
                  const active = tab === item.id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => setTab(item.id)}
                      className={`flex w-full items-center gap-3 rounded-xl px-3.5 py-2 text-left text-xs font-bold transition ${
                        active ? "bg-[#65A66F] text-white shadow" : "text-stone-300 hover:bg-white/10 hover:text-white"
                      }`}
                    >
                      <Icon className="h-4 w-4" />
                      {item.label}
                    </button>
                  );
                })}
              </div>
            </div>

            <div>
              <p className="mb-1.5 px-3 text-[10px] font-extrabold uppercase tracking-widest text-stone-400">
                CONTENT &amp; SEO
              </p>
              <button
                type="button"
                onClick={() => setTab("content")}
                className={`flex w-full items-center gap-3 rounded-xl px-3.5 py-2 text-left text-xs font-bold transition ${
                  tab === "content" ? "bg-[#65A66F] text-white shadow" : "text-stone-300 hover:bg-white/10 hover:text-white"
                }`}
              >
                <FileText className="h-4 w-4" />
                Nội dung &amp; AI Draft
              </button>
            </div>
          </nav>
        </div>

        <div className="mt-6 space-y-2 border-t border-white/10 pt-4 text-xs">
          <div className="px-2">
            <p className="truncate font-bold text-white">{user.full_name}</p>
            <p className="truncate text-[11px] text-stone-400">
              {user.email} ({user.role_name})
            </p>
          </div>
          <Link
            href="/"
            target="_blank"
            className="flex items-center gap-2 rounded-xl px-3 py-2 text-stone-300 hover:bg-white/10"
          >
            <ExternalLink className="h-3.5 w-3.5" />
            Xem trang chủ ngoài
          </Link>
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-red-300 hover:bg-red-500/10"
          >
            <LogOut className="h-3.5 w-3.5" />
            Đăng xuất
          </button>
        </div>
      </aside>

      {/* Right Workspace */}
      <main className="flex-1 overflow-y-auto p-6 lg:p-8">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-extrabold text-[#202124]">Xin chào, {user.full_name}!</h1>
            <p className="text-xs text-stone-500">
              Hệ thống đồng bộ đa nguồn (Shopee API • Manual Data • Excel/CSV • External Data API) độc lập không phụ thuộc một nguồn duy nhất.
            </p>
          </div>
          <div className="flex gap-2.5">
            <button
              type="button"
              onClick={() => setTab("csv_import")}
              className="rounded-xl bg-[#142421] px-4 py-2.5 text-xs font-bold text-white hover:opacity-95"
            >
              + Import Excel / CSV
            </button>
            <button
              type="button"
              onClick={() => setTab("add_product")}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#F97316] px-4 py-2.5 text-xs font-extrabold text-white hover:bg-[#EA580C]"
            >
              <Plus className="h-4 w-4" />
              Add Product
            </button>
          </div>
        </div>

        {toast && (
          <div role="status" className="mb-5 rounded-xl bg-[#202124] px-4 py-3 text-xs font-bold text-white shadow-lg">
            {toast}
          </div>
        )}

        {/* OVERVIEW DASHBOARD (All Multi-Source Metrics Required by Section 5) */}
        {tab === "overview" && overview && (
          <div className="space-y-6">
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <div className="rounded-2xl border border-stone-200 bg-white p-5">
                <p className="text-xs font-semibold text-stone-500">Sản phẩm theo từng nguồn (Active)</p>
                <p className="mt-2 text-3xl font-extrabold text-[#202124]">{overview.products.active}</p>
                <div className="mt-2 grid grid-cols-2 gap-1 text-[11px] font-semibold text-stone-600">
                  <span>Shopee API: <strong>{bySource.shopee_api}</strong></span>
                  <span>Manual: <strong>{bySource.manual}</strong></span>
                  <span>CSV/Excel: <strong>{bySource.csv}</strong></span>
                  <span>External API: <strong>{bySource.external_api}</strong></span>
                </div>
              </div>

              <div className="rounded-2xl border border-stone-200 bg-white p-5">
                <p className="text-xs font-semibold text-stone-500">Xác minh dữ liệu &amp; Cảnh báo</p>
                <div className="mt-2 flex items-baseline gap-4">
                  <div>
                    <span className="text-2xl font-extrabold text-amber-600">{overview.products.unverified}</span>
                    <small className="block text-[11px] text-stone-500">Chưa xác minh</small>
                  </div>
                  <div>
                    <span className="text-2xl font-extrabold text-red-600">{overview.products.needs_update}</span>
                    <small className="block text-[11px] text-stone-500">Cần cập nhật</small>
                  </div>
                  <div>
                    <span className="text-2xl font-extrabold text-stone-800">{overview.sync.broken_links_count}</span>
                    <small className="block text-[11px] text-stone-500">Link lỗi</small>
                  </div>
                </div>
              </div>

              <div className="rounded-2xl border border-stone-200 bg-white p-5">
                <p className="text-xs font-semibold text-stone-500">Kết quả đồng bộ gần nhất</p>
                <p className="mt-2 text-sm font-extrabold text-[#202124]">
                  {formatDateTimeVN(overview.sync.last_sync_at)}
                </p>
                <p className="mt-2 text-xs text-stone-600">
                  Thành công: <strong className="text-[#2F6B39]">{overview.sync.last_sync_success_count}</strong> • Thất bại:{" "}
                  <strong className="text-red-600">{overview.sync.last_sync_failed_count}</strong>
                </p>
                <p className="mt-0.5 text-[11px] text-stone-400">
                  Tổng Job lỗi lịch sử: {overview.sync.error_jobs_count}
                </p>
              </div>

              <div className="rounded-2xl border border-emerald-200 bg-gradient-to-br from-[#ECFDF3] to-[#D9F99D]/40 p-5">
                <p className="text-xs font-extrabold text-[#142421]">Tổng lượt Click Affiliate</p>
                <p className="mt-1 text-3xl font-extrabold text-[#2F6B39]">{overview.clicks.total}</p>
                <p className="mt-1 text-[11px] text-stone-700">
                  Hôm nay: <strong>{overview.clicks.today}</strong> • 7 ngày: <strong>{overview.clicks.last_7_days}</strong> • 30 ngày:{" "}
                  <strong>{overview.clicks.last_30_days}</strong>
                </p>
              </div>
            </div>

            <div className="grid gap-6 lg:grid-cols-12">
              <section className="rounded-2xl border border-stone-200 bg-white p-6 lg:col-span-6">
                <h2 className="mb-4 inline-flex items-center gap-2 text-base font-extrabold text-[#202124]">
                  <BarChart3 className="h-4 w-4 text-[#F97316]" />
                  Biểu đồ Click 7 ngày gần nhất
                </h2>
                <div className="flex h-44 items-end gap-3 pt-6">
                  {dailySeries.map((d) => {
                    const hPct = Math.max(8, Math.round((d.clicks / maxDailyClick) * 100));
                    return (
                      <div key={d.date} className="flex flex-1 flex-col items-center gap-1.5">
                        <span className="text-[11px] font-bold text-[#EA580C]">{d.clicks}</span>
                        <div className="flex h-28 w-full items-end rounded-lg bg-stone-100 p-1">
                          <div style={{ height: `${hPct}%` }} className="w-full rounded-md bg-[#F97316]" />
                        </div>
                        <span className="text-[11px] text-stone-500">{d.date}</span>
                      </div>
                    );
                  })}
                </div>
              </section>

              <section className="rounded-2xl border border-stone-200 bg-white p-6 lg:col-span-6">
                <h2 className="mb-4 text-base font-extrabold text-[#202124]">Top sản phẩm được Click nhiều nhất</h2>
                <div className="divide-y divide-stone-100 text-xs">
                  {overview.top_clicked_products.map((tp) => (
                    <div key={tp.id} className="flex items-center justify-between py-3">
                      <div className="min-w-0 pr-3">
                        <p className="truncate font-bold text-[#202124]">
                          {tp.code} — {tp.name}
                        </p>
                        <p className="text-stone-500">{formatVND(tp.current_price)}</p>
                      </div>
                      <span className="shrink-0 rounded-full bg-[#FFF7ED] px-3 py-1 font-extrabold text-[#EA580C]">
                        {tp.clicks} click
                      </span>
                    </div>
                  ))}
                </div>
              </section>
            </div>
          </div>
        )}

        {/* 1. ALL PRODUCTS */}
        {tab === "all_products" && (
          <section className="overflow-hidden rounded-2xl border border-stone-200 bg-white">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-stone-100 px-6 py-4">
              <div className="flex flex-wrap items-center gap-3">
                <h2 className="text-base font-extrabold text-[#202124]">
                  All Products ({visibleProducts.length})
                </h2>

                <select
                  value={sourceFilter}
                  onChange={(e) => setSourceFilter(e.target.value)}
                  aria-label="Lọc theo nguồn dữ liệu"
                  className="rounded-lg border border-stone-300 px-2.5 py-1 text-xs font-bold"
                >
                  <option value="all">Tất cả nguồn dữ liệu</option>
                  <option value="shopee_api">Nguồn: Shopee API</option>
                  <option value="manual">Nguồn: Manual Data</option>
                  <option value="csv">Nguồn: CSV / Excel</option>
                  <option value="external_api">Nguồn: External API</option>
                </select>

                <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-stone-100 px-2.5 py-1 text-[11px] font-bold text-stone-700">
                  <input
                    type="checkbox"
                    checked={hideDemoInList}
                    onChange={(e) => setHideDemoInList(e.target.checked)}
                  />
                  Ẩn dòng DEMO
                </label>
              </div>

              {selectedIds.length > 0 && (
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold text-[#EA580C]">Đã chọn {selectedIds.length}:</span>
                  <select
                    value={bulkAction}
                    onChange={(e) => setBulkAction(e.target.value)}
                    aria-label="Chọn thao tác hàng loạt"
                    className="rounded-xl border border-stone-300 px-3 py-1.5 text-xs font-semibold"
                  >
                    <option value="activate">Hiển thị (Active)</option>
                    <option value="hide">Ẩn sản phẩm</option>
                    <option value="feature">Đánh dấu Nổi bật</option>
                    <option value="unfeature">Bỏ đánh dấu Nổi bật</option>
                    <option value="delete">Xóa vĩnh viễn</option>
                  </select>
                  <button
                    type="button"
                    onClick={handleBulkExecute}
                    className="rounded-xl bg-[#202124] px-3.5 py-1.5 text-xs font-bold text-white"
                  >
                    Thực thi Bulk
                  </button>
                </div>
              )}
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-[#FAFAF8] font-bold uppercase text-stone-500">
                  <tr>
                    <th className="p-3.5">
                      <input
                        type="checkbox"
                        aria-label="Chọn tất cả"
                        checked={selectedIds.length > 0 && selectedIds.length === visibleProducts.length}
                        onChange={(e) => setSelectedIds(e.target.checked ? visibleProducts.map((p) => p.id) : [])}
                      />
                    </th>
                    <th className="p-3.5">Sản phẩm</th>
                    <th className="p-3.5">Nguồn &amp; Xác minh</th>
                    <th className="p-3.5">Dán link ảnh nhanh (Ctrl+V tự lưu)</th>
                    <th className="p-3.5">Giá đồng bộ</th>
                    <th className="p-3.5">Trạng thái</th>
                    <th className="p-3.5">Thao tác</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-stone-100">
                  {visibleProducts.map((p) => {
                    const imgInputVal =
                      quickImages[p.id] !== undefined
                        ? quickImages[p.id]
                        : p.primary_image.startsWith("/images/airfryer-placeholder")
                          ? ""
                          : p.primary_image;
                    return (
                      <tr key={p.id} className="hover:bg-[#FAFAF8]">
                        <td className="p-3.5">
                          <input
                            type="checkbox"
                            aria-label={`Chọn ${p.name}`}
                            checked={selectedIds.includes(p.id)}
                            onChange={(e) =>
                              setSelectedIds((prev) =>
                                e.target.checked ? [...prev, p.id] : prev.filter((x) => x !== p.id)
                              )
                            }
                          />
                        </td>
                        <td className="p-3.5">
                          <div className="flex items-center gap-3">
                            <img
                              src={p.primary_image}
                              alt=""
                              width={48}
                              height={48}
                              className="h-12 w-12 shrink-0 rounded-lg border border-stone-200 bg-stone-100 object-contain p-0.5"
                            />
                            <div className="min-w-0 max-w-xs">
                              <Link
                                href={`/san-pham/${p.slug}`}
                                target="_blank"
                                className="line-clamp-2 font-bold text-[#202124] hover:text-[#F97316]"
                              >
                                {p.code} — {p.name}
                              </Link>
                              <p className="text-[11px] text-stone-400">
                                {p.brand?.name || "—"} • Click: {p.click_count}
                              </p>
                            </div>
                          </div>
                        </td>
                        <td className="p-3.5">
                          <span className="inline-block rounded bg-stone-100 px-2 py-0.5 font-mono text-[11px] font-bold text-stone-700">
                            {p.data_source || "manual"}
                          </span>
                          {p.data_verified_at ? (
                            <span className="mt-1 flex items-center gap-1 text-[11px] font-semibold text-[#2F6B39]">
                              <CheckCircle2 className="h-3 w-3" />
                              Đã xác minh
                            </span>
                          ) : (
                            <button
                              type="button"
                              onClick={() => handleVerifyProduct(p.id)}
                              className="mt-1 block text-[11px] font-bold text-amber-700 underline"
                            >
                              Xác minh ngay
                            </button>
                          )}
                        </td>
                        <td className="p-3.5">
                          <div className="flex items-center gap-1.5">
                            <input
                              type="url"
                              value={imgInputVal}
                              placeholder="Dán link ảnh (https://...)"
                              onChange={(e) => setQuickImages((prev) => ({ ...prev, [p.id]: e.target.value }))}
                              onPaste={(e) => {
                                const pasted = e.clipboardData.getData("text").trim();
                                if (pasted.startsWith("http://") || pasted.startsWith("https://")) {
                                  e.preventDefault();
                                  setQuickImages((prev) => ({ ...prev, [p.id]: pasted }));
                                  handleSaveQuickImage(p.id, pasted);
                                }
                              }}
                              onKeyDown={(e) => {
                                if (e.key === "Enter") {
                                  e.preventDefault();
                                  handleSaveQuickImage(p.id, imgInputVal);
                                }
                              }}
                              className="w-48 rounded-lg border border-stone-300 px-2.5 py-1.5 text-[11px] focus:border-[#F97316] focus:outline-none"
                            />
                            <button
                              type="button"
                              disabled={savingImgId === p.id || !imgInputVal.trim()}
                              onClick={() => handleSaveQuickImage(p.id, imgInputVal)}
                              className="rounded-lg bg-[#65A66F] px-2.5 py-1.5 text-[11px] font-bold text-white disabled:opacity-40"
                            >
                              {savingImgId === p.id ? "..." : "Lưu"}
                            </button>
                          </div>
                        </td>
                        <td className="p-3.5 font-extrabold text-[#EA580C]">{formatVND(p.current_price)}</td>
                        <td className="p-3.5">
                          <span
                            className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 font-bold ${
                              p.status === "active"
                                ? "bg-[#ECFDF3] text-[#2F6B39]"
                                : p.status === "needs_review"
                                  ? "bg-amber-100 text-amber-900"
                                  : "bg-stone-200 text-stone-700"
                            }`}
                          >
                            {p.status === "needs_review" && <AlertTriangle className="h-3 w-3" />}
                            {p.status}
                          </span>
                        </td>
                        <td className="p-3.5">
                          <div className="flex gap-1.5">
                            <button
                              type="button"
                              onClick={() => openProductModal(p)}
                              className="rounded-lg border border-stone-300 px-2.5 py-1 font-bold hover:border-[#F97316]"
                            >
                              Sửa
                            </button>
                            <button
                              type="button"
                              aria-label={`Xóa ${p.name}`}
                              onClick={async () => {
                                if (!window.confirm(`Xác nhận xóa vĩnh viễn sản phẩm "${p.name}"?`)) return;
                                try {
                                  await adminFetch(`/api/v1/admin/products/${p.id}?confirm=true`, { method: "DELETE" });
                                  notify("Đã xóa sản phẩm.");
                                  await loadWorkspaceData();
                                } catch (err) {
                                  notify((err as Error).message);
                                }
                              }}
                              className="rounded-lg border border-red-200 p-1.5 text-red-600 hover:bg-red-50"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {/* 2. ADD PRODUCT (ManualProductAdapter) */}
        {tab === "add_product" && (
          <AddProductManualPanel
            brands={brands}
            categories={categories}
            onSaved={() => {
              loadWorkspaceData();
              setTab("all_products");
            }}
            notify={notify}
          />
        )}

        {/* 3. SHOPEE IMPORT */}
        {tab === "shopee_import" && (
          <ShopeeIntegrationPanel categories={categories} onImported={loadWorkspaceData} notify={notify} />
        )}

        {/* 4. CSV / EXCEL IMPORT */}
        {tab === "csv_import" && <ExcelCsvImportPanel onImported={loadWorkspaceData} notify={notify} />}

        {/* 5. EXTERNAL DATA API */}
        {tab === "external_api" && <ExternalDataApiPanel onSynced={loadWorkspaceData} notify={notify} />}

        {/* 6. PRODUCT SYNC */}
        {tab === "product_sync" && <SyncManagementPanel notify={notify} />}

        {/* 7. SYNC LOGS */}
        {tab === "sync_logs" && <SyncManagementPanel notify={notify} onlyLogs />}

        {/* 8. AFFILIATE LINKS */}
        {tab === "affiliate_links" && <AffiliateManagementPanel notify={notify} />}

        {/* 9. PRICE HISTORY */}
        {tab === "price_history" && <PriceHistoryPanel />}

        {/* CONTENT & AI */}
        {tab === "content" && <ContentAndAIPanel products={products} notify={notify} />}
      </main>

      {/* NATIVE <dialog> FOR EDITING EXISTING PRODUCT */}
      <dialog
        ref={productDialogRef}
        aria-labelledby="product-modal-heading"
        className="w-full max-w-3xl rounded-3xl border border-stone-200 bg-white p-0 text-[#202124] shadow-2xl"
      >
        <div className="sticky top-0 z-10 flex items-center justify-between border-b border-stone-200 bg-white px-6 py-4">
          <h1 id="product-modal-heading" className="text-lg font-extrabold">
            Chỉnh sửa sản phẩm #{formState.id}
          </h1>
          <form method="dialog">
            <button
              type="submit"
              aria-label="Đóng cửa sổ"
              className="rounded-full bg-stone-100 px-3 py-1 text-sm font-bold hover:bg-stone-200"
            >
              ✕
            </button>
          </form>
        </div>

        <form onSubmit={handleSaveProduct} className="space-y-4 p-6 text-xs">
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="font-bold sm:col-span-2">
              Tên sản phẩm *
              <input
                required
                value={formState.name}
                onChange={(e) => setFormState({ ...formState, name: e.target.value })}
                className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2 text-sm"
              />
            </label>

            <label className="font-bold">
              Thương hiệu
              <select
                value={formState.brand_id}
                onChange={(e) => setFormState({ ...formState, brand_id: e.target.value })}
                className="mt-1 w-full rounded-xl border border-stone-300 bg-white px-3 py-2"
              >
                <option value="">-- Chọn thương hiệu --</option>
                {brands.map((b) => (
                  <option key={b.id} value={b.id}>{b.name}</option>
                ))}
              </select>
            </label>

            <label className="font-bold">
              Danh mục
              <select
                value={formState.category_id}
                onChange={(e) => setFormState({ ...formState, category_id: e.target.value })}
                className="mt-1 w-full rounded-xl border border-stone-300 bg-white px-3 py-2"
              >
                <option value="">-- Chọn danh mục --</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </label>

            <label className="font-bold">
              Giá hiện tại (VNĐ)
              <input
                type="number"
                min={0}
                value={formState.current_price}
                onChange={(e) => setFormState({ ...formState, current_price: e.target.value })}
                className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2"
              />
            </label>

            <label className="font-bold">
              Giá gốc (nếu có)
              <input
                type="number"
                min={0}
                value={formState.original_price}
                onChange={(e) => setFormState({ ...formState, original_price: e.target.value })}
                className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2"
              />
            </label>

            <label className="font-bold">
              Dung tích (Lít)
              <input
                type="number"
                step="0.1"
                value={formState.capacity_liters}
                onChange={(e) => setFormState({ ...formState, capacity_liters: e.target.value })}
                className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2"
              />
            </label>

            <label className="font-bold">
              Công suất (W)
              <input
                type="number"
                value={formState.power_watts}
                onChange={(e) => setFormState({ ...formState, power_watts: e.target.value })}
                className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2"
              />
            </label>

            <label className="font-bold">
              Kiểu nồi
              <select
                value={formState.product_type}
                onChange={(e) => setFormState({ ...formState, product_type: e.target.value })}
                className="mt-1 w-full rounded-xl border border-stone-300 bg-white px-3 py-2"
              >
                <option value="single_basket">Giỏ kéo đơn</option>
                <option value="dual_basket">Hai ngăn độc lập</option>
                <option value="oven_glass">Lò cửa kính</option>
                <option value="steam_fryer">Chiên kết hợp hơi nước</option>
                <option value="accessory">Phụ kiện</option>
              </select>
            </label>

            <label className="font-bold">
              Trạng thái hiển thị
              <select
                value={formState.status}
                onChange={(e) => setFormState({ ...formState, status: e.target.value })}
                className="mt-1 w-full rounded-xl border border-stone-300 bg-white px-3 py-2"
              >
                <option value="active">Đang hoạt động (Active)</option>
                <option value="hidden">Ẩn (Hidden)</option>
                <option value="needs_review">Cần kiểm tra (Needs Review)</option>
                <option value="draft">Bản nháp</option>
              </select>
            </label>

            <div className="sm:col-span-2 rounded-xl border border-dashed border-stone-300 p-3">
              <p className="mb-1.5 font-bold">Hình ảnh sản phẩm</p>
              <div className="flex flex-wrap gap-2">
                <input
                  value={formState.image_url}
                  onChange={(e) => setFormState({ ...formState, image_url: e.target.value })}
                  placeholder="https://... hoặc /media/..."
                  className="flex-1 rounded-xl border border-stone-300 px-3 py-2"
                />
                <label className="cursor-pointer rounded-xl bg-[#202124] px-3.5 py-2 font-bold text-white">
                  Tải ảnh từ máy
                  <input type="file" accept="image/png,image/jpeg,image/webp" onChange={handleUploadImage} className="hidden" />
                </label>
              </div>
            </div>

            <label className="font-bold">
              Shopee Original URL
              <input
                value={formState.original_url}
                onChange={(e) => setFormState({ ...formState, original_url: e.target.value })}
                className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2"
              />
            </label>

            <label className="font-bold">
              Shopee Affiliate URL
              <input
                value={formState.affiliate_url}
                onChange={(e) => setFormState({ ...formState, affiliate_url: e.target.value })}
                className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2"
              />
            </label>

            <label className="font-bold sm:col-span-2">
              Đánh giá biên tập độc lập
              <textarea
                rows={3}
                value={formState.editorial_review}
                onChange={(e) => setFormState({ ...formState, editorial_review: e.target.value })}
                className="mt-1 w-full rounded-xl border border-stone-300 p-2.5"
              />
            </label>

            <label className="font-bold">
              Ưu điểm (mỗi dòng 1 ý)
              <textarea
                rows={3}
                value={formState.pros_text}
                onChange={(e) => setFormState({ ...formState, pros_text: e.target.value })}
                className="mt-1 w-full rounded-xl border border-stone-300 p-2.5"
              />
            </label>

            <label className="font-bold">
              Nhược điểm (mỗi dòng 1 ý)
              <textarea
                rows={3}
                value={formState.cons_text}
                onChange={(e) => setFormState({ ...formState, cons_text: e.target.value })}
                className="mt-1 w-full rounded-xl border border-stone-300 p-2.5"
              />
            </label>
          </div>

          <div className="flex items-center justify-between border-t border-stone-200 pt-4">
            <label className="flex items-center gap-1.5 font-bold">
              <input
                type="checkbox"
                checked={formState.is_featured}
                onChange={(e) => setFormState({ ...formState, is_featured: e.target.checked })}
              />
              Sản phẩm nổi bật
            </label>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => productDialogRef.current?.close()}
                className="rounded-xl border border-stone-300 px-4 py-2 font-bold"
              >
                Hủy
              </button>
              <button type="submit" className="rounded-xl bg-[#F97316] px-5 py-2 font-extrabold text-white">
                Lưu thay đổi
              </button>
            </div>
          </div>
        </form>
      </dialog>
    </div>
  );
}
