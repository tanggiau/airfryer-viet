from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.entities import Article, Brand, Product, ProductCategory, SeoMetadata


def upsert_seo_metadata(
    db: Session,
    entity_type: str,
    entity_id: int,
    data: Dict[str, Any],
    page_key: str = "",
) -> SeoMetadata:
    row = (
        db.query(SeoMetadata)
        .filter(SeoMetadata.entity_type == entity_type, SeoMetadata.entity_id == entity_id)
        .first()
    )
    if not row:
        row = SeoMetadata(entity_type=entity_type, entity_id=entity_id, page_key=page_key)
        db.add(row)

    for field in (
        "meta_title",
        "meta_description",
        "canonical_url",
        "og_title",
        "og_description",
        "og_image",
        "robots_directive",
        "focus_keyword",
        "schema_type",
    ):
        if field in data and data[field] is not None:
            setattr(row, field, str(data[field]).strip())
    if "schema_json" in data and isinstance(data["schema_json"], dict):
        row.schema_json = data["schema_json"]
    return row


def get_seo_for_entity(db: Session, entity_type: str, entity_id: int) -> Optional[SeoMetadata]:
    return (
        db.query(SeoMetadata)
        .filter(SeoMetadata.entity_type == entity_type, SeoMetadata.entity_id == entity_id)
        .first()
    )


def build_product_seo_payload(db: Session, product: Product) -> Dict[str, Any]:
    site = settings.NEXT_PUBLIC_SITE_URL.rstrip("/")
    custom = get_seo_for_entity(db, "product", product.id)
    brand_name = product.brand.name if product.brand else "Chính hãng"
    cap_txt = f" {product.capacity_liters:g}L" if product.capacity_liters else ""

    default_title = f"{product.name}{cap_txt} — Đánh giá, Thông số & Giá tốt nhất | AirFryer Việt"
    default_desc = (
        product.short_description
        or f"Xem thông số kỹ thuật, ưu nhược điểm và giá cập nhật mới nhất của {product.name} ({brand_name}) tại AirFryer Việt."
    )[:300]
    canonical = (custom.canonical_url if custom and custom.canonical_url else f"{site}/san-pham/{product.slug}")
    primary_img = next((im.source_url for im in product.images if im.is_primary), "") or (
        product.images[0].source_url if product.images else f"{site}/images/airfryer-placeholder.svg"
    )
    if primary_img.startswith("/"):
        primary_img_abs = f"{site}{primary_img}"
    else:
        primary_img_abs = primary_img

    # Truthful Schema.org Product JSON-LD (never fabricates ratings or certifications!)
    schema: Dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": product.name,
        "sku": product.code,
        "image": [primary_img_abs],
        "description": default_desc,
        "brand": {"@type": "Brand", "name": brand_name},
    }
    if product.current_price is not None:
        schema["offers"] = {
            "@type": "Offer",
            "url": canonical,
            "priceCurrency": product.currency or "VND",
            "price": product.current_price,
            "availability": "https://schema.org/InStock" if product.status == "active" else "https://schema.org/Discontinued",
        }
    if product.official_rating and product.official_sold_count and product.official_sold_count > 0:
        schema["aggregateRating"] = {
            "@type": "AggregateRating",
            "ratingValue": product.official_rating,
            "reviewCount": product.official_sold_count,
            "bestRating": 5,
            "worstRating": 1,
        }

    return {
        "meta_title": (custom.meta_title if custom and custom.meta_title else default_title),
        "meta_description": (custom.meta_description if custom and custom.meta_description else default_desc),
        "canonical_url": canonical,
        "og_title": (custom.og_title if custom and custom.og_title else default_title),
        "og_description": (custom.og_description if custom and custom.og_description else default_desc),
        "og_image": (custom.og_image if custom and custom.og_image else primary_img_abs),
        "robots_directive": (custom.robots_directive if custom and custom.robots_directive else "index,follow"),
        "focus_keyword": (custom.focus_keyword if custom else ""),
        "schema_json": schema,
    }


