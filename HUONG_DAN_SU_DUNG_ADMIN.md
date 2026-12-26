# HƯỚNG DẪN SỬ DỤNG TỪ A – Z: MULTI-SOURCE PRODUCT SYNC ENGINE (`/admin`)

Website **AirFryer Việt** vận hành trên kiến trúc **Đồng bộ Sản phẩm Đa nguồn (Multi-Source Product Sync Engine)** — hoàn toàn độc lập, không phụ thuộc duy nhất vào Shopee Open API.

## 1. Khởi động & Đăng nhập
- Nhấp đúp `start-airfryer-viet.bat` để bật Backend (`:8000`) + Frontend (`:3000`) + Trình duyệt.
- Truy cập `http://localhost:3000/admin` (`admin@airfryerviet.vn` / `Admin@AirFryer2026!` trên máy local).

## 2. Cấu trúc Menu `PRODUCT MANAGEMENT` (9 Mục Chuyên Biệt)
1. **All Products:** Quản lý toàn bộ sản phẩm, lọc theo 4 nguồn (`shopee_api`, `manual`, `csv`, `external_api`), bấm **Xác minh ngay** 1-click, dán nhanh URL ảnh (`Ctrl+V` tự lưu) và chạy **Bulk Actions**.
2. **Add Product (`ManualProductAdapter`):** Nhập trực tiếp Affiliate Link + dữ liệu thủ công (tên, giá, hãng, dung tích, công suất, upload ảnh WebP, mô tả, ưu/nhược điểm). Các trường thủ công được khóa bảo vệ (`field_provenance`) không bị CSV hay API kém tin cậy ghi đè.
3. **Shopee Import (`ShopeeAffiliateAdapter`):** Kết nối Shopee Affiliate Open API chính thức (khi tài khoản được cấp `App ID` & `Secret`), tự tạo shortlink và nhập theo URL Shopee.
4. **CSV Import (`CSVImportAdapter` — Excel `.xlsx` & `.csv`):**
   - Tải file mẫu chuẩn (`.xlsx` hoặc `.csv`), hoặc dùng trực tiếp file `.csv` xuất từ Shopee Affiliate Portal.
   - **Mapping các cột** linh hoạt trên giao diện.
   - **Preview & Validate** từng dòng trước khi import (báo rõ dòng nào *Tạo mới*, *Cập nhật*, *Trùng bỏ qua*, *Lỗi định dạng*).
   - Tùy chọn **Upsert** (cập nhật giá sản phẩm cũ mà vẫn giữ nguyên bài review biên tập).
5. **External API (`ExternalDataAdapter`):** Cấu hình nhà cung cấp dữ liệu bên thứ ba hợp pháp (API Key mã hóa Fernet, chỉnh Timeout & Retry, xác nhận bản quyền dữ liệu, chặn tự động mọi hành vi crawl trái phép).
6. **Product Sync (Smart Sync Engine):** Đồng bộ thông minh theo lịch (`6h / 12h / 24h`), phát hiện thay đổi giá, link lỗi, ảnh lỗi và cảnh báo cần cập nhật.
7. **Sync Logs:** Tra cứu lịch sử từng tiến trình đồng bộ, dữ liệu cũ → mới và bấm **Retry lỗi**.
8. **Affiliate Links (Affiliate Link Manager):** Quản lý Original URL & Affiliate URL, bấm **Kiểm tra URL toàn bộ**, đổi link tập trung 1 nơi cập nhật toàn web `/go/{slug}`, lưu lịch sử đổi link và xem thống kê Click.
9. **Price History:** Theo dõi toàn bộ lịch sử biến động giá sản phẩm theo thời gian và nguồn dữ liệu (`shopee_api`, `manual`, `csv`, `external_api`).
