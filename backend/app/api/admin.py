from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, Response, UploadFile, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import (
    enforce_rate_limit,
    get_client_ip,
    get_current_user,
    require_admin,
    require_editor_or_admin,
)
from app.core.config import settings
from app.core.database import get_db
from app.core.security import anonymize_ip, create_access_token, sanitize_text, verify_password
from app.models.entities import (
    AffiliateClick,
    AffiliateLink,
    Article,
    ArticleCategory,
    AuditLog,
    Banner,
    Brand,
    Product,
    ProductAttribute,
    ProductCategory,
    ProductImage,
    ProductPriceHistory,
    SyncJob,
    SyncLog,
    User,
)
from app.schemas.api_schemas import (
    AIAssistRequest,
    AffiliateLinkUpdateRequest,
    ArticleCreateUpdate,
    BannerCreateUpdate,
    BrandCreateUpdate,
    BulkProductActionRequest,
    CategoryCreateUpdate,
    LoginRequest,
    ProductCreateUpdate,
    ShopeeBatchUrlImportRequest,
    ShopeeConfigInput,
    SyncScheduleUpdateRequest,
    SyncTriggerRequest,
    TokenResponse,
    UserOut,
)
from app.services.affiliate_service import get_primary_affiliate_link, update_affiliate_link
from app.services.ai_service import generate_grounded_ai_content
from app.services.analytics_service import get_admin_dashboard_overview
from app.services.media_service import save_uploaded_image_with_webp_thumb
from app.services.seo_service import upsert_seo_metadata
from app.services.serializer import (
    serialize_article,
    serialize_banner,
    serialize_brand,
    serialize_category,
    serialize_product_detail,
)
from app.services.shopee_service import (
    ShopeeAffiliateClient,
    _next_unique_code_and_slug,
    get_shopee_credentials,
    import_shopee_items,
    parse_csv_products,
    parse_shopee_url,
    save_shopee_credentials,
    test_and_record_shopee_connection,
)
from app.services.sync_service import (
    execute_sync_job,
    get_sync_schedule_config,
    retry_failed_sync_job,
    update_sync_schedule_config,
)
from app.utils.slugify import is_valid_http_url, vietnamese_slugify

router = APIRouter()


# ==============================================================================
# AUTHENTICATION
# ==============================================================================
@router.post("/api/v1/auth/login", response_model=TokenResponse)
def admin_login(body: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    enforce_rate_limit(request, "admin_login", max_requests=10, window_seconds=60)
    user = db.query(User).filter(User.email == body.email.lower().strip()).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email hoặc mật khẩu không chính xác.")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Tài khoản đã bị vô hiệu hóa.")

    role_name = user.role.name if user.role else "editor"
    token = create_access_token(subject=str(user.id), role=role_name)
    user.last_login_at = datetime.now(timezone.utc)

    db.add(
        AuditLog(
            user_id=user.id,
            action="login",
            entity_type="user",
            entity_id=user.id,
            ip_anon=anonymize_ip(get_client_ip(request)),
        )
    )
    db.commit()

    response.set_cookie(
        key="afv_admin_token",
        value=token,
        httponly=True,
        secure=settings.APP_ENV == "production",
        samesite="lax",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )

    return TokenResponse(
        access_token=token,
        user=UserOut(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            role_name=role_name,
            is_active=user.is_active,
        ),
    )


@router.post("/api/v1/auth/logout")
def admin_logout(response: Response):
    response.delete_cookie("afv_admin_token", path="/")
    return {"ok": True}


@router.get("/api/v1/auth/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        role_name=current_user.role.name if current_user.role else "editor",
        is_active=current_user.is_active,
    )


# ==============================================================================
# DASHBOARD OVERVIEW
# ==============================================================================
@router.get("/api/v1/admin/dashboard")
def admin_dashboard(db: Session = Depends(get_db), _user: User = Depends(require_editor_or_admin)):
    return get_admin_dashboard_overview(db)


# ==============================================================================
# PRODUCT MANAGEMENT & BULK ACTIONS
# ==============================================================================
@router.get("/api/v1/admin/products")
def admin_list_products(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    q: Optional[str] = None,
    db: Session = Depends(get_db),
    _user: User = Depends(require_editor_or_admin),
):
    query = db.query(Product)
    if status_filter:
        query = query.filter(Product.status == status_filter)
    if q and q.strip():
        kw = f"%{q.strip()}%"
        query = query.filter((Product.name.ilike(kw)) | (Product.code.ilike(kw)))
    items = query.order_by(Product.id.desc()).all()
    return {"items": [serialize_product_detail(db, p, include_admin_fields=True) for p in items]}


