import csv
import io
import json
import re
import time
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import httpx
from openpyxl import Workbook, load_workbook
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.security import sanitize_text
from app.models.entities import (
    AffiliateLink,
    Brand,
    Product,
    ProductAttribute,
    ProductCategory,
    ProductImage,
    ProductPriceHistory,
    SyncJob,
    SyncLog,
)
from app.services.shopee_service import (
    ShopeeAffiliateClient,
    _get_setting,
    _infer_airfryer_metadata,
    _next_unique_code_and_slug,
    _parse_int_price,
    _parse_sold_count,
    _set_setting,
    get_shopee_credentials,
)
from app.utils.slugify import is_valid_http_url, parse_shopee_url, vietnamese_slugify

VALID_SOURCES = {"shopee_api", "manual", "csv", "external_api"}


# ==============================================================================
# 1. NORMALIZED PRODUCT SCHEMA (20 Standard Fields + Editorial Extensions)
# ==============================================================================
class NormalizedProductRecord(BaseModel):
    product_id: Optional[int] = None
    external_product_id: Optional[str] = None
    source: str = "manual"
    source_url: str = ""
    affiliate_url: str = ""
    product_name: str = ""
    brand: str = ""
    category: str = ""
    description: str = ""
    price: Optional[int] = None
    original_price: Optional[int] = None
    currency: str = "VND"
    capacity_liter: Optional[float] = None
    power_watt: Optional[int] = None
    product_images: List[str] = Field(default_factory=list)
    specifications: List[Dict[str, str]] = Field(default_factory=list)
    availability_status: str = "in_stock"
    last_synced_at: Optional[datetime] = None
    data_source: str = "manual"
    data_verified_at: Optional[datetime] = None

    # Optional domain extensions
    shopee_shop_id: Optional[str] = None
    shopee_item_id: Optional[str] = None
    shop_name: str = ""
    product_type: str = "single_basket"
    technology: str = ""
    warranty_months: Optional[int] = None
    editorial_review: str = ""
    pros: List[str] = Field(default_factory=list)
    cons: List[str] = Field(default_factory=list)
    official_rating: Optional[float] = None
    official_sold_count: Optional[int] = None
    campaign_id: str = ""
    sub_id_1: str = "AirFryerViet"
    badge_label: str = ""
    is_featured: bool = False


# ==============================================================================
# 2. PRODUCT DATA NORMALIZER & PROVENANCE UPSERT ENGINE
# ==============================================================================
def _parse_float_num(raw: Any) -> Optional[float]:
    if raw is None or raw == "":
        return None
    if isinstance(raw, (int, float)):
        return float(raw) if raw > 0 else None
    s = re.sub(r"[^0-9.,]", "", str(raw).strip()).replace(",", ".")
    if not s:
        return None
    try:
        val = float(s)
        return round(val, 2) if 0 < val <= 100 else None
    except Exception:
        return None


def _parse_int_watt(raw: Any) -> Optional[int]:
    if raw is None or raw == "":
        return None
    if isinstance(raw, (int, float)):
        iv = int(round(raw))
        return iv if 0 < iv <= 15000 else None
    m = re.search(r"(\d{3,5})", str(raw).replace(".", "").replace(",", ""))
    if not m:
        return None
    iv = int(m.group(1))
    return iv if 50 <= iv <= 15000 else None


