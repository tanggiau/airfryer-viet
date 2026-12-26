from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import enforce_rate_limit, get_client_ip
from app.core.database import get_db
from app.models.entities import Article, ArticleCategory, Banner, Brand, Product, ProductCategory, Setting
from app.schemas.api_schemas import ClickTrackInput
from app.services.affiliate_service import record_click_and_resolve_target
from app.services.seo_service import get_sitemap_entries
from app.services.serializer import (
    serialize_article,
    serialize_banner,
    serialize_brand,
    serialize_category,
    serialize_product_card,
    serialize_product_detail,
)

router = APIRouter()


@router.get("/api/v1/public/home")
def get_home_payload(db: Session = Depends(get_db)):
    banners = (
        db.query(Banner)
        .filter(Banner.is_active.is_(True), Banner.placement == "home_hero")
        .order_by(Banner.sort_order.asc())
        .all()
    )
    categories = (
        db.query(ProductCategory)
        .filter(ProductCategory.is_active.is_(True))
        .order_by(ProductCategory.sort_order.asc())
        .all()
    )
    brands = db.query(Brand).filter(Brand.is_featured.is_(True)).order_by(Brand.name.asc()).all()

    featured_products = (
        db.query(Product)
        .filter(Product.status == "active", Product.is_featured.is_(True))
        .order_by(Product.id.asc())
        .limit(8)
        .all()
    )
    if not featured_products:
        featured_products = db.query(Product).filter(Product.status == "active").limit(8).all()

    top_rated_products = (
        db.query(Product)
        .filter(Product.status == "active", Product.is_top_rated.is_(True))
        .order_by(Product.editorial_score.desc().nullslast(), Product.id.asc())
        .limit(4)
        .all()
    )

    compare_showcase = (
        db.query(Product)
        .filter(Product.status == "active")
        .order_by(Product.is_featured.desc(), Product.id.asc())
        .limit(4)
        .all()
    )

    buying_guides = (
        db.query(Article)
        .filter(Article.status == "published", Article.article_type.in_(["guide", "review", "brand_comparison", "tips", "cleaning"]))
        .order_by(Article.is_featured.desc(), Article.id.desc())
        .limit(4)
        .all()
    )

    recipes = (
        db.query(Article)
        .filter(Article.status == "published", Article.article_type == "recipe")
        .order_by(Article.id.desc())
        .limit(3)
        .all()
    )

    disclosure_row = db.query(Setting).filter(Setting.setting_key == "affiliate_disclosure").first()

    home_faqs = [
        {
            "question": "Nên chọn nồi chiên không dầu dung tích bao nhiêu lít cho gia đình 4 người?",
            "answer": "Gia đình 3–5 người nên ưu tiên nồi chiên giỏ kéo từ 5L – 6.5L hoặc lò chiên cửa kính 10L – 12L để xếp thực phẩm thoáng trên một mặt phẳng, giúp luồng khí đối lưu làm chín giòn đều mà không cần chia nhiều mẻ.",
        },
        {
            "question": "Giá sản phẩm trên AirFryer Việt được cập nhật như thế nào?",
            "answer": "Hệ thống tự động kiểm tra và đồng bộ dữ liệu theo chu kỳ cấu hình (mặc định mỗi 6 giờ với sản phẩm kết nối Shopee Affiliate Open API) và luôn hiển thị rõ thời điểm cập nhật gần nhất cạnh mức giá.",
        },
        {
            "question": "Nồi chiên không dầu hai ngăn khác gì nồi một ngăn truyền thống?",
            "answer": "Nồi hai ngăn có 2 giỏ chiên và 2 vùng nhiệt độc lập, cho phép nướng hai món có mức nhiệt và thời gian khác nhau cùng lúc (ví dụ cá hồi 180°C và khoai tây 200°C) mà không bị lẫn mùi.",
        },
        {
            "question": "Mua hàng qua nút 'Mua tại Shopee' trên AirFryer Việt có bị tăng giá không?",
            "answer": "Hoàn toàn không. Bạn mua trực tiếp trên ứng dụng hoặc website Shopee với đúng giá niêm yết và áp dụng đầy đủ mã giảm giá Shopee Mall. AirFryer Việt có thể nhận một khoản hoa hồng tiếp thị liên kết từ sàn để duy trì hoạt động đánh giá độc lập.",
        },
    ]

    return {
        "banners": [serialize_banner(b) for b in banners],
        "categories": [serialize_category(c) for c in categories],
        "brands": [serialize_brand(b) for b in brands],
        "featured_products": [serialize_product_card(db, p) for p in featured_products],
        "top_rated_products": [serialize_product_card(db, p) for p in top_rated_products],
        "comparison_products": [serialize_product_card(db, p) for p in compare_showcase],
        "buying_guides": [serialize_article(db, a) for a in buying_guides],
        "recipes": [serialize_article(db, a) for a in recipes],
        "faqs": home_faqs,
        "affiliate_disclosure": (
            disclosure_row.setting_value
            if disclosure_row
            else "AirFryer Việt sử dụng liên kết tiếp thị liên kết (Shopee Affiliate). Khi bạn mua sản phẩm qua liên kết trên website, chúng tôi có thể nhận hoa hồng mà không làm phát sinh thêm bất kỳ chi phí nào cho bạn."
        ),
    }


