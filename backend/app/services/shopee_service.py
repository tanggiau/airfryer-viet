import csv
import hashlib
import io
import json
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import decrypt_secret, encrypt_secret, mask_secret, sanitize_text
from app.models.entities import (
    AffiliateLink,
    Brand,
    Product,
    ProductAttribute,
    ProductCategory,
    ProductImage,
    ProductPriceHistory,
    Setting,
    SyncJob,
    SyncLog,
)
from app.utils.slugify import (
    is_valid_http_url,
    is_valid_shopee_or_affiliate_url,
    parse_shopee_url,
    vietnamese_slugify,
)


def _get_setting(db: Session, key: str, default: str = "") -> str:
    row = db.query(Setting).filter(Setting.setting_key == key).first()
    if not row:
        return default
    if row.is_encrypted:
        return decrypt_secret(row.setting_value) or default
    return row.setting_value if row.setting_value is not None else default


def _set_setting(
    db: Session,
    key: str,
    value: str,
    group: str = "shopee_api",
    encrypted: bool = False,
    description: str = "",
    user_id: Optional[int] = None,
) -> None:
    stored = encrypt_secret(value) if encrypted and value else value
    row = db.query(Setting).filter(Setting.setting_key == key).first()
    if row:
        row.setting_value = stored
        row.is_encrypted = encrypted
        row.setting_group = group
        if description:
            row.description = description
        row.updated_by = user_id
    else:
        db.add(
            Setting(
                setting_key=key,
                setting_group=group,
                setting_value=stored,
                is_encrypted=encrypted,
                description=description,
                updated_by=user_id,
            )
        )


def get_shopee_credentials(db: Session) -> Dict[str, Any]:
    app_id = _get_setting(db, "shopee_app_id", "")
    secret = _get_setting(db, "shopee_api_secret", "")
    endpoint = _get_setting(db, "shopee_endpoint", settings.SHOPEE_AFFILIATE_ENDPOINT)
    default_sub_id = _get_setting(db, "shopee_default_sub_id", "airfryerviet")
    auto_shortlink = _get_setting(db, "shopee_auto_shortlink", "true").lower() == "true"
    status = _get_setting(db, "shopee_connection_status", "not_configured")
    last_checked = _get_setting(db, "shopee_last_checked_at", "")
    last_error = _get_setting(db, "shopee_last_error", "")
    return {
        "app_id": app_id,
        "api_secret": secret,
        "masked_secret": mask_secret(secret),
        "has_credentials": bool(app_id and secret),
        "endpoint": endpoint,
        "default_sub_id": default_sub_id,
        "auto_shortlink": auto_shortlink,
        "connection_status": status if (app_id and secret) else "not_configured",
        "last_checked_at": last_checked,
        "last_error": last_error,
    }


def save_shopee_credentials(
    db: Session,
    app_id: str,
    api_secret: str,
    endpoint: str,
    default_sub_id: str,
    auto_shortlink: bool,
    user_id: Optional[int] = None,
) -> Dict[str, Any]:
    _set_setting(db, "shopee_app_id", app_id.strip(), encrypted=False, description="Shopee Affiliate App ID", user_id=user_id)
    if api_secret.strip() and "*" not in api_secret:
        _set_setting(
            db,
            "shopee_api_secret",
            api_secret.strip(),
            encrypted=True,
            description="Shopee Affiliate API Secret (Fernet encrypted)",
            user_id=user_id,
        )
    _set_setting(db, "shopee_endpoint", endpoint.strip() or settings.SHOPEE_AFFILIATE_ENDPOINT, user_id=user_id)
    _set_setting(db, "shopee_default_sub_id", default_sub_id.strip() or "airfryerviet", user_id=user_id)
    _set_setting(db, "shopee_auto_shortlink", "true" if auto_shortlink else "false", user_id=user_id)
    if not app_id.strip():
        _set_setting(db, "shopee_connection_status", "not_configured", user_id=user_id)
    db.commit()
    return get_shopee_credentials(db)