def _extract_factual_specs_from_title(name: str, inferred: Dict[str, Any], shop_name: str = "") -> Dict[str, Any]:
    """
    Extracts strictly factual attributes & helpful guidance from the verified product title
    so newly imported items never render blank specification sections, while NEVER inventing fake numbers.
    """
    low = (name or "").lower()
    specs: List[Dict[str, str]] = []
    pros: List[str] = []
    cons: List[str] = []
    tech = ""

    if shop_name:
        specs.append({"label": "Gian hàng cung cấp", "value": shop_name})

    if inferred["is_accessory"]:
        specs.append({"label": "Nhóm sản phẩm", "value": "Phụ kiện & Linh kiện nồi chiên không dầu"})
        if "silicon" in low or "silica" in low:
            specs.append({"label": "Chất liệu", "value": "Silicon chịu nhiệt dùng cho thực phẩm"})
            pros.append("Chất liệu silicon mềm dẻo, tái sử dụng nhiều lần giúp hạn chế bám bẩn đáy rổ chiên")
            pros.append("Dễ lật rửa bằng nước ấm hoặc đặt vào ngăn trên máy rửa chén")
            cons.append("Cần đo kích thước lòng nồi trước khi đặt để chọn khay vừa vặn")
        elif "thép không gỉ" in low or "inox" in low:
            specs.append({"label": "Chất liệu", "value": "Thép không gỉ chịu nhiệt"})
            pros.append("Tăng diện tích xếp thực phẩm nhiều tầng, chịu nhiệt cao không biến dạng")
            cons.append("Cần dùng kẹp gắp cách nhiệt khi lấy vỉ ra ngay sau khi nướng")
        elif "giỏ thay thế" in low:
            specs.append({"label": "Loại linh kiện", "value": "Giỏ chiên thay thế phủ chống dính"})
            pros.append("Khôi phục hiệu quả chống dính khi giỏ chiên cũ bị trầy xước")
            cons.append("Bắt buộc đối chiếu đúng mã model và dung tích nồi đang sử dụng")
        elif "chân cao su" in low:
            specs.append({"label": "Loại linh kiện", "value": "Đệm cao su chịu nhiệt cố định vỉ chiên"})
            pros.append("Bảo vệ thành lòng nồi không bị cọ xước khi tháo lắp vỉ lọc mỡ")
            cons.append("Chi tiết nhỏ, nên kiểm tra kích thước khe gài vỉ trước khi thay")
        elif "động cơ" in low or "quạt" in low:
            specs.append({"label": "Loại linh kiện", "value": "Động cơ quạt đối lưu tản nhiệt thay thế"})
            pros.append("Linh kiện thay thế sửa chữa giúp tiết kiệm chi phí so với mua nồi mới")
            cons.append("Yêu cầu người có kiến thức kỹ thuật điện gia dụng khi tháo lắp")

        if "bpa-free" in low or "không chứa bpa" in low:
            specs.append({"label": "Tiêu chuẩn an toàn", "value": "Không chứa BPA (BPA-Free)"})
        if "ninja sl401" in low:
            specs.append({"label": "Tương thích gợi ý", "value": "Nồi chiên 2 ngăn Ninja SL401 & khay tương đương"})
        elif "5.5qt" in low:
            specs.append({"label": "Tương thích gợi ý", "value": "Nồi chiên cỡ 5.5QT (~5.2L) Power XL / DASH / Gowise"})
        elif "7qt" in low:
            specs.append({"label": "Tương thích gợi ý", "value": "Nồi chiên lòng vuông 7QT (~6.6L)"})
        elif "4.2-5.8qt" in low:
            specs.append({"label": "Tương thích gợi ý", "value": "Nồi chiên dung tích 4.2 – 5.8QT"})

        short_desc = f"{name} — phụ kiện chuyên dụng hỗ trợ chế biến, bảo vệ lớp chống dính và giúp vệ sinh nồi chiên không dầu thuận tiện hơn."
        editorial = (
            f"Nhận định biên tập AirFryer Việt: Đây là phụ kiện/linh kiện thuộc nhóm hỗ trợ vận hành nồi chiên không dầu. "
            f"Người mua nên đối chiếu kỹ đường kính hoặc kích thước dài x rộng của lòng nồi thực tế tại nhà với thông tin chi tiết trên gian hàng trước khi đặt mua."
        )
    else:
        cap = inferred["capacity_liters"]
        p_type = inferred["product_type"]
        if p_type == "steam_fryer":
            tech = "Đối lưu khí nóng kết hợp bù ẩm hơi nước"
            specs.append({"label": "Kiểu gia nhiệt", "value": "Chiên không dầu kết hợp phun hơi nước bù ẩm"})
            pros.append("Cơ chế bù ẩm hơi nước giúp món nướng giữ độ mềm ẩm bên trong, hạn chế khô cứng")
            cons.append("Cần châm nước sạch và đổ khay nước thừa sau mỗi đợt sử dụng")
        elif p_type == "oven_glass":
            tech = "Khoang lò đối lưu không khí 360° dung tích lớn"
            specs.append({"label": "Kiểu khoang nấu", "value": "Khoang lò dung tích lớn đa năng"})
            pros.append("Khoang chứa rộng rãi phù hợp gia đình đông người hoặc chế biến gà/vịt, nhiều khay thực phẩm")
            cons.append("Kích thước thân máy lớn hơn dòng giỏ kéo mini, cần bố trí mặt bàn bếp thoáng")
        elif p_type == "dual_basket":
            tech = "Hai vùng nhiệt độc lập (Dual Basket)"
            specs.append({"label": "Cấu trúc ngăn", "value": "2 giỏ chiên độc lập"})
            pros.append("Nấu song song 2 món mặn - ngọt hoặc thịt - rau củ mà không lẫn mùi")
            cons.append("Bề ngang máy rộng hơn nồi đơn truyền thống")
        else:
            tech = "Lưu thông khí nóng đối lưu tốc độ cao"
            specs.append({"label": "Cấu trúc lòng nồi", "value": "Giỏ kéo tháo rời tiện vệ sinh"})
            pros.append("Thiết kế gọn gàng, thao tác kéo giỏ và chùi rửa sau bữa ăn nhanh chóng")
            cons.append("Nên xếp thực phẩm vừa đủ một lớp để luồng gió nóng lưu thông đều nhất")

        if cap:
            family = "1–3 người" if cap < 4.5 else ("3–5 người" if cap <= 6.5 else "5–8 người / tiệc gia đình")
            specs.append({"label": "Quy mô gia đình phù hợp", "value": family})
            pros.append(f"Dung tích {cap:g}L đáp ứng tốt khẩu phần {family}")

        m_model = re.search(r"\b(AF-[A-Z0-9-]+|HD\d{4}(?:/\d+)?|CAF-[A-Z0-9]+|EY\d+|GA-[A-Z0-9]+|EJF\d+)\b", name, re.I)
        if m_model:
            specs.append({"label": "Mã Model nhận diện", "value": m_model.group(1).upper()})

        short_desc = f"{name} giúp chế biến thực phẩm chín vàng giảm dầu mỡ bằng luồng khí nóng đối lưu, tối ưu thời gian nấu nướng hằng ngày."
        editorial = (
            f"Nhận định biên tập AirFryer Việt: {name} là lựa chọn đáng cân nhắc trong phân khúc "
            f"{'dung tích lớn cho gia đình đông thành viên' if (cap and cap >= 10) else 'gia dụng bếp hiện đại'}. "
            f"Khi đặt mua trên Shopee, bạn nên kiểm tra thêm chính sách bảo hành của gian hàng {shop_name or 'chính thức'} và áp dụng voucher sàn để có mức giá tối ưu."
        )

    return {
        "technology": tech,
        "specifications": specs,
        "pros": pros,
        "cons": cons,
        "short_description": short_desc,
        "editorial_review": editorial,
    }