def build_article_seo_payload(db: Session, article: Article) -> Dict[str, Any]:
    site = settings.NEXT_PUBLIC_SITE_URL.rstrip("/")
    custom = get_seo_for_entity(db, "article", article.id)

    if article.article_type == "review":
        route_prefix = "review"
        schema_type = "Article"
    elif article.article_type == "recipe":
        route_prefix = "cong-thuc"
        schema_type = "Recipe"
    else:
        route_prefix = "blog"
        schema_type = "Article"

    canonical = (custom.canonical_url if custom and custom.canonical_url else f"{site}/{route_prefix}/{article.slug}")
    title = (custom.meta_title if custom and custom.meta_title else f"{article.title} | AirFryer Việt")
    desc = (custom.meta_description if custom and custom.meta_description else (article.excerpt or article.title)[:300])

    schema: Dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": schema_type,
        "headline": article.title,
        "name": article.title,
        "description": desc,
        "mainEntityOfPage": canonical,
        "publisher": {"@type": "Organization", "name": "AirFryer Việt"},
    }
    if article.published_at:
        schema["datePublished"] = article.published_at.isoformat()
    if article.updated_at:
        schema["dateModified"] = article.updated_at.isoformat()

    faq_schema: Optional[Dict[str, Any]] = None
    if article.faq_items_json:
        faq_schema = {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": item.get("question", ""),
                    "acceptedAnswer": {"@type": "Answer", "text": item.get("answer", "")},
                }
                for item in article.faq_items_json
                if item.get("question") and item.get("answer")
            ],
        }

    return {
        "meta_title": title,
        "meta_description": desc,
        "canonical_url": canonical,
        "og_title": (custom.og_title if custom and custom.og_title else title),
        "og_description": (custom.og_description if custom and custom.og_description else desc),
        "og_image": (custom.og_image if custom and custom.og_image else article.cover_image),
        "robots_directive": (custom.robots_directive if custom and custom.robots_directive else "index,follow"),
        "focus_keyword": (custom.focus_keyword if custom else ""),
        "schema_json": schema,
        "faq_schema_json": faq_schema,
    }


def get_sitemap_entries(db: Session) -> List[Dict[str, Any]]:
    site = settings.NEXT_PUBLIC_SITE_URL.rstrip("/")
    entries: List[Dict[str, Any]] = [
        {"url": f"{site}/", "changefreq": "daily", "priority": 1.0},
        {"url": f"{site}/noi-chien-khong-dau", "changefreq": "daily", "priority": 0.9},
        {"url": f"{site}/so-sanh", "changefreq": "weekly", "priority": 0.8},
        {"url": f"{site}/blog", "changefreq": "daily", "priority": 0.85},
    ]

    for brand in db.query(Brand).all():
        entries.append(
            {"url": f"{site}/noi-chien-khong-dau/{brand.slug}", "changefreq": "weekly", "priority": 0.8}
        )

    for cat in db.query(ProductCategory).filter(ProductCategory.is_active.is_(True)).all():
        entries.append(
            {"url": f"{site}/noi-chien-khong-dau?category={cat.slug}", "changefreq": "weekly", "priority": 0.8}
        )

    for prod in db.query(Product).filter(Product.status == "active").all():
        entries.append(
            {
                "url": f"{site}/san-pham/{prod.slug}",
                "lastmod": (prod.updated_at or prod.created_at).isoformat(),
                "changefreq": "daily",
                "priority": 0.9,
            }
        )

    for art in db.query(Article).filter(Article.status == "published").all():
        prefix = "review" if art.article_type == "review" else ("cong-thuc" if art.article_type == "recipe" else "blog")
        entries.append(
            {
                "url": f"{site}/{prefix}/{art.slug}",
                "lastmod": (art.updated_at or art.created_at).isoformat(),
                "changefreq": "weekly",
                "priority": 0.75,
            }
        )
    return entries