@router.get("/api/v1/public/categories")
def list_public_categories(db: Session = Depends(get_db)):
    cats = db.query(ProductCategory).filter(ProductCategory.is_active.is_(True)).order_by(ProductCategory.sort_order.asc()).all()
    return {"items": [serialize_category(c) for c in cats]}


@router.get("/api/v1/public/brands")
def list_public_brands(db: Session = Depends(get_db)):
    brands = db.query(Brand).order_by(Brand.name.asc()).all()
    return {"items": [serialize_brand(b) for b in brands]}


@router.get("/api/v1/public/products")
def list_public_products(
    brand: Optional[str] = None,
    category: Optional[str] = None,
    product_type: Optional[str] = None,
    min_price: Optional[int] = Query(default=None, ge=0),
    max_price: Optional[int] = Query(default=None, ge=0),
    min_capacity: Optional[float] = Query(default=None, ge=0),
    max_capacity: Optional[float] = Query(default=None, ge=0),
    min_power: Optional[int] = Query(default=None, ge=0),
    max_power: Optional[int] = Query(default=None, ge=0),
    q: Optional[str] = None,
    sort: str = "featured",  # featured | price_asc | price_desc | newest
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=24, ge=1, le=60),
    db: Session = Depends(get_db),
):
    query = db.query(Product).filter(Product.status == "active")

    active_category = None
    if category:
        active_category = db.query(ProductCategory).filter(ProductCategory.slug == category).first()
        if active_category:
            preset = active_category.filter_preset_json or {}
            if preset:
                if "min_price" in preset and min_price is None:
                    min_price = int(preset["min_price"])
                if "max_price" in preset and max_price is None:
                    max_price = int(preset["max_price"])
                if "min_capacity" in preset and min_capacity is None:
                    min_capacity = float(preset["min_capacity"])
                if "product_type" in preset and not product_type:
                    product_type = str(preset["product_type"])
            else:
                query = query.filter(Product.category_id == active_category.id)

    active_brand = None
    if brand:
        active_brand = db.query(Brand).filter(Brand.slug == brand).first()
        if active_brand:
            query = query.filter(Product.brand_id == active_brand.id)
        else:
            query = query.filter(Product.id == -1)

    if product_type:
        query = query.filter(Product.product_type == product_type)
    if min_price is not None:
        query = query.filter(Product.current_price >= min_price)
    if max_price is not None:
        query = query.filter(Product.current_price <= max_price)
    if min_capacity is not None:
        query = query.filter(Product.capacity_liters >= min_capacity)
    if max_capacity is not None:
        query = query.filter(Product.capacity_liters <= max_capacity)
    if min_power is not None:
        query = query.filter(Product.power_watts >= min_power)
    if max_power is not None:
        query = query.filter(Product.power_watts <= max_power)

    if q and q.strip():
        kw = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Product.name.ilike(kw),
                Product.code.ilike(kw),
                Product.technology.ilike(kw),
                Product.short_description.ilike(kw),
            )
        )

    total = query.count()

    if sort == "price_asc":
        query = query.order_by(Product.current_price.asc().nullslast(), Product.id.asc())
    elif sort == "price_desc":
        query = query.order_by(Product.current_price.desc().nullslast(), Product.id.asc())
    elif sort == "newest":
        query = query.order_by(Product.created_at.desc(), Product.id.desc())
    else:
        query = query.order_by(Product.is_featured.desc(), Product.is_top_rated.desc(), Product.id.asc())

    rows = query.offset((page - 1) * limit).limit(limit).all()
    return {
        "total": total,
        "page": page,
        "limit": limit,
        "active_category": serialize_category(active_category),
        "active_brand": serialize_brand(active_brand),
        "items": [serialize_product_card(db, p) for p in rows],
    }


@router.get("/api/v1/public/products/{slug}")
def get_public_product_detail(slug: str, db: Session = Depends(get_db)):
    product = (
        db.query(Product)
        .filter(Product.slug == slug, Product.status.in_(["active", "needs_review"]))
        .first()
    )
    if not product:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm.")

    # Similar products (same type or brand)
    similar = (
        db.query(Product)
        .filter(
            Product.status == "active",
            Product.id != product.id,
            or_(Product.product_type == product.product_type, Product.brand_id == product.brand_id),
        )
        .limit(4)
        .all()
    )

    # Same price segment (+/- 30%)
    same_segment = []
    if product.current_price:
        low = int(product.current_price * 0.7)
        high = int(product.current_price * 1.3)
        same_segment = (
            db.query(Product)
            .filter(
                Product.status == "active",
                Product.id != product.id,
                Product.current_price >= low,
                Product.current_price <= high,
            )
            .limit(4)
            .all()
        )

    detail = serialize_product_detail(db, product)
    detail["similar_products"] = [serialize_product_card(db, s) for s in similar]
    detail["same_segment_products"] = [serialize_product_card(db, s) for s in same_segment]
    return detail