class ShopeeAffiliateClient:
    """
    Official Shopee Affiliate Open API GraphQL Client (open-api.affiliate.shopee.vn/graphql).
    Implements SHA256 Signature Authorization:
      Authorization: SHA256 Credential={AppId}, Timestamp={Timestamp}, Signature={SHA256(AppId + Timestamp + Payload + Secret)}
    Strictly NO unauthorized scraping, NO headless browser spoofing, NO account cookies.
    """

    def __init__(self, app_id: str, api_secret: str, endpoint: str = settings.SHOPEE_AFFILIATE_ENDPOINT):
        self.app_id = app_id.strip()
        self.api_secret = api_secret.strip()
        self.endpoint = endpoint.strip() or settings.SHOPEE_AFFILIATE_ENDPOINT

    def build_signed_request(self, query: str, variables: Optional[Dict[str, Any]] = None) -> Tuple[str, Dict[str, str]]:
        payload_obj: Dict[str, Any] = {"query": query}
        if variables:
            payload_obj["variables"] = variables
        payload_str = json.dumps(payload_obj, separators=(",", ":"), ensure_ascii=False)
        timestamp = int(time.time())
        factor = f"{self.app_id}{timestamp}{payload_str}{self.api_secret}"
        signature = hashlib.sha256(factor.encode("utf-8")).hexdigest()
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"SHA256 Credential={self.app_id}, Timestamp={timestamp}, Signature={signature}",
        }
        return payload_str, headers

    def execute_graphql(self, query: str, variables: Optional[Dict[str, Any]] = None, timeout: float = 12.0) -> Dict[str, Any]:
        if not self.app_id or not self.api_secret:
            raise ValueError("Chưa cấu hình Shopee App ID hoặc API Secret.")
        payload_str, headers = self.build_signed_request(query, variables)
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(self.endpoint, content=payload_str.encode("utf-8"), headers=headers)
        if resp.status_code >= 400:
            raise RuntimeError(f"HTTP {resp.status_code} từ Shopee Open API: {resp.text[:250]}")
        data = resp.json()
        if "errors" in data and data["errors"]:
            first_err = data["errors"][0]
            msg = first_err.get("message", str(first_err))
            ext_code = (first_err.get("extensions") or {}).get("code", "")
            raise RuntimeError(f"Lỗi xác thực/quyền Shopee API ({ext_code}): {msg}")
        return data.get("data") or {}

    def test_connection(self) -> Dict[str, Any]:
        query = """
        {
          productOfferV2(keyword: "noi chien khong dau", page: 1, limit: 1) {
            nodes {
              itemId
              productName
              priceMin
              offerLink
            }
          }
        }
        """
        data = self.execute_graphql(query)
        nodes = ((data.get("productOfferV2") or {}).get("nodes")) or []
        return {
            "connected": True,
            "permissions": ["productOfferV2", "generateShortLink"],
            "sample_count": len(nodes),
        }

    def search_product_offers(
        self,
        keyword: str = "nồi chiên không dầu",
        item_id: Optional[str] = None,
        shop_id: Optional[str] = None,
        page: int = 1,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        args = [f"page: {int(page)}", f"limit: {int(limit)}"]
        if item_id:
            args.append(f"itemId: {int(item_id)}")
        if shop_id:
            args.append(f"shopId: {int(shop_id)}")
        if keyword and not item_id:
            safe_kw = keyword.replace('"', "").strip()
            args.append(f'keyword: "{safe_kw}"')
        arg_str = ", ".join(args)
        query = f"""
        {{
          productOfferV2({arg_str}) {{
            nodes {{
              itemId
              shopId
              shopName
              productName
              imageUrl
              priceMin
              priceMax
              priceDiscountRate
              ratingStar
              sales
              productLink
              offerLink
              commissionRate
            }}
          }}
        }}
        """
        data = self.execute_graphql(query)
        return ((data.get("productOfferV2") or {}).get("nodes")) or []

    def generate_short_link(self, origin_url: str, sub_ids: Optional[List[str]] = None) -> str:
        clean_subs = [re.sub(r"[^a-zA-Z0-9_-]", "", s)[:32] for s in (sub_ids or []) if s][:5]
        subs_json = json.dumps(clean_subs)
        safe_url = origin_url.replace('"', "")
        mutation = f"""
        mutation {{
          generateShortLink(input: {{ originUrl: "{safe_url}", subIds: {subs_json} }}) {{
            shortLink
          }}
        }}
        """
        data = self.execute_graphql(mutation)
        return ((data.get("generateShortLink") or {}).get("shortLink")) or ""


import re


def test_and_record_shopee_connection(db: Session, user_id: Optional[int] = None) -> Dict[str, Any]:
    creds = get_shopee_credentials(db)
    now_iso = datetime.now(timezone.utc).isoformat()
    if not creds["has_credentials"]:
        _set_setting(db, "shopee_connection_status", "not_configured", user_id=user_id)
        _set_setting(db, "shopee_last_checked_at", now_iso, user_id=user_id)
        _set_setting(db, "shopee_last_error", "Chưa nhập App ID và API Secret.", user_id=user_id)
        db.commit()
        return {
            "ok": False,
            "status": "not_configured",
            "message": "Chưa cấu hình App ID & API Secret. Hệ thống đang hoạt động ở chế độ Nhập thủ công / CSV.",
            "checked_at": now_iso,
        }

    client = ShopeeAffiliateClient(creds["app_id"], creds["api_secret"], creds["endpoint"])
    try:
        res = client.test_connection()
        _set_setting(db, "shopee_connection_status", "connected", user_id=user_id)
        _set_setting(db, "shopee_last_checked_at", now_iso, user_id=user_id)
        _set_setting(db, "shopee_last_error", "", user_id=user_id)
        db.commit()
        return {
            "ok": True,
            "status": "connected",
            "permissions": res["permissions"],
            "message": "Kết nối Shopee Affiliate Open API thành công!",
            "checked_at": now_iso,
        }
    except Exception as exc:
        err_msg = str(exc)
        _set_setting(db, "shopee_connection_status", "auth_error", user_id=user_id)
        _set_setting(db, "shopee_last_checked_at", now_iso, user_id=user_id)
        _set_setting(db, "shopee_last_error", err_msg, user_id=user_id)
        db.commit()
        return {
            "ok": False,
            "status": "auth_error",
            "message": err_msg,
            "checked_at": now_iso,
        }


def _next_unique_code_and_slug(db: Session, name: str, desired_code: Optional[str] = None) -> Tuple[str, str]:
    if desired_code:
        code = desired_code.strip().upper()
    else:
        count = db.query(Product).count() + 1
        code = f"AFV{count:03d}"
        while db.query(Product).filter(Product.code == code).first():
            count += 1
            code = f"AFV{count:03d}"

    base_slug = vietnamese_slugify(name)
    slug = base_slug
    idx = 2
    while db.query(Product).filter(Product.slug == slug).first():
        slug = f"{base_slug}-{idx}"
        idx += 1
    return code, slug


def _parse_int_price(raw: Any) -> Optional[int]:
    if raw is None or raw == "":
        return None
    if isinstance(raw, (int, float)):
        iv = int(round(raw))
        return iv if iv >= 0 else None
    s = str(raw).strip().lower().replace("₫", "").replace("đ", "").replace("vnd", "").replace(" ", "")
    if not s:
        return None
    try:
        # Vietnamese Shopee shorthand: "1,4tr" -> 1_400_000, "306,9k" -> 306_900
        if s.endswith("tr"):
            num = float(s[:-2].replace(",", "."))
            return int(round(num * 1_000_000))
        if s.endswith("k"):
            num = float(s[:-1].replace(",", "."))
            return int(round(num * 1_000))
        cleaned = s.replace(",", "").replace(".", "") if ("." in s and len(s.split(".")[-1]) == 3) else s.replace(",", "")
        iv = int(round(float(cleaned)))
        return iv if iv >= 0 else None
    except Exception:
        return None


def _parse_sold_count(raw: Any) -> Optional[int]:
    if raw is None or raw == "":
        return None
    s = str(raw).strip().lower().replace("+", "").replace(" ", "")
    if not s or s == "0":
        return None
    try:
        if s.endswith("k"):
            return int(round(float(s[:-1].replace(",", ".")) * 1_000))
        val = int(round(float(s.replace(",", "").replace(".", ""))))
        return val if val > 0 else None
    except Exception:
        return None


_ACCESSORY_KEYWORDS = (
    "phụ kiện",
    "silicon",
    "lót nồi",
    "lót chảo",
    "giỏ thay thế",
    "giá nướng",
    "chân cao su",
    "động cơ",
    "quạt chiên",
    "khay đựng",
    "chảo nướng silicon",
    "giấy nến",
)

_KNOWN_BRANDS = (
    "Philips",
    "Cosori",
    "Tefal",
    "Ninja",
    "Kalite",
    "Xiaomi",
    "Gaabor",
    "Bear",
    "OOKAS",
    "Camel",
    "Lock&Lock",
    "Bluestone",
    "Sharp",
    "Sunhouse",
)


def _infer_airfryer_metadata(name: str, price: Optional[int]) -> Dict[str, Any]:
    low = (name or "").lower()
    is_accessory = any(kw in low for kw in _ACCESSORY_KEYWORDS)

    brand_name = ""
    for b in _KNOWN_BRANDS:
        if b.lower() in low:
            brand_name = b
            break

    cap_val: Optional[float] = None
    if not is_accessory:
        m_cap = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:lít|lit|l)\b", low)
        if m_cap:
            try:
                cap_val = float(m_cap.group(1).replace(",", "."))
            except Exception:
                cap_val = None

    if is_accessory:
        p_type = "accessory"
        cat_slug = "phu-kien-noi-chien"
    else:
        if "hơi nước" in low or "hấp" in low:
            p_type = "steam_fryer"
        elif "hai ngăn" in low or "2 ngăn" in low or "dual" in low:
            p_type = "dual_basket"
        elif "lò nướng" in low or "lò chiên" in low or (cap_val is not None and cap_val >= 10):
            p_type = "oven_glass"
        else:
            p_type = "single_basket"

        if p_type == "dual_basket":
            cat_slug = "noi-chien-hai-ngan"
        elif cap_val is not None and cap_val >= 6.5:
            cat_slug = "noi-chien-dung-tich-lon"
        elif price is not None and price < 1_000_000:
            cat_slug = "noi-chien-duoi-1-trieu"
        elif price is not None and price <= 2_000_000:
            cat_slug = "noi-chien-tu-1-2-trieu"
        elif price is not None and price <= 3_000_000:
            cat_slug = "noi-chien-tu-2-3-trieu"
        elif price is not None and price > 3_000_000:
            cat_slug = "noi-chien-cao-cap"
        else:
            cat_slug = ""

    return {
        "is_accessory": is_accessory,
        "brand_name": brand_name,
        "capacity_liters": cap_val,
        "product_type": p_type,
        "category_slug": cat_slug,
    }


