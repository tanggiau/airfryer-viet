import asyncio
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.entities import (
    AffiliateLink,
    Product,
    ProductImage,
    ProductPriceHistory,
    Setting,
    SyncJob,
    SyncLog,
)
from app.services.shopee_service import (
    ShopeeAffiliateClient,
    _get_setting,
    _parse_int_price,
    _set_setting,
    get_shopee_credentials,
)
from app.utils.slugify import is_valid_http_url

_SYNC_LOCK = threading.Lock()


def get_sync_schedule_config(db: Session) -> Dict[str, Any]:
    return {
        "price_sync_hours": int(_get_setting(db, "sync_price_hours", "6") or 6),
        "link_check_hours": int(_get_setting(db, "sync_link_hours", "12") or 12),
        "product_info_hours": int(_get_setting(db, "sync_info_hours", "24") or 24),
        "image_check_hours": int(_get_setting(db, "sync_image_hours", "24") or 24),
        "sync_paused": _get_setting(db, "sync_paused", "false").lower() == "true",
        "rate_limit_per_minute": int(_get_setting(db, "sync_rate_limit_per_min", "30") or 30),
        "last_price_sync_at": _get_setting(db, "last_price_sync_at", ""),
        "last_link_check_at": _get_setting(db, "last_link_check_at", ""),
        "last_info_sync_at": _get_setting(db, "last_info_sync_at", ""),
        "last_image_check_at": _get_setting(db, "last_image_check_at", ""),
    }


def update_sync_schedule_config(
    db: Session,
    price_sync_hours: int,
    link_check_hours: int,
    product_info_hours: int,
    image_check_hours: int,
    sync_paused: bool,
    rate_limit_per_minute: int,
    user_id: Optional[int] = None,
) -> Dict[str, Any]:
    _set_setting(db, "sync_price_hours", str(price_sync_hours), group="sync_schedule", user_id=user_id)
    _set_setting(db, "sync_link_hours", str(link_check_hours), group="sync_schedule", user_id=user_id)
    _set_setting(db, "sync_info_hours", str(product_info_hours), group="sync_schedule", user_id=user_id)
    _set_setting(db, "sync_image_hours", str(image_check_hours), group="sync_schedule", user_id=user_id)
    _set_setting(db, "sync_paused", "true" if sync_paused else "false", group="sync_schedule", user_id=user_id)
    _set_setting(db, "sync_rate_limit_per_min", str(rate_limit_per_minute), group="sync_schedule", user_id=user_id)
    db.commit()
    return get_sync_schedule_config(db)


def _fetch_offer_with_retry(
    client: ShopeeAffiliateClient,
    item_id: str,
    shop_id: Optional[str],
    max_retries: int = 3,
) -> Optional[Dict[str, Any]]:
    last_exc: Optional[Exception] = None
    for attempt in range(1, max_retries + 1):
        try:
            nodes = client.search_product_offers(keyword="", item_id=item_id, shop_id=shop_id, limit=1)
            return nodes[0] if nodes else None
        except Exception as exc:
            last_exc = exc
            if attempt < max_retries:
                time.sleep(0.4 * attempt)
    if last_exc:
        raise last_exc
    return None