@router.get("/api/v1/public/compare")
def compare_public_products(
    ids: str = Query(default="", description="Danh sách ID hoặc slug cách nhau bằng dấu phẩy (2-4 sản phẩm)"),
    db: Session = Depends(get_db),
):
    tokens = [t.strip() for t in ids.split(",") if t.strip()][:4]
    if not tokens:
        default_prods = db.query(Product).filter(Product.status == "active").order_by(Product.is_featured.desc()).limit(3).all()
        return {"items": [serialize_product_detail(db, p) for p in default_prods]}

    num_ids = [int(t) for t in tokens if t.isdigit()]
    slugs = [t for t in tokens if not t.isdigit()]

    conds = []
    if num_ids:
        conds.append(Product.id.in_(num_ids))
    if slugs:
        conds.append(Product.slug.in_(slugs))

    prods = db.query(Product).filter(Product.status == "active", or_(*conds)).limit(4).all() if conds else []
    return {"items": [serialize_product_detail(db, p) for p in prods]}


@router.get("/api/v1/public/articles")
def list_public_articles(
    category: Optional[str] = None,
    article_type: Optional[str] = None,
    q: Optional[str] = None,
    limit: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
):
    query = db.query(Article).filter(Article.status == "published")
    if category:
        cat = db.query(ArticleCategory).filter(ArticleCategory.slug == category).first()
        if cat:
            query = query.filter(Article.category_id == cat.id)
        else:
            query = query.filter(Article.id == -1)
    if article_type:
        query = query.filter(Article.article_type == article_type)
    if q and q.strip():
        kw = f"%{q.strip()}%"
        query = query.filter(or_(Article.title.ilike(kw), Article.excerpt.ilike(kw)))

    items = query.order_by(Article.is_featured.desc(), Article.id.desc()).limit(limit).all()
    cats = db.query(ArticleCategory).order_by(ArticleCategory.sort_order.asc()).all()
    return {
        "categories": [{"id": c.id, "name": c.name, "slug": c.slug, "description": c.description} for c in cats],
        "items": [serialize_article(db, a) for a in items],
    }


@router.get("/api/v1/public/articles/{slug}")
def get_public_article_detail(slug: str, db: Session = Depends(get_db)):
    art = db.query(Article).filter(Article.slug == slug, Article.status == "published").first()
    if not art:
        raise HTTPException(status_code=404, detail="Không tìm thấy bài viết.")
    data = serialize_article(db, art, include_content=True)
    rel_ids = art.related_product_ids_json or []
    rel_prods = db.query(Product).filter(Product.id.in_(rel_ids), Product.status == "active").all() if rel_ids else []
    if not rel_prods:
        rel_prods = db.query(Product).filter(Product.status == "active", Product.is_featured.is_(True)).limit(3).all()
    data["related_products"] = [serialize_product_card(db, p) for p in rel_prods]
    return data


@router.get("/api/v1/public/seo/sitemap-data")
def public_sitemap_data(db: Session = Depends(get_db)):
    return {"entries": get_sitemap_entries(db)}


@router.post("/api/v1/public/go/{slug}")
def api_resolve_and_track_click(
    slug: str,
    body: ClickTrackInput,
    request: Request,
    db: Session = Depends(get_db),
):
    enforce_rate_limit(request, "affiliate_click", max_requests=60, window_seconds=60)
    target_url, product = record_click_and_resolve_target(
        db=db,
        slug=slug,
        referrer=body.referrer or request.headers.get("referer", ""),
        cta_position=body.cta_position,
        utm_source=body.utm_source,
        utm_medium=body.utm_medium,
        utm_campaign=body.utm_campaign,
        sub_id=body.sub_id,
        user_agent=request.headers.get("user-agent", ""),
        client_ip=get_client_ip(request),
        variant_id=body.variant_id,
    )
    if not product:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm.")
    if not target_url:
        raise HTTPException(status_code=404, detail="Sản phẩm chưa có liên kết mua hàng hợp lệ.")
    return {"redirect_url": target_url, "product_slug": product.slug}


@router.get("/go/{slug}")
def direct_affiliate_redirect(
    slug: str,
    request: Request,
    pos: str = Query(default="direct_go"),
    sub_id: str = Query(default=""),
    utm_source: str = Query(default=""),
    utm_medium: str = Query(default=""),
    utm_campaign: str = Query(default=""),
    variant_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    enforce_rate_limit(request, "affiliate_click", max_requests=60, window_seconds=60)
    target_url, product = record_click_and_resolve_target(
        db=db,
        slug=slug,
        referrer=request.headers.get("referer", ""),
        cta_position=pos,
        utm_source=utm_source,
        utm_medium=utm_medium,
        utm_campaign=utm_campaign,
        sub_id=sub_id,
        user_agent=request.headers.get("user-agent", ""),
        client_ip=get_client_ip(request),
        variant_id=variant_id,
    )
    if not product or not target_url:
        raise HTTPException(status_code=404, detail="Liên kết mua hàng không tồn tại hoặc đang được cập nhật.")
    return RedirectResponse(url=target_url, status_code=302, headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow"})