@router.post("/api/v1/admin/products", status_code=201)
def admin_create_product(
    body: ProductCreateUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_editor_or_admin),
):
    shop_id = (body.shopee_shop_id or "").strip() or None
    item_id = (body.shopee_item_id or "").strip() or None
    if not (shop_id and item_id) and body.original_url:
        p_shop, p_item, _ = parse_shopee_url(body.original_url)
        shop_id = shop_id or p_shop
        item_id = item_id or p_item

    if shop_id and item_id:
        dup = db.query(Product).filter(Product.shopee_shop_id == shop_id, Product.shopee_item_id == item_id).first()
        if dup:
            raise HTTPException(
                status_code=409,
                detail=f"Sản phẩm Shopee này đã tồn tại trên hệ thống ({dup.code} - {dup.name}).",
            )

    code, auto_slug = _next_unique_code_and_slug(db, body.name, body.code)
    slug = vietnamese_slugify(body.slug) if body.slug else auto_slug
    if db.query(Product).filter(Product.slug == slug).first():
        slug = auto_slug

    now = datetime.now(timezone.utc)
    p = Product(
        code=code,
        name=sanitize_text(body.name),
        slug=slug,
        shopee_item_id=item_id,
        shopee_shop_id=shop_id,
        shopee_shop_name=sanitize_text(body.shopee_shop_name),
        brand_id=body.brand_id,
        category_id=body.category_id,
        status=body.status if body.status in ("active", "draft", "hidden", "needs_review") else "active",
        product_type=body.product_type,
        capacity_liters=body.capacity_liters,
        power_watts=body.power_watts,
        technology=sanitize_text(body.technology),
        warranty_months=body.warranty_months,
        current_price=body.current_price,
        original_price=body.original_price,
        price_updated_at=now if body.current_price is not None else None,
        official_rating=body.official_rating,
        official_sold_count=body.official_sold_count,
        badge_label=sanitize_text(body.badge_label),
        short_description=sanitize_text(body.short_description),
        supplier_description=sanitize_text(body.supplier_description),
        editorial_review=sanitize_text(body.editorial_review),
        editorial_score=body.editorial_score,
        pros_json=[sanitize_text(x) for x in body.pros if x.strip()],
        cons_json=[sanitize_text(x) for x in body.cons if x.strip()],
        is_featured=body.is_featured,
        is_top_rated=body.is_top_rated,
        is_demo=body.is_demo,
        sync_status="manual",
    )
    db.add(p)
    db.flush()

    if body.images:
        for idx, im in enumerate(body.images):
            if im.source_url.strip():
                db.add(
                    ProductImage(
                        product_id=p.id,
                        source_url=im.source_url.strip(),
                        alt_text=sanitize_text(im.alt_text or p.name),
                        is_primary=(idx == 0) if not any(x.is_primary for x in body.images) else im.is_primary,
                        sort_order=idx,
                        is_manual_override=im.is_manual_override,
                    )
                )

    if body.attributes:
        for idx, attr in enumerate(body.attributes):
            db.add(
                ProductAttribute(
                    product_id=p.id,
                    attr_key=sanitize_text(attr.attr_key),
                    attr_label=sanitize_text(attr.attr_label),
                    attr_value=sanitize_text(attr.attr_value),
                    attr_unit=sanitize_text(attr.attr_unit),
                    sort_order=idx,
                )
            )

    orig_url = body.original_url.strip() or body.affiliate_url.strip()
    aff_url = body.affiliate_url.strip() or orig_url
    if aff_url:
        if not is_valid_http_url(aff_url):
            raise HTTPException(status_code=400, detail="Định dạng Affiliate URL không hợp lệ.")
        db.add(
            AffiliateLink(
                product_id=p.id,
                platform="shopee",
                original_url=orig_url,
                affiliate_url=aff_url,
                shopee_item_id=item_id,
                shopee_shop_id=shop_id,
                campaign_id=sanitize_text(body.campaign_id),
                sub_id_1=sanitize_text(body.sub_id_1 or "web"),
                is_primary=True,
                created_by=user.id,
                updated_by=user.id,
            )
        )

    if body.current_price is not None:
        db.add(ProductPriceHistory(product_id=p.id, price=body.current_price, original_price=body.original_price, source="manual"))

    if body.seo:
        upsert_seo_metadata(db, "product", p.id, body.seo.model_dump())

    db.add(
        AuditLog(
            user_id=user.id,
            action="create_product",
            entity_type="product",
            entity_id=p.id,
            after_json={"code": p.code, "name": p.name, "price": p.current_price},
            ip_anon=anonymize_ip(get_client_ip(request)),
        )
    )
    db.commit()
    db.refresh(p)
    return serialize_product_detail(db, p, include_admin_fields=True)


@router.put("/api/v1/admin/products/{product_id}")
def admin_update_product(
    product_id: int,
    body: ProductCreateUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_editor_or_admin),
):
    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm.")

    before = {"name": p.name, "price": p.current_price, "status": p.status}
    price_changed = body.current_price is not None and body.current_price != p.current_price

    p.name = sanitize_text(body.name)
    if body.slug and vietnamese_slugify(body.slug) != p.slug:
        candidate = vietnamese_slugify(body.slug)
        if not db.query(Product).filter(Product.slug == candidate, Product.id != p.id).first():
            p.slug = candidate
    p.brand_id = body.brand_id
    p.category_id = body.category_id
    p.status = body.status if body.status in ("active", "draft", "hidden", "needs_review") else p.status
    p.product_type = body.product_type
    p.capacity_liters = body.capacity_liters
    p.power_watts = body.power_watts
    p.technology = sanitize_text(body.technology)
    p.warranty_months = body.warranty_months
    if body.current_price is not None:
        p.current_price = body.current_price
        if price_changed:
            p.price_updated_at = datetime.now(timezone.utc)
            db.add(ProductPriceHistory(product_id=p.id, price=body.current_price, original_price=body.original_price, source="manual"))
    p.original_price = body.original_price
    p.official_rating = body.official_rating
    p.official_sold_count = body.official_sold_count
    p.badge_label = sanitize_text(body.badge_label)
    p.short_description = sanitize_text(body.short_description)
    p.supplier_description = sanitize_text(body.supplier_description)
    p.editorial_review = sanitize_text(body.editorial_review)
    p.editorial_score = body.editorial_score
    p.pros_json = [sanitize_text(x) for x in body.pros if x.strip()]
    p.cons_json = [sanitize_text(x) for x in body.cons if x.strip()]
    p.is_featured = body.is_featured
    p.is_top_rated = body.is_top_rated
    p.is_demo = body.is_demo

    if body.images is not None:
        db.query(ProductImage).filter(ProductImage.product_id == p.id).delete()
        for idx, im in enumerate(body.images):
            if im.source_url.strip():
                db.add(
                    ProductImage(
                        product_id=p.id,
                        source_url=im.source_url.strip(),
                        alt_text=sanitize_text(im.alt_text or p.name),
                        is_primary=(idx == 0) if not any(x.is_primary for x in body.images) else im.is_primary,
                        sort_order=idx,
                        is_manual_override=True,
                    )
                )

    if body.attributes is not None:
        db.query(ProductAttribute).filter(ProductAttribute.product_id == p.id).delete()
        for idx, attr in enumerate(body.attributes):
            db.add(
                ProductAttribute(
                    product_id=p.id,
                    attr_key=sanitize_text(attr.attr_key),
                    attr_label=sanitize_text(attr.attr_label),
                    attr_value=sanitize_text(attr.attr_value),
                    attr_unit=sanitize_text(attr.attr_unit),
                    sort_order=idx,
                )
            )

    if body.affiliate_url.strip():
        link = get_primary_affiliate_link(db, p.id)
        if link:
            update_affiliate_link(
                db=db,
                link_id=link.id,
                new_affiliate_url=body.affiliate_url.strip(),
                original_url=body.original_url.strip() or link.original_url,
                campaign_id=body.campaign_id,
                sub_id_1=body.sub_id_1,
                user_id=user.id,
                user_email=user.email,
                ip_addr=get_client_ip(request),
            )
        else:
            if not is_valid_http_url(body.affiliate_url.strip()):
                raise HTTPException(status_code=400, detail="Affiliate URL không hợp lệ.")
            db.add(
                AffiliateLink(
                    product_id=p.id,
                    platform="shopee",
                    original_url=body.original_url.strip() or body.affiliate_url.strip(),
                    affiliate_url=body.affiliate_url.strip(),
                    campaign_id=sanitize_text(body.campaign_id),
                    sub_id_1=sanitize_text(body.sub_id_1 or "web"),
                    is_primary=True,
                    created_by=user.id,
                    updated_by=user.id,
                )
            )

    if body.seo:
        upsert_seo_metadata(db, "product", p.id, body.seo.model_dump())

    db.add(
        AuditLog(
            user_id=user.id,
            action="update_product",
            entity_type="product",
            entity_id=p.id,
            before_json=before,
            after_json={"name": p.name, "price": p.current_price, "status": p.status},
            ip_anon=anonymize_ip(get_client_ip(request)),
        )
    )
    db.commit()
    db.refresh(p)
    return serialize_product_detail(db, p, include_admin_fields=True)