class ProductDataNormalizer:
    """
    Unified Product Data Normalizer for all 4 ingestion sources:
    - shopee_api
    - manual
    - csv
    - external_api
    """

    @staticmethod
    def normalize(raw: Dict[str, Any], source: str, verified: bool = False) -> NormalizedProductRecord:
        norm_source = source if source in VALID_SOURCES else "manual"
        now = datetime.now(timezone.utc)

        source_url = str(raw.get("source_url") or raw.get("url") or raw.get("original_url") or "").strip()
        affiliate_url = str(raw.get("affiliate_url") or raw.get("offer_link") or "").strip()

        if not source_url and affiliate_url:
            source_url = affiliate_url
        if not affiliate_url and source_url:
            # Never fabricate affiliate params — use clean original source_url until official affiliate link is set
            affiliate_url = source_url

        shop_id, item_id, guessed_title = parse_shopee_url(source_url)
        shop_id = str(raw.get("shopee_shop_id") or shop_id or "").strip() or None
        item_id = str(raw.get("shopee_item_id") or item_id or "").strip() or None

        ext_id = str(raw.get("external_product_id") or "").strip() or None
        if not ext_id and shop_id and item_id:
            ext_id = f"shopee:{shop_id}:{item_id}"
        elif not ext_id and item_id:
            ext_id = f"shopee_item:{item_id}"

        raw_name = sanitize_text(
            str(raw.get("product_name") or raw.get("name") or guessed_title or "").strip()
        )
        if not raw_name:
            raw_name = f"Sản phẩm #{item_id or ext_id or 'Moi'}"

        price = _parse_int_price(raw.get("price") if raw.get("price") is not None else raw.get("current_price"))
        orig_price = _parse_int_price(raw.get("original_price"))
        if orig_price and price and orig_price <= price:
            orig_price = None

        inferred = _infer_airfryer_metadata(raw_name, price)

        cap_val = _parse_float_num(
            raw.get("capacity_liter") if raw.get("capacity_liter") is not None else raw.get("capacity_liters")
        )
        if cap_val is None:
            cap_val = inferred["capacity_liters"]

        power_val = _parse_int_watt(
            raw.get("power_watt") if raw.get("power_watt") is not None else raw.get("power_watts")
        )

        brand_str = sanitize_text(str(raw.get("brand") or raw.get("brand_name") or inferred["brand_name"] or ""))
        cat_str = str(raw.get("category") or raw.get("category_slug") or inferred["category_slug"] or "").strip()
        shop_name = sanitize_text(str(raw.get("shop_name") or raw.get("shopee_shop_name") or ""))

        # Collect clean images
        images: List[str] = []
        raw_imgs = raw.get("product_images") or raw.get("images") or []
        if isinstance(raw_imgs, str):
            raw_imgs = [u.strip() for u in re.split(r"[,\n|]+", raw_imgs) if u.strip()]
        elif isinstance(raw_imgs, list):
            for entry in raw_imgs:
                if isinstance(entry, dict) and entry.get("source_url"):
                    images.append(str(entry["source_url"]).strip())
                elif isinstance(entry, str) and entry.strip():
                    images.append(entry.strip())
        single_img = str(raw.get("image_url") or raw.get("image") or "").strip()
        if single_img and single_img not in images:
            images.insert(0, single_img)
        images = [u for u in images if is_valid_http_url(u) or u.startswith("/")]

        enrichment = _extract_factual_specs_from_title(raw_name, inferred, shop_name=shop_name)

        # Specifications list
        specs: List[Dict[str, str]] = []
        raw_specs = raw.get("specifications") or raw.get("attributes") or []
        if isinstance(raw_specs, dict):
            for k, v in raw_specs.items():
                if v not in (None, ""):
                    specs.append({"label": sanitize_text(str(k)), "value": sanitize_text(str(v))})
        elif isinstance(raw_specs, list):
            for sp in raw_specs:
                if isinstance(sp, dict):
                    lbl = sanitize_text(str(sp.get("label") or sp.get("attr_label") or sp.get("key") or ""))
                    val = sanitize_text(str(sp.get("value") or sp.get("attr_value") or ""))
                    if lbl and val:
                        specs.append({"label": lbl, "value": val})
        if not specs:
            specs = enrichment["specifications"]

        desc = sanitize_text(str(raw.get("description") or raw.get("short_description") or enrichment["short_description"]))
        editorial = sanitize_text(str(raw.get("editorial_review") or enrichment["editorial_review"]))
        pros = [sanitize_text(x) for x in (raw.get("pros") or enrichment["pros"]) if str(x).strip()]
        cons = [sanitize_text(x) for x in (raw.get("cons") or enrichment["cons"]) if str(x).strip()]
        tech = sanitize_text(str(raw.get("technology") or enrichment["technology"]))

        avail = str(raw.get("availability_status") or "in_stock").strip().lower()
        if avail not in ("in_stock", "out_of_stock", "unknown", "discontinued"):
            avail = "in_stock"

        rating_val: Optional[float] = None
        if raw.get("official_rating") not in (None, ""):
            try:
                rv = float(raw["official_rating"])
                if 0 < rv <= 5:
                    rating_val = round(rv, 2)
            except Exception:
                pass

        sold_val = _parse_sold_count(raw.get("official_sold_count"))

        return NormalizedProductRecord(
            product_id=int(raw["product_id"]) if raw.get("product_id") else None,
            external_product_id=ext_id,
            source=norm_source,
            source_url=source_url,
            affiliate_url=affiliate_url,
            product_name=raw_name,
            brand=brand_str,
            category=cat_str,
            description=desc,
            price=price,
            original_price=orig_price,
            currency=str(raw.get("currency") or "VND").upper()[:10],
            capacity_liter=cap_val,
            power_watt=power_val,
            product_images=images,
            specifications=specs,
            availability_status=avail,
            last_synced_at=now if norm_source in ("shopee_api", "external_api") else None,
            data_source=norm_source,
            data_verified_at=now if (verified or norm_source in ("shopee_api", "manual")) else None,
            shopee_shop_id=shop_id,
            shopee_item_id=item_id,
            shop_name=shop_name,
            product_type=str(raw.get("product_type") or inferred["product_type"]),
            technology=tech,
            warranty_months=int(raw["warranty_months"]) if raw.get("warranty_months") not in (None, "") else None,
            editorial_review=editorial,
            pros=pros,
            cons=cons,
            official_rating=rating_val,
            official_sold_count=sold_val,
            campaign_id=sanitize_text(str(raw.get("campaign_id") or "")),
            sub_id_1=sanitize_text(str(raw.get("sub_id_1") or "AirFryerViet")),
            badge_label=sanitize_text(
                str(raw.get("badge_label") or ("Phụ kiện nồi chiên" if inferred["is_accessory"] else ""))
            ),
            is_featured=bool(raw.get("is_featured", not inferred["is_accessory"])),
        )

    @staticmethod
    def find_existing_product(db: Session, rec: NormalizedProductRecord) -> Optional[Product]:
        if rec.product_id:
            found = db.query(Product).filter(Product.id == rec.product_id).first()
            if found:
                return found
        if rec.shopee_shop_id and rec.shopee_item_id:
            found = (
                db.query(Product)
                .filter(
                    Product.shopee_shop_id == rec.shopee_shop_id,
                    Product.shopee_item_id == rec.shopee_item_id,
                )
                .first()
            )
            if found:
                return found
        if rec.external_product_id:
            found = db.query(Product).filter(Product.external_product_id == rec.external_product_id).first()
            if found:
                return found
        if rec.source_url:
            link = db.query(AffiliateLink).filter(AffiliateLink.original_url == rec.source_url).first()
            if link and link.product:
                return link.product
        return None

    @staticmethod
    def upsert_to_db(
        db: Session,
        rec: NormalizedProductRecord,
        update_existing: bool = True,
        allow_overwrite_manual: bool = False,
        user_id: Optional[int] = None,
    ) -> Tuple[Product, str]:
        """
        Smart Sync Upsert:
        - Preserves Admin editorial content & manually locked fields against untrusted overwrites.
        - Tracks per-field provenance (source + updated_at) in field_provenance_json.
        - Logs ProductPriceHistory whenever price changes.
        """
        now = datetime.now(timezone.utc)
        now_iso = now.isoformat()
        existing = ProductDataNormalizer.find_existing_product(db, rec)

        # Resolve Brand
        brand_id: Optional[int] = None
        if rec.brand:
            b_slug = vietnamese_slugify(rec.brand)
            b_obj = db.query(Brand).filter((Brand.slug == b_slug) | (Brand.name.ilike(rec.brand))).first()
            if not b_obj:
                b_obj = Brand(name=rec.brand, slug=b_slug)
                db.add(b_obj)
                db.flush()
            brand_id = b_obj.id

        # Resolve Category
        cat_id: Optional[int] = None
        if rec.category:
            c_slug = vietnamese_slugify(rec.category)
            c_obj = (
                db.query(ProductCategory)
                .filter((ProductCategory.slug == rec.category) | (ProductCategory.slug == c_slug))
                .first()
            )
            if c_obj:
                cat_id = c_obj.id

        if existing and not update_existing:
            return existing, "skipped_duplicate"

        def _can_update_field(prov_map: Dict[str, Any], field_key: str) -> bool:
            if rec.data_source == "manual" or allow_overwrite_manual:
                return True
            prev = prov_map.get(field_key) or {}
            # Never overwrite manual Admin data with unverified CSV / external sync
            if prev.get("source") == "manual" and rec.data_source in ("csv", "external_api"):
                return False
            return True

        if existing:
            p = existing
            prov = dict(p.field_provenance_json or {})

            if rec.product_name and not rec.product_name.startswith("Sản phẩm #") and _can_update_field(prov, "product_name"):
                p.name = rec.product_name
                prov["product_name"] = {"source": rec.data_source, "updated_at": now_iso}

            if brand_id and _can_update_field(prov, "brand"):
                p.brand_id = brand_id
                prov["brand"] = {"source": rec.data_source, "updated_at": now_iso}

            if cat_id and _can_update_field(prov, "category"):
                p.category_id = cat_id
                prov["category"] = {"source": rec.data_source, "updated_at": now_iso}

            if rec.price is not None and rec.price > 0 and _can_update_field(prov, "price"):
                price_changed = p.current_price != rec.price
                p.current_price = rec.price
                if rec.original_price is not None:
                    p.original_price = rec.original_price
                p.price_updated_at = now
                prov["price"] = {"source": rec.data_source, "updated_at": now_iso}
                if price_changed:
                    db.add(
                        ProductPriceHistory(
                            product_id=p.id,
                            price=rec.price,
                            original_price=rec.original_price,
                            source=rec.data_source,
                        )
                    )

            if rec.capacity_liter is not None and _can_update_field(prov, "capacity_liter"):
                p.capacity_liters = rec.capacity_liter
                prov["capacity_liter"] = {"source": rec.data_source, "updated_at": now_iso}

            if rec.power_watt is not None and _can_update_field(prov, "power_watt"):
                p.power_watts = rec.power_watt
                prov["power_watt"] = {"source": rec.data_source, "updated_at": now_iso}

            if rec.description and (not p.short_description or _can_update_field(prov, "description")):
                p.short_description = rec.description
                prov["description"] = {"source": rec.data_source, "updated_at": now_iso}

            if rec.technology and not p.technology:
                p.technology = rec.technology
            if rec.shop_name:
                p.shopee_shop_name = rec.shop_name
            if rec.external_product_id and not p.external_product_id:
                p.external_product_id = rec.external_product_id
            if rec.source_url:
                p.source_url = rec.source_url
            p.availability_status = rec.availability_status
            if rec.data_verified_at:
                p.data_verified_at = rec.data_verified_at
            if rec.last_synced_at:
                p.last_synced_at = rec.last_synced_at

            # Never overwrite editorial review / pros / cons unless currently empty or manual edit!
            if rec.data_source == "manual":
                if rec.editorial_review:
                    p.editorial_review = rec.editorial_review
                if rec.pros:
                    p.pros_json = rec.pros
                if rec.cons:
                    p.cons_json = rec.cons
            else:
                if not p.editorial_review and rec.editorial_review:
                    p.editorial_review = rec.editorial_review
                if not p.pros_json and rec.pros:
                    p.pros_json = rec.pros
                if not p.cons_json and rec.cons:
                    p.cons_json = rec.cons

            # Images: only update if no manual override exists (unless manual source)
            if rec.product_images:
                has_manual_img = any(im.is_manual_override for im in p.images)
                if rec.data_source == "manual" or not has_manual_img:
                    db.query(ProductImage).filter(ProductImage.product_id == p.id).delete()
                    for idx, img_url in enumerate(rec.product_images):
                        db.add(
                            ProductImage(
                                product_id=p.id,
                                source_url=img_url,
                                thumbnail_path=img_url,
                                alt_text=p.name,
                                is_primary=(idx == 0),
                                sort_order=idx,
                                is_manual_override=(rec.data_source == "manual"),
                            )
                        )
                    prov["product_images"] = {"source": rec.data_source, "updated_at": now_iso}

            # Attributes: populate if empty or manual source
            if rec.specifications and (rec.data_source == "manual" or not p.attributes):
                db.query(ProductAttribute).filter(ProductAttribute.product_id == p.id).delete()
                for idx, sp in enumerate(rec.specifications):
                    db.add(
                        ProductAttribute(
                            product_id=p.id,
                            attr_key=f"spec_{idx}",
                            attr_label=sp["label"],
                            attr_value=sp["value"],
                            sort_order=idx,
                        )
                    )

            # Affiliate link update (with history)
            if rec.affiliate_url and is_valid_http_url(rec.affiliate_url):
                link = next((l for l in p.affiliate_links if l.is_primary), None) or (
                    p.affiliate_links[0] if p.affiliate_links else None
                )
                if link:
                    if link.affiliate_url != rec.affiliate_url and _can_update_field(prov, "affiliate_url"):
                        hist = list(link.link_history_json or [])
                        hist.insert(
                            0,
                            {
                                "old_affiliate_url": link.affiliate_url,
                                "new_affiliate_url": rec.affiliate_url,
                                "changed_at": now_iso,
                                "source": rec.data_source,
                            },
                        )
                        link.link_history_json = hist[:50]
                        link.affiliate_url = rec.affiliate_url
                        prov["affiliate_url"] = {"source": rec.data_source, "updated_at": now_iso}
                    if rec.source_url and is_valid_http_url(rec.source_url):
                        link.original_url = rec.source_url
                else:
                    db.add(
                        AffiliateLink(
                            product_id=p.id,
                            platform="shopee",
                            original_url=rec.source_url or rec.affiliate_url,
                            affiliate_url=rec.affiliate_url,
                            shopee_shop_id=rec.shopee_shop_id,
                            shopee_item_id=rec.shopee_item_id,
                            campaign_id=rec.campaign_id,
                            sub_id_1=rec.sub_id_1,
                            is_primary=True,
                            created_by=user_id,
                            updated_by=user_id,
                        )
                    )

            p.field_provenance_json = prov
            db.flush()
            return p, "updated"

        # CREATE NEW PRODUCT
        code, slug = _next_unique_code_and_slug(db, rec.product_name)
        prov = {
            "product_name": {"source": rec.data_source, "updated_at": now_iso},
        }
        if rec.price is not None:
            prov["price"] = {"source": rec.data_source, "updated_at": now_iso}
        if brand_id:
            prov["brand"] = {"source": rec.data_source, "updated_at": now_iso}
        if cat_id:
            prov["category"] = {"source": rec.data_source, "updated_at": now_iso}
        if rec.capacity_liter is not None:
            prov["capacity_liter"] = {"source": rec.data_source, "updated_at": now_iso}
        if rec.power_watt is not None:
            prov["power_watt"] = {"source": rec.data_source, "updated_at": now_iso}
        if rec.description:
            prov["description"] = {"source": rec.data_source, "updated_at": now_iso}
        if rec.product_images:
            prov["product_images"] = {"source": rec.data_source, "updated_at": now_iso}
        if rec.affiliate_url:
            prov["affiliate_url"] = {"source": rec.data_source, "updated_at": now_iso}

        p = Product(
            code=code,
            name=rec.product_name,
            slug=slug,
            external_product_id=rec.external_product_id,
            data_source=rec.data_source,
            source_url=rec.source_url,
            availability_status=rec.availability_status,
            data_verified_at=rec.data_verified_at,
            field_provenance_json=prov,
            shopee_shop_id=rec.shopee_shop_id,
            shopee_item_id=rec.shopee_item_id,
            shopee_shop_name=rec.shop_name,
            brand_id=brand_id,
            category_id=cat_id,
            status="active",
            product_type=rec.product_type,
            capacity_liters=rec.capacity_liter,
            power_watts=rec.power_watt,
            technology=rec.technology,
            warranty_months=rec.warranty_months,
            current_price=rec.price,
            original_price=rec.original_price,
            currency=rec.currency,
            price_updated_at=now if rec.price is not None else None,
            official_rating=rec.official_rating,
            official_sold_count=rec.official_sold_count,
            badge_label=rec.badge_label,
            short_description=rec.description,
            editorial_review=rec.editorial_review,
            pros_json=rec.pros,
            cons_json=rec.cons,
            is_featured=rec.is_featured,
            is_demo=False,
            sync_status="synced" if rec.data_source in ("shopee_api", "external_api") else "manual",
            last_synced_at=rec.last_synced_at,
        )
        db.add(p)
        db.flush()

        for idx, img_url in enumerate(rec.product_images):
            db.add(
                ProductImage(
                    product_id=p.id,
                    source_url=img_url,
                    thumbnail_path=img_url,
                    alt_text=p.name,
                    is_primary=(idx == 0),
                    sort_order=idx,
                    is_manual_override=(rec.data_source == "manual"),
                )
            )

        for idx, sp in enumerate(rec.specifications):
            db.add(
                ProductAttribute(
                    product_id=p.id,
                    attr_key=f"spec_{idx}",
                    attr_label=sp["label"],
                    attr_value=sp["value"],
                    sort_order=idx,
                )
            )

        if rec.affiliate_url and is_valid_http_url(rec.affiliate_url):
            db.add(
                AffiliateLink(
                    product_id=p.id,
                    platform="shopee",
                    original_url=rec.source_url or rec.affiliate_url,
                    affiliate_url=rec.affiliate_url,
                    shopee_shop_id=rec.shopee_shop_id,
                    shopee_item_id=rec.shopee_item_id,
                    campaign_id=rec.campaign_id,
                    sub_id_1=rec.sub_id_1,
                    link_status="active",
                    is_primary=True,
                    created_by=user_id,
                    updated_by=user_id,
                )
            )

        if rec.price is not None:
            db.add(
                ProductPriceHistory(
                    product_id=p.id,
                    price=rec.price,
                    original_price=rec.original_price,
                    source=rec.data_source,
                )
            )

        return p, "created"


