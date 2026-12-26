import hashlib
import io
import os
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from PIL import Image

# Use isolated test SQLite DB before importing app
TEST_DB_PATH = Path(__file__).resolve().parent / "test_airfryer_viet.db"
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["INITIAL_ADMIN_EMAIL"] = "qa_admin@airfryerviet.vn"
os.environ["INITIAL_ADMIN_PASSWORD"] = "StrongPass@2026!"
os.environ["SYNC_RUNNER_MODE"] = "disabled"

from app.main import app  # noqa: E402
from app.services.shopee_service import ShopeeAffiliateClient  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c
    if TEST_DB_PATH.exists():
        try:
            TEST_DB_PATH.unlink()
        except OSError:
            pass


@pytest.fixture(scope="module")
def auth_headers(client: TestClient):
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "qa_admin@airfryerviet.vn", "password": "StrongPass@2026!"},
    )
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# 1. Đăng nhập Admin & Phân quyền bảo mật
def test_01_admin_authentication_and_security(client: TestClient):
    # Unauthenticated access blocked
    unauth = client.get("/api/v1/admin/dashboard")
    assert unauth.status_code == 401

    # Wrong password rejected
    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "qa_admin@airfryerviet.vn", "password": "WrongPassword123"},
    )
    assert bad.status_code == 401

    # Valid login sets token & HttpOnly cookie
    ok = client.post(
        "/api/v1/auth/login",
        json={"email": "qa_admin@airfryerviet.vn", "password": "StrongPass@2026!"},
    )
    assert ok.status_code == 200
    assert "afv_admin_token" in ok.cookies
    assert ok.json()["user"]["role_name"] == "admin"


# 2 & 3. Import sản phẩm Shopee (URL + CSV) & Chống sản phẩm trùng
def test_02_03_import_shopee_and_deduplication(client: TestClient, auth_headers: dict):
    # Verify official Shopee SHA256 signature calculation formula
    sc = ShopeeAffiliateClient("123456", "my_secret_key")
    payload_str, headers = sc.build_signed_request("{ productOfferV2 { nodes { itemId } } }")
    auth_val = headers["Authorization"]
    assert auth_val.startswith("SHA256 Credential=123456, Timestamp=")
    ts = auth_val.split("Timestamp=")[1].split(",")[0]
    expected_sig = hashlib.sha256(f"123456{ts}{payload_str}my_secret_key".encode("utf-8")).hexdigest()
    assert f"Signature={expected_sig}" in auth_val

    # First import via Shopee URL
    url_1 = "https://shopee.vn/Noi-Chien-Philips-HD9270-i.555888.999111222"
    res1 = client.post(
        "/api/v1/admin/shopee/import-urls",
        headers=auth_headers,
        json={
            "items": [
                {
                    "url": url_1,
                    "affiliate_url": "https://s.shopee.vn/test_hd9270",
                    "name": "Nồi chiên không dầu Philips HD9270 4.1L",
                    "current_price": 2190000,
                    "capacity_liters": 4.1,
                    "power_watts": 1400,
                }
            ]
        },
    )
    assert res1.status_code == 200, res1.text
    d1 = res1.json()
    assert d1["created_count"] == 1
    assert d1["skipped_duplicate_count"] == 0

    # Duplicate import with same (shop_id=555888, item_id=999111222) MUST be skipped
    res_dup = client.post(
        "/api/v1/admin/shopee/import-urls",
        headers=auth_headers,
        json={"urls": ["https://shopee.vn/product/555888/999111222"]},
    )
    assert res_dup.status_code == 200
    assert res_dup.json()["created_count"] == 0
    assert res_dup.json()["skipped_duplicate_count"] == 1

    # CSV Import test (including official Shopee Affiliate Portal Vietnam CSV format!)
    csv_content = (
        "Mã sản phẩm,Tên sản phẩm,Giá,Doanh thu,Tên cửa hàng,Tỉ lệ hoa hồng,Hoa hồng,Link sản phẩm,Link ưu đãi\n"
        "17596957920,OOKAS Nồi chiên không dầu 16L đa năng,\"1,4tr\",5k+,OOKAS-VN9D,8%,₫109.008,https://shopee.vn/product/1133556019/17596957920,https://s.shopee.vn/1W1hCzCu4J\n"
        "51318698651,Khay đựng nồi chiên không khí bằng silicon 7qt,\"110,8k\",0,polandbe.vn,7%,₫7.753,https://shopee.vn/product/169905306/51318698651,https://s.shopee.vn/4qI9B70DIl\n"
    )
    res_csv = client.post(
        "/api/v1/admin/shopee/import-csv",
        headers=auth_headers,
        files={"file": ("shopee_portal_export.csv", csv_content.encode("utf-8"), "text/csv")},
    )
    assert res_csv.status_code == 200
    assert res_csv.json()["created_count"] == 2
    created_ookas = next(x for x in res_csv.json()["created"] if x["shopee_item_id"] == "17596957920")
    assert created_ookas["current_price"] == 1_400_000