@router.put("/api/v1/admin/products/{product_id}/quick-image")
def admin_quick_update_product_image(
    product_id: int,
    body: dict,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_editor_or_admin),
):
    raw_url = str((body or {}).get("image_url") or "").strip()
    if not raw_url or not (is_valid_http_url(raw_url) or raw_url.startswith("/")):
        raise HTTPException(status_code=400, detail="URL hình ảnh không hợp lệ (bắt đầu bằng https:// hoặc /media/).")

    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm.")

    primary = next((im for im in p.images if im.is_primary), None) or (p.images[0] if p.images else None)
    old_url = primary.source_url if primary else ""
    if primary:
        primary.source_url = raw_url
        primary.thumbnail_path = raw_url
        primary.is_primary = True
        primary.is_manual_override = True
        primary.status = "ok"
    else:
        db.add(
            ProductImage(
                product_id=p.id,
                source_url=raw_url,
                thumbnail_path=raw_url,
                alt_text=p.name,
                is_primary=True,
                sort_order=0,
                is_manual_override=True,
            )
        )

    db.add(
        AuditLog(
            user_id=user.id,
            action="quick_update_image",
            entity_type="product",
            entity_id=p.id,
            before_json={"image_url": old_url},
            after_json={"image_url": raw_url},
            ip_anon=anonymize_ip(get_client_ip(request)),
        )
    )
    db.commit()
    return {"ok": True, "product_id": p.id, "image_url": raw_url}


@router.delete("/api/v1/admin/products/{product_id}")
def admin_delete_product(
    product_id: int,
    confirm: bool = Query(default=False),
    request: Request = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):
    if not confirm:
        raise HTTPException(status_code=400, detail="Thao tác xóa sản phẩm yêu cầu xác nhận rõ ràng (confirm=true).")
    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm.")
    snap = {"code": p.code, "name": p.name}
    db.delete(p)
    db.add(
        AuditLog(
            user_id=user.id,
            action="delete_product",
            entity_type="product",
            entity_id=product_id,
            before_json=snap,
            ip_anon=anonymize_ip(get_client_ip(request)) if request else "anon",
        )
    )
    db.commit()
    return {"ok": True, "deleted_id": product_id}


@router.post("/api/v1/admin/products/bulk")
def admin_bulk_product_action(
    body: BulkProductActionRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_editor_or_admin),
):
    prods = db.query(Product).filter(Product.id.in_(body.product_ids)).all()
    if not prods:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm nào trong danh sách đã chọn.")

    if body.action == "delete":
        if (user.role.name if user.role else "") != "admin":
            raise HTTPException(status_code=403, detail="Chỉ Admin mới được xóa hàng loạt.")
        if not body.confirm_delete:
            raise HTTPException(status_code=400, detail="Cần xác nhận confirm_delete=true trước khi xóa hàng loạt.")
        count = len(prods)
        for p in prods:
            db.delete(p)
    elif body.action == "activate":
        for p in prods:
            p.status = "active"
        count = len(prods)
    elif body.action == "hide":
        for p in prods:
            p.status = "hidden"
        count = len(prods)
    elif body.action == "feature":
        for p in prods:
            p.is_featured = True
        count = len(prods)
    elif body.action == "unfeature":
        for p in prods:
            p.is_featured = False
        count = len(prods)
    elif body.action == "assign_category" and body.category_id:
        for p in prods:
            p.category_id = body.category_id
        count = len(prods)
    elif body.action == "assign_brand" and body.brand_id:
        for p in prods:
            p.brand_id = body.brand_id
        count = len(prods)
    else:
        raise HTTPException(status_code=400, detail="Hành động hàng loạt không hợp lệ.")

    db.add(
        AuditLog(
            user_id=user.id,
            action=f"bulk_{body.action}",
            entity_type="product",
            after_json={"ids": body.product_ids, "count": count},
            ip_anon=anonymize_ip(get_client_ip(request)),
        )
    )
    db.commit()
    return {"ok": True, "affected": count}


# ==============================================================================
# MEDIA UPLOAD (WEBP THUMBNAIL)
# ==============================================================================
@router.post("/api/v1/admin/media/upload")
async def admin_upload_media(
    file: UploadFile = File(...),
    _user: User = Depends(require_editor_or_admin),
):
    raw = await file.read()
    try:
        res = save_uploaded_image_with_webp_thumb(file.filename or "image.jpg", raw)
        return res
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ==============================================================================
# SHOPEE AFFILIATE INTEGRATION & IMPORT
# ==============================================================================
@router.get("/api/v1/admin/shopee/config")
def admin_get_shopee_config(db: Session = Depends(get_db), _user: User = Depends(require_admin)):
    creds = get_shopee_credentials(db)
    # Never expose raw api_secret to frontend!
    return {
        "app_id": creds["app_id"],
        "masked_secret": creds["masked_secret"],
        "has_credentials": creds["has_credentials"],
        "endpoint": creds["endpoint"],
        "default_sub_id": creds["default_sub_id"],
        "auto_shortlink": creds["auto_shortlink"],
        "connection_status": creds["connection_status"],
        "last_checked_at": creds["last_checked_at"],
        "last_error": creds["last_error"],
    }


@router.put("/api/v1/admin/shopee/config")
def admin_save_shopee_config(
    body: ShopeeConfigInput,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):
    creds = save_shopee_credentials(
        db=db,
        app_id=body.app_id,
        api_secret=body.api_secret,
        endpoint=body.endpoint,
        default_sub_id=body.default_sub_id,
        auto_shortlink=body.auto_shortlink,
        user_id=user.id,
    )
    db.add(
        AuditLog(
            user_id=user.id,
            action="update_shopee_api_config",
            entity_type="setting",
            after_json={"app_id": creds["app_id"], "has_credentials": creds["has_credentials"]},
            ip_anon=anonymize_ip(get_client_ip(request)),
        )
    )
    db.commit()
    return {
        "app_id": creds["app_id"],
        "masked_secret": creds["masked_secret"],
        "has_credentials": creds["has_credentials"],
        "endpoint": creds["endpoint"],
        "default_sub_id": creds["default_sub_id"],
        "auto_shortlink": creds["auto_shortlink"],
        "connection_status": creds["connection_status"],
    }


