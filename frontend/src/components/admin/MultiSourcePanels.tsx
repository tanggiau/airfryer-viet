"use client";

import { useEffect, useState } from "react";
import {
  CheckCircle2,
  Database,
  Download,
  FileSpreadsheet,
  Globe,
  PlusCircle,
  RefreshCw,
  ShieldCheck,
  TrendingDown,
  Upload,
} from "lucide-react";
import { BrandDTO, CategoryDTO, adminFetch } from "@/lib/api";
import { formatDateTimeVN, formatVND } from "@/lib/format";

// ============================================================================
// 1. ADD PRODUCT PANEL (Method B: AFFILIATE LINK + MANUAL DATA ADAPTER)
// ============================================================================
export function AddProductManualPanel({
  brands,
  categories,
  onSaved,
  notify,
}: {
  brands: BrandDTO[];
  categories: CategoryDTO[];
  onSaved: () => void;
  notify: (msg: string) => void;
}) {
  const [form, setForm] = useState({
    affiliate_url: "",
    source_url: "",
    product_name: "",
    price: "",
    original_price: "",
    brand: "",
    category: categories[0]?.slug || "",
    capacity_liter: "",
    power_watt: "",
    product_type: "single_basket",
    technology: "",
    warranty_months: "12",
    image_url: "",
    description: "",
    editorial_review: "",
    pros_text: "",
    cons_text: "",
  });
  const [uploading, setUploading] = useState(false);
  const [saving, setSaving] = useState(false);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    const fd = new FormData();
    fd.append("file", file);
    try {
      const res = await adminFetch<{ source_url: string }>("/api/v1/admin/media/upload", {
        method: "POST",
        body: fd,
      });
      setForm((s) => ({ ...s, image_url: res.source_url }));
      notify("Đã tải ảnh lên và tự động tối ưu sang WebP!");
    } catch (err) {
      notify((err as Error).message);
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const res = await adminFetch<{ outcome: string; product: { code: string; name: string } }>(
        "/api/v1/admin/products/manual-adapter",
        {
          method: "POST",
          body: JSON.stringify({
            affiliate_url: form.affiliate_url,
            source_url: form.source_url || form.affiliate_url,
            product_name: form.product_name,
            price: form.price ? Number(form.price) : null,
            original_price: form.original_price ? Number(form.original_price) : null,
            brand: form.brand,
            category: form.category,
            capacity_liter: form.capacity_liter ? Number(form.capacity_liter) : null,
            power_watt: form.power_watt ? Number(form.power_watt) : null,
            product_type: form.product_type,
            technology: form.technology,
            warranty_months: form.warranty_months ? Number(form.warranty_months) : null,
            image_url: form.image_url,
            description: form.description,
            editorial_review: form.editorial_review,
            pros: form.pros_text.split("\n").map((s) => s.trim()).filter(Boolean),
            cons: form.cons_text.split("\n").map((s) => s.trim()).filter(Boolean),
          }),
        }
      );
      notify(`Đã lưu qua ManualProductAdapter (${res.outcome}): ${res.product.code} — ${res.product.name}`);
      onSaved();
    } catch (err) {
      notify((err as Error).message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <section className="rounded-2xl border border-stone-200 bg-white p-6">
      <div className="mb-5 border-b border-stone-100 pb-4">
        <h2 className="inline-flex items-center gap-2 text-lg font-extrabold text-[#202124]">
          <PlusCircle className="h-5 w-5 text-[#F97316]" />
          Thêm Sản Phẩm Thủ Công (Affiliate Link + Manual Data Adapter)
        </h2>
        <p className="mt-1 text-xs text-stone-500">
          Dữ liệu nhập tại đây đi qua <code>ProductDataNormalizer</code> với nguồn <code>manual</code> (được đánh dấu đã xác minh và khóa bảo vệ không bị ghi đè bởi CSV/API kém tin cậy).
        </p>
      </div>

      <form onSubmit={handleSubmit} className="grid gap-4 text-xs md:grid-cols-2">
        <label className="font-bold">
          Affiliate Link (Shopee Shortlink / Offer URL) *
          <input
            required
            type="url"
            value={form.affiliate_url}
            onChange={(e) => setForm({ ...form, affiliate_url: e.target.value })}
            placeholder="https://s.shopee.vn/..."
            className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2.5 text-sm"
          />
        </label>

        <label className="font-bold">
          Link sản phẩm gốc (Original Product URL)
          <input
            type="url"
            value={form.source_url}
            onChange={(e) => setForm({ ...form, source_url: e.target.value })}
            placeholder="https://shopee.vn/product/... (để trống sẽ lấy theo Affiliate Link)"
            className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2.5 text-sm"
          />
        </label>

        <label className="font-bold md:col-span-2">
          Tên sản phẩm *
          <input
            required
            value={form.product_name}
            onChange={(e) => setForm({ ...form, product_name: e.target.value })}
            placeholder="VD: Nồi chiên không dầu Philips Essential XL HD9280/90 6.2L"
            className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2.5 text-sm"
          />
        </label>

        <label className="font-bold">
          Giá bán hiện tại (VNĐ) *
          <input
            required
            type="number"
            min={0}
            value={form.price}
            onChange={(e) => setForm({ ...form, price: e.target.value })}
            placeholder="2790000"
            className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2"
          />
        </label>

        <label className="font-bold">
          Giá gốc niêm yết (VNĐ - nếu có)
          <input
            type="number"
            min={0}
            value={form.original_price}
            onChange={(e) => setForm({ ...form, original_price: e.target.value })}
            placeholder="3690000"
            className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2"
          />
        </label>

        <label className="font-bold">
          Thương hiệu (Chọn hoặc nhập mới)
          <input
            list="manual-brand-list"
            value={form.brand}
            onChange={(e) => setForm({ ...form, brand: e.target.value })}
            placeholder="Philips, Bear, Cosori, Ninja..."
            className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2"
          />
          <datalist id="manual-brand-list">
            {brands.map((b) => (
              <option key={b.id} value={b.name} />
            ))}
          </datalist>
        </label>

        <label className="font-bold">
          Danh mục phân khúc
          <select
            value={form.category}
            onChange={(e) => setForm({ ...form, category: e.target.value })}
            className="mt-1 w-full rounded-xl border border-stone-300 bg-white px-3 py-2"
          >
            {categories.map((c) => (
              <option key={c.id} value={c.slug}>{c.name}</option>
            ))}
          </select>
        </label>

        <label className="font-bold">
          Dung tích (Lít)
          <input
            type="number"
            step="0.1"
            value={form.capacity_liter}
            onChange={(e) => setForm({ ...form, capacity_liter: e.target.value })}
            placeholder="6.2"
            className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2"
          />
        </label>

        <label className="font-bold">
          Công suất (W)
          <input
            type="number"
            value={form.power_watt}
            onChange={(e) => setForm({ ...form, power_watt: e.target.value })}
            placeholder="2000"
            className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2"
          />
        </label>

        <label className="font-bold">
          Loại thiết kế
          <select
            value={form.product_type}
            onChange={(e) => setForm({ ...form, product_type: e.target.value })}
            className="mt-1 w-full rounded-xl border border-stone-300 bg-white px-3 py-2"
          >
            <option value="single_basket">Nồi chiên giỏ kéo đơn</option>
            <option value="dual_basket">Nồi chiên hai ngăn độc lập</option>
            <option value="oven_glass">Lò chiên cửa kính</option>
            <option value="steam_fryer">Nồi chiên kết hợp hơi nước</option>
            <option value="accessory">Phụ kiện nồi chiên</option>
          </select>
        </label>

        <label className="font-bold">
          Công nghệ gia nhiệt
          <input
            value={form.technology}
            onChange={(e) => setForm({ ...form, technology: e.target.value })}
            placeholder="VD: Rapid Air xoáy nhiệt đáy sao"
            className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2"
          />
        </label>

        <div className="md:col-span-2 rounded-xl border border-dashed border-stone-300 bg-[#FAFAF8] p-4">
          <p className="mb-2 font-bold">Hình ảnh sản phẩm (Upload ảnh tối ưu WebP hoặc dán URL ảnh)</p>
          <div className="flex flex-wrap items-center gap-3">
            {form.image_url && (
              <img
                src={form.image_url}
                alt="Preview"
                width={56}
                height={56}
                className="h-14 w-14 rounded-xl border bg-white object-contain p-1"
              />
            )}
            <input
              value={form.image_url}
              onChange={(e) => setForm({ ...form, image_url: e.target.value })}
              placeholder="https://... hoặc /media/..."
              className="flex-1 rounded-xl border border-stone-300 bg-white px-3 py-2"
            />
            <label className="cursor-pointer rounded-xl bg-[#202124] px-4 py-2 font-bold text-white">
              {uploading ? "Đang tải..." : "Upload ảnh từ máy"}
              <input type="file" accept="image/jpeg,image/png,image/webp" onChange={handleFileUpload} className="hidden" />
            </label>
          </div>
        </div>

        <label className="font-bold md:col-span-2">
          Mô tả sản phẩm
          <textarea
            rows={2}
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            placeholder="Tóm tắt đặc điểm chính của sản phẩm..."
            className="mt-1 w-full rounded-xl border border-stone-300 p-3"
          />
        </label>

        <label className="font-bold">
          Ưu điểm (mỗi dòng 1 ý)
          <textarea
            rows={3}
            value={form.pros_text}
            onChange={(e) => setForm({ ...form, pros_text: e.target.value })}
            className="mt-1 w-full rounded-xl border border-stone-300 p-3"
          />
        </label>

        <label className="font-bold">
          Nhược điểm / Lưu ý (mỗi dòng 1 ý)
          <textarea
            rows={3}
            value={form.cons_text}
            onChange={(e) => setForm({ ...form, cons_text: e.target.value })}
            className="mt-1 w-full rounded-xl border border-stone-300 p-3"
          />
        </label>

        <div className="md:col-span-2 flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="rounded-xl bg-[#F97316] px-6 py-3 text-sm font-extrabold text-white shadow hover:bg-[#EA580C]"
          >
            {saving ? "Đang chuẩn hóa & lưu..." : "Lưu sản phẩm (Manual Adapter)"}
          </button>
        </div>
      </form>
    </section>
  );
}

// ============================================================================
// 2. EXCEL / CSV IMPORT PANEL WITH COLUMN MAPPING, PREVIEW & UPSERT (Method C)
// ============================================================================
export function ExcelCsvImportPanel({
  onImported,
  notify,
}: {
  onImported: () => void;
  notify: (msg: string) => void;
}) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [updateExisting, setUpdateExisting] = useState(true);
  const [mapping, setMapping] = useState<Record<string, string>>({});
  const [preview, setPreview] = useState<{
    filename: string;
    headers: string[];
    suggested_mapping: Record<string, string>;
    standard_fields: Array<{ key: string; label: string }>;
    summary: { total: number; will_create: number; will_update: number; duplicate_skip: number; error: number };
    preview_rows: Array<{
      row_number: number;
      status: string;
      existing_code: string | null;
      product_name: string;
      price: number | null;
      affiliate_url: string;
      errors: string[];
    }>;
  } | null>(null);
  const [commitResult, setCommitResult] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(false);

  const runPreview = async (file: File, customMap?: Record<string, string>, upsertFlag = updateExisting) => {
    setLoading(true);
    const fd = new FormData();
    fd.append("file", file);
    const qs = new URLSearchParams();
    qs.set("update_existing", String(upsertFlag));
    if (customMap && Object.keys(customMap).length > 0) {
      qs.set("mapping_json", JSON.stringify(customMap));
    }
    try {
      const res = await adminFetch<NonNullable<typeof preview>>(`/api/v1/admin/import/preview?${qs.toString()}`, {
        method: "POST",
        body: fd,
      });
      setPreview(res);
      if (!customMap) {
        setMapping(res.suggested_mapping || {});
      }
    } catch (err) {
      notify(`Lỗi đọc file: ${(err as Error).message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleDownloadTemplate = async (fmt: "xlsx" | "csv") => {
    const token = localStorage.getItem("afv_token") || "";
    const resp = await fetch(`/api/v1/admin/import/template?fmt=${fmt}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!resp.ok) {
      notify("Không tải được file mẫu.");
      return;
    }
    const blob = await resp.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `airfryer_viet_import_template.${fmt}`;
    a.click();
  };

  const handleExecuteImport = async () => {
    if (!selectedFile) return;
    setLoading(true);
    const fd = new FormData();
    fd.append("file", selectedFile);
    const qs = new URLSearchParams({
      update_existing: String(updateExisting),
      mapping_json: JSON.stringify(mapping),
    });
    try {
      const res = await adminFetch<Record<string, unknown>>(`/api/v1/admin/import/execute?${qs.toString()}`, {
        method: "POST",
        body: fd,
      });
      setCommitResult(res);
      onImported();
      notify(
        `Import hoàn tất: Tạo mới ${res.created_count}, Cập nhật ${res.updated_count}, Bỏ qua ${res.skipped_count}, Lỗi ${res.error_count}.`
      );
    } catch (err) {
      notify((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-stone-200 bg-white p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="inline-flex items-center gap-2 text-lg font-extrabold text-[#202124]">
              <FileSpreadsheet className="h-5 w-5 text-[#65A66F]" />
              Excel (.xlsx) &amp; CSV Import — Column Mapping, Preview &amp; Upsert
            </h2>
            <p className="mt-0.5 text-xs text-stone-500">
              Hỗ trợ cả file Excel <code>.xlsx</code> chuẩn, file <code>.csv</code> tùy chỉnh và file <code>.csv</code> xuất trực tiếp từ Shopee Affiliate Portal.
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => handleDownloadTemplate("xlsx")}
              className="inline-flex items-center gap-1.5 rounded-xl border border-stone-300 px-3.5 py-2 text-xs font-bold text-[#202124] hover:border-[#F97316]"
            >
              <Download className="h-3.5 w-3.5" />
              Tải mẫu Excel (.xlsx)
            </button>
            <button
              type="button"
              onClick={() => handleDownloadTemplate("csv")}
              className="inline-flex items-center gap-1.5 rounded-xl border border-stone-300 px-3.5 py-2 text-xs font-bold text-stone-700 hover:border-[#F97316]"
            >
              <Download className="h-3.5 w-3.5" />
              Tải mẫu CSV (.csv)
            </button>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-4 rounded-2xl border border-dashed border-stone-300 bg-[#FAFAF8] p-5">
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl bg-[#202124] px-5 py-2.5 text-xs font-extrabold text-white hover:bg-stone-800">
            <Upload className="h-4 w-4" />
            Chọn file CSV hoặc Excel (.xlsx)
            <input
              type="file"
              accept=".csv,.xlsx"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) {
                  setSelectedFile(f);
                  setCommitResult(null);
                  runPreview(f, undefined, updateExisting);
                }
              }}
              className="hidden"
            />
          </label>

          <label className="flex cursor-pointer items-center gap-2 text-xs font-bold text-stone-700">
            <input
              type="checkbox"
              checked={updateExisting}
              onChange={(e) => {
                const val = e.target.checked;
                setUpdateExisting(val);
                if (selectedFile) runPreview(selectedFile, mapping, val);
              }}
              className="accent-[#F97316]"
            />
            Cho phép cập nhật sản phẩm cũ nếu trùng mã (Upsert — vẫn bảo vệ bài review &amp; trường thủ công)
          </label>

          {selectedFile && (
            <span className="text-xs font-semibold text-[#EA580C]">File đang chọn: {selectedFile.name}</span>
          )}
        </div>

        {/* Column Mapping Matrix */}
        {preview && (
          <div className="mt-6 space-y-5">
            <div className="rounded-2xl border border-stone-200 p-4">
              <div className="mb-3 flex items-center justify-between">
                <h3 className="text-sm font-extrabold text-[#202124]">Bước 1: Mapping các cột dữ liệu</h3>
                <button
                  type="button"
                  disabled={loading || !selectedFile}
                  onClick={() => selectedFile && runPreview(selectedFile, mapping, updateExisting)}
                  className="rounded-lg bg-stone-100 px-3 py-1.5 text-xs font-bold hover:bg-stone-200"
                >
                  Cập nhật bản Preview theo Mapping
                </button>
              </div>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {preview.standard_fields.map((sf) => (
                  <label key={sf.key} className="text-xs font-semibold text-stone-600">
                    {sf.label}
                    <select
                      value={mapping[sf.key] || ""}
                      onChange={(e) => setMapping({ ...mapping, [sf.key]: e.target.value })}
                      className="mt-1 w-full rounded-lg border border-stone-300 bg-white px-2.5 py-1.5 text-xs font-bold text-[#202124]"
                    >
                      <option value="">-- Bỏ qua --</option>
                      {preview.headers.map((h) => (
                        <option key={h} value={h}>{h}</option>
                      ))}
                    </select>
                  </label>
                ))}
              </div>
            </div>

            {/* Preview & Validation Summary */}
            <div className="rounded-2xl border border-stone-200 p-4">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap gap-2 text-xs font-bold">
                  <span className="rounded-full bg-stone-100 px-3 py-1">Tổng: {preview.summary.total} dòng</span>
                  <span className="rounded-full bg-[#ECFDF3] px-3 py-1 text-[#2F6B39]">
                    Sẽ tạo mới: {preview.summary.will_create}
                  </span>
                  <span className="rounded-full bg-blue-50 px-3 py-1 text-blue-700">
                    Sẽ cập nhật: {preview.summary.will_update}
                  </span>
                  <span className="rounded-full bg-amber-50 px-3 py-1 text-amber-800">
                    Trùng bỏ qua: {preview.summary.duplicate_skip}
                  </span>
                  <span className="rounded-full bg-red-50 px-3 py-1 text-red-700">
                    Lỗi dữ liệu: {preview.summary.error}
                  </span>
                </div>

                <button
                  type="button"
                  disabled={loading || preview.summary.will_create + preview.summary.will_update === 0}
                  onClick={handleExecuteImport}
                  className="rounded-xl bg-[#F97316] px-5 py-2.5 text-xs font-extrabold text-white shadow hover:bg-[#EA580C] disabled:opacity-40"
                >
                  {loading ? "Đang xử lý..." : "Xác nhận Import hàng loạt"}
                </button>
              </div>

              <div className="max-h-72 overflow-auto rounded-xl border border-stone-100">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[#FAFAF8] font-bold text-stone-500">
                    <tr>
                      <th className="p-2.5">Dòng</th>
                      <th className="p-2.5">Trạng thái</th>
                      <th className="p-2.5">Tên sản phẩm chuẩn hóa</th>
                      <th className="p-2.5">Giá</th>
                      <th className="p-2.5">Chi tiết / Báo lỗi</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-stone-100">
                    {preview.preview_rows.map((r) => (
                      <tr key={r.row_number}>
                        <td className="p-2.5 font-mono">#{r.row_number}</td>
                        <td className="p-2.5">
                          <span
                            className={`rounded-full px-2 py-0.5 font-bold ${
                              r.status === "will_create"
                                ? "bg-[#ECFDF3] text-[#2F6B39]"
                                : r.status === "will_update"
                                  ? "bg-blue-50 text-blue-700"
                                  : r.status === "error"
                                    ? "bg-red-50 text-red-700"
                                    : "bg-amber-50 text-amber-800"
                            }`}
                          >
                            {r.status === "will_create"
                              ? "Tạo mới"
                              : r.status === "will_update"
                                ? `Cập nhật (${r.existing_code})`
                                : r.status === "error"
                                  ? "Lỗi"
                                  : `Trùng (${r.existing_code})`}
                          </span>
                        </td>
                        <td className="p-2.5 font-semibold">{r.product_name}</td>
                        <td className="p-2.5 font-bold text-[#EA580C]">{formatVND(r.price)}</td>
                        <td className="p-2.5 text-red-600">{r.errors.join("; ") || "Hợp lệ"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {commitResult && (
          <div className="mt-4 flex items-center gap-2 rounded-xl bg-[#ECFDF3] p-4 text-xs font-bold text-[#2F6B39]">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>
              Job #{String(commitResult.job_id)} hoàn tất: Tạo mới {String(commitResult.created_count)} • Cập nhật{" "}
              {String(commitResult.updated_count)} • Bỏ qua {String(commitResult.skipped_count)} • Lỗi{" "}
              {String(commitResult.error_count)}.
            </span>
          </div>
        )}
      </section>
    </div>
  );
}

// ============================================================================
// 3. EXTERNAL DATA API ADAPTER PANEL (Method D)
// ============================================================================
export function ExternalDataApiPanel({
  onSynced,
  notify,
}: {
  onSynced: () => void;
  notify: (msg: string) => void;
}) {
  const [cfg, setCfg] = useState({
    provider_name: "",
    endpoint_url: "",
    auth_type: "bearer",
    auth_header_name: "X-API-Key",
    api_key: "",
    masked_api_key: "",
    items_json_path: "items",
    timeout_seconds: 10,
    max_retries: 2,
    usage_rights_confirmed: false,
    last_status: "not_configured",
    last_sync_at: "",
  });
  const [syncing, setSyncing] = useState(false);

  useEffect(() => {
    adminFetch<typeof cfg>("/api/v1/admin/external-api/config")
      .then((res) => setCfg((prev) => ({ ...prev, ...res, api_key: "" })))
      .catch(() => null);
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const saved = await adminFetch<typeof cfg>("/api/v1/admin/external-api/config", {
        method: "PUT",
        body: JSON.stringify(cfg),
      });
      setCfg((prev) => ({ ...prev, ...saved, api_key: "" }));
      notify("Đã lưu cấu hình External Data API Adapter (API Key mã hóa Fernet).");
    } catch (err) {
      notify((err as Error).message);
    }
  };

  const handleRunSync = async () => {
    setSyncing(true);
    try {
      const res = await adminFetch<{ fetched: number; created: number; updated: number }>(
        "/api/v1/admin/external-api/sync?update_existing=true",
        { method: "POST" }
      );
      onSynced();
      notify(`Đồng bộ External API thành công: Đọc ${res.fetched} SP (Tạo mới ${res.created}, Cập nhật ${res.updated}).`);
    } catch (err) {
      notify(`Lỗi External API: ${(err as Error).message}`);
    } finally {
      setSyncing(false);
    }
  };

  return (
    <section className="rounded-2xl border border-stone-200 bg-white p-6">
      <div className="mb-4 border-b border-stone-100 pb-4">
        <h2 className="inline-flex items-center gap-2 text-lg font-extrabold text-[#202124]">
          <Globe className="h-5 w-5 text-[#F97316]" />
          External Data API Adapter (Nhà cung cấp dữ liệu bên thứ ba hợp pháp)
        </h2>
        <p className="mt-1 text-xs text-stone-500">
          Không phụ thuộc cố định vào một nhà cung cấp. Hỗ trợ quản lý khóa API mã hóa, Timeout, Exponential Retry và chuẩn hóa qua <code>ProductDataNormalizer</code>.
        </p>
      </div>

      <form onSubmit={handleSave} className="grid gap-4 text-xs md:grid-cols-2">
        <label className="font-bold">
          Tên nhà cung cấp dữ liệu (Provider Name)
          <input
            value={cfg.provider_name}
            onChange={(e) => setCfg({ ...cfg, provider_name: e.target.value })}
            placeholder="VD: Accesstrade Product Feed / Partner Catalog API"
            className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2"
          />
        </label>

        <label className="font-bold">
          JSON Endpoint URL
          <input
            type="url"
            value={cfg.endpoint_url}
            onChange={(e) => setCfg({ ...cfg, endpoint_url: e.target.value })}
            placeholder="https://api.partner-catalog.vn/v1/airfryers"
            className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2"
          />
        </label>

        <label className="font-bold">
          Cơ chế xác thực (Auth Type)
          <select
            value={cfg.auth_type}
            onChange={(e) => setCfg({ ...cfg, auth_type: e.target.value })}
            className="mt-1 w-full rounded-xl border border-stone-300 bg-white px-3 py-2"
          >
            <option value="bearer">Authorization: Bearer &lt;API_KEY&gt;</option>
            <option value="header_key">Custom Header (X-API-Key)</option>
            <option value="query_key">Query Parameter (?api_key=...)</option>
            <option value="none">Public JSON Feed (Không dùng Key)</option>
          </select>
        </label>

        <label className="font-bold">
          API Key ({cfg.masked_api_key ? `Đã mã hóa: ${cfg.masked_api_key}` : "Chưa lưu"})
          <input
            type="password"
            value={cfg.api_key}
            onChange={(e) => setCfg({ ...cfg, api_key: e.target.value })}
            placeholder="Nhập API Key mới (để trống nếu giữ nguyên)"
            className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2"
          />
        </label>

        <label className="font-bold">
          Đường dẫn mảng JSON (Items Path)
          <input
            value={cfg.items_json_path}
            onChange={(e) => setCfg({ ...cfg, items_json_path: e.target.value })}
            placeholder="items hoặc data.products"
            className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2"
          />
        </label>

        <div className="grid grid-cols-2 gap-2">
          <label className="font-bold">
            Timeout (giây)
            <input
              type="number"
              min={2}
              max={30}
              value={cfg.timeout_seconds}
              onChange={(e) => setCfg({ ...cfg, timeout_seconds: Number(e.target.value) })}
              className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2"
            />
          </label>
          <label className="font-bold">
            Số lần Retry khi lỗi
            <input
              type="number"
              min={0}
              max={5}
              value={cfg.max_retries}
              onChange={(e) => setCfg({ ...cfg, max_retries: Number(e.target.value) })}
              className="mt-1 w-full rounded-xl border border-stone-300 px-3 py-2"
            />
          </label>
        </div>

        <label className="md:col-span-2 flex items-start gap-2 rounded-xl border border-emerald-200 bg-[#ECFDF3]/60 p-3.5 font-semibold text-[#142421]">
          <input
            type="checkbox"
            checked={cfg.usage_rights_confirmed}
            onChange={(e) => setCfg({ ...cfg, usage_rights_confirmed: e.target.checked })}
            className="mt-0.5 accent-[#65A66F]"
          />
          <span>
            <ShieldCheck className="mr-1 inline h-4 w-4 text-[#2F6B39]" />
            Tôi xác nhận nguồn API trên là hợp pháp, được nhà cung cấp cấp quyền truy cập và không vi phạm điều khoản sử dụng dữ liệu.
          </span>
        </label>

        <div className="md:col-span-2 flex flex-wrap gap-3">
          <button
            type="submit"
            className="rounded-xl bg-[#202124] px-5 py-2.5 font-bold text-white hover:bg-stone-800"
          >
            Lưu cấu hình Adapter
          </button>
          <button
            type="button"
            disabled={syncing}
            onClick={handleRunSync}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#F97316] px-5 py-2.5 font-extrabold text-white hover:bg-[#EA580C]"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${syncing ? "animate-spin" : ""}`} />
            Đồng bộ từ External API ngay
          </button>
        </div>
      </form>
    </section>
  );
}

// ============================================================================
// 4. GLOBAL PRICE HISTORY PANEL (Price History Menu Item)
// ============================================================================
export function PriceHistoryPanel() {
  const [items, setItems] = useState<
    Array<{
      id: number;
      product_code: string;
      product_name: string;
      price: number;
      original_price: number | null;
      source: string;
      recorded_at: string | null;
    }>
  >([]);

  useEffect(() => {
    adminFetch<{ items: typeof items }>("/api/v1/admin/price-history?limit=120")
      .then((res) => setItems(res.items || []))
      .catch(() => null);
  }, []);

  return (
    <section className="overflow-hidden rounded-2xl border border-stone-200 bg-white">
      <div className="border-b border-stone-100 px-6 py-4">
        <h2 className="inline-flex items-center gap-2 text-base font-extrabold text-[#202124]">
          <TrendingDown className="h-4 w-4 text-[#F97316]" />
          Lịch Sử Biến Động Giá Sản Phẩm Đa Nguồn (Price History)
        </h2>
        <p className="text-xs text-stone-500">
          Ghi nhận tự động mỗi khi giá sản phẩm được khởi tạo hoặc thay đổi qua Shopee API, Manual Data, CSV/XLSX hoặc External API.
        </p>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-[#FAFAF8] font-bold uppercase text-stone-500">
            <tr>
              <th className="p-3.5">Mã &amp; Tên sản phẩm</th>
              <th className="p-3.5">Giá ghi nhận</th>
              <th className="p-3.5">Giá gốc</th>
              <th className="p-3.5">Nguồn dữ liệu</th>
              <th className="p-3.5">Thời gian</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-stone-100">
            {items.map((row) => (
              <tr key={row.id} className="hover:bg-[#FAFAF8]">
                <td className="p-3.5 font-bold text-[#202124]">
                  {row.product_code} — {row.product_name}
                </td>
                <td className="p-3.5 font-extrabold text-[#EA580C]">{formatVND(row.price)}</td>
                <td className="p-3.5 text-stone-400 line-through">
                  {row.original_price ? formatVND(row.original_price) : "—"}
                </td>
                <td className="p-3.5">
                  <span className="inline-flex items-center gap-1 rounded-full bg-stone-100 px-2.5 py-0.5 font-bold text-stone-700">
                    <Database className="h-3 w-3 text-[#F97316]" />
                    {row.source}
                  </span>
                </td>
                <td className="p-3.5 text-stone-500">{formatDateTimeVN(row.recorded_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