def execute_sync_job(
    db: Session,
    job_type: str = "full_sync",
    product_ids: Optional[List[int]] = None,
    trigger_source: str = "manual",
    user_id: Optional[int] = None,
) -> SyncJob:
    """
    Core Sync Engine:
    - Prevents concurrent duplicate execution via lock.
    - Respects pause flag for scheduled runs.
    - Never overwrites editorial content (editorial_review, pros_json, cons_json, manual images).
    - Keeps last valid price & price_updated_at when price cannot be retrieved.
    - Marks disappeared products as status='needs_review' without deleting them.
    """
    sched = get_sync_schedule_config(db)
    if trigger_source == "scheduler" and sched["sync_paused"]:
        skipped_job = SyncJob(
            job_type=job_type,
            trigger_source=trigger_source,
            status="paused",
            started_at=datetime.now(timezone.utc),
            finished_at=datetime.now(timezone.utc),
            error_summary="Đồng bộ tự động đang tạm dừng theo cấu hình Admin.",
        )
        db.add(skipped_job)
        db.commit()
        return skipped_job

    if not _SYNC_LOCK.acquire(blocking=False):
        busy_job = SyncJob(
            job_type=job_type,
            trigger_source=trigger_source,
            status="skipped",
            started_at=datetime.now(timezone.utc),
            finished_at=datetime.now(timezone.utc),
            error_summary="Đã bỏ qua vì có một tiến trình đồng bộ khác đang chạy.",
        )
        db.add(busy_job)
        db.commit()
        return busy_job

    try:
        query = db.query(Product).filter(Product.status != "hidden")
        if product_ids:
            query = db.query(Product).filter(Product.id.in_(product_ids))
        products = query.order_by(Product.id.asc()).all()

        job = SyncJob(
            job_type=job_type,
            trigger_source=trigger_source,
            status="running",
            total_items=len(products),
            started_at=datetime.now(timezone.utc),
            triggered_by=user_id,
        )
        db.add(job)
        db.flush()

        creds = get_shopee_credentials(db)
        api_client: Optional[ShopeeAffiliateClient] = None
        if creds["has_credentials"]:
            api_client = ShopeeAffiliateClient(creds["app_id"], creds["api_secret"], creds["endpoint"])

        min_interval_sec = max(0.05, 60.0 / max(5, sched["rate_limit_per_minute"]))

        for idx, product in enumerate(products):
            t0 = time.perf_counter()
            now = datetime.now(timezone.utc)
            old_snapshot = {
                "current_price": product.current_price,
                "original_price": product.original_price,
                "status": product.status,
                "sync_status": product.sync_status,
            }

            try:
                # 1. Link check (runs in link_check or full_sync or single_product)
                if job_type in ("link_check", "full_sync", "single_product"):
                    for link in product.affiliate_links:
                        valid = is_valid_http_url(link.affiliate_url) and is_valid_http_url(link.original_url)
                        link.link_status = "active" if valid else "broken"
                        link.last_checked_at = now

                # 2. Image check (runs in image_check or full_sync or single_product)
                if job_type in ("image_check", "full_sync", "single_product"):
                    for img in product.images:
                        ok_url = img.source_url.startswith("/") or is_valid_http_url(img.source_url)
                        img.status = "ok" if ok_url else "broken"
                        img.last_checked_at = now

                # 3. Shopee Open API price & product info sync
                if job_type in ("price_sync", "product_info_sync", "full_sync", "single_product"):
                    if api_client and product.shopee_item_id:
                        offer = _fetch_offer_with_retry(api_client, product.shopee_item_id, product.shopee_shop_id)
                        if offer is None:
                            # Product no longer returned by Shopee Affiliate Offer feed -> mark needs_review, DO NOT delete
                            product.status = "needs_review"
                            product.sync_status = "needs_check"
                            product.last_synced_at = now
                            job.skipped_count += 1
                            db.add(
                                SyncLog(
                                    sync_job_id=job.id,
                                    product_id=product.id,
                                    level="warning",
                                    action="product_missing_on_offer",
                                    old_data_json=old_snapshot,
                                    new_data_json={"status": "needs_review", "sync_status": "needs_check"},
                                    message=f"Sản phẩm {product.code} không còn trên Shopee Offer Feed. Đã đánh dấu 'Cần kiểm tra' (giữ nguyên giá cũ & bài viết).",
                                    duration_ms=int((time.perf_counter() - t0) * 1000),
                                )
                            )
                            continue

                        new_price = _parse_int_price(offer.get("priceMin"))
                        new_orig = _parse_int_price(offer.get("priceMax"))
                        if new_orig and new_price and new_orig <= new_price:
                            new_orig = product.original_price if (product.original_price and product.original_price > new_price) else None

                        if new_price is not None and new_price > 0:
                            price_changed = new_price != product.current_price
                            product.current_price = new_price
                            if new_orig is not None:
                                product.original_price = new_orig
                            product.price_updated_at = now
                            if price_changed:
                                db.add(
                                    ProductPriceHistory(
                                        product_id=product.id,
                                        price=new_price,
                                        original_price=new_orig,
                                        source="shopee_api",
                                    )
                                )

                        if job_type in ("product_info_sync", "full_sync", "single_product"):
                            if offer.get("shopName"):
                                product.shopee_shop_name = str(offer["shopName"])[:200]
                            if offer.get("ratingStar"):
                                try:
                                    product.official_rating = round(float(offer["ratingStar"]), 2)
                                except Exception:
                                    pass
                            if offer.get("sales"):
                                try:
                                    product.official_sold_count = int(offer["sales"])
                                except Exception:
                                    pass
                            # Update non-manual primary image only if source changed
                            new_img = (offer.get("imageUrl") or "").strip()
                            if new_img and is_valid_http_url(new_img):
                                primary_img = next((im for im in product.images if im.is_primary), None)
                                if primary_img and not primary_img.is_manual_override:
                                    primary_img.source_url = new_img
                                    primary_img.last_checked_at = now
                                elif not primary_img:
                                    db.add(
                                        ProductImage(
                                            product_id=product.id,
                                            source_url=new_img,
                                            alt_text=product.name,
                                            is_primary=True,
                                            sort_order=0,
                                        )
                                    )

                        product.sync_status = "synced"
                        product.last_synced_at = now
                        job.success_count += 1
                        db.add(
                            SyncLog(
                                sync_job_id=job.id,
                                product_id=product.id,
                                level="info",
                                action="shopee_api_synced",
                                old_data_json=old_snapshot,
                                new_data_json={
                                    "current_price": product.current_price,
                                    "original_price": product.original_price,
                                    "sync_status": product.sync_status,
                                },
                                message=f"Đồng bộ Shopee API thành công cho {product.code}.",
                                duration_ms=int((time.perf_counter() - t0) * 1000),
                            )
                        )
                        if idx < len(products) - 1:
                            time.sleep(min(min_interval_sec, 0.25))
                    else:
                        # Manual mode / no Shopee API credentials configured: validate integrity without faking API prices
                        product.last_synced_at = now
                        if not api_client:
                            job.skipped_count += 1
                            db.add(
                                SyncLog(
                                    sync_job_id=job.id,
                                    product_id=product.id,
                                    level="info",
                                    action="manual_mode_verified",
                                    old_data_json=old_snapshot,
                                    new_data_json={"link_count": len(product.affiliate_links), "image_count": len(product.images)},
                                    message=f"Đã kiểm tra tính hợp lệ link & ảnh cho {product.code} (Chưa cấu hình Shopee Open API, giữ nguyên giá cuối cùng).",
                                    duration_ms=int((time.perf_counter() - t0) * 1000),
                                )
                            )
                        else:
                            job.skipped_count += 1
                            db.add(
                                SyncLog(
                                    sync_job_id=job.id,
                                    product_id=product.id,
                                    level="warning",
                                    action="missing_shopee_item_id",
                                    message=f"Sản phẩm {product.code} chưa gắn Shopee Item ID.",
                                    duration_ms=int((time.perf_counter() - t0) * 1000),
                                )
                            )
                else:
                    product.last_synced_at = now
                    job.success_count += 1
                    db.add(
                        SyncLog(
                            sync_job_id=job.id,
                            product_id=product.id,
                            level="info",
                            action=job_type,
                            message=f"Hoàn tất {job_type} cho {product.code}.",
                            duration_ms=int((time.perf_counter() - t0) * 1000),
                        )
                    )

            except Exception as exc:
                # Keep last valid price & price_updated_at untouched!
                product.sync_status = "error"
                job.failed_count += 1
                db.add(
                    SyncLog(
                        sync_job_id=job.id,
                        product_id=product.id,
                        level="error",
                        action="sync_error",
                        old_data_json=old_snapshot,
                        message=f"Lỗi đồng bộ {product.code} (giữ nguyên giá cuối cùng): {exc}",
                        duration_ms=int((time.perf_counter() - t0) * 1000),
                    )
                )

        now_iso = datetime.now(timezone.utc).isoformat()
        if job_type in ("price_sync", "full_sync"):
            _set_setting(db, "last_price_sync_at", now_iso, group="sync_schedule")
        if job_type in ("link_check", "full_sync"):
            _set_setting(db, "last_link_check_at", now_iso, group="sync_schedule")
        if job_type in ("product_info_sync", "full_sync"):
            _set_setting(db, "last_info_sync_at", now_iso, group="sync_schedule")
        if job_type in ("image_check", "full_sync"):
            _set_setting(db, "last_image_check_at", now_iso, group="sync_schedule")

        job.finished_at = datetime.now(timezone.utc)
        job.status = "completed" if job.failed_count == 0 else ("partial_failed" if (job.success_count + job.skipped_count) > 0 else "failed")
        if job.failed_count > 0:
            job.error_summary = f"{job.failed_count}/{job.total_items} sản phẩm gặp lỗi khi đồng bộ."
        db.commit()
        db.refresh(job)
        return job
    finally:
        _SYNC_LOCK.release()