@router.post("/api/v1/admin/shopee/test-connection")
def admin_test_shopee_connection(db: Session = Depends(get_db), user: User = Depends(require_admin)):
    return test_and_record_shopee_connection(db, user_id=user.id)


@router.get("/api/v1/admin/shopee/search")
def admin_search_shopee_offers(
    keyword: str = Query(default="nồi chiên không dầu"),
    page: int = Query(default=1, ge=1),
    db: Session = Depends(get_db),
    _user: User = Depends(require_editor_or_admin),
):
    creds = get_shopee_credentials(db)
    if not creds["has_credentials"]:
        raise HTTPException(
            status_code=400,
            detail="Chưa cấu hình Shopee Affiliate Open API. Hãy sử dụng chế độ Nhập URL Shopee hoặc Nhập CSV.",
        )
    client = ShopeeAffiliateClient(creds["app_id"], creds["api_secret"], creds["endpoint"])
    try:
        nodes = client.search_product_offers(keyword=keyword, page=page, limit=12)
        return {"items": nodes}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@router.post("/api/v1/admin/shopee/import-urls")
def admin_import_shopee_urls(
    body: ShopeeBatchUrlImportRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_editor_or_admin),
):
    items_payload = [it.model_dump() for it in body.items]
    for u in body.urls:
        if u.strip():
            items_payload.append({"url": u.strip(), "sub_id_1": body.sub_id_1})
    if not items_payload:
        raise HTTPException(status_code=400, detail="Vui lòng nhập ít nhất 1 URL sản phẩm Shopee.")

    return import_shopee_items(
        db=db,
        items=items_payload,
        default_category_id=body.default_category_id,
        sub_id_1=body.sub_id_1,
        user_id=user.id,
        trigger_source="import",
    )


@router.post("/api/v1/admin/shopee/import-csv")
async def admin_import_shopee_csv(
    file: UploadFile = File(...),
    default_category_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(require_editor_or_admin),
):
    raw = await file.read()
    rows = parse_csv_products(raw)
    if not rows:
        raise HTTPException(status_code=400, detail="File CSV trống hoặc thiếu cột 'url' / 'shopee_url'.")
    return import_shopee_items(
        db=db,
        items=rows,
        default_category_id=default_category_id,
        sub_id_1="csv_import",
        user_id=user.id,
        trigger_source="csv",
    )


# ==============================================================================
# SYNC MANAGEMENT
# ==============================================================================
@router.get("/api/v1/admin/sync/overview")
def admin_sync_overview(db: Session = Depends(get_db), _user: User = Depends(require_editor_or_admin)):
    sched = get_sync_schedule_config(db)
    products = db.query(Product).order_by(Product.last_synced_at.desc().nullslast(), Product.id.desc()).all()
    jobs = db.query(SyncJob).order_by(SyncJob.id.desc()).limit(25).all()
    return {
        "schedule": sched,
        "products": [
            {
                "id": p.id,
                "code": p.code,
                "name": p.name,
                "current_price": p.current_price,
                "price_updated_at": p.price_updated_at.isoformat() if p.price_updated_at else None,
                "last_synced_at": p.last_synced_at.isoformat() if p.last_synced_at else None,
                "sync_status": p.sync_status,
                "status": p.status,
                "shopee_item_id": p.shopee_item_id,
            }
            for p in products
        ],
        "recent_jobs": [
            {
                "id": j.id,
                "job_type": j.job_type,
                "trigger_source": j.trigger_source,
                "status": j.status,
                "total_items": j.total_items,
                "success_count": j.success_count,
                "failed_count": j.failed_count,
                "skipped_count": j.skipped_count,
                "started_at": j.started_at.isoformat() if j.started_at else None,
                "finished_at": j.finished_at.isoformat() if j.finished_at else None,
                "error_summary": j.error_summary,
            }
            for j in jobs
        ],
    }


@router.post("/api/v1/admin/sync/run")
def admin_trigger_sync(
    body: SyncTriggerRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_editor_or_admin),
):
    job = execute_sync_job(
        db=db,
        job_type=body.job_type,
        product_ids=body.product_ids or None,
        trigger_source="manual",
        user_id=user.id,
    )
    return {
        "job_id": job.id,
        "status": job.status,
        "total_items": job.total_items,
        "success_count": job.success_count,
        "failed_count": job.failed_count,
        "skipped_count": job.skipped_count,
        "error_summary": job.error_summary,
    }


@router.put("/api/v1/admin/sync/schedule")
def admin_update_sync_schedule(
    body: SyncScheduleUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):
    return update_sync_schedule_config(
        db=db,
        price_sync_hours=body.price_sync_hours,
        link_check_hours=body.link_check_hours,
        product_info_hours=body.product_info_hours,
        image_check_hours=body.image_check_hours,
        sync_paused=body.sync_paused,
        rate_limit_per_minute=body.rate_limit_per_minute,
        user_id=user.id,
    )


@router.get("/api/v1/admin/sync/logs")
def admin_get_sync_logs(
    job_id: Optional[int] = None,
    limit: int = Query(default=100, ge=1, le=300),
    db: Session = Depends(get_db),
    _user: User = Depends(require_editor_or_admin),
):
    query = db.query(SyncLog)
    if job_id:
        query = query.filter(SyncLog.sync_job_id == job_id)
    logs = query.order_by(SyncLog.id.desc()).limit(limit).all()
    return {
        "items": [
            {
                "id": lg.id,
                "sync_job_id": lg.sync_job_id,
                "product_id": lg.product_id,
                "level": lg.level,
                "action": lg.action,
                "old_data": lg.old_data_json,
                "new_data": lg.new_data_json,
                "message": lg.message,
                "duration_ms": lg.duration_ms,
                "created_at": lg.created_at.isoformat() if lg.created_at else None,
            }
            for lg in logs
        ]
    }


@router.post("/api/v1/admin/sync/retry/{job_id}")
def admin_retry_sync_job(job_id: int, db: Session = Depends(get_db), user: User = Depends(require_editor_or_admin)):
    try:
        job = retry_failed_sync_job(db, job_id=job_id, user_id=user.id)
        return {"job_id": job.id, "status": job.status}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# ==============================================================================
