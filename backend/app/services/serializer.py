from typing import Any, Dict, Optional
from sqlalchemy.orm import Session

from app.models.entities import AffiliateLink, Article, Banner, Brand, Product, ProductCategory
from app.services.affiliate_service import get_primary_affiliate_link
from app.services.seo_service import build_article_seo_payload, build_product_seo_payload

DEFAULT_PLACEHOLDER_IMG = "/images/airfryer-placeholder.svg"


def serialize_brand(b: Optional[Brand]) -> Optional[Dict[str, Any]]:
    if not b:
        return None
    return {
        "id": b.id,
        "name": b.name,
        "slug": b.slug,
        "country": b.country,
        "logo_url": b.logo_url,
        "description": b.description,
        "is_featured": b.is_featured,
    }


def serialize_category(c: Optional[ProductCategory]) -> Optional[Dict[str, Any]]:
    if not c:
        return None
    return {
        "id": c.id,
        "name": c.name,
        "slug": c.slug,
        "description": c.description,
        "icon": c.icon,
        "filter_preset": c.filter_preset_json or {},
        "sort_order": c.sort_order,
        "is_active": c.is_active,
    }


def serialize_product_card(db: Session, p: Product) -> Dict[str, Any]:
    primary_img = next((im for im in p.images if im.is_primary), None) or (p.images[0] if p.images else None)
    img_url = (primary_img.thumbnail_path or primary_img.source_url) if primary_img else DEFAULT_PLACEHOLDER_IMG
    link = get_primary_affiliate_link(db, p.id)

    discount_pct: Optional[int] = None
    if p.current_price and p.original_price and p.original_price > p.current_price:
        discount_pct = round((1 - p.current_price / p.original_price) * 100)

    return {
        "id": p.id,
        "code": p.code,
        "name": p.name,
        "slug": p.slug,
        "status": p.status,
        "product_type": p.product_type,
        "brand": serialize_brand(p.brand),
        "category": serialize_category(p.category),
        "primary_image": img_url,
        "capacity_liters": p.capacity_liters,
        "power_watts": p.power_watts,
        "technology": p.technology,
        "warranty_months": p.warranty_months,
        "current_price": p.current_price,
        "original_price": p.original_price,
        "discount_percent": discount_pct,
        "currency": p.currency,
        "price_updated_at": p.price_updated_at.isoformat() if p.price_updated_at else None,
        "official_rating": p.official_rating,
        "official_sold_count": p.official_sold_count,
        "editorial_score": p.editorial_score,
        "badge_label": p.badge_label,
        "short_description": p.short_description,
        "pros": p.pros_json or [],
        "cons": p.cons_json or [],
        "is_featured": p.is_featured,
        "is_top_rated": p.is_top_rated,
        "is_demo": p.is_demo,
        "external_product_id": p.external_product_id,
        "data_source": p.data_source or "manual",
        "source_url": p.source_url or "",
        "availability_status": p.availability_status or "in_stock",
        "data_verified_at": p.data_verified_at.isoformat() if p.data_verified_at else None,
        "field_provenance": p.field_provenance_json or {},
        "sync_status": p.sync_status,
        "last_synced_at": p.last_synced_at.isoformat() if p.last_synced_at else None,
        "go_url": f"/go/{p.slug}",
        "has_affiliate_link": bool(link and link.affiliate_url),
        "click_count": link.click_count if link else 0,
    }


