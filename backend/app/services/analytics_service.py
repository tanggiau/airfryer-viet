from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.entities import AffiliateClick, AffiliateLink, Article, Product, SyncJob
from app.services.shopee_service import get_shopee_credentials
from app.services.sync_service import get_sync_schedule_config


def get_admin_dashboard_overview(db: Session) -> Dict[str, Any]:
    """
    Computes 100% real metrics from the database.
    Strictly zero fabricated sales, revenue, or fake click counts.
    """
    now = datetime.now(timezone.utc)
    start_today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    since_7d = now - timedelta(days=7)
    since_30d = now - timedelta(days=30)

    total_products = db.query(func.count(Product.id)).scalar() or 0
    active_products = db.query(func.count(Product.id)).filter(Product.status == "active").scalar() or 0
    needs_update_products = (
        db.query(func.count(Product.id))
        .filter(
            (Product.status == "needs_review")
            | (Product.sync_status.in_(["error", "needs_check"]))
            | (Product.current_price.is_(None))
        )
        .scalar()
        or 0
    )
    unverified_products = (
        db.query(func.count(Product.id))
        .filter(Product.is_demo.is_(False), Product.data_verified_at.is_(None))
        .scalar()
        or 0
    )

    source_rows = (
        db.query(Product.data_source, func.count(Product.id))
        .filter(Product.status != "hidden")
        .group_by(Product.data_source)
        .all()
    )
    by_source = {"shopee_api": 0, "manual": 0, "csv": 0, "external_api": 0}
    for src_key, cnt in source_rows:
        k = src_key if src_key in by_source else "manual"
        by_source[k] += int(cnt or 0)
    total_articles = db.query(func.count(Article.id)).scalar() or 0
    published_articles = db.query(func.count(Article.id)).filter(Article.status == "published").scalar() or 0
    draft_articles = db.query(func.count(Article.id)).filter(Article.status == "draft").scalar() or 0

    total_clicks = db.query(func.count(AffiliateClick.id)).scalar() or 0
    clicks_today = db.query(func.count(AffiliateClick.id)).filter(AffiliateClick.clicked_at >= start_today).scalar() or 0
    clicks_7d = db.query(func.count(AffiliateClick.id)).filter(AffiliateClick.clicked_at >= since_7d).scalar() or 0
    clicks_30d = db.query(func.count(AffiliateClick.id)).filter(AffiliateClick.clicked_at >= since_30d).scalar() or 0

    # Top clicked products (real join)
    top_rows = (
        db.query(
            Product.id,
            Product.code,
            Product.name,
            Product.slug,
            Product.current_price,
            func.count(AffiliateClick.id).label("clicks"),
        )
        .outerjoin(AffiliateClick, AffiliateClick.product_id == Product.id)
        .group_by(Product.id)
        .order_by(func.count(AffiliateClick.id).desc(), Product.id.asc())
        .limit(6)
        .all()
    )
    top_products = [
        {
            "id": r.id,
            "code": r.code,
            "name": r.name,
            "slug": r.slug,
            "current_price": r.current_price,
            "clicks": int(r.clicks or 0),
        }
        for r in top_rows
    ]

    # Daily clicks chart for the last 7 days
    recent_clicks = (
        db.query(AffiliateClick.clicked_at)
        .filter(AffiliateClick.clicked_at >= since_7d)
        .all()
    )
    day_buckets: Dict[str, int] = {}
    for i in range(6, -1, -1):
        d_key = (now - timedelta(days=i)).strftime("%d/%m")
        day_buckets[d_key] = 0
    for (c_at,) in recent_clicks:
        if c_at:
            dt = c_at if c_at.tzinfo else c_at.replace(tzinfo=timezone.utc)
            k = dt.strftime("%d/%m")
            if k in day_buckets:
                day_buckets[k] += 1

    daily_series: List[Dict[str, Any]] = [{"date": k, "clicks": v} for k, v in day_buckets.items()]

    last_job = db.query(SyncJob).order_by(SyncJob.id.desc()).first()
    sync_error_count = (
        db.query(func.count(SyncJob.id))
        .filter(SyncJob.status.in_(["failed", "partial_failed"]))
        .scalar()
        or 0
    )

    broken_links = (
        db.query(func.count(AffiliateLink.id))
        .filter(AffiliateLink.link_status != "active")
        .scalar()
        or 0
    )

    shopee_creds = get_shopee_credentials(db)
    sched = get_sync_schedule_config(db)

    return {
        "products": {
            "total": total_products,
            "active": active_products,
            "needs_update": needs_update_products,
            "unverified": unverified_products,
            "by_source": by_source,
        },
        "articles": {
            "total": total_articles,
            "published": published_articles,
            "draft": draft_articles,
        },
        "clicks": {
            "total": total_clicks,
            "today": clicks_today,
            "last_7_days": clicks_7d,
            "last_30_days": clicks_30d,
            "daily_series": daily_series,
        },
        "top_clicked_products": top_products,
        "shopee_api": {
            "has_credentials": shopee_creds["has_credentials"],
            "connection_status": shopee_creds["connection_status"],
            "last_checked_at": shopee_creds["last_checked_at"],
            "last_error": shopee_creds["last_error"],
            "conversion_report_enabled": False,
            "conversion_note": "Báo cáo đơn hàng/hoa hồng chỉ hiển thị khi tài khoản Shopee Affiliate được cấp quyền API conversionReport.",
        },
        "sync": {
            "paused": sched["sync_paused"],
            "last_sync_at": last_job.finished_at.isoformat() if (last_job and last_job.finished_at) else None,
            "last_job_status": last_job.status if last_job else "never_run",
            "last_job_type": last_job.job_type if last_job else None,
            "last_sync_success_count": int(last_job.success_count or 0) if last_job else 0,
            "last_sync_failed_count": int(last_job.failed_count or 0) if last_job else 0,
            "error_jobs_count": sync_error_count,
            "broken_links_count": broken_links,
        },
    }