# AFFILIATE LINK MANAGEMENT & CLICK ANALYTICS
# ==============================================================================
@router.get("/api/v1/admin/affiliate/links")
def admin_list_affiliate_links(db: Session = Depends(get_db), _user: User = Depends(require_editor_or_admin)):
    links = db.query(AffiliateLink).order_by(AffiliateLink.click_count.desc(), AffiliateLink.id.desc()).all()
    return {
        "items": [
            {
                "id": l.id,
                "product_id": l.product_id,
                "product_code": l.product.code if l.product else "",
                "product_name": l.product.name if l.product else "",
                "product_slug": l.product.slug if l.product else "",
                "go_path": f"/go/{l.product.slug}" if l.product else "",
                "original_url": l.original_url,
                "affiliate_url": l.affiliate_url,
                "campaign_id": l.campaign_id,
                "sub_id_1": l.sub_id_1,
                "sub_id_2": l.sub_id_2,
                "sub_id_3": l.sub_id_3,
                "link_status": l.link_status,
                "click_count": l.click_count,
                "link_history": l.link_history_json or [],
                "updated_at": l.updated_at.isoformat() if l.updated_at else None,
            }
            for l in links
        ]
    }


@router.put("/api/v1/admin/affiliate/links/{link_id}")
def admin_edit_affiliate_link(
    link_id: int,
    body: AffiliateLinkUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_editor_or_admin),
):
    try:
        updated = update_affiliate_link(
            db=db,
            link_id=link_id,
            new_affiliate_url=body.affiliate_url,
            original_url=body.original_url,
            campaign_id=body.campaign_id,
            sub_id_1=body.sub_id_1,
            sub_id_2=body.sub_id_2,
            sub_id_3=body.sub_id_3,
            link_status=body.link_status,
            user_id=user.id,
            user_email=user.email,
            ip_addr=get_client_ip(request),
        )
        return {
            "id": updated.id,
            "affiliate_url": updated.affiliate_url,
            "original_url": updated.original_url,
            "campaign_id": updated.campaign_id,
            "sub_id_1": updated.sub_id_1,
            "link_status": updated.link_status,
            "link_history": updated.link_history_json,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/api/v1/admin/affiliate/analytics")
def admin_affiliate_analytics(db: Session = Depends(get_db), _user: User = Depends(require_editor_or_admin)):
    by_pos = (
        db.query(AffiliateClick.cta_position, func.count(AffiliateClick.id))
        .group_by(AffiliateClick.cta_position)
        .all()
    )
    by_sub = (
        db.query(AffiliateClick.sub_id, func.count(AffiliateClick.id))
        .group_by(AffiliateClick.sub_id)
        .order_by(func.count(AffiliateClick.id).desc())
        .limit(15)
        .all()
    )
    recent = db.query(AffiliateClick).order_by(AffiliateClick.id.desc()).limit(40).all()
    return {
        "by_cta_position": [{"position": pos or "unknown", "clicks": int(cnt)} for pos, cnt in by_pos],
        "by_sub_id": [{"sub_id": sub or "(mặc định)", "clicks": int(cnt)} for sub, cnt in by_sub],
        "recent_clicks": [
            {
                "id": c.id,
                "slug": c.slug,
                "cta_position": c.cta_position,
                "referrer": c.referrer,
                "sub_id": c.sub_id,
                "utm_campaign": c.utm_campaign,
                "device": c.user_agent_family,
                "clicked_at": c.clicked_at.isoformat() if c.clicked_at else None,
            }
            for c in recent
        ],
    }


# ==============================================================================
# CONTENT MANAGEMENT (ARTICLES, CATEGORIES, BRANDS, BANNERS) & AI ASSISTANT
# ==============================================================================
@router.get("/api/v1/admin/articles")
def admin_list_articles(db: Session = Depends(get_db), _user: User = Depends(require_editor_or_admin)):
    arts = db.query(Article).order_by(Article.id.desc()).all()
    cats = db.query(ArticleCategory).order_by(ArticleCategory.sort_order.asc()).all()
    return {
        "categories": [{"id": c.id, "name": c.name, "slug": c.slug} for c in cats],
        "items": [serialize_article(db, a, include_content=True) for a in arts],
    }


@router.post("/api/v1/admin/articles", status_code=201)
def admin_create_article(
    body: ArticleCreateUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_editor_or_admin),
):
    base_slug = vietnamese_slugify(body.slug or body.title)
    slug = base_slug
    idx = 2
    while db.query(Article).filter(Article.slug == slug).first():
        slug = f"{base_slug}-{idx}"
        idx += 1

    now = datetime.now(timezone.utc)
    art = Article(
        title=sanitize_text(body.title),
        slug=slug,
        excerpt=sanitize_text(body.excerpt),
        content_markdown=sanitize_text(body.content_markdown),
        cover_image=body.cover_image.strip(),
        category_id=body.category_id,
        article_type=body.article_type,
        status=body.status if body.status in ("draft", "pending_review", "published", "archived") else "draft",
        is_ai_generated=body.is_ai_generated,
        related_product_ids_json=body.related_product_ids,
        faq_items_json=body.faq_items,
        recipe_meta_json=body.recipe_meta,
        author_id=user.id,
        reviewed_by=user.id if body.status == "published" else None,
        published_at=now if body.status == "published" else None,
        is_featured=body.is_featured,
    )
    db.add(art)
    db.flush()
    if body.seo:
        upsert_seo_metadata(db, "article", art.id, body.seo.model_dump())
    db.commit()
    db.refresh(art)
    return serialize_article(db, art, include_content=True)


@router.put("/api/v1/admin/articles/{article_id}")
def admin_update_article(
    article_id: int,
    body: ArticleCreateUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_editor_or_admin),
):
    art = db.query(Article).filter(Article.id == article_id).first()
    if not art:
        raise HTTPException(status_code=404, detail="Không tìm thấy bài viết.")

    art.title = sanitize_text(body.title)
    if body.slug:
        cand = vietnamese_slugify(body.slug)
        if not db.query(Article).filter(Article.slug == cand, Article.id != art.id).first():
            art.slug = cand
    art.excerpt = sanitize_text(body.excerpt)
    art.content_markdown = sanitize_text(body.content_markdown)
    art.cover_image = body.cover_image.strip()
    art.category_id = body.category_id
    art.article_type = body.article_type
    if body.status in ("draft", "pending_review", "published", "archived"):
        if body.status == "published" and art.status != "published":
            art.published_at = datetime.now(timezone.utc)
            art.reviewed_by = user.id
        art.status = body.status
    art.related_product_ids_json = body.related_product_ids
    art.faq_items_json = body.faq_items
    art.recipe_meta_json = body.recipe_meta
    art.is_featured = body.is_featured

    if body.seo:
        upsert_seo_metadata(db, "article", art.id, body.seo.model_dump())
    db.commit()
    db.refresh(art)
    return serialize_article(db, art, include_content=True)