def retry_failed_sync_job(db: Session, job_id: int, user_id: Optional[int] = None) -> SyncJob:
    orig = db.query(SyncJob).filter(SyncJob.id == job_id).first()
    if not orig:
        raise ValueError("Không tìm thấy tiến trình đồng bộ.")
    failed_logs = (
        db.query(SyncLog)
        .filter(SyncLog.sync_job_id == job_id, SyncLog.level == "error", SyncLog.product_id.isnot(None))
        .all()
    )
    pids = sorted({lg.product_id for lg in failed_logs if lg.product_id})
    return execute_sync_job(
        db,
        job_type=orig.job_type,
        product_ids=pids if pids else None,
        trigger_source="retry",
        user_id=user_id,
    )


def _is_due(last_iso: str, interval_hours: int) -> bool:
    if not last_iso:
        return False
    try:
        dt = datetime.fromisoformat(last_iso)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return datetime.now(timezone.utc) - dt >= timedelta(hours=max(1, interval_hours))
    except Exception:
        return False


async def embedded_sync_scheduler_loop(stop_event: asyncio.Event) -> None:
    """
    Embedded background scheduler for local / single-container runtime when Celery Beat isn't active.
    Executes the exact same SyncEngine on configurable 6h / 12h / 24h intervals.
    """
    while not stop_event.is_set():
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=60.0)
            break
        except asyncio.TimeoutError:
            pass

        db = SessionLocal()
        try:
            cfg = get_sync_schedule_config(db)
            if cfg["sync_paused"]:
                continue
            now_iso = datetime.now(timezone.utc).isoformat()
            # Initialize baseline timestamps on first boot so we don't hammer immediately
            if not cfg["last_price_sync_at"]:
                _set_setting(db, "last_price_sync_at", now_iso, group="sync_schedule")
                _set_setting(db, "last_link_check_at", now_iso, group="sync_schedule")
                _set_setting(db, "last_info_sync_at", now_iso, group="sync_schedule")
                _set_setting(db, "last_image_check_at", now_iso, group="sync_schedule")
                db.commit()
                continue

            if _is_due(cfg["last_price_sync_at"], cfg["price_sync_hours"]):
                await asyncio.to_thread(execute_sync_job, db, "price_sync", None, "scheduler", None)
            elif _is_due(cfg["last_link_check_at"], cfg["link_check_hours"]):
                await asyncio.to_thread(execute_sync_job, db, "link_check", None, "scheduler", None)
            elif _is_due(cfg["last_info_sync_at"], cfg["product_info_hours"]):
                await asyncio.to_thread(execute_sync_job, db, "product_info_sync", None, "scheduler", None)
            elif _is_due(cfg["last_image_check_at"], cfg["image_check_hours"]):
                await asyncio.to_thread(execute_sync_job, db, "image_check", None, "scheduler", None)
        except Exception:
            pass
        finally:
            db.close()
