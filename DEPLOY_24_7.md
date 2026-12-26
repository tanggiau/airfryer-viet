# Hướng dẫn đưa AirFryer Việt chạy 24/7 miễn phí (\$0/tháng)

Kiến trúc chuẩn sản xuất không cần bật máy tính:
- **Frontend (Next.js 15)**: Deploy trên **Vercel** (miễn phí, CDN toàn cầu, HTTPS tự động).
- **Backend (FastAPI) + Database (PostgreSQL)**: Deploy trên **Render** khu vực **Singapore** bằng file cấu hình tự động `render.yaml` (miễn phí).

---

## Bước 1: Đưa mã nguồn lên GitHub (2 phút)

1. Đăng nhập [https://github.com](https://github.com) → bấm **New repository** → đặt tên `airfryer-viet` (chọn **Private** hoặc **Public**) → bấm **Create repository**.
2. Mở PowerShell tại thư mục dự án (`airfryer-viet`) và chạy 2 lệnh sau (thay `TEN_GITHUB_CUA_BAN` bằng username GitHub của bạn):

```powershell
git remote add origin https://github.com/TEN_GITHUB_CUA_BAN/airfryer-viet.git
git push -u origin main
```

---

## Bước 2: Triển khai Backend + Database tự động trên Render (2 phút)

1. Vào [https://dashboard.render.com](https://dashboard.render.com) (đăng nhập bằng GitHub hoặc Google).
2. Bấm **New +** → chọn **Blueprint**.
3. Chọn repository `airfryer-viet` → Render tự đọc file `render.yaml` và tạo sẵn:
   - `airfryer-viet-db` (PostgreSQL Singapore miễn phí)
   - `airfryer-viet-api` (FastAPI Python Singapore miễn phí)
4. Bấm **Apply** và chờ khoảng 2–3 phút cho tới khi trạng thái báo **Live**.
5. Copy đường link Backend vừa tạo (dạng `https://airfryer-viet-api.onrender.com`).

---

## Bước 3: Triển khai Frontend trên Vercel (1 phút)

1. Vào [https://vercel.com/new](https://vercel.com/new) (đăng nhập bằng GitHub hoặc Google).
2. Chọn **Import** repository `airfryer-viet`.
3. Ở mục **Root Directory**: bấm **Edit** → chọn thư mục **`frontend`**.
4. Mở mục **Environment Variables**, thêm 2 biến:
   - `BACKEND_INTERNAL_URL` = `https://airfryer-viet-api.onrender.com` *(link Render ở Bước 2, không có dấu `/` ở cuối)*
   - `NEXT_PUBLIC_SITE_URL` = `https://airfryer-viet.vercel.app` *(cập nhật lại đúng domain của bạn sau khi deploy xong)*
5. Bấm **Deploy** → chờ ~1 phút là có website chạy **24/7 không cần bật máy tính**!

---

## Mẹo giữ Backend Render luôn phản hồi tức thì (không ngủ sau 15 phút)
Gói miễn phí của Render sẽ tạm ngủ sau 15 phút không có truy cập. Bạn có thể tạo tài khoản miễn phí tại [https://uptimerobot.com](https://uptimerobot.com) và tạo 1 HTTP Monitor ping vào `https://airfryer-viet-api.onrender.com/api/health` mỗi **10 phút** — trang web sẽ luôn phản hồi nhanh 24/7!

## Gắn tên miền riêng qua Cloudflare (khi bạn mua domain `.vn`/`.com`)
1. Vào Vercel → Project Settings → **Domains** → nhập tên miền của bạn (VD: `airfryerviet.vn`).
2. Vào Cloudflare DNS → thêm bản ghi `A` / `CNAME` theo hướng dẫn của Vercel → bật SSL tự động.