@router.delete("/api/v1/admin/articles/{article_id}")
def admin_delete_article(
    article_id: int,
    confirm: bool = Query(default=False),
    db: Session = Depends(get_db),
    _user: User = Depends(require_editor_or_admin),
):
    if not confirm:
        raise HTTPException(status_code=400, detail="Cần xác nhận confirm=true trước khi xóa bài viết.")
    art = db.query(Article).filter(Article.id == article_id).first()
    if not art:
        raise HTTPException(status_code=404, detail="Không tìm thấy bài viết.")
    db.delete(art)
    db.commit()
    return {"ok": True}


@router.post("/api/v1/admin/categories", status_code=201)
def admin_create_category(body: CategoryCreateUpdate, db: Session = Depends(get_db), _user: User = Depends(require_editor_or_admin)):
    slug = vietnamese_slugify(body.slug or body.name)
    if db.query(ProductCategory).filter(ProductCategory.slug == slug).first():
        raise HTTPException(status_code=409, detail="Slug danh mục đã tồn tại.")
    cat = ProductCategory(
        name=sanitize_text(body.name),
        slug=slug,
        description=sanitize_text(body.description),
        icon=body.icon,
        filter_preset_json=body.filter_preset,
        sort_order=body.sort_order,
        is_active=body.is_active,
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return serialize_category(cat)


@router.post("/api/v1/admin/brands", status_code=201)
def admin_create_brand(body: BrandCreateUpdate, db: Session = Depends(get_db), _user: User = Depends(require_editor_or_admin)):
    slug = vietnamese_slugify(body.slug or body.name)
    if db.query(Brand).filter(Brand.slug == slug).first():
        raise HTTPException(status_code=409, detail="Thương hiệu đã tồn tại.")
    b = Brand(
        name=sanitize_text(body.name),
        slug=slug,
        country=sanitize_text(body.country),
        logo_url=body.logo_url.strip(),
        description=sanitize_text(body.description),
        is_featured=body.is_featured,
    )
    db.add(b)
    db.commit()
    db.refresh(b)
    return serialize_brand(b)


@router.get("/api/v1/admin/banners")
def admin_list_banners(db: Session = Depends(get_db), _user: User = Depends(require_editor_or_admin)):
    rows = db.query(Banner).order_by(Banner.sort_order.asc()).all()
    return {"items": [serialize_banner(b) for b in rows]}


@router.post("/api/v1/admin/banners", status_code=201)
def admin_create_banner(body: BannerCreateUpdate, db: Session = Depends(get_db), _user: User = Depends(require_editor_or_admin)):
    b = Banner(**body.model_dump())
    db.add(b)
    db.commit()
    db.refresh(b)
    return serialize_banner(b)


@router.post("/api/v1/admin/ai/assist")
def admin_ai_content_assistant(
    body: AIAssistRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_editor_or_admin),
):
    return generate_grounded_ai_content(
        db=db,
        task=body.task,
        product_id=body.product_id,
        topic=body.topic,
        save_as_draft=body.save_as_draft,
        author_id=user.id,
    )