def serialize_product_detail(db: Session, p: Product, include_admin_fields: bool = False) -> Dict[str, Any]:
    card = serialize_product_card(db, p)
    link: Optional[AffiliateLink] = get_primary_affiliate_link(db, p.id)

    gallery = [
        {
            "id": im.id,
            "product_id": im.product_id,
            "image_url": im.source_url,
            "source_url": im.source_url,
            "thumbnail_url": im.thumbnail_path or im.source_url,
            "thumbnail_path": im.thumbnail_path or im.source_url,
            "alt_text": im.alt_text or p.name,
            "display_order": im.sort_order,
            "sort_order": im.sort_order,
            "is_primary": im.is_primary,
            "source": im.source or "admin_upload",
            "license_verified": bool(im.license_verified),
            "is_manual_override": im.is_manual_override,
            "status": im.status,
            "created_at": im.created_at.isoformat() if im.created_at else None,
            "updated_at": im.updated_at.isoformat() if im.updated_at else None,
        }
        for im in sorted(p.images, key=lambda x: (not x.is_primary, x.sort_order, x.id))
    ]
    if not gallery:
        gallery = [
            {
                "id": 0,
                "product_id": p.id,
                "image_url": DEFAULT_PLACEHOLDER_IMG,
                "source_url": DEFAULT_PLACEHOLDER_IMG,
                "thumbnail_url": DEFAULT_PLACEHOLDER_IMG,
                "thumbnail_path": DEFAULT_PLACEHOLDER_IMG,
                "alt_text": p.name,
                "display_order": 0,
                "sort_order": 0,
                "is_primary": True,
                "source": "self_produced",
                "license_verified": True,
                "is_manual_override": False,
                "status": "ok",
                "created_at": None,
                "updated_at": None,
            }
        ]

    variants_list = [
        {
            "id": v.id,
            "product_id": v.product_id,
            "variant_name": v.variant_name,
            "variant_group": v.variant_group or "Phân loại",
            "sku_model": v.sku_model or "",
            "color": v.color or "",
            "capacity_liters": v.capacity_liters,
            "power_watts": v.power_watts,
            "price": v.price,
            "original_price": v.original_price,
            "image_url": v.image_url or "",
            "affiliate_url": v.affiliate_url or "",
            "availability_status": v.availability_status or "in_stock",
            "sort_order": v.sort_order,
            "is_default": bool(v.is_default),
        }
        for v in sorted(p.variants or [], key=lambda x: (x.sort_order, x.id))
    ]

    card.update(
        {
            "shopee_item_id": p.shopee_item_id,
            "shopee_shop_id": p.shopee_shop_id,
            "shopee_shop_name": p.shopee_shop_name,
            "model_code": p.model_code or "",
            "color": p.color or "",
            "usage_guide": p.usage_guide or "",
            "faqs": p.faq_json or [],
            "supplier_description": p.supplier_description,
            "editorial_review": p.editorial_review,
            "images": gallery,
            "variants": variants_list,
            "attributes": [
                {
                    "id": a.id,
                    "attr_key": a.attr_key,
                    "attr_label": a.attr_label,
                    "attr_value": a.attr_value,
                    "attr_unit": a.attr_unit,
                    "sort_order": a.sort_order,
                }
                for a in p.attributes
            ],
            "price_history": [
                {
                    "price": ph.price,
                    "original_price": ph.original_price,
                    "source": ph.source,
                    "recorded_at": ph.recorded_at.isoformat() if ph.recorded_at else None,
                }
                for ph in (p.price_history or [])[:20]
            ],
            "seo": build_product_seo_payload(db, p),
        }
    )

    if include_admin_fields:
        card["affiliate_link"] = (
            {
                "id": link.id,
                "original_url": link.original_url,
                "affiliate_url": link.affiliate_url,
                "campaign_id": link.campaign_id,
                "sub_id_1": link.sub_id_1,
                "sub_id_2": link.sub_id_2,
                "sub_id_3": link.sub_id_3,
                "link_status": link.link_status,
                "click_count": link.click_count,
                "link_history": link.link_history_json or [],
            }
            if link
            else None
        )
    return card


def serialize_article(db: Session, a: Article, include_content: bool = False) -> Dict[str, Any]:
    prefix = "review" if a.article_type == "review" else ("cong-thuc" if a.article_type == "recipe" else "blog")
    data: Dict[str, Any] = {
        "id": a.id,
        "title": a.title,
        "slug": a.slug,
        "url_path": f"/{prefix}/{a.slug}",
        "excerpt": a.excerpt,
        "cover_image": a.cover_image or "/images/article-placeholder.svg",
        "article_type": a.article_type,
        "status": a.status,
        "is_ai_generated": a.is_ai_generated,
        "is_featured": a.is_featured,
        "is_demo": a.is_demo,
        "category": {"id": a.category.id, "name": a.category.name, "slug": a.category.slug} if a.category else None,
        "author_name": a.author.full_name if a.author else "Ban biên tập AirFryer Việt",
        "published_at": a.published_at.isoformat() if a.published_at else None,
        "updated_at": a.updated_at.isoformat() if a.updated_at else None,
        "recipe_meta": a.recipe_meta_json or {},
    }
    if include_content:
        data["content_markdown"] = a.content_markdown
        data["faq_items"] = a.faq_items_json or []
        data["related_product_ids"] = a.related_product_ids_json or []
        data["seo"] = build_article_seo_payload(db, a)
    return data


def serialize_banner(b: Banner) -> Dict[str, Any]:
    return {
        "id": b.id,
        "title": b.title,
        "subtitle": b.subtitle,
        "badge_text": b.badge_text,
        "image_url": b.image_url or "/images/hero-airfryer-editorial.svg",
        "cta_primary_label": b.cta_primary_label,
        "cta_primary_url": b.cta_primary_url,
        "cta_secondary_label": b.cta_secondary_label,
        "cta_secondary_url": b.cta_secondary_url,
        "placement": b.placement,
        "sort_order": b.sort_order,
        "is_active": b.is_active,
    }