def import_shopee_items(
    db: Session,
    items: List[Dict[str, Any]],
    default_category_id: Optional[int] = None,
    sub_id_1: str = "import_web",
    user_id: Optional[int] = None,
    trigger_source: str = "import",
) -> Dict[str, Any]:
    """
    Imports products from Shopee URLs / CSV rows / Open API offers.
    Enforces strict deduplication on (shopee_shop_id, shopee_item_id).
    Never fabricates specs, ratings, or affiliate URL query strings.
    """
    creds = get_shopee_credentials(db)
    api_client: Optional[ShopeeAffiliateClient] = None
    if creds["has_credentials"] and creds["connection_status"] != "not_configured":
        api_client = ShopeeAffiliateClient(creds["app_id"], creds["api_secret"], creds["endpoint"])

    job = SyncJob(
        job_type="import_shopee",
        trigger_source=trigger_source,
        status="running",
        total_items=len(items),
        started_at=datetime.now(timezone.utc),
        triggered_by=user_id,
    )
    db.add(job)
    db.flush()

    created_products: List[Dict[str, Any]] = []
    skipped_duplicates: List[Dict[str, Any]] = []
    errors: List[Dict[str, Any]] = []

    for idx, raw in enumerate(items, start=1):
        url = (raw.get("url") or raw.get("original_url") or "").strip()
        if not is_valid_shopee_or_affiliate_url(url):
            job.failed_count += 1
            msg = f"Dòng {idx}: URL không hợp lệ hoặc không thuộc tên miền Shopee ({url})"
            errors.append({"url": url, "error": msg})
            db.add(SyncLog(sync_job_id=job.id, level="error", action="import_validate", message=msg))
            continue

        shop_id, item_id, guessed_title = parse_shopee_url(url)
        shop_id = str(raw.get("shopee_shop_id") or shop_id or "").strip() or None
        item_id = str(raw.get("shopee_item_id") or item_id or "").strip() or None

        # Deduplication check on (shop_id, item_id)
        if shop_id and item_id:
            existing = (
                db.query(Product)
                .filter(Product.shopee_shop_id == shop_id, Product.shopee_item_id == item_id)
                .first()
            )
            if existing:
                job.skipped_count += 1
                dup_info = {
                    "url": url,
                    "product_id": existing.id,
                    "name": existing.name,
                    "shopee_shop_id": shop_id,
                    "shopee_item_id": item_id,
                }
                skipped_duplicates.append(dup_info)
                db.add(
                    SyncLog(
                        sync_job_id=job.id,
                        product_id=existing.id,
                        level="warning",
                        action="skip_duplicate",
                        message=f"Bỏ qua sản phẩm trùng (ShopID={shop_id}, ItemID={item_id}): {existing.name}",
                    )
                )
                continue

        # Attempt Official Shopee Open API enrichment if credentials exist
        api_node: Dict[str, Any] = {}
        if api_client and item_id:
            try:
                offers = api_client.search_product_offers(keyword="", item_id=item_id, shop_id=shop_id, limit=1)
                if offers:
                    api_node = offers[0]
            except Exception as api_exc:
                db.add(
                    SyncLog(
                        sync_job_id=job.id,
                        level="warning",
                        action="api_enrich_fallback",
                        message=f"Không lấy được dữ liệu Open API cho item {item_id}, chuyển sang chế độ thủ công: {api_exc}",
                    )
                )

        name = sanitize_text(
            raw.get("name")
            or api_node.get("productName")
            or guessed_title
            or (f"Sản phẩm Shopee #{item_id}" if item_id else "Sản phẩm Shopee mới")
        )
        price = _parse_int_price(raw.get("current_price")) or _parse_int_price(api_node.get("priceMin"))
        orig_price = _parse_int_price(raw.get("original_price")) or _parse_int_price(api_node.get("priceMax"))
        if orig_price and price and orig_price <= price:
            orig_price = None

        rating_val: Optional[float] = None
        if api_node.get("ratingStar"):
            try:
                rating_val = round(float(api_node["ratingStar"]), 2)
            except Exception:
                rating_val = None

        sold_val: Optional[int] = _parse_sold_count(raw.get("official_sold_count"))
        if sold_val is None and api_node.get("sales"):
            sold_val = _parse_sold_count(api_node.get("sales"))

        # Brand resolution
        brand_id: Optional[int] = None
        brand_name = sanitize_text(raw.get("brand_name") or "")
        if brand_name:
            b_slug = vietnamese_slugify(brand_name)
            brand = db.query(Brand).filter((Brand.slug == b_slug) | (Brand.name.ilike(brand_name))).first()
            if not brand:
                brand = Brand(name=brand_name, slug=b_slug)
                db.add(brand)
                db.flush()
            brand_id = brand.id

        # Category resolution
        cat_id = default_category_id
        cat_slug = (raw.get("category_slug") or "").strip()
        if cat_slug:
            cat = db.query(ProductCategory).filter(ProductCategory.slug == cat_slug).first()
            if cat:
                cat_id = cat.id

        # Affiliate URL: either provided explicitly, returned by offerLink, or generated via official generateShortLink
        aff_url = (raw.get("affiliate_url") or api_node.get("offerLink") or "").strip()
        if not aff_url and api_client and creds.get("auto_shortlink"):
            try:
                aff_url = api_client.generate_short_link(url, [sub_id_1 or creds["default_sub_id"]])
            except Exception:
                aff_url = ""
        # If still empty (manual mode without affiliate shortlink yet), use original Shopee URL safely (never append fake params!)
        if not aff_url:
            aff_url = url

        code, slug = _next_unique_code_and_slug(db, name)
        now = datetime.now(timezone.utc)
        now_iso = now.isoformat()
        src_tag = "shopee_api" if api_node else ("csv" if trigger_source == "csv" else "manual")
        shop_name_clean = sanitize_text(api_node.get("shopName") or raw.get("shop_name") or "")
        inferred_meta = _infer_airfryer_metadata(name, price)

        from app.services.multisource_engine import _extract_factual_specs_from_title

        auto_enrich = _extract_factual_specs_from_title(name, inferred_meta, shop_name=shop_name_clean)

        product = Product(
            code=code,
            name=name,
            slug=slug,
            external_product_id=f"shopee:{shop_id}:{item_id}" if (shop_id and item_id) else (f"shopee_item:{item_id}" if item_id else None),
            data_source=src_tag,
            source_url=url,
            availability_status="in_stock",
            data_verified_at=now if api_node else None,
            field_provenance_json={
                "product_name": {"source": src_tag, "updated_at": now_iso},
                "price": {"source": src_tag, "updated_at": now_iso},
                "affiliate_url": {"source": src_tag, "updated_at": now_iso},
            },
            shopee_item_id=item_id,
            shopee_shop_id=shop_id,
            shopee_shop_name=shop_name_clean,
            brand_id=brand_id,
            category_id=cat_id,
            status="active",
            product_type=raw.get("product_type") or inferred_meta["product_type"],
            capacity_liters=float(raw["capacity_liters"]) if raw.get("capacity_liters") not in (None, "") else inferred_meta["capacity_liters"],
            power_watts=int(raw["power_watts"]) if raw.get("power_watts") not in (None, "") else None,
            technology=sanitize_text(raw.get("technology") or auto_enrich["technology"]),
            current_price=price,
            original_price=orig_price,
            price_updated_at=now if price is not None else None,
            official_rating=rating_val,
            official_sold_count=sold_val,
            badge_label=sanitize_text(raw.get("badge_label") or ""),
            short_description=sanitize_text(raw.get("short_description") or auto_enrich["short_description"]),
            editorial_review=auto_enrich["editorial_review"],
            pros_json=auto_enrich["pros"],
            cons_json=auto_enrich["cons"],
            is_featured=bool(raw.get("is_featured", not inferred_meta["is_accessory"])),
            sync_status="synced" if api_node else "manual",
            last_synced_at=now if api_node else None,
            is_demo=False,
        )
        db.add(product)
        db.flush()

        for s_idx, sp in enumerate(auto_enrich["specifications"]):
            db.add(
                ProductAttribute(
                    product_id=product.id,
                    attr_key=f"spec_{s_idx}",
                    attr_label=sp["label"],
                    attr_value=sp["value"],
                    sort_order=s_idx,
                )
            )

        image_url = (raw.get("image_url") or api_node.get("imageUrl") or "").strip()
        if image_url and (is_valid_http_url(image_url) or image_url.startswith("/")):
            db.add(
                ProductImage(
                    product_id=product.id,
                    source_url=image_url,
                    alt_text=name,
                    is_primary=True,
                    sort_order=0,
                    is_manual_override=bool(raw.get("image_url")),
                )
            )

        db.add(
            AffiliateLink(
                product_id=product.id,
                platform="shopee",
                original_url=url,
                affiliate_url=aff_url,
                shopee_item_id=item_id,
                shopee_shop_id=shop_id,
                campaign_id=sanitize_text(raw.get("campaign_id") or ""),
                sub_id_1=sanitize_text(raw.get("sub_id_1") or sub_id_1),
                link_status="active",
                is_primary=True,
                created_by=user_id,
                updated_by=user_id,
            )
        )

        if price is not None:
            db.add(
                ProductPriceHistory(
                    product_id=product.id,
                    price=price,
                    original_price=orig_price,
                    source="shopee_api" if api_node else ("csv_import" if trigger_source == "csv" else "manual"),
                )
            )

        job.success_count += 1
        created_products.append(
            {
                "id": product.id,
                "code": product.code,
                "name": product.name,
                "slug": product.slug,
                "shopee_shop_id": shop_id,
                "shopee_item_id": item_id,
                "current_price": price,
                "sync_status": product.sync_status,
            }
        )
        db.add(
            SyncLog(
                sync_job_id=job.id,
                product_id=product.id,
                level="info",
                action="import_created",
                new_data_json={"name": product.name, "price": price, "affiliate_url": aff_url},
                message=f"Đã nhập thành công sản phẩm {product.code}: {product.name}",
            )
        )

    job.finished_at = datetime.now(timezone.utc)
    job.status = "completed" if job.failed_count == 0 else ("partial_failed" if job.success_count > 0 else "failed")
    if errors:
        job.error_summary = "; ".join(e["error"] for e in errors[:5])
    db.commit()

    return {
        "job_id": job.id,
        "status": job.status,
        "total": len(items),
        "created_count": len(created_products),
        "skipped_duplicate_count": len(skipped_duplicates),
        "failed_count": len(errors),
        "created": created_products,
        "skipped_duplicates": skipped_duplicates,
        "errors": errors,
    }