# 4 & 5. Đồng bộ giá & Đồng bộ hình ảnh (Bảo toàn nội dung biên tập, xử lý sản phẩm biến mất & WebP upload)
def test_04_05_price_and_image_sync_and_media_webp(client: TestClient, auth_headers: dict):
    # Save encrypted Shopee credentials
    cfg_res = client.put(
        "/api/v1/admin/shopee/config",
        headers=auth_headers,
        json={
            "app_id": "998877",
            "api_secret": "TopSecretShopeeKey2026",
            "endpoint": "https://open-api.affiliate.shopee.vn/graphql",
            "default_sub_id": "afv_sync",
            "auto_shortlink": True,
        },
    )
    assert cfg_res.status_code == 200
    # Raw secret must NEVER be returned to client
    assert "TopSecretShopeeKey2026" not in cfg_res.text
    assert "*" in cfg_res.json()["masked_secret"]

    # Find imported product HD9270 and add editorial review + image
    prods = client.get("/api/v1/admin/products?q=HD9270", headers=auth_headers).json()["items"]
    assert len(prods) == 1
    prod = prods[0]
    pid = prod["id"]

    upd = client.put(
        f"/api/v1/admin/products/{pid}",
        headers=auth_headers,
        json={
            "name": prod["name"],
            "current_price": 2190000,
            "editorial_review": "Bài đánh giá độc quyền của biên tập viên AirFryer Việt.",
            "pros": ["Gọn nhẹ cho bếp nhỏ"],
            "cons": ["Dung tích 4.1L"],
        },
    )
    assert upd.status_code == 200

    # Mock Shopee Open API returning new price 1,990,000đ & official imageUrl
    mock_offer = [
        {
            "itemId": "999111222",
            "shopId": "555888",
            "shopName": "Philips Official Mall",
            "productName": "Tên thô trên Shopee không được ghi đè bài review",
            "imageUrl": "https://cf.shopee.vn/file/official_hd9270.jpg",
            "priceMin": 1990000,
            "priceMax": 2690000,
            "ratingStar": 4.9,
            "sales": 320,
        }
    ]
    with patch.object(ShopeeAffiliateClient, "search_product_offers", return_value=mock_offer):
        sync_res = client.post(
            "/api/v1/admin/sync/run",
            headers=auth_headers,
            json={"job_type": "full_sync", "product_ids": [pid]},
        )
        assert sync_res.status_code == 200
        assert sync_res.json()["success_count"] == 1

    refreshed = client.get(f"/api/v1/public/products/{prod['slug']}").json()
    assert refreshed["current_price"] == 1990000
    assert refreshed["original_price"] == 2690000
    assert len(refreshed["price_history"]) >= 2
    # Editorial content MUST NOT be overwritten!
    assert refreshed["editorial_review"] == "Bài đánh giá độc quyền của biên tập viên AirFryer Việt."
    assert refreshed["images"][0]["source_url"] == "https://cf.shopee.vn/file/official_hd9270.jpg"

    # When product disappears from Shopee Offer feed -> marked needs_review, NOT deleted!
    with patch.object(ShopeeAffiliateClient, "search_product_offers", return_value=[]):
        client.post(
            "/api/v1/admin/sync/run",
            headers=auth_headers,
            json={"job_type": "price_sync", "product_ids": [pid]},
        )
    after_missing = client.get(f"/api/v1/public/products/{prod['slug']}").json()
    assert after_missing["status"] == "needs_review"
    assert after_missing["current_price"] == 1990000  # Last known price preserved

    # Test Media WebP upload & thumbnail generation
    img_buf = io.BytesIO()
    Image.new("RGB", (800, 800), color=(249, 115, 22)).save(img_buf, format="PNG")
    img_buf.seek(0)
    up_res = client.post(
        "/api/v1/admin/media/upload",
        headers=auth_headers,
        files={"file": ("product_photo.png", img_buf.getvalue(), "image/png")},
    )
    assert up_res.status_code == 200
    assert up_res.json()["source_url"].endswith(".webp")
    assert up_res.json()["thumbnail_path"].endswith("_thumb.webp")


