# AIRFRYER VIỆT — Shopee Affiliate Platform (Product Sync & SEO Commerce)

Nền tảng thương mại nội dung (Content Commerce) & tiếp thị liên kết Shopee Affiliate chuyên biệt cho ngành hàng **Nồi chiên không dầu** tại thị trường Việt Nam.

## 1. Công nghệ sử dụng

- **Frontend:** Next.js 15 (App Router), TypeScript, Tailwind CSS, Lucide Icons, Font `Be Vietnam Pro`.
- **Backend:** Python FastAPI, SQLAlchemy 2.0 (18 bảng chuẩn hóa), Alembic Migrations, Pydantic v2, Pillow (tạo WebP Thumbnail).
- **Bảo mật:** JWT + HttpOnly Cookie, Phân quyền RBAC (`admin`, `editor`, `analyst`), Mã hóa khóa Shopee API bằng **Fernet (AES-128-CBC + HMAC)**, Rate Limiting, Sanitization chống XSS/SQLi, Audit Logs.
- **Đồng bộ nền & Hạ tầng:** PostgreSQL 16 + Redis 7 + Celery Worker/Beat + Nginx Reverse Proxy (hỗ trợ chạy Local không cần Docker với SQLite WAL & Embedded Async Scheduler).

---

## 2. Hướng dẫn chạy Local (Windows / macOS / Linux — không cần Docker)

### Bước 1: Cấu hình biến môi trường
```powershell
Copy-Item .env.example .env
```
*(Thay đổi `SECRET_KEY`, `INITIAL_ADMIN_EMAIL` và `INITIAL_ADMIN_PASSWORD` trong file `.env` theo nhu cầu của bạn).*

### Bước 2: Khởi chạy Backend FastAPI (:8000)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
- API Healthcheck: `http://localhost:8000/api/health`
- OpenAPI Docs: `http://localhost:8000/docs`

### Bước 3: Khởi chạy Frontend Next.js (:3000)
Mở terminal thứ hai:
```powershell
cd frontend
npm install
npm run dev
```
- Trang chủ Storefront: `http://localhost:3000`
- Trang quản trị Admin: `http://localhost:3000/admin`
  - Tài khoản khởi tạo mặc định trong `.env.example` / cấu hình dev:
    - Email: `admin@airfryerviet.vn`
    - Mật khẩu (local dev mặc định nếu chưa tạo `.env`): `Admin@AirFryer2026!` *(hãy đổi ngay khi lên môi trường thật)*.

### Bước 4: Chạy bộ kiểm thử tự động (Pytest)
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```

---

## 3. Hướng dẫn triển khai Production với Docker Compose & Nginx

1. Sao chép và cấu hình `.env` bảo mật:
   ```bash
   cp .env.example .env
   ```
   - Đặt `SECRET_KEY` ngẫu nhiên tối thiểu 32 byte.
   - Đặt `POSTGRES_PASSWORD` và `INITIAL_ADMIN_PASSWORD` mạnh.
   - Đặt `NEXT_PUBLIC_SITE_URL=https://ten-mien-cua-ban.vn`.
   - Khi đã nhập sản phẩm thật của bạn, có thể đặt `SEED_DEMO_DATA=false` hoặc ẩn/xóa các sản phẩm gắn nhãn `DEMO` trong `/admin`.

2. Build và khởi chạy toàn bộ cụm 7 container (`postgres`, `redis`, `backend`, `celery_worker`, `celery_beat`, `frontend`, `nginx`):
   ```bash
   docker compose up -d --build
   ```

3. Sao lưu cơ sở dữ liệu định kỳ:
   ```bash
   bash scripts/backup_db.sh
   ```

---

## 4. Kết nối Shopee Affiliate Open API hoặc Chế độ Thủ công / CSV

1. Đăng nhập `/admin` → chọn mục **Shopee API & Import**.
2. **Nếu tài khoản đã được Shopee cấp quyền Open API:** Nhập `App ID` và `API Secret` → bấm **Lưu cấu hình bảo mật** → bấm **Kiểm tra kết nối & Quyền API**. Hệ thống sẽ ký request GraphQL bằng chuẩn `SHA256 Credential=..., Timestamp=..., Signature=...` tới `https://open-api.affiliate.shopee.vn/graphql`.
3. **Nếu chưa có quyền Open API:** Bạn sử dụng ngay mục **IMPORT SHOPEE PRODUCT** bằng cách dán danh sách URL Shopee (1 hoặc nhiều URL) hoặc tải file **CSV mẫu** điền thông tin và bấm **Import từ file CSV**. Hệ thống tự động bóc tách `Shop ID` & `Item ID` để chống trùng sản phẩm và định tuyến toàn bộ nút mua qua `/go/{product-slug}`.