def parse_csv_products(csv_bytes: bytes) -> List[Dict[str, Any]]:
    """
    Parses both custom CSV templates AND official Shopee Affiliate Portal Vietnam CSV exports:
    Columns: Mã sản phẩm, Tên sản phẩm, Giá, Doanh thu, Tên cửa hàng, Tỉ lệ hoa hồng, Hoa hồng, Link sản phẩm, Link ưu đãi
    """
    text = csv_bytes.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    rows: List[Dict[str, Any]] = []
    for row in reader:
        norm = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
        url = (
            norm.get("url")
            or norm.get("shopee_url")
            or norm.get("original_url")
            or norm.get("product_url")
            or norm.get("link sản phẩm")
            or norm.get("đường dẫn sản phẩm")
            or ""
        )
        if not url:
            continue

        name = norm.get("name") or norm.get("product_name") or norm.get("tên sản phẩm") or ""
        raw_price = norm.get("current_price") or norm.get("price") or norm.get("giá") or None
        parsed_price = _parse_int_price(raw_price)
        inferred = _infer_airfryer_metadata(name, parsed_price)

        brand_name = norm.get("brand") or norm.get("brand_name") or inferred["brand_name"]
        cat_slug = norm.get("category_slug") or norm.get("category") or inferred["category_slug"]
        p_type = norm.get("product_type") or inferred["product_type"]
        cap_liters = norm.get("capacity_liters") or norm.get("capacity") or inferred["capacity_liters"]
        sold_raw = norm.get("doanh thu") or norm.get("sales") or norm.get("sold") or None
        shop_name = norm.get("shop_name") or norm.get("tên cửa hàng") or ""
        aff_url = (
            norm.get("affiliate_url")
            or norm.get("offer_link")
            or norm.get("link ưu đãi")
            or norm.get("liên kết ưu đãi")
            or ""
        )

        rows.append(
            {
                "url": url,
                "affiliate_url": aff_url,
                "name": name,
                "shop_name": shop_name,
                "brand_name": brand_name,
                "category_slug": cat_slug,
                "current_price": parsed_price if parsed_price is not None else raw_price,
                "original_price": norm.get("original_price") or norm.get("old_price") or None,
                "image_url": norm.get("image_url") or norm.get("image") or "",
                "capacity_liters": cap_liters,
                "power_watts": norm.get("power_watts") or norm.get("power") or None,
                "product_type": p_type,
                "technology": norm.get("technology") or "",
                "short_description": norm.get("short_description") or "",
                "official_sold_count": sold_raw,
                "is_featured": not inferred["is_accessory"],
                "badge_label": "Chính hãng Shopee" if not inferred["is_accessory"] else "Phụ kiện nồi chiên",
                "campaign_id": norm.get("campaign_id") or "",
                "sub_id_1": norm.get("sub_id_1") or norm.get("sub_id") or "AirFryerViet",
                "shopee_shop_id": norm.get("shop_id") or norm.get("shopee_shop_id") or "",
                "shopee_item_id": norm.get("item_id") or norm.get("shopee_item_id") or norm.get("mã sản phẩm") or "",
            }
        )
    return rows