# 6, 7 & 8. Thay Affiliate URL, Tracking Click & Redirect /go/{slug}
def test_06_07_08_affiliate_link_update_click_tracking_and_redirect(client: TestClient, auth_headers: dict):
    links = client.get("/api/v1/admin/affiliate/links", headers=auth_headers).json()["items"]
    target = next(l for l in links if "hd9270" in l["product_slug"])
    link_id = target["id"]
    slug = target["product_slug"]

    # Reject invalid javascript: XSS URL
    bad_link = client.put(
        f"/api/v1/admin/affiliate/links/{link_id}",
        headers=auth_headers,
        json={"affiliate_url": "javascript:alert(1)"},
    )
    assert bad_link.status_code == 400

    # Valid update records history
    new_aff = "https://s.shopee.vn/updated_official_shortlink_9270"
    ok_link = client.put(
        f"/api/v1/admin/affiliate/links/{link_id}",
        headers=auth_headers,
        json={"affiliate_url": new_aff, "campaign_id": "sale_12_12", "sub_id_1": "hero_cta"},
    )
    assert ok_link.status_code == 200
    assert ok_link.json()["affiliate_url"] == new_aff
    assert len(ok_link.json()["link_history"]) >= 1

    # Hit /go/{slug} without following external redirect -> verify 302 & click recorded
    redir = client.get(f"/go/{slug}?pos=product_detail_primary&sub_id=test_sub", follow_redirects=False)
    assert redir.status_code == 302
    assert redir.headers["location"] == new_aff

    analytics = client.get("/api/v1/admin/affiliate/analytics", headers=auth_headers).json()
    assert any(r["slug"] == slug and r["sub_id"] == "test_sub" for r in analytics["recent_clicks"])


# 9 & 10. SEO Metadata, Sitemap, AI Draft Guard & Security Input Sanitization
def test_09_10_seo_metadata_ai_draft_and_security_guards(client: TestClient, auth_headers: dict):
    # Product SEO & Schema.org check
    detail = client.get("/api/v1/public/products/noi-chien-khong-dau-philips-hd9280-90-6-2l")
    assert detail.status_code == 200
    seo = detail.json()["seo"]
    assert "AirFryer Việt" in seo["meta_title"]
    assert seo["schema_json"]["@type"] == "Product"
    # Demo product without official_rating MUST NOT fabricate aggregateRating in Schema.org!
    assert "aggregateRating" not in seo["schema_json"]

    # Sitemap data endpoint
    sm = client.get("/api/v1/public/seo/sitemap-data")
    assert sm.status_code == 200
    urls = [e["url"] for e in sm.json()["entries"]]
    assert any("/noi-chien-khong-dau/philips" in u for u in urls)
    assert any("/san-pham/noi-chien-khong-dau-philips-hd9280-90-6-2l" in u for u in urls)

    # AI Assistant MUST save generated review as draft (never published automatically)
    ai_res = client.post(
        "/api/v1/admin/ai/assist",
        headers=auth_headers,
        json={"task": "review_outline", "product_id": detail.json()["id"], "save_as_draft": True},
    )
    assert ai_res.status_code == 200
    assert ai_res.json()["saved_draft_article"]["status"] == "draft"

    # SQL Injection probe in search query safely handled
    sqli = client.get("/api/v1/public/products?q=' OR 1=1 --")
    assert sqli.status_code == 200

    # XSS sanitization & delete confirmation guard
    xss_art = client.post(
        "/api/v1/admin/articles",
        headers=auth_headers,
        json={
            "title": "Bài kiểm thử <script>alert('xss')</script> an toàn",
            "content_markdown": "Nội dung sạch <script>evil()</script>",
            "status": "draft",
        },
    )
    assert xss_art.status_code == 201
    assert "<script>" not in xss_art.json()["title"]
    art_id = xss_art.json()["id"]

    # Deleting without confirm=true MUST fail with 400
    del_no_confirm = client.delete(f"/api/v1/admin/articles/{art_id}", headers=auth_headers)
    assert del_no_confirm.status_code == 400
    del_ok = client.delete(f"/api/v1/admin/articles/{art_id}?confirm=true", headers=auth_headers)
    assert del_ok.status_code == 200


