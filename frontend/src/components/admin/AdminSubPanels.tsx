"use client";

import { useEffect, useState } from "react";
import {
  CheckCircle2,
  Download,
  FileSpreadsheet,
  History,
  Link2,
  Pause,
  Play,
  RefreshCw,
  Search,
  ShieldAlert,
  Sparkles,
  Upload,
} from "lucide-react";
import { ArticleDTO, CategoryDTO, ProductDetailDTO, adminFetch } from "@/lib/api";
import { formatDateTimeVN, formatVND } from "@/lib/format";

// ============================================================================
// TAB 3: SHOPEE AFFILIATE API & PRODUCT IMPORT
// ============================================================================
export function ShopeeIntegrationPanel({
  categories,
  onImported,
  notify,
}: {
  categories: CategoryDTO[];
  onImported: () => void;
  notify: (msg: string) => void;
}) {
  const [cfg, setCfg] = useState({
    app_id: "",
    api_secret: "",
    masked_secret: "",
    has_credentials: false,
    endpoint: "https://open-api.affiliate.shopee.vn/graphql",
    default_sub_id: "airfryerviet",
    auto_shortlink: true,
    connection_status: "not_configured",
    last_checked_at: "",
    last_error: "",
  });
  const [testing, setTesting] = useState(false);
  const [urlsText, setUrlsText] = useState("");
  const [manualName, setManualName] = useState("");
  const [manualPrice, setManualPrice] = useState("");
  const [manualAffUrl, setManualAffUrl] = useState("");
  const [manualCatId, setManualCatId] = useState<string>("");
  const [subId, setSubId] = useState("import_admin");
  const [importReport, setImportReport] = useState<Record<string, unknown> | null>(null);
  const [apiKeyword, setApiKeyword] = useState("nồi chiên không dầu");
  const [apiResults, setApiResults] = useState<Array<Record<string, unknown>>>([]);

  const loadConfig = async () => {
    try {
      const data = await adminFetch<typeof cfg>("/api/v1/admin/shopee/config");
      setCfg((prev) => ({ ...prev, ...data, api_secret: "" }));
    } catch {
      /* editor role might not view raw config */
    }
  };

  useEffect(() => {
    loadConfig();
  }, []);

  const handleSaveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const saved = await adminFetch<typeof cfg>("/api/v1/admin/shopee/config", {
        method: "PUT",
        body: JSON.stringify({
          app_id: cfg.app_id,
          api_secret: cfg.api_secret,
          endpoint: cfg.endpoint,
          default_sub_id: cfg.default_sub_id,
          auto_shortlink: cfg.auto_shortlink,
        }),
      });
      setCfg((p) => ({ ...p, ...saved, api_secret: "" }));
      notify("Đã lưu và mã hóa thông tin Shopee Affiliate API.");
    } catch (err) {
      notify(`Lỗi lưu cấu hình: ${(err as Error).message}`);
    }
  };

  const handleTestConnection = async () => {
    setTesting(true);
    try {
      const res = await adminFetch<{ ok: boolean; status: string; message: string }>(
        "/api/v1/admin/shopee/test-connection",
        { method: "POST" }
      );
      notify(res.message);
      await loadConfig();
    } catch (err) {
      notify(`Lỗi kiểm tra: ${(err as Error).message}`);
    } finally {
      setTesting(false);
    }
  };

  const handleImportUrls = async (e: React.FormEvent) => {
    e.preventDefault();
    const lines = urlsText
      .split(/\r?\n/)
      .map((s) => s.trim())
      .filter(Boolean);
    if (!lines.length) {
      notify("Vui lòng dán ít nhất 1 URL sản phẩm Shopee.");
      return;
    }
    try {
      const payload =
        lines.length === 1 && (manualName || manualPrice || manualAffUrl)
          ? {
              items: [
                {
                  url: lines[0],
                  name: manualName,
                  current_price: manualPrice ? Number(manualPrice) : null,
                  affiliate_url: manualAffUrl,
                  sub_id_1: subId,
                },
              ],
              default_category_id: manualCatId ? Number(manualCatId) : null,
              sub_id_1: subId,
            }
          : {
              urls: lines,
              default_category_id: manualCatId ? Number(manualCatId) : null,
              sub_id_1: subId,
            };

      const res = await adminFetch<Record<string, unknown>>("/api/v1/admin/shopee/import-urls", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setImportReport(res);
      setUrlsText("");
      setManualName("");
      setManualPrice("");
      setManualAffUrl("");
      onImported();
      notify(`Hoàn tất import: Tạo mới ${res.created_count}, Trùng bỏ qua ${res.skipped_duplicate_count}.`);
    } catch (err) {
      notify(`Lỗi import: ${(err as Error).message}`);
    }
  };

  const handleCsvUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    const qs = manualCatId ? `?default_category_id=${manualCatId}` : "";
    try {
      const res = await adminFetch<Record<string, unknown>>(`/api/v1/admin/shopee/import-csv${qs}`, {
        method: "POST",
        body: fd,
      });
      setImportReport(res);
      onImported();
      notify(`Import CSV hoàn tất: Tạo mới ${res.created_count}, Trùng ${res.skipped_duplicate_count}.`);
    } catch (err) {
      notify(`Lỗi CSV: ${(err as Error).message}`);
    } finally {
      e.target.value = "";
    }
  };

  const downloadSampleCsv = () => {
    const csv =
      "url,affiliate_url,name,brand,current_price,original_price,capacity_liters,power_watts,product_type,technology\n" +
      "https://shopee.vn/Lock-Lock-Jumbo-EJF357-i.200010.8800357,https://s.shopee.vn/demo_ejf357,Nồi chiên không dầu Lock&Lock Jumbo Plus EJF357 5.2L,Lock&Lock,1950000,2890000,5.2,1800,single_basket,Đối lưu chân không\n";
    const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8;" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "mau_import_shopee_airfryer_viet.csv";
    a.click();
  };

  const handleApiSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await adminFetch<{ items: Array<Record<string, unknown>> }>(
        `/api/v1/admin/shopee/search?keyword=${encodeURIComponent(apiKeyword)}`
      );
      setApiResults(res.items || []);
    } catch (err) {
      notify((err as Error).message);
    }
  };

  return (
    <div className="space-y-6">
      {/* 1. API Credentials Card */}
      <section className="rounded-2xl border border-stone-200 bg-white p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-extrabold text-[#202124]">1. Cấu hình Shopee Affiliate Open API</h2>
            <p className="text-xs text-stone-500">
              API Secret được mã hóa đối xứng Fernet trong cơ sở dữ liệu và không bao giờ trả ngược về trình duyệt.
            </p>
          </div>
          <span
            className={`rounded-full px-3 py-1 text-xs font-bold ${
              cfg.connection_status === "connected"
                ? "bg-[#ECFDF3] text-[#2F6B39]"
                : cfg.connection_status === "auth_error"
                  ? "bg-red-50 text-red-700"
                  : "bg-stone-100 text-stone-600"
            }`}
          >
            Trạng thái:{" "}
            {cfg.connection_status === "connected"
              ? "Đã kết nối Open API"
              : cfg.connection_status === "auth_error"
                ? "Lỗi xác thực API"
                : "Chế độ Thủ công / CSV (Chưa nhập Key)"}
          </span>
        </div>

        <form onSubmit={handleSaveConfig} className="grid gap-4 md:grid-cols-2">
          <label className="text-xs font-bold text-stone-700">
            Shopee App ID
            <input
              value={cfg.app_id}
              onChange={(e) => setCfg({ ...cfg, app_id: e.target.value })}
              placeholder="Nhập App ID được Shopee Affiliate cấp"
              className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-bold text-stone-700">
            API Secret ({cfg.masked_secret ? `Đã lưu: ${cfg.masked_secret}` : "Chưa lưu"})
            <input
              type="password"
              value={cfg.api_secret}
              onChange={(e) => setCfg({ ...cfg, api_secret: e.target.value })}
              placeholder="Nhập Secret mới để cập nhật (để trống nếu giữ nguyên)"
              className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-bold text-stone-700">
            GraphQL Endpoint
            <input
              value={cfg.endpoint}
              onChange={(e) => setCfg({ ...cfg, endpoint: e.target.value })}
              className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-bold text-stone-700">
            Sub ID Tracking mặc định
            <input
              value={cfg.default_sub_id}
              onChange={(e) => setCfg({ ...cfg, default_sub_id: e.target.value })}
              className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2 text-sm"
            />
          </label>

          {cfg.last_error && (
            <div className="md:col-span-2 flex items-start gap-2 rounded-xl bg-amber-50 p-3 text-xs text-amber-900">
              <ShieldAlert className="h-4 w-4 shrink-0 text-amber-600" />
              <span>Ghi nhận kiểm tra gần nhất: {cfg.last_error}</span>
            </div>
          )}

          <div className="md:col-span-2 flex flex-wrap gap-3">
            <button
              type="submit"
              className="rounded-xl bg-[#202124] px-5 py-2.5 text-xs font-bold text-white hover:bg-stone-800"
            >
              Lưu cấu hình bảo mật
            </button>
            <button
              type="button"
              disabled={testing}
              onClick={handleTestConnection}
              className="inline-flex items-center gap-1.5 rounded-xl border border-stone-300 bg-white px-4 py-2.5 text-xs font-bold text-[#202124] hover:border-[#F97316]"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${testing ? "animate-spin" : ""}`} />
              Kiểm tra kết nối &amp; Quyền API
            </button>
          </div>
        </form>
      </section>

      {/* 2. IMPORT SHOPEE PRODUCT (URLs + CSV) */}
      <section className="rounded-2xl border border-stone-200 bg-white p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-extrabold text-[#202124]">2. IMPORT SHOPEE PRODUCT (URL &amp; CSV)</h2>
            <p className="text-xs text-stone-500">
              Hỗ trợ dán 1 hoặc nhiều URL Shopee (mỗi dòng 1 link), tự tách Shop ID &amp; Item ID để chống trùng tuyệt đối.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={downloadSampleCsv}
              className="inline-flex items-center gap-1.5 rounded-xl border border-stone-300 px-3 py-2 text-xs font-bold text-stone-700 hover:border-[#F97316]"
            >
              <Download className="h-3.5 w-3.5" />
              Tải CSV mẫu
            </button>
            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl bg-[#65A66F] px-4 py-2 text-xs font-bold text-white hover:opacity-95">
              <FileSpreadsheet className="h-3.5 w-3.5" />
              Import từ file CSV
              <input type="file" accept=".csv" onChange={handleCsvUpload} className="hidden" />
            </label>
          </div>
        </div>

        <form onSubmit={handleImportUrls} className="space-y-4">
          <label className="block text-xs font-bold text-stone-700">
            Danh sách URL sản phẩm Shopee (1 hoặc nhiều URL, mỗi dòng 1 URL)
            <textarea
              rows={4}
              value={urlsText}
              onChange={(e) => setUrlsText(e.target.value)}
              placeholder={"https://shopee.vn/Ten-Noi-Chien-i.123456.7890123\nhttps://shopee.vn/product/123456/9998887"}
              className="mt-1 w-full rounded-xl border border-stone-300 p-3 font-mono text-xs"
            />
          </label>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <label className="text-xs font-bold text-stone-700">
              Danh mục mặc định
              <select
                value={manualCatId}
                onChange={(e) => setManualCatId(e.target.value)}
                className="mt-1 w-full rounded-xl border border-stone-300 bg-white px-3 py-2 text-xs"
              >
                <option value="">-- Tự động / Chưa gắn --</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </label>
            <label className="text-xs font-bold text-stone-700">
              Sub ID Tracking
              <input
                value={subId}
                onChange={(e) => setSubId(e.target.value)}
                className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2 text-xs"
              />
            </label>
            <label className="text-xs font-bold text-stone-700">
              Tên sản phẩm (tùy chọn khi nhập 1 link)
              <input
                value={manualName}
                onChange={(e) => setManualName(e.target.value)}
                placeholder="Tự động lấy từ API / URL nếu để trống"
                className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2 text-xs"
              />
            </label>
            <label className="text-xs font-bold text-stone-700">
              Giá bán &amp; Affiliate Shortlink (tùy chọn)
              <div className="mt-1 flex gap-1.5">
                <input
                  type="number"
                  value={manualPrice}
                  onChange={(e) => setManualPrice(e.target.value)}
                  placeholder="Giá (đ)"
                  className="w-28 rounded-xl border border-stone-300 px-2.5 py-2 text-xs"
                />
                <input
                  value={manualAffUrl}
                  onChange={(e) => setManualAffUrl(e.target.value)}
                  placeholder="https://s.shopee.vn/..."
                  className="flex-1 rounded-xl border border-stone-300 px-2.5 py-2 text-xs"
                />
              </div>
            </label>
          </div>

          <button
            type="submit"
            className="inline-flex items-center gap-2 rounded-xl bg-[#F97316] px-5 py-2.5 text-xs font-extrabold text-white hover:bg-[#EA580C]"
          >
            <Upload className="h-4 w-4" />
            Tiến hành Import Shopee
          </button>
        </form>

        {importReport && (
          <div className="mt-4 rounded-xl border border-stone-200 bg-[#FAFAF8] p-4 text-xs">
            <p className="font-bold text-[#202124]">
              Kết quả Job #{String(importReport.job_id)}: Đã tạo{" "}
              <span className="text-[#2F6B39]">{String(importReport.created_count)}</span> • Chống trùng bỏ qua{" "}
              <span className="text-amber-700">{String(importReport.skipped_duplicate_count)}</span> • Lỗi{" "}
              <span className="text-red-600">{String(importReport.failed_count)}</span>
            </p>
          </div>
        )}
      </section>

      {/* 3. Search via Official API */}
      <section className="rounded-2xl border border-stone-200 bg-white p-6">
        <h2 className="mb-2 text-base font-extrabold text-[#202124]">
          3. Tìm kiếm ưu đãi trực tiếp qua Shopee Affiliate Open API (productOfferV2)
        </h2>
        <form onSubmit={handleApiSearch} className="flex gap-2">
          <input
            value={apiKeyword}
            onChange={(e) => setApiKeyword(e.target.value)}
            placeholder="Nhập từ khóa tìm trên Shopee Offer..."
            className="flex-1 rounded-xl border border-stone-300 px-3.5 py-2 text-sm"
          />
          <button
            type="submit"
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#202124] px-4 py-2 text-xs font-bold text-white"
          >
            <Search className="h-3.5 w-3.5" />
            Tìm qua API
          </button>
        </form>
        {apiResults.length > 0 && (
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {apiResults.map((node, i) => (
              <div key={i} className="flex items-center justify-between gap-3 rounded-xl border border-stone-200 p-3 text-xs">
                <div>
                  <p className="font-bold">{String(node.productName)}</p>
                  <p className="text-[#EA580C] font-extrabold">{formatVND(Number(node.priceMin || 0))}</p>
                </div>
                <button
                  type="button"
                  onClick={async () => {
                    await adminFetch("/api/v1/admin/shopee/import-urls", {
                      method: "POST",
                      body: JSON.stringify({
                        items: [
                          {
                            url: String(node.productLink),
                            affiliate_url: String(node.offerLink || ""),
                            name: String(node.productName || ""),
                            current_price: Number(node.priceMin || 0),
                            image_url: String(node.imageUrl || ""),
                          },
                        ],
                      }),
                    });
                    onImported();
                    notify("Đã nhập sản phẩm từ Shopee API!");
                  }}
                  className="rounded-lg bg-[#F97316] px-3 py-1.5 font-bold text-white"
                >
                  + Nhập
                </button>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

// ============================================================================
// TAB 4: SYNC ENGINE MANAGEMENT
// ============================================================================
export function SyncManagementPanel({
  notify,
  onlyLogs = false,
}: {
  notify: (msg: string) => void;
  onlyLogs?: boolean;
}) {
  const [overview, setOverview] = useState<{
    schedule: {
      price_sync_hours: number;
      link_check_hours: number;
      product_info_hours: number;
      image_check_hours: number;
      sync_paused: boolean;
      rate_limit_per_minute: number;
    };
    products: Array<{
      id: number;
      code: string;
      name: string;
      current_price: number | null;
      last_synced_at: string | null;
      sync_status: string;
      status: string;
    }>;
    recent_jobs: Array<{
      id: number;
      job_type: string;
      trigger_source: string;
      status: string;
      total_items: number;
      success_count: number;
      failed_count: number;
      skipped_count: number;
      finished_at: string | null;
      error_summary: string;
    }>;
  } | null>(null);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [logs, setLogs] = useState<Array<Record<string, unknown>>>([]);
  const [running, setRunning] = useState(false);

  const loadData = async () => {
    const [ov, lg] = await Promise.all([
      adminFetch<NonNullable<typeof overview>>("/api/v1/admin/sync/overview"),
      adminFetch<{ items: Array<Record<string, unknown>> }>("/api/v1/admin/sync/logs?limit=40"),
    ]);
    setOverview(ov);
    setLogs(lg.items || []);
  };

  useEffect(() => {
    loadData();
  }, []);

  const triggerSync = async (jobType: string, pids: number[] = []) => {
    setRunning(true);
    try {
      const res = await adminFetch<{ job_id: number; status: string }>("/api/v1/admin/sync/run", {
        method: "POST",
        body: JSON.stringify({ job_type: jobType, product_ids: pids }),
      });
      notify(`Đã chạy tiến trình đồng bộ #${res.job_id} (${res.status}).`);
      await loadData();
    } catch (err) {
      notify(`Lỗi đồng bộ: ${(err as Error).message}`);
    } finally {
      setRunning(false);
    }
  };

  const saveSchedule = async (pausedOverride?: boolean) => {
    if (!overview) return;
    const s = overview.schedule;
    try {
      const next = await adminFetch<typeof overview.schedule>("/api/v1/admin/sync/schedule", {
        method: "PUT",
        body: JSON.stringify({
          ...s,
          sync_paused: pausedOverride !== undefined ? pausedOverride : s.sync_paused,
        }),
      });
      setOverview({ ...overview, schedule: next });
      notify(next.sync_paused ? "Đã tạm dừng lịch đồng bộ tự động." : "Đã cập nhật lịch đồng bộ tự động.");
    } catch (err) {
      notify((err as Error).message);
    }
  };

  if (!overview) return <p className="text-sm text-stone-500">Đang tải dữ liệu Sync Engine...</p>;

  return (
    <div className="space-y-6">
      {!onlyLogs && (
        <>
      {/* Controls & Schedule */}
      <section className="rounded-2xl border border-stone-200 bg-white p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-extrabold text-[#202124]">Điều khiển Sync Engine &amp; Lịch chạy nền</h2>
            <p className="text-xs text-stone-500">
              Không bao giờ ghi đè nội dung biên tập riêng hoặc tự ý xóa sản phẩm khi Shopee ngừng chiến dịch.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={running}
              onClick={() => triggerSync("full_sync")}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#F97316] px-4 py-2 text-xs font-extrabold text-white hover:bg-[#EA580C]"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${running ? "animate-spin" : ""}`} />
              Sync toàn bộ ngay
            </button>
            {selectedIds.length > 0 && (
              <button
                type="button"
                disabled={running}
                onClick={() => triggerSync("full_sync", selectedIds)}
                className="rounded-xl bg-[#202124] px-4 py-2 text-xs font-bold text-white"
              >
                Sync {selectedIds.length} sản phẩm đã chọn
              </button>
            )}
            <button
              type="button"
              onClick={() => saveSchedule(!overview.schedule.sync_paused)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-stone-300 px-3.5 py-2 text-xs font-bold text-stone-700"
            >
              {overview.schedule.sync_paused ? <Play className="h-3.5 w-3.5 text-[#65A66F]" /> : <Pause className="h-3.5 w-3.5 text-amber-600" />}
              {overview.schedule.sync_paused ? "Tiếp tục lịch tự động" : "Tạm dừng đồng bộ"}
            </button>
          </div>
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <label className="text-xs font-bold text-stone-600">
            Đồng bộ giá (giờ)
            <input
              type="number"
              min={1}
              value={overview.schedule.price_sync_hours}
              onChange={(e) =>
                setOverview({ ...overview, schedule: { ...overview.schedule, price_sync_hours: Number(e.target.value) } })
              }
              className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-bold text-stone-600">
            Kiểm tra link (giờ)
            <input
              type="number"
              min={1}
              value={overview.schedule.link_check_hours}
              onChange={(e) =>
                setOverview({ ...overview, schedule: { ...overview.schedule, link_check_hours: Number(e.target.value) } })
              }
              className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-bold text-stone-600">
            Thông tin SP (giờ)
            <input
              type="number"
              min={1}
              value={overview.schedule.product_info_hours}
              onChange={(e) =>
                setOverview({ ...overview, schedule: { ...overview.schedule, product_info_hours: Number(e.target.value) } })
              }
              className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2 text-sm"
            />
          </label>
          <label className="text-xs font-bold text-stone-600">
            Kiểm tra ảnh (giờ)
            <input
              type="number"
              min={1}
              value={overview.schedule.image_check_hours}
              onChange={(e) =>
                setOverview({ ...overview, schedule: { ...overview.schedule, image_check_hours: Number(e.target.value) } })
              }
              className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2 text-sm"
            />
          </label>
          <div className="flex items-end">
            <button
              type="button"
              onClick={() => saveSchedule()}
              className="w-full rounded-xl bg-[#202124] py-2.5 text-xs font-bold text-white hover:bg-stone-800"
            >
              Lưu chu kỳ lịch
            </button>
          </div>
        </div>
      </section>

      {/* Product Sync Status Table (Exact required columns: Sản phẩm | Giá | Lần đồng bộ | Trạng thái) */}
      <section className="overflow-hidden rounded-2xl border border-stone-200 bg-white">
        <div className="border-b border-stone-100 px-6 py-4">
          <h3 className="text-sm font-extrabold text-[#202124]">Bảng trạng thái đồng bộ sản phẩm</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#FAFAF8] font-bold uppercase text-stone-500">
              <tr>
                <th className="p-3.5">
                  <input
                    type="checkbox"
                    aria-label="Chọn tất cả sản phẩm để đồng bộ"
                    checked={selectedIds.length > 0 && selectedIds.length === overview.products.length}
                    onChange={(e) =>
                      setSelectedIds(e.target.checked ? overview.products.map((p) => p.id) : [])
                    }
                  />
                </th>
                <th className="p-3.5">Sản phẩm</th>
                <th className="p-3.5">Giá hiện tại</th>
                <th className="p-3.5">Lần đồng bộ</th>
                <th className="p-3.5">Trạng thái</th>
                <th className="p-3.5">Thao tác</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-100">
              {overview.products.map((p) => (
                <tr key={p.id}>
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
                  <td className="p-3.5 font-bold text-[#202124]">
                    {p.code} — {p.name}
                  </td>
                  <td className="p-3.5 font-extrabold text-[#EA580C]">{formatVND(p.current_price)}</td>
                  <td className="p-3.5 text-stone-500">{formatDateTimeVN(p.last_synced_at)}</td>
                  <td className="p-3.5">
                    <span
                      className={`rounded-full px-2.5 py-0.5 font-bold ${
                        p.sync_status === "synced"
                          ? "bg-[#ECFDF3] text-[#2F6B39]"
                          : p.sync_status === "error"
                            ? "bg-red-50 text-red-700"
                            : "bg-stone-100 text-stone-700"
                      }`}
                    >
                      {p.sync_status === "synced" ? "Thành công" : p.sync_status === "error" ? "Lỗi" : p.sync_status}
                    </span>
                  </td>
                  <td className="p-3.5">
                    <button
                      type="button"
                      disabled={running}
                      onClick={() => triggerSync("single_product", [p.id])}
                      className="rounded-lg border border-stone-300 px-2.5 py-1 font-bold hover:border-[#F97316]"
                    >
                      Sync ngay
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
        </>
      )}

      {/* Recent Jobs & Retry + Logs */}
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-stone-200 bg-white p-5">
          <h3 className="mb-3 text-sm font-extrabold text-[#202124]">Lịch sử Job chạy gần đây</h3>
          <div className="max-h-72 space-y-2 overflow-y-auto text-xs">
            {overview.recent_jobs.map((j) => (
              <div key={j.id} className="flex items-center justify-between rounded-xl border border-stone-100 p-3">
                <div>
                  <p className="font-bold">
                    #{j.id} • {j.job_type} ({j.trigger_source})
                  </p>
                  <p className="text-stone-500">
                    OK: {j.success_count} | Skip: {j.skipped_count} | Lỗi: {j.failed_count} • {formatDateTimeVN(j.finished_at)}
                  </p>
                </div>
                {j.failed_count > 0 && (
                  <button
                    type="button"
                    onClick={async () => {
                      await adminFetch(`/api/v1/admin/sync/retry/${j.id}`, { method: "POST" });
                      notify(`Đã chạy Retry cho Job #${j.id}`);
                      loadData();
                    }}
                    className="rounded-lg bg-red-50 px-2.5 py-1 font-bold text-red-700"
                  >
                    Retry lỗi
                  </button>
                )}
              </div>
            ))}
          </div>
        </section>

        <section className="rounded-2xl border border-stone-200 bg-white p-5">
          <h3 className="mb-3 text-sm font-extrabold text-[#202124]">Nhật ký chi tiết (Sync Logs)</h3>
          <div className="max-h-72 space-y-2 overflow-y-auto font-mono text-[11px]">
            {logs.map((lg) => (
              <div key={String(lg.id)} className="rounded-lg bg-[#FAFAF8] p-2.5">
                <span
                  className={`mr-2 font-bold uppercase ${
                    lg.level === "error" ? "text-red-600" : lg.level === "warning" ? "text-amber-600" : "text-[#2F6B39]"
                  }`}
                >
                  [{String(lg.level)}]
                </span>
                <span>{String(lg.message)}</span>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}

// ============================================================================
// TAB 5: AFFILIATE LINK MANAGEMENT & CLICK ANALYTICS
// ============================================================================
export function AffiliateManagementPanel({ notify }: { notify: (msg: string) => void }) {
  const [links, setLinks] = useState<Array<Record<string, unknown>>>([]);
  const [analytics, setAnalytics] = useState<{
    by_cta_position: Array<{ position: string; clicks: number }>;
    by_sub_id: Array<{ sub_id: string; clicks: number }>;
    recent_clicks: Array<Record<string, unknown>>;
  } | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editAffUrl, setEditAffUrl] = useState("");
  const [editCampaign, setEditCampaign] = useState("");
  const [editSub1, setEditSub1] = useState("");
  const [historyView, setHistoryView] = useState<Array<Record<string, unknown>> | null>(null);

  const loadAll = async () => {
    const [lRes, aRes] = await Promise.all([
      adminFetch<{ items: Array<Record<string, unknown>> }>("/api/v1/admin/affiliate/links"),
      adminFetch<NonNullable<typeof analytics>>("/api/v1/admin/affiliate/analytics"),
    ]);
    setLinks(lRes.items || []);
    setAnalytics(aRes);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const saveLink = async (id: number) => {
    try {
      await adminFetch(`/api/v1/admin/affiliate/links/${id}`, {
        method: "PUT",
        body: JSON.stringify({
          affiliate_url: editAffUrl,
          campaign_id: editCampaign,
          sub_id_1: editSub1,
        }),
      });
      setEditingId(null);
      notify("Đã cập nhật Affiliate Link toàn hệ thống & lưu lịch sử thay đổi!");
      await loadAll();
    } catch (err) {
      notify((err as Error).message);
    }
  };

  return (
    <div className="space-y-6">
      <section className="overflow-hidden rounded-2xl border border-stone-200 bg-white">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-stone-100 px-6 py-4">
          <div>
            <h2 className="text-base font-extrabold text-[#202124]">
              Affiliate Link Manager (Original URL, Affiliate URL, Kiểm tra URL &amp; Lịch sử)
            </h2>
            <p className="text-xs text-stone-500">
              Khi thay đổi Affiliate URL tại đây, mọi nút mua ở Trang chủ, Danh mục, Bảng so sánh và Bài viết tự động trỏ tới link mới qua <code>/go/product-slug</code>.
            </p>
          </div>
          <button
            type="button"
            onClick={async () => {
              const res = await adminFetch<{ checked: number; broken_count: number }>(
                "/api/v1/admin/affiliate/check-links",
                { method: "POST" }
              );
              notify(`Đã kiểm tra ${res.checked} liên kết — Phát hiện ${res.broken_count} link lỗi.`);
              loadAll();
            }}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#202124] px-4 py-2 text-xs font-bold text-white hover:bg-stone-800"
          >
            <CheckCircle2 className="h-3.5 w-3.5 text-[#65A66F]" />
            Kiểm tra URL toàn bộ
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#FAFAF8] font-bold uppercase text-stone-500">
              <tr>
                <th className="p-3.5">Sản phẩm</th>
                <th className="p-3.5">Đường dẫn nội bộ</th>
                <th className="p-3.5">Affiliate URL đích</th>
                <th className="p-3.5">Campaign / SubID</th>
                <th className="p-3.5">Lượt Click</th>
                <th className="p-3.5">Thao tác</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-100">
              {links.map((l) => {
                const lid = Number(l.id);
                const isEdit = editingId === lid;
                const hist = (l.link_history as Array<Record<string, unknown>>) || [];
                return (
                  <tr key={lid}>
                    <td className="p-3.5 font-bold text-[#202124]">
                      {String(l.product_code)} — {String(l.product_name)}
                    </td>
                    <td className="p-3.5 font-mono text-[#EA580C]">{String(l.go_path)}</td>
                    <td className="p-3.5">
                      {isEdit ? (
                        <input
                          value={editAffUrl}
                          onChange={(e) => setEditAffUrl(e.target.value)}
                          className="w-64 rounded-lg border border-stone-300 px-2 py-1"
                        />
                      ) : (
                        <span className="block max-w-xs truncate text-stone-600">{String(l.affiliate_url)}</span>
                      )}
                    </td>
                    <td className="p-3.5">
                      {isEdit ? (
                        <div className="flex gap-1">
                          <input
                            value={editCampaign}
                            onChange={(e) => setEditCampaign(e.target.value)}
                            placeholder="Campaign"
                            className="w-24 rounded-lg border border-stone-300 px-2 py-1"
                          />
                          <input
                            value={editSub1}
                            onChange={(e) => setEditSub1(e.target.value)}
                            placeholder="SubID"
                            className="w-24 rounded-lg border border-stone-300 px-2 py-1"
                          />
                        </div>
                      ) : (
                        <span>
                          {String(l.campaign_id || "—")} / <strong>{String(l.sub_id_1 || "—")}</strong>
                        </span>
                      )}
                    </td>
                    <td className="p-3.5 font-extrabold text-[#202124]">{String(l.click_count)}</td>
                    <td className="p-3.5">
                      <div className="flex gap-1.5">
                        {isEdit ? (
                          <>
                            <button
                              type="button"
                              onClick={() => saveLink(lid)}
                              className="rounded-lg bg-[#65A66F] px-2.5 py-1 font-bold text-white"
                            >
                              Lưu
                            </button>
                            <button
                              type="button"
                              onClick={() => setEditingId(null)}
                              className="rounded-lg border px-2 py-1"
                            >
                              Hủy
                            </button>
                          </>
                        ) : (
                          <button
                            type="button"
                            onClick={() => {
                              setEditingId(lid);
                              setEditAffUrl(String(l.affiliate_url || ""));
                              setEditCampaign(String(l.campaign_id || ""));
                              setEditSub1(String(l.sub_id_1 || ""));
                            }}
                            className="inline-flex items-center gap-1 rounded-lg border border-stone-300 px-2.5 py-1 font-bold hover:border-[#F97316]"
                          >
                            <Link2 className="h-3 w-3" />
                            Đổi link
                          </button>
                        )}
                        {hist.length > 0 && (
                          <button
                            type="button"
                            onClick={() => setHistoryView(hist)}
                            className="inline-flex items-center gap-1 rounded-lg bg-stone-100 px-2 py-1 font-semibold text-stone-700"
                          >
                            <History className="h-3 w-3" />
                            Lịch sử ({hist.length})
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      {historyView && (
        <section className="rounded-2xl border border-amber-200 bg-amber-50/60 p-4 text-xs">
          <div className="mb-2 flex justify-between">
            <strong className="font-extrabold">Lịch sử thay đổi Affiliate Link</strong>
            <button type="button" onClick={() => setHistoryView(null)} className="font-bold underline">
              Đóng
            </button>
          </div>
          <ul className="space-y-1.5">
            {historyView.map((h, i) => (
              <li key={i}>
                {formatDateTimeVN(String(h.changed_at))} bởi <strong>{String(h.changed_by_email || "Admin")}</strong>:{" "}
                <code className="line-through text-stone-500">{String(h.old_affiliate_url)}</code> →{" "}
                <code className="font-bold text-[#2F6B39]">{String(h.new_affiliate_url)}</code>
              </li>
            ))}
          </ul>
        </section>
      )}

      {/* Click Statistics */}
      {analytics && (
        <div className="grid gap-6 lg:grid-cols-2">
          <section className="rounded-2xl border border-stone-200 bg-white p-5">
            <h3 className="mb-3 text-sm font-extrabold text-[#202124]">Thống kê Click theo vị trí CTA</h3>
            <ul className="space-y-2 text-xs">
              {analytics.by_cta_position.length === 0 ? (
                <li className="text-stone-400">Chưa phát sinh lượt click nào.</li>
              ) : (
                analytics.by_cta_position.map((row, idx) => (
                  <li key={idx} className="flex justify-between rounded-lg bg-[#FAFAF8] px-3 py-2">
                    <span className="font-semibold">{row.position}</span>
                    <strong className="text-[#EA580C]">{row.clicks} click</strong>
                  </li>
                ))
              )}
            </ul>
          </section>

          <section className="rounded-2xl border border-stone-200 bg-white p-5">
            <h3 className="mb-3 text-sm font-extrabold text-[#202124]">Luồng Click gần nhất (Ẩn danh IP)</h3>
            <div className="max-h-56 space-y-1.5 overflow-y-auto text-xs">
              {analytics.recent_clicks.length === 0 ? (
                <p className="text-stone-400">Chưa có dữ liệu click.</p>
              ) : (
                analytics.recent_clicks.map((c) => (
                  <div key={String(c.id)} className="flex justify-between rounded-lg border border-stone-100 p-2">
                    <span>
                      <strong>{String(c.slug)}</strong> • {String(c.cta_position)} ({String(c.device)})
                    </span>
                    <span className="text-stone-400">{formatDateTimeVN(String(c.clicked_at))}</span>
                  </div>
                ))
              )}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}

// ============================================================================
// TAB 6: CONTENT MANAGEMENT & GROUNDED AI CONTENT ASSISTANT
// ============================================================================
export function ContentAndAIPanel({
  products,
  notify,
}: {
  products: ProductDetailDTO[];
  notify: (msg: string) => void;
}) {
  const [articles, setArticles] = useState<ArticleDTO[]>([]);
  const [categories, setCategories] = useState<Array<{ id: number; name: string; slug: string }>>([]);
  const [editing, setEditing] = useState<Partial<ArticleDTO> | null>(null);

  // AI Assistant state
  const [aiTask, setAiTask] = useState("review_outline");
  const [aiProductId, setAiProductId] = useState<string>("");
  const [aiTopic, setAiTopic] = useState("");
  const [aiOutput, setAiOutput] = useState<Record<string, unknown> | null>(null);

  const loadArticles = async () => {
    const res = await adminFetch<{ categories: typeof categories; items: ArticleDTO[] }>("/api/v1/admin/articles");
    setCategories(res.categories || []);
    setArticles(res.items || []);
  };

  useEffect(() => {
    loadArticles();
  }, []);

  const saveArticle = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editing?.title) return;
    try {
      const method = editing.id ? "PUT" : "POST";
      const url = editing.id ? `/api/v1/admin/articles/${editing.id}` : "/api/v1/admin/articles";
      await adminFetch(url, {
        method,
        body: JSON.stringify({
          title: editing.title,
          excerpt: editing.excerpt || "",
          content_markdown: editing.content_markdown || "",
          article_type: editing.article_type || "guide",
          status: editing.status || "draft",
          category_id: editing.category?.id || categories[0]?.id || null,
          is_featured: Boolean(editing.is_featured),
        }),
      });
      setEditing(null);
      notify("Đã lưu bài viết!");
      await loadArticles();
    } catch (err) {
      notify((err as Error).message);
    }
  };

  const runAiAssist = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await adminFetch<Record<string, unknown>>("/api/v1/admin/ai/assist", {
        method: "POST",
        body: JSON.stringify({
          task: aiTask,
          product_id: aiProductId ? Number(aiProductId) : null,
          topic: aiTopic,
          save_as_draft: aiTask === "review_outline",
        }),
      });
      setAiOutput(res);
      if (res.saved_draft_article) {
        await loadArticles();
        notify("AI Assistant đã lưu bản nháp (status = draft). Vui lòng kiểm duyệt trước khi xuất bản!");
      } else {
        notify("AI Assistant đã tạo gợi ý dựa trên dữ liệu xác thực.");
      }
    } catch (err) {
      notify((err as Error).message);
    }
  };

  return (
    <div className="space-y-6">
      {/* Grounded AI Content Assistant */}
      <section className="rounded-2xl border border-orange-200 bg-gradient-to-br from-[#FFF7ED] to-white p-6">
        <div className="mb-3 flex items-center gap-2 text-xs font-extrabold uppercase tracking-wider text-[#EA580C]">
          <Sparkles className="h-4 w-4" />
          Hybrid AI Content Assistant (0 USD/tháng • Chống bịa thông số • Bắt buộc lưu Nháp)
        </div>
        <form onSubmit={runAiAssist} className="grid gap-3 md:grid-cols-4">
          <select
            value={aiTask}
            onChange={(e) => setAiTask(e.target.value)}
            aria-label="Chọn tác vụ AI"
            className="rounded-xl border border-stone-300 bg-white px-3 py-2 text-xs font-bold"
          >
            <option value="review_outline">Tạo Outline Review &amp; Lưu bản nháp</option>
            <option value="seo_title">Gợi ý Tiêu đề chuẩn SEO</option>
            <option value="product_description">Viết mô tả tóm tắt từ thông số thật</option>
            <option value="keywords">Gợi ý bộ từ khóa SEO</option>
            <option value="related_topics">Gợi ý chủ đề bài viết liên quan</option>
            <option value="grounded_faq">Tạo FAQ có căn cứ từ DB</option>
          </select>

          <select
            value={aiProductId}
            onChange={(e) => setAiProductId(e.target.value)}
            aria-label="Chọn sản phẩm căn cứ"
            className="rounded-xl border border-stone-300 bg-white px-3 py-2 text-xs"
          >
            <option value="">-- Chọn sản phẩm làm căn cứ dữ liệu --</option>
            {products.map((p) => (
              <option key={p.id} value={p.id}>
                {p.code} — {p.name}
              </option>
            ))}
          </select>

          <input
            value={aiTopic}
            onChange={(e) => setAiTopic(e.target.value)}
            placeholder="Hoặc nhập chủ đề (VD: Nồi chiên 6L)"
            className="rounded-xl border border-stone-300 bg-white px-3 py-2 text-xs"
          />

          <button
            type="submit"
            className="rounded-xl bg-[#F97316] px-4 py-2 text-xs font-extrabold text-white hover:bg-[#EA580C]"
          >
            Tạo nội dung nháp
          </button>
        </form>

        {aiOutput && (
          <div className="mt-4 rounded-xl border border-stone-200 bg-white p-4 text-xs">
            <p className="mb-2 font-bold text-amber-800">{String(aiOutput.disclaimer || "")}</p>
            <pre className="max-h-60 overflow-auto whitespace-pre-wrap rounded-lg bg-[#FAFAF8] p-3 font-sans text-stone-700">
              {String(
                aiOutput.draft_markdown ||
                  JSON.stringify(
                    aiOutput.suggestions || aiOutput.keywords || aiOutput.related_articles || aiOutput.faq_items,
                    null,
                    2
                  )
              )}
            </pre>
          </div>
        )}
      </section>

      {/* Article Editor + List */}
      <section className="rounded-2xl border border-stone-200 bg-white p-6">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-base font-extrabold text-[#202124]">Quản lý Bài viết, Review &amp; Công thức</h2>
          <button
            type="button"
            onClick={() =>
              setEditing({ title: "", excerpt: "", content_markdown: "", article_type: "guide", status: "draft" })
            }
            className="rounded-xl bg-[#202124] px-4 py-2 text-xs font-bold text-white"
          >
            + Viết bài mới
          </button>
        </div>

        {editing && (
          <form onSubmit={saveArticle} className="mb-6 space-y-3 rounded-2xl border border-stone-200 bg-[#FAFAF8] p-5">
            <div className="grid gap-3 md:grid-cols-3">
              <input
                required
                value={editing.title || ""}
                onChange={(e) => setEditing({ ...editing, title: e.target.value })}
                placeholder="Tiêu đề bài viết"
                className="rounded-xl border border-stone-300 bg-white px-3 py-2 text-sm font-bold md:col-span-2"
              />
              <div className="flex gap-2">
                <select
                  value={editing.article_type || "guide"}
                  onChange={(e) => setEditing({ ...editing, article_type: e.target.value })}
                  className="flex-1 rounded-xl border border-stone-300 bg-white px-2.5 py-2 text-xs font-semibold"
                >
                  <option value="guide">Kinh nghiệm</option>
                  <option value="review">Review (/review/...)</option>
                  <option value="recipe">Công thức (/cong-thuc/...)</option>
                  <option value="brand_comparison">So sánh hãng</option>
                  <option value="cleaning">Vệ sinh</option>
                </select>
                <select
                  value={editing.status || "draft"}
                  onChange={(e) => setEditing({ ...editing, status: e.target.value })}
                  className="rounded-xl border border-stone-300 bg-white px-2.5 py-2 text-xs font-bold"
                >
                  <option value="draft">Bản nháp</option>
                  <option value="published">Xuất bản</option>
                </select>
              </div>
            </div>
            <input
              value={editing.excerpt || ""}
              onChange={(e) => setEditing({ ...editing, excerpt: e.target.value })}
              placeholder="Mô tả tóm tắt (Meta Description / Excerpt)"
              className="w-full rounded-xl border border-stone-300 bg-white px-3 py-2 text-xs"
            />
            <textarea
              rows={8}
              value={editing.content_markdown || ""}
              onChange={(e) => setEditing({ ...editing, content_markdown: e.target.value })}
              placeholder="Nội dung Markdown (## Tiêu đề mục, danh sách - ...)"
              className="w-full rounded-xl border border-stone-300 bg-white p-3 text-sm"
            />
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setEditing(null)}
                className="rounded-xl border border-stone-300 bg-white px-4 py-2 text-xs font-bold"
              >
                Hủy
              </button>
              <button type="submit" className="rounded-xl bg-[#F97316] px-5 py-2 text-xs font-extrabold text-white">
                Lưu bài viết
              </button>
            </div>
          </form>
        )}

        <div className="divide-y divide-stone-100 text-xs">
          {articles.map((a) => (
            <div key={a.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
              <div>
                <div className="flex items-center gap-2">
                  <span
                    className={`rounded-full px-2.5 py-0.5 font-bold ${
                      a.status === "published" ? "bg-[#ECFDF3] text-[#2F6B39]" : "bg-amber-100 text-amber-900"
                    }`}
                  >
                    {a.status === "published" ? "Đã xuất bản" : "Bản nháp"}
                  </span>
                  {a.is_ai_generated && (
                    <span className="rounded bg-purple-100 px-2 py-0.5 font-bold text-purple-800">AI Draft</span>
                  )}
                  <strong className="text-sm text-[#202124]">{a.title}</strong>
                </div>
                <p className="mt-0.5 text-stone-500">URL: {a.url_path}</p>
              </div>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setEditing(a)}
                  className="rounded-lg border border-stone-300 px-3 py-1.5 font-bold hover:border-[#F97316]"
                >
                  Sửa / Duyệt
                </button>
                <button
                  type="button"
                  onClick={async () => {
                    if (!window.confirm(`Xác nhận xóa bài viết "${a.title}"?`)) return;
                    await adminFetch(`/api/v1/admin/articles/${a.id}?confirm=true`, { method: "DELETE" });
                    notify("Đã xóa bài viết.");
                    loadArticles();
                  }}
                  className="rounded-lg border border-red-200 px-3 py-1.5 font-bold text-red-600"
                >
                  Xóa
                </button>
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