# ==============================================================================
# 3. FOUR SOURCE ADAPTERS (FUTURE-PROOF ADAPTER INTERFACE)
# ==============================================================================
class BaseProductSourceAdapter(ABC):
    source_name: str = "manual"

    @abstractmethod
    def normalize_item(self, raw: Dict[str, Any]) -> NormalizedProductRecord:
        raise NotImplementedError


# A. ShopeeAffiliateAdapter
class ShopeeAffiliateAdapter(BaseProductSourceAdapter):
    source_name = "shopee_api"

    def normalize_item(self, raw: Dict[str, Any]) -> NormalizedProductRecord:
        mapped = {
            "external_product_id": f"shopee:{raw.get('shopId')}:{raw.get('itemId')}" if raw.get("itemId") else None,
            "shopee_shop_id": raw.get("shopId"),
            "shopee_item_id": raw.get("itemId"),
            "shop_name": raw.get("shopName") or "",
            "source_url": raw.get("productLink") or raw.get("url") or "",
            "affiliate_url": raw.get("offerLink") or raw.get("affiliate_url") or "",
            "product_name": raw.get("productName") or raw.get("name") or "",
            "price": raw.get("priceMin") or raw.get("price"),
            "original_price": raw.get("priceMax"),
            "product_images": [raw["imageUrl"]] if raw.get("imageUrl") else [],
            "official_rating": raw.get("ratingStar"),
            "official_sold_count": raw.get("sales"),
        }
        return ProductDataNormalizer.normalize(mapped, source=self.source_name, verified=True)

    def fetch_and_import_by_keyword(
        self,
        db: Session,
        keyword: str = "nồi chiên không dầu",
        limit: int = 10,
        update_existing: bool = True,
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        creds = get_shopee_credentials(db)
        if not creds["has_credentials"]:
            raise ValueError(
                "Chưa cấu hình Shopee Affiliate Open API. Vui lòng dùng chế độ Nhập thủ công (Manual Data) hoặc Excel/CSV Import."
            )
        client = ShopeeAffiliateClient(creds["app_id"], creds["api_secret"], creds["endpoint"])
        nodes = client.search_product_offers(keyword=keyword, limit=limit)
        created, updated, skipped = 0, 0, 0
        for node in nodes:
            rec = self.normalize_item(node)
            _, outcome = ProductDataNormalizer.upsert_to_db(db, rec, update_existing=update_existing, user_id=user_id)
            if outcome == "created":
                created += 1
            elif outcome == "updated":
                updated += 1
            else:
                skipped += 1
        db.commit()
        return {"source": self.source_name, "fetched": len(nodes), "created": created, "updated": updated, "skipped": skipped}


# B. ManualProductAdapter
class ManualProductAdapter(BaseProductSourceAdapter):
    source_name = "manual"

    def normalize_item(self, raw: Dict[str, Any]) -> NormalizedProductRecord:
        return ProductDataNormalizer.normalize(raw, source=self.source_name, verified=True)

    def save_manual_product(
        self,
        db: Session,
        payload: Dict[str, Any],
        user_id: Optional[int] = None,
    ) -> Tuple[Product, str]:
        aff_url = str(payload.get("affiliate_url") or "").strip()
        src_url = str(payload.get("source_url") or payload.get("original_url") or aff_url).strip()
        if aff_url and not is_valid_http_url(aff_url):
            raise ValueError("Affiliate URL không hợp lệ (bắt buộc http:// hoặc https://).")
        if src_url and not is_valid_http_url(src_url):
            raise ValueError("Original Product URL không hợp lệ.")
        rec = self.normalize_item({**payload, "source_url": src_url, "affiliate_url": aff_url})
        product, outcome = ProductDataNormalizer.upsert_to_db(
            db, rec, update_existing=True, allow_overwrite_manual=True, user_id=user_id
        )
        db.commit()
        db.refresh(product)
        return product, outcome


# C. CSVImportAdapter (CSV & Excel .xlsx with Column Mapping, Preview, Validation & Upsert)
STANDARD_IMPORT_FIELDS = [
    ("product_name", "Tên sản phẩm *"),
    ("affiliate_url", "Affiliate URL (Link rút gọn/ưu đãi) *"),
    ("source_url", "Link sản phẩm gốc (Original URL)"),
    ("external_product_id", "Mã SP ngoài / Mã Shopee"),
    ("price", "Giá bán hiện tại (VNĐ)"),
    ("original_price", "Giá gốc (VNĐ)"),
    ("brand", "Thương hiệu"),
    ("category", "Danh mục (slug)"),
    ("capacity_liter", "Dung tích (Lít)"),
    ("power_watt", "Công suất (W)"),
    ("image_url", "URL Hình ảnh"),
    ("description", "Mô tả sản phẩm"),
    ("shop_name", "Tên cửa hàng"),
    ("official_sold_count", "Lượt bán / Doanh thu"),
]

_HEADER_SYNONYMS: Dict[str, List[str]] = {
    "product_name": ["product_name", "name", "tên sản phẩm", "ten san pham", "title"],
    "affiliate_url": ["affiliate_url", "offer_link", "link ưu đãi", "liên kết ưu đãi", "short_link", "affiliate link"],
    "source_url": ["source_url", "url", "original_url", "shopee_url", "product_url", "link sản phẩm", "đường dẫn sản phẩm"],
    "external_product_id": ["external_product_id", "item_id", "shopee_item_id", "mã sản phẩm", "sku", "id"],
    "price": ["price", "current_price", "giá", "giá bán", "gia"],
    "original_price": ["original_price", "old_price", "giá gốc", "gia goc"],
    "brand": ["brand", "brand_name", "thương hiệu", "hãng"],
    "category": ["category", "category_slug", "danh mục"],
    "capacity_liter": ["capacity_liter", "capacity_liters", "capacity", "dung tích", "lít"],
    "power_watt": ["power_watt", "power_watts", "power", "công suất", "watt"],
    "image_url": ["image_url", "image", "product_image", "hình ảnh", "link ảnh"],
    "description": ["description", "short_description", "mô tả"],
    "shop_name": ["shop_name", "tên cửa hàng", "gian hàng"],
    "official_sold_count": ["official_sold_count", "sales", "sold", "doanh thu", "lượt bán"],
}


class CSVImportAdapter(BaseProductSourceAdapter):
    source_name = "csv"

    def normalize_item(self, raw: Dict[str, Any]) -> NormalizedProductRecord:
        return ProductDataNormalizer.normalize(raw, source=self.source_name, verified=False)

    @staticmethod
    def generate_template_bytes(fmt: str = "xlsx") -> Tuple[bytes, str, str]:
        headers = [f[0] for f in STANDARD_IMPORT_FIELDS]
        sample_row = [
            "Nồi chiên không dầu Philips Essential XL HD9280/90 6.2L",
            "https://s.shopee.vn/sample_hd9280",
            "https://shopee.vn/product/100001/928090999",
            "928090999",
            "2790000",
            "3690000",
            "Philips",
            "noi-chien-tu-2-3-trieu",
            "6.2",
            "2000",
            "https://example.com/images/philips-hd9280.jpg",
            "Nồi chiên không dầu giỏ kéo 6.2L công nghệ Rapid Air đáy sao biển.",
            "Philips Official Mall",
            "1200",
        ]
        if fmt == "csv":
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(headers)
            writer.writerow(sample_row)
            return (
                ("\ufeff" + buf.getvalue()).encode("utf-8"),
                "text/csv; charset=utf-8",
                "airfryer_viet_import_template.csv",
            )

        wb = Workbook()
        ws = wb.active
        ws.title = "Products_Import"
        ws.append(headers)
        ws.append(sample_row)
        out = io.BytesIO()
        wb.save(out)
        return (
            out.getvalue(),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "airfryer_viet_import_template.xlsx",
        )

    @staticmethod
    def parse_raw_spreadsheet(filename: str, raw_bytes: bytes) -> Tuple[List[str], List[Dict[str, str]]]:
        ext = (filename or "").lower()
        if ext.endswith(".xlsx"):
            wb = load_workbook(io.BytesIO(raw_bytes), read_only=True, data_only=True)
            ws = wb.active
            rows_iter = list(ws.iter_rows(values_only=True))
            if not rows_iter:
                return [], []
            headers = [str(h or "").strip() for h in rows_iter[0]]
            data_rows: List[Dict[str, str]] = []
            for r in rows_iter[1:]:
                if not r or all(cell is None or str(cell).strip() == "" for cell in r):
                    continue
                row_dict = {}
                for idx, h in enumerate(headers):
                    if h:
                        val = r[idx] if idx < len(r) else ""
                        row_dict[h] = "" if val is None else str(val).strip()
                data_rows.append(row_dict)
            return [h for h in headers if h], data_rows

        # Default CSV
        text = raw_bytes.decode("utf-8-sig", errors="replace")
        reader = csv.DictReader(io.StringIO(text))
        headers = [h.strip() for h in (reader.fieldnames or []) if h and h.strip()]
        data_rows = []
        for row in reader:
            cleaned = {(k or "").strip(): (v or "").strip() for k, v in row.items() if k and k.strip()}
            if any(cleaned.values()):
                data_rows.append(cleaned)
        return headers, data_rows

    @staticmethod
    def auto_suggest_mapping(headers: List[str]) -> Dict[str, str]:
        """Returns {standard_field: file_column_header}."""
        mapping: Dict[str, str] = {}
        lower_to_orig = {h.lower().strip(): h for h in headers}
        for std_field, synonyms in _HEADER_SYNONYMS.items():
            for syn in synonyms:
                if syn.lower() in lower_to_orig:
                    mapping[std_field] = lower_to_orig[syn.lower()]
                    break
        return mapping

    def _apply_mapping_and_validate_row(
        self,
        db: Session,
        row_num: int,
        raw_row: Dict[str, str],
        mapping: Dict[str, str],
        update_existing: bool,
    ) -> Tuple[Optional[NormalizedProductRecord], Dict[str, Any]]:
        mapped_input: Dict[str, Any] = {}
        for std_field, col_header in mapping.items():
            if col_header and col_header in raw_row:
                mapped_input[std_field] = raw_row[col_header]

        aff_url = str(mapped_input.get("affiliate_url") or "").strip()
        src_url = str(mapped_input.get("source_url") or "").strip()
        p_name = str(mapped_input.get("product_name") or "").strip()

        errors: List[str] = []
        if not aff_url and not src_url:
            errors.append("Thiếu cả Affiliate URL và Link sản phẩm gốc.")
        if aff_url and not is_valid_http_url(aff_url):
            errors.append(f"Affiliate URL không hợp lệ ({aff_url}).")
        if src_url and not is_valid_http_url(src_url):
            errors.append(f"Link sản phẩm gốc không hợp lệ ({src_url}).")
        if not p_name and not src_url:
            errors.append("Thiếu tên sản phẩm.")

        if errors:
            return None, {
                "row_number": row_num,
                "status": "error",
                "product_name": p_name or "(Trống)",
                "price": None,
                "affiliate_url": aff_url,
                "errors": errors,
            }

        rec = self.normalize_item(mapped_input)
        existing = ProductDataNormalizer.find_existing_product(db, rec)
        action_status = "will_create"
        if existing:
            action_status = "will_update" if update_existing else "duplicate_skip"

        return rec, {
            "row_number": row_num,
            "status": action_status,
            "existing_code": existing.code if existing else None,
            "product_name": rec.product_name,
            "brand": rec.brand,
            "category": rec.category,
            "price": rec.price,
            "capacity_liter": rec.capacity_liter,
            "power_watt": rec.power_watt,
            "affiliate_url": rec.affiliate_url,
            "errors": [],
        }

    def preview_spreadsheet(
        self,
        db: Session,
        filename: str,
        raw_bytes: bytes,
        custom_mapping: Optional[Dict[str, str]] = None,
        update_existing: bool = False,
    ) -> Dict[str, Any]:
        headers, rows = self.parse_raw_spreadsheet(filename, raw_bytes)
        mapping = custom_mapping if custom_mapping else self.auto_suggest_mapping(headers)

        preview_rows = []
        counts = {"total": len(rows), "will_create": 0, "will_update": 0, "duplicate_skip": 0, "error": 0}
        for idx, r in enumerate(rows, start=2):
            _, info = self._apply_mapping_and_validate_row(db, idx, r, mapping, update_existing)
            counts[info["status"]] = counts.get(info["status"], 0) + 1
            preview_rows.append(info)

        return {
            "filename": filename,
            "headers": headers,
            "suggested_mapping": mapping,
            "standard_fields": [{"key": k, "label": lbl} for k, lbl in STANDARD_IMPORT_FIELDS],
            "summary": counts,
            "preview_rows": preview_rows[:100],
        }

    def execute_spreadsheet_import(
        self,
        db: Session,
        filename: str,
        raw_bytes: bytes,
        custom_mapping: Optional[Dict[str, str]] = None,
        update_existing: bool = False,
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        headers, rows = self.parse_raw_spreadsheet(filename, raw_bytes)
        mapping = custom_mapping if custom_mapping else self.auto_suggest_mapping(headers)

        job = SyncJob(
            job_type="csv_xlsx_import",
            trigger_source="csv",
            status="running",
            total_items=len(rows),
            started_at=datetime.now(timezone.utc),
            triggered_by=user_id,
        )
        db.add(job)
        db.flush()

        created_list, updated_list, skipped_list, row_errors = [], [], [], []
        for idx, r in enumerate(rows, start=2):
            rec, info = self._apply_mapping_and_validate_row(db, idx, r, mapping, update_existing)
            if info["status"] == "error" or rec is None:
                job.failed_count += 1
                err_txt = f"Dòng {idx}: {'; '.join(info['errors'])}"
                row_errors.append({"row_number": idx, "errors": info["errors"]})
                db.add(SyncLog(sync_job_id=job.id, level="error", action="csv_row_error", message=err_txt))
                continue

            prod, outcome = ProductDataNormalizer.upsert_to_db(
                db, rec, update_existing=update_existing, allow_overwrite_manual=False, user_id=user_id
            )
            if outcome == "created":
                job.success_count += 1
                created_list.append({"row": idx, "code": prod.code, "name": prod.name, "price": prod.current_price})
                db.add(
                    SyncLog(
                        sync_job_id=job.id,
                        product_id=prod.id,
                        level="info",
                        action="csv_created",
                        message=f"Dòng {idx}: Tạo mới {prod.code} — {prod.name}",
                    )
                )
            elif outcome == "updated":
                job.success_count += 1
                updated_list.append({"row": idx, "code": prod.code, "name": prod.name, "price": prod.current_price})
                db.add(
                    SyncLog(
                        sync_job_id=job.id,
                        product_id=prod.id,
                        level="info",
                        action="csv_updated",
                        message=f"Dòng {idx}: Cập nhật {prod.code} — {prod.name}",
                    )
                )
            else:
                job.skipped_count += 1
                skipped_list.append({"row": idx, "code": prod.code, "name": prod.name})
                db.add(
                    SyncLog(
                        sync_job_id=job.id,
                        product_id=prod.id,
                        level="warning",
                        action="csv_duplicate_skip",
                        message=f"Dòng {idx}: Bỏ qua sản phẩm trùng {prod.code}",
                    )
                )

        job.finished_at = datetime.now(timezone.utc)
        job.status = "completed" if job.failed_count == 0 else ("partial_failed" if job.success_count > 0 else "failed")
        if row_errors:
            job.error_summary = f"{len(row_errors)} dòng gặp lỗi dữ liệu."
        db.commit()

        return {
            "job_id": job.id,
            "status": job.status,
            "total_rows": len(rows),
            "created_count": len(created_list),
            "updated_count": len(updated_list),
            "skipped_count": len(skipped_list),
            "error_count": len(row_errors),
            "created": created_list,
            "updated": updated_list,
            "skipped": skipped_list,
            "row_errors": row_errors,
        }


# D. ExternalDataAdapter (Configurable 3rd-Party Authorized Data Provider with Key Vault, Timeout & Retry)
FORBIDDEN_SCRAPE_HOSTS = {"shopee.vn", "www.shopee.vn"}


def get_external_api_config(db: Session) -> Dict[str, Any]:
    raw_json = _get_setting(db, "external_data_api_config", "{}")
    api_key = _get_setting(db, "external_data_api_key", "")
    try:
        cfg = json.loads(raw_json) if raw_json else {}
    except Exception:
        cfg = {}
    return {
        "provider_name": cfg.get("provider_name", ""),
        "endpoint_url": cfg.get("endpoint_url", ""),
        "auth_type": cfg.get("auth_type", "bearer"),  # bearer | header_key | query_key | none
        "auth_header_name": cfg.get("auth_header_name", "X-API-Key"),
        "has_api_key": bool(api_key),
        "masked_api_key": (f"{api_key[:3]}***{api_key[-3:]}" if len(api_key) > 6 else ("***" if api_key else "")),
        "api_key": api_key,
        "items_json_path": cfg.get("items_json_path", "items"),
        "timeout_seconds": int(cfg.get("timeout_seconds", 10)),
        "max_retries": int(cfg.get("max_retries", 2)),
        "usage_rights_confirmed": bool(cfg.get("usage_rights_confirmed", False)),
        "field_mapping": cfg.get(
            "field_mapping",
            {
                "external_product_id": "id",
                "product_name": "name",
                "price": "price",
                "original_price": "original_price",
                "brand": "brand",
                "capacity_liter": "capacity_liter",
                "power_watt": "power_watt",
                "image_url": "image_url",
                "source_url": "source_url",
                "affiliate_url": "affiliate_url",
                "description": "description",
            },
        ),
        "last_status": _get_setting(db, "external_data_api_status", "not_configured"),
        "last_sync_at": _get_setting(db, "external_data_api_last_sync", ""),
    }


def save_external_api_config(db: Session, payload: Dict[str, Any], user_id: Optional[int] = None) -> Dict[str, Any]:
    endpoint = str(payload.get("endpoint_url") or "").strip()
    if endpoint:
        if not is_valid_http_url(endpoint):
            raise ValueError("Endpoint External API phải là URL http/https hợp lệ.")
        host = (urlparse(endpoint).hostname or "").lower()
        if host in FORBIDDEN_SCRAPE_HOSTS:
            raise ValueError("Không được cấu hình External API trỏ trực tiếp vào trang HTML Shopee trái phép.")

    clean_cfg = {
        "provider_name": sanitize_text(str(payload.get("provider_name") or "")),
        "endpoint_url": endpoint,
        "auth_type": payload.get("auth_type") if payload.get("auth_type") in ("bearer", "header_key", "query_key", "none") else "bearer",
        "auth_header_name": sanitize_text(str(payload.get("auth_header_name") or "X-API-Key")),
        "items_json_path": sanitize_text(str(payload.get("items_json_path") or "items")),
        "timeout_seconds": max(2, min(30, int(payload.get("timeout_seconds") or 10))),
        "max_retries": max(0, min(5, int(payload.get("max_retries") or 2))),
        "usage_rights_confirmed": bool(payload.get("usage_rights_confirmed", False)),
        "field_mapping": payload.get("field_mapping") or {},
    }
    _set_setting(db, "external_data_api_config", json.dumps(clean_cfg, ensure_ascii=False), group="external_api", user_id=user_id)
    new_key = str(payload.get("api_key") or "").strip()
    if new_key and "*" not in new_key:
        _set_setting(db, "external_data_api_key", new_key, group="external_api", encrypted=True, user_id=user_id)
    db.commit()
    return get_external_api_config(db)


class ExternalDataAdapter(BaseProductSourceAdapter):
    source_name = "external_api"

    def __init__(self, config: Dict[str, Any]):
        self.config = config

    def normalize_item(self, raw: Dict[str, Any]) -> NormalizedProductRecord:
        fmap: Dict[str, str] = self.config.get("field_mapping") or {}
        mapped: Dict[str, Any] = {}
        for target_field, src_key in fmap.items():
            if src_key and src_key in raw:
                mapped[target_field] = raw[src_key]
        # Fallback direct keys if not mapped
        for k in ("product_name", "name", "price", "affiliate_url", "source_url", "brand", "image_url", "external_product_id"):
            if k not in mapped and k in raw:
                mapped[k] = raw[k]
        return ProductDataNormalizer.normalize(mapped, source=self.source_name, verified=True)

    def fetch_remote_items(self) -> List[Dict[str, Any]]:
        endpoint = self.config.get("endpoint_url") or ""
        if not endpoint or not is_valid_http_url(endpoint):
            raise ValueError("Chưa cấu hình Endpoint URL hợp lệ cho External Data API.")
        if not self.config.get("usage_rights_confirmed"):
            raise PermissionError("Bạn cần tích xác nhận nguồn dữ liệu hợp pháp & có quyền sử dụng trước khi đồng bộ External API.")

        host = (urlparse(endpoint).hostname or "").lower()
        if host in FORBIDDEN_SCRAPE_HOSTS:
            raise PermissionError("Từ chối kết nối tới nguồn không được cấp phép.")

        headers: Dict[str, str] = {"Accept": "application/json"}
        params: Dict[str, str] = {}
        api_key = self.config.get("api_key") or ""
        auth_type = self.config.get("auth_type", "bearer")
        if api_key:
            if auth_type == "bearer":
                headers["Authorization"] = f"Bearer {api_key}"
            elif auth_type == "header_key":
                headers[self.config.get("auth_header_name") or "X-API-Key"] = api_key
            elif auth_type == "query_key":
                params["api_key"] = api_key

        timeout = float(self.config.get("timeout_seconds") or 10)
        retries = int(self.config.get("max_retries") or 2)

        last_err: Optional[Exception] = None
        payload_json: Any = None
        for attempt in range(retries + 1):
            try:
                with httpx.Client(timeout=timeout) as client:
                    resp = client.get(endpoint, headers=headers, params=params)
                if resp.status_code >= 400:
                    raise RuntimeError(f"HTTP {resp.status_code} từ External API: {resp.text[:200]}")
                payload_json = resp.json()
                last_err = None
                break
            except Exception as exc:
                last_err = exc
                if attempt < retries:
                    time.sleep(0.4 * (attempt + 1))

        if last_err is not None:
            raise last_err

        if isinstance(payload_json, list):
            return [x for x in payload_json if isinstance(x, dict)]

        path = (self.config.get("items_json_path") or "").strip()
        curr = payload_json
        if path and isinstance(curr, dict):
            for part in path.split("."):
                if isinstance(curr, dict) and part in curr:
                    curr = curr[part]
                else:
                    curr = []
                    break
        return [x for x in curr if isinstance(x, dict)] if isinstance(curr, list) else []

    def sync_to_db(self, db: Session, update_existing: bool = True, user_id: Optional[int] = None) -> Dict[str, Any]:
        job = SyncJob(
            job_type="external_api_sync",
            trigger_source="external_api",
            status="running",
            started_at=datetime.now(timezone.utc),
            triggered_by=user_id,
        )
        db.add(job)
        db.flush()

        try:
            items = self.fetch_remote_items()
            job.total_items = len(items)
            created, updated, skipped = 0, 0, 0
            for raw_item in items:
                rec = self.normalize_item(raw_item)
                prod, outcome = ProductDataNormalizer.upsert_to_db(
                    db, rec, update_existing=update_existing, allow_overwrite_manual=False, user_id=user_id
                )
                if outcome == "created":
                    created += 1
                    job.success_count += 1
                elif outcome == "updated":
                    updated += 1
                    job.success_count += 1
                else:
                    skipped += 1
                    job.skipped_count += 1
                db.add(
                    SyncLog(
                        sync_job_id=job.id,
                        product_id=prod.id,
                        level="info",
                        action=f"external_{outcome}",
                        message=f"[{self.config.get('provider_name') or 'ExternalAPI'}] {outcome}: {prod.code} — {prod.name}",
                    )
                )

            now_iso = datetime.now(timezone.utc).isoformat()
            _set_setting(db, "external_data_api_status", "connected", group="external_api", user_id=user_id)
            _set_setting(db, "external_data_api_last_sync", now_iso, group="external_api", user_id=user_id)
            job.status = "completed"
            job.finished_at = datetime.now(timezone.utc)
            db.commit()
            return {"job_id": job.id, "fetched": len(items), "created": created, "updated": updated, "skipped": skipped}
        except Exception as exc:
            job.status = "failed"
            job.failed_count = 1
            job.error_summary = str(exc)
            job.finished_at = datetime.now(timezone.utc)
            _set_setting(db, "external_data_api_status", "error", group="external_api", user_id=user_id)
            db.add(SyncLog(sync_job_id=job.id, level="error", action="external_sync_error", message=str(exc)))
            db.commit()
            raise