# 11. Multi-Source Engine: ManualProductAdapter + Excel (.xlsx) Column Mapping, Preview, Upsert & Provenance Protection
def test_11_multisource_manual_and_xlsx_import_with_provenance(client: TestClient, auth_headers: dict):
    import json
    from openpyxl import Workbook

    # A. Download XLSX sample template
    tpl_res = client.get("/api/v1/admin/import/template?fmt=xlsx", headers=auth_headers)
    assert tpl_res.status_code == 200
    assert len(tpl_res.content) > 500

    # B. Save a product via ManualProductAdapter (data_source = "manual", verified = True)
    manual_res = client.post(
        "/api/v1/admin/products/manual-adapter",
        headers=auth_headers,
        json={
            "external_product_id": "EXT-BEAR-100",
            "affiliate_url": "https://s.shopee.vn/manual_bear100",
            "source_url": "https://shopee.vn/product/299293784/990000100",
            "product_name": "Tên chuẩn do Biên tập viên đặt cho Bear 6L",
            "price": 2350000,
            "brand": "Bear",
            "capacity_liter": 6.0,
            "power_watt": 2100,
            "editorial_review": "Đánh giá thủ công được bảo vệ tuyệt đối.",
        },
    )
    assert manual_res.status_code == 201, manual_res.text
    m_prod = manual_res.json()["product"]
    assert m_prod["data_source"] == "manual"
    assert m_prod["data_verified_at"] is not None
    assert m_prod["field_provenance"]["product_name"]["source"] == "manual"

    # C. Build an Excel (.xlsx) file with custom column headers + 1 invalid row + 1 new row + 1 duplicate row
    wb = Workbook()
    ws = wb.active
    ws.append(["MaNgoai", "TenSP_Excel", "GiaBan", "LinkAff", "LinkGoc", "DungTichL"])
    # Row 2: New product
    ws.append(["EXT-TEFAL-200", "Nồi chiên Tefal Easy Fry 5L", "1.950.000", "https://s.shopee.vn/tefal200", "https://shopee.vn/product/100/200", "5.0"])
    # Row 3: Matches manual product EXT-BEAR-100 (should NOT overwrite manually locked product_name!)
    ws.append(["EXT-BEAR-100", "Tên CSV Kém Tin Cậy Không Được Ghi Đè", "2.150.000", "https://s.shopee.vn/manual_bear100", "https://shopee.vn/product/299293784/990000100", "6.0"])
    # Row 4: Invalid row (bad URL)
    ws.append(["EXT-BAD-300", "Sản phẩm lỗi link", "500000", "not-a-valid-url", "", "4.0"])
    xlsx_buf = io.BytesIO()
    wb.save(xlsx_buf)
    xlsx_bytes = xlsx_buf.getvalue()

    custom_mapping = json.dumps({
        "external_product_id": "MaNgoai",
        "product_name": "TenSP_Excel",
        "price": "GiaBan",
        "affiliate_url": "LinkAff",
        "source_url": "LinkGoc",
        "capacity_liter": "DungTichL",
    })

    # Step 1: Preview before import
    prev_res = client.post(
        f"/api/v1/admin/import/preview?update_existing=true&mapping_json={custom_mapping}",
        headers=auth_headers,
        files={"file": ("batch_products.xlsx", xlsx_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert prev_res.status_code == 200, prev_res.text
    summary = prev_res.json()["summary"]
    assert summary["total"] == 3
    assert summary["will_create"] == 1
    assert summary["will_update"] == 1
    assert summary["error"] == 1

    # Step 2: Execute batch XLSX import
    exec_res = client.post(
        f"/api/v1/admin/import/execute?update_existing=true&mapping_json={custom_mapping}",
        headers=auth_headers,
        files={"file": ("batch_products.xlsx", xlsx_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert exec_res.status_code == 200
    ej = exec_res.json()
    assert ej["created_count"] == 1
    assert ej["updated_count"] == 1
    assert ej["error_count"] == 1

    # Verify manual product title & editorial review were PROTECTED from CSV overwrite!
    check_bear = client.get(f"/api/v1/public/products/{m_prod['slug']}").json()
    assert check_bear["name"] == "Tên chuẩn do Biên tập viên đặt cho Bear 6L"
    assert check_bear["editorial_review"] == "Đánh giá thủ công được bảo vệ tuyệt đối."


# 12. Multi-Source Engine: ExternalDataAdapter, Dashboard Source Metrics & Price History
def test_12_external_data_adapter_and_price_history(client: TestClient, auth_headers: dict):
    from app.services.multisource_engine import ExternalDataAdapter

    # Reject unauthorized shopee.vn scraping endpoint
    bad_ext = client.put(
        "/api/v1/admin/external-api/config",
        headers=auth_headers,
        json={"provider_name": "IllegalScraper", "endpoint_url": "https://shopee.vn/api/illegal"},
    )
    assert bad_ext.status_code == 400

    # Save valid partner API config WITHOUT usage_rights_confirmed -> sync must block
    cfg_unconfirmed = client.put(
        "/api/v1/admin/external-api/config",
        headers=auth_headers,
        json={
            "provider_name": "PartnerCatalogVN",
            "endpoint_url": "https://api.partner-catalog.example.com/v1/airfryers",
            "auth_type": "bearer",
            "api_key": "PartnerSecretToken999",
            "items_json_path": "data.items",
            "usage_rights_confirmed": False,
        },
    )
    assert cfg_unconfirmed.status_code == 200
    assert "PartnerSecretToken999" not in cfg_unconfirmed.text

    blocked_sync = client.post("/api/v1/admin/external-api/sync", headers=auth_headers)
    assert blocked_sync.status_code == 400

    # Confirm usage rights & mock authorized partner JSON response
    client.put(
        "/api/v1/admin/external-api/config",
        headers=auth_headers,
        json={
            "provider_name": "PartnerCatalogVN",
            "endpoint_url": "https://api.partner-catalog.example.com/v1/airfryers",
            "auth_type": "bearer",
            "items_json_path": "data.items",
            "usage_rights_confirmed": True,
        },
    )
    mock_partner_items = [
        {
            "id": "PARTNER-AF-900",
            "name": "Nồi chiên không dầu Bluestone AFB-5880 5.5L",
            "price": 1790000,
            "brand": "Bluestone",
            "capacity_liter": 5.5,
            "power_watt": 1700,
            "source_url": "https://partner.example.com/bluestone-afb-5880",
            "affiliate_url": "https://s.shopee.vn/partner_afb5880",
        }
    ]
    with patch.object(ExternalDataAdapter, "fetch_remote_items", return_value=mock_partner_items):
        ext_sync = client.post("/api/v1/admin/external-api/sync", headers=auth_headers)
        assert ext_sync.status_code == 200, ext_sync.text
        assert ext_sync.json()["created"] == 1

    # Verify Dashboard reports multi-source breakdown & Price History endpoint works
    dash = client.get("/api/v1/admin/dashboard", headers=auth_headers).json()
    assert "by_source" in dash["products"]
    assert dash["products"]["by_source"]["external_api"] >= 1
    assert dash["products"]["by_source"]["manual"] >= 1
    assert dash["products"]["by_source"]["csv"] >= 1

    ph = client.get("/api/v1/admin/price-history", headers=auth_headers)
    assert ph.status_code == 200
    assert len(ph.json()["items"]) >= 3