@router.get("/api/v1/admin/audit-logs")
def admin_audit_logs(db: Session = Depends(get_db), _user: User = Depends(require_admin)):
    logs = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(60).all()
    return {
        "items": [
            {
                "id": a.id,
                "user_id": a.user_id,
                "action": a.action,
                "entity_type": a.entity_type,
                "entity_id": a.entity_id,
                "before": a.before_json,
                "after": a.after_json,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in logs
        ]
    }


# ==============================================================================
# MULTI-SOURCE PRODUCT SYNC ENGINE ENDPOINTS (ADAPTERS A / B / C / D + PRICE HISTORY)
# ==============================================================================
@router.get("/api/v1/admin/import/template")
def admin_download_import_template(
    fmt: str = Query(default="xlsx", pattern="^(xlsx|csv)$"),
    _user: User = Depends(require_editor_or_admin),
):
    from app.services.multisource_engine import CSVImportAdapter

    raw_bytes, media_type, fname = CSVImportAdapter.generate_template_bytes(fmt=fmt)
    return Response(
        content=raw_bytes,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


@router.post("/api/v1/admin/import/preview")
async def admin_preview_spreadsheet_import(
    file: UploadFile = File(...),
    mapping_json: str = Query(default=""),
    update_existing: bool = Query(default=False),
    db: Session = Depends(get_db),
    _user: User = Depends(require_editor_or_admin),
):
    import json as _json
    from app.services.multisource_engine import CSVImportAdapter

    raw = await file.read()
    custom_map = None
    if mapping_json.strip():
        try:
            custom_map = _json.loads(mapping_json)
        except Exception:
            raise HTTPException(status_code=400, detail="Định dạng mapping_json không hợp lệ.")

    adapter = CSVImportAdapter()
    return adapter.preview_spreadsheet(
        db=db,
        filename=file.filename or "upload.csv",
        raw_bytes=raw,
        custom_mapping=custom_map,
        update_existing=update_existing,
    )


@router.post("/api/v1/admin/import/execute")
async def admin_execute_spreadsheet_import(
    file: UploadFile = File(...),
    mapping_json: str = Query(default=""),
    update_existing: bool = Query(default=False),
    db: Session = Depends(get_db),
    user: User = Depends(require_editor_or_admin),
):
    import json as _json
    from app.services.multisource_engine import CSVImportAdapter

    raw = await file.read()
    custom_map = None
    if mapping_json.strip():
        try:
            custom_map = _json.loads(mapping_json)
        except Exception:
            raise HTTPException(status_code=400, detail="Định dạng mapping_json không hợp lệ.")

    adapter = CSVImportAdapter()
    return adapter.execute_spreadsheet_import(
        db=db,
        filename=file.filename or "upload.csv",
        raw_bytes=raw,
        custom_mapping=custom_map,
        update_existing=update_existing,
        user_id=user.id,
    )


@router.post("/api/v1/admin/products/manual-adapter", status_code=201)
def admin_save_via_manual_adapter(
    body: dict,
    db: Session = Depends(get_db),
    user: User = Depends(require_editor_or_admin),
):
    from app.services.multisource_engine import ManualProductAdapter

    adapter = ManualProductAdapter()
    try:
        prod, outcome = adapter.save_manual_product(db=db, payload=body, user_id=user.id)
        return {"outcome": outcome, "product": serialize_product_detail(db, prod, include_admin_fields=True)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/api/v1/admin/products/{product_id}/verify")
def admin_mark_product_verified(
    product_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(require_editor_or_admin),
):
    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm.")
    p.data_verified_at = datetime.now(timezone.utc)
    db.commit()
    return {"ok": True, "product_id": p.id, "data_verified_at": p.data_verified_at.isoformat()}


@router.get("/api/v1/admin/external-api/config")
def admin_get_external_api_config(db: Session = Depends(get_db), _user: User = Depends(require_admin)):
    from app.services.multisource_engine import get_external_api_config

    cfg = get_external_api_config(db)
    cfg.pop("api_key", None)  # Never return raw key to client
    return cfg


@router.put("/api/v1/admin/external-api/config")
def admin_save_external_api_config(
    body: dict,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):
    from app.services.multisource_engine import save_external_api_config

    try:
        cfg = save_external_api_config(db=db, payload=body, user_id=user.id)
        cfg.pop("api_key", None)
        return cfg
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/api/v1/admin/external-api/sync")
def admin_run_external_api_sync(
    update_existing: bool = Query(default=True),
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):
    from app.services.multisource_engine import ExternalDataAdapter, get_external_api_config

    cfg = get_external_api_config(db)
    adapter = ExternalDataAdapter(cfg)
    try:
        return adapter.sync_to_db(db=db, update_existing=update_existing, user_id=user.id)
    except (ValueError, PermissionError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@router.get("/api/v1/admin/price-history")
def admin_list_price_history(
    product_id: Optional[int] = None,
    limit: int = Query(default=100, ge=1, le=300),
    db: Session = Depends(get_db),
    _user: User = Depends(require_editor_or_admin),
):
    query = db.query(ProductPriceHistory, Product).join(Product, Product.id == ProductPriceHistory.product_id)
    if product_id:
        query = query.filter(ProductPriceHistory.product_id == product_id)
    rows = query.order_by(ProductPriceHistory.recorded_at.desc(), ProductPriceHistory.id.desc()).limit(limit).all()
    return {
        "items": [
            {
                "id": ph.id,
                "product_id": p.id,
                "product_code": p.code,
                "product_name": p.name,
                "price": ph.price,
                "original_price": ph.original_price,
                "source": ph.source,
                "recorded_at": ph.recorded_at.isoformat() if ph.recorded_at else None,
            }
            for ph, p in rows
        ]
    }


@router.post("/api/v1/admin/affiliate/check-links")
def admin_verify_all_affiliate_links(
    db: Session = Depends(get_db),
    user: User = Depends(require_editor_or_admin),
):
    job = execute_sync_job(db=db, job_type="link_check", trigger_source="manual", user_id=user.id)
    broken = db.query(func.count(AffiliateLink.id)).filter(AffiliateLink.link_status != "active").scalar() or 0
    return {"job_id": job.id, "checked": job.total_items, "broken_count": broken}


# ==============================================================================
# GALLERY IMAGE DATA MANAGEMENT & PRODUCT VARIANTS ENDPOINTS
# ==============================================================================
ALLOWED_IMAGE_SOURCES = {"shopee_api", "admin_upload", "supplier_licensed", "self_produced"}


@router.get("/api/v1/admin/products/{product_id}/images")
def admin_list_product_images(
    product_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(require_editor_or_admin),
):
    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm.")
    detail = serialize_product_detail(db, p, include_admin_fields=True)
    return {"items": detail["images"]}


@router.post("/api/v1/admin/products/{product_id}/images", status_code=201)
def admin_add_product_image(
    product_id: int,
    body: dict,
    db: Session = Depends(get_db),
    _user: User = Depends(require_editor_or_admin),
):
    from app.schemas.api_schemas import GalleryImageCreateUpdate

    data = GalleryImageCreateUpdate(**body)
    img_url = data.image_url.strip()
    if not (is_valid_http_url(img_url) or img_url.startswith("/")):
        raise HTTPException(status_code=400, detail="URL hình ảnh không hợp lệ.")

    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm.")

    existing_imgs = db.query(ProductImage).filter(ProductImage.product_id == product_id).order_by(ProductImage.sort_order.asc()).all()
    next_order = data.display_order if data.display_order is not None else len(existing_imgs)
    make_primary = data.is_primary or (len(existing_imgs) == 0)

    if make_primary:
        for ex in existing_imgs:
            ex.is_primary = False

    src = data.source if data.source in ALLOWED_IMAGE_SOURCES else "admin_upload"
    new_img = ProductImage(
        product_id=product_id,
        source_url=img_url,
        thumbnail_path=(data.thumbnail_url.strip() or img_url),
        alt_text=sanitize_text(data.alt_text or p.name),
        sort_order=next_order,
        is_primary=make_primary,
        source=src,
        license_verified=data.license_verified,
        is_manual_override=True,
    )
    db.add(new_img)
    db.commit()
    db.refresh(p)
    return {"items": serialize_product_detail(db, p, include_admin_fields=True)["images"]}


@router.put("/api/v1/admin/products/{product_id}/images/reorder")
def admin_reorder_product_images(
    product_id: int,
    body: dict,
    db: Session = Depends(get_db),
    _user: User = Depends(require_editor_or_admin),
):
    from app.schemas.api_schemas import GalleryReorderRequest

    req = GalleryReorderRequest(**body)
    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm.")

    imgs = db.query(ProductImage).filter(ProductImage.product_id == product_id).all()
    img_map = {im.id: im for im in imgs}
    order_idx = 0
    for iid in req.image_ids:
        if iid in img_map:
            img_map[iid].sort_order = order_idx
            if order_idx == 0:
                # First dragged image becomes primary display photo automatically
                for other in imgs:
                    other.is_primary = False
                img_map[iid].is_primary = True
            order_idx += 1

    # Keep any unspecified images at the end
    for im in sorted(imgs, key=lambda x: x.sort_order):
        if im.id not in req.image_ids:
            im.sort_order = order_idx
            order_idx += 1

    db.commit()
    db.refresh(p)
    return {"items": serialize_product_detail(db, p, include_admin_fields=True)["images"]}


@router.put("/api/v1/admin/products/{product_id}/images/{image_id}")
def admin_update_product_image(
    product_id: int,
    image_id: int,
    body: dict,
    db: Session = Depends(get_db),
    _user: User = Depends(require_editor_or_admin),
):
    im = db.query(ProductImage).filter(ProductImage.id == image_id, ProductImage.product_id == product_id).first()
    if not im:
        raise HTTPException(status_code=404, detail="Không tìm thấy hình ảnh.")

    if "image_url" in body and body["image_url"]:
        u = str(body["image_url"]).strip()
        if not (is_valid_http_url(u) or u.startswith("/")):
            raise HTTPException(status_code=400, detail="URL hình ảnh không hợp lệ.")
        im.source_url = u
        if not body.get("thumbnail_url"):
            im.thumbnail_path = u
    if "thumbnail_url" in body and body["thumbnail_url"]:
        im.thumbnail_path = str(body["thumbnail_url"]).strip()
    if "alt_text" in body and body["alt_text"] is not None:
        im.alt_text = sanitize_text(str(body["alt_text"]))
    if "source" in body and body["source"] in ALLOWED_IMAGE_SOURCES:
        im.source = body["source"]
    if "license_verified" in body:
        im.license_verified = bool(body["license_verified"])
    if "display_order" in body and body["display_order"] is not None:
        im.sort_order = int(body["display_order"])
    if body.get("is_primary"):
        siblings = db.query(ProductImage).filter(ProductImage.product_id == product_id).all()
        for s in siblings:
            s.is_primary = (s.id == im.id)
        im.sort_order = 0

    im.is_manual_override = True
    im.updated_at = datetime.now(timezone.utc)
    db.commit()
    p = db.query(Product).filter(Product.id == product_id).first()
    return {"items": serialize_product_detail(db, p, include_admin_fields=True)["images"]}


@router.delete("/api/v1/admin/products/{product_id}/images/{image_id}")
def admin_delete_product_image(
    product_id: int,
    image_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(require_editor_or_admin),
):
    im = db.query(ProductImage).filter(ProductImage.id == image_id, ProductImage.product_id == product_id).first()
    if not im:
        raise HTTPException(status_code=404, detail="Không tìm thấy hình ảnh.")
    was_primary = im.is_primary
    db.delete(im)
    db.flush()
    remaining = (
        db.query(ProductImage)
        .filter(ProductImage.product_id == product_id)
        .order_by(ProductImage.sort_order.asc(), ProductImage.id.asc())
        .all()
    )
    if was_primary and remaining:
        remaining[0].is_primary = True
    for idx, r in enumerate(remaining):
        r.sort_order = idx
    db.commit()
    p = db.query(Product).filter(Product.id == product_id).first()
    return {"items": serialize_product_detail(db, p, include_admin_fields=True)["images"]}


@router.get("/api/v1/admin/products/{product_id}/variants")
def admin_list_product_variants(
    product_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(require_editor_or_admin),
):
    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm.")
    return {"items": serialize_product_detail(db, p, include_admin_fields=True)["variants"]}


@router.post("/api/v1/admin/products/{product_id}/variants", status_code=201)
def admin_create_product_variant(
    product_id: int,
    body: dict,
    db: Session = Depends(get_db),
    _user: User = Depends(require_editor_or_admin),
):
    from app.models.entities import ProductVariant
    from app.schemas.api_schemas import ProductVariantCreateUpdate

    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm.")

    data = ProductVariantCreateUpdate(**body)
    if data.affiliate_url and not is_valid_http_url(data.affiliate_url):
        raise HTTPException(status_code=400, detail="Affiliate URL của biến thể không hợp lệ.")

    if data.is_default:
        for ex in p.variants:
            ex.is_default = False

    v = ProductVariant(
        product_id=product_id,
        variant_name=sanitize_text(data.variant_name),
        variant_group=sanitize_text(data.variant_group or "Phân loại"),
        sku_model=sanitize_text(data.sku_model),
        color=sanitize_text(data.color),
        capacity_liters=data.capacity_liters,
        power_watts=data.power_watts,
        price=data.price,
        original_price=data.original_price,
        image_url=data.image_url.strip(),
        affiliate_url=data.affiliate_url.strip(),
        availability_status=data.availability_status if data.availability_status in ("in_stock", "out_of_stock", "unknown") else "in_stock",
        sort_order=data.sort_order,
        is_default=data.is_default,
    )
    db.add(v)
    db.commit()
    db.refresh(p)
    return {"items": serialize_product_detail(db, p, include_admin_fields=True)["variants"]}


@router.put("/api/v1/admin/products/{product_id}/variants/{variant_id}")
def admin_update_product_variant(
    product_id: int,
    variant_id: int,
    body: dict,
    db: Session = Depends(get_db),
    _user: User = Depends(require_editor_or_admin),
):
    from app.models.entities import ProductVariant
    from app.schemas.api_schemas import ProductVariantCreateUpdate

    v = db.query(ProductVariant).filter(ProductVariant.id == variant_id, ProductVariant.product_id == product_id).first()
    if not v:
        raise HTTPException(status_code=404, detail="Không tìm thấy biến thể sản phẩm.")

    data = ProductVariantCreateUpdate(**body)
    if data.is_default:
        siblings = db.query(ProductVariant).filter(ProductVariant.product_id == product_id).all()
        for s in siblings:
            s.is_default = (s.id == v.id)

    v.variant_name = sanitize_text(data.variant_name)
    v.variant_group = sanitize_text(data.variant_group or "Phân loại")
    v.sku_model = sanitize_text(data.sku_model)
    v.color = sanitize_text(data.color)
    v.capacity_liters = data.capacity_liters
    v.power_watts = data.power_watts
    v.price = data.price
    v.original_price = data.original_price
    v.image_url = data.image_url.strip()
    v.affiliate_url = data.affiliate_url.strip()
    v.availability_status = data.availability_status if data.availability_status in ("in_stock", "out_of_stock", "unknown") else "in_stock"
    v.sort_order = data.sort_order
    v.is_default = data.is_default
    v.updated_at = datetime.now(timezone.utc)
    db.commit()

    p = db.query(Product).filter(Product.id == product_id).first()
    return {"items": serialize_product_detail(db, p, include_admin_fields=True)["variants"]}


@router.delete("/api/v1/admin/products/{product_id}/variants/{variant_id}")
def admin_delete_product_variant(
    product_id: int,
    variant_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(require_editor_or_admin),
):
    from app.models.entities import ProductVariant

    v = db.query(ProductVariant).filter(ProductVariant.id == variant_id, ProductVariant.product_id == product_id).first()
    if not v:
        raise HTTPException(status_code=404, detail="Không tìm thấy biến thể.")
    db.delete(v)
    db.commit()
    p = db.query(Product).filter(Product.id == product_id).first()
    return {"items": serialize_product_detail(db, p, include_admin_fields=True)["variants"]}
