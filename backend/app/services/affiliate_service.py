from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple

from sqlalchemy.orm import Session

from app.core.security import anonymize_ip, sanitize_text
from app.models.entities import AffiliateClick, AffiliateLink, AuditLog, Product
from app.utils.slugify import is_valid_http_url


def _detect_ua_family(ua: str) -> str:
    u = (ua or "").lower()
    if not u:
        return "unknown"
    if "bot" in u or "spider" in u or "crawl" in u:
        return "bot"
    if "iphone" in u or "ipad" in u:
        return "ios"
    if "android" in u:
        return "android"
    if "windows" in u:
        return "windows"
    if "macintosh" in u or "mac os" in u:
        return "macos"
    return "other"


def get_primary_affiliate_link(db: Session, product_id: int) -> Optional[AffiliateLink]:
    link = (
        db.query(AffiliateLink)
        .filter(AffiliateLink.product_id == product_id, AffiliateLink.is_primary.is_(True))
        .first()
    )
    if not link:
        link = db.query(AffiliateLink).filter(AffiliateLink.product_id == product_id).first()
    return link


def update_affiliate_link(
    db: Session,
    link_id: int,
    new_affiliate_url: str,
    original_url: Optional[str] = None,
    campaign_id: Optional[str] = None,
    sub_id_1: Optional[str] = None,
    sub_id_2: Optional[str] = None,
    sub_id_3: Optional[str] = None,
    link_status: str = "active",
    user_id: Optional[int] = None,
    user_email: str = "",
    ip_addr: str = "",
) -> AffiliateLink:
    """
    Updates an affiliate link centrally:
    - Strictly validates URL format (never appends illegal parameters).
    - Records old link history with timestamp & user in link_history_json AND AuditLog.
    - Every product CTA across the entire site routes through /go/{product.slug}, so updating this
      immediately updates every CTA location site-wide.
    """
    clean_aff = (new_affiliate_url or "").strip()
    if not is_valid_http_url(clean_aff):
        raise ValueError("Định dạng Affiliate URL không hợp lệ (bắt buộc bắt đầu bằng http:// hoặc https://).")

    if original_url is not None and original_url.strip() and not is_valid_http_url(original_url.strip()):
        raise ValueError("Định dạng Shopee Original URL không hợp lệ.")

    link = db.query(AffiliateLink).filter(AffiliateLink.id == link_id).first()
    if not link:
        raise LookupError("Không tìm thấy liên kết Affiliate.")

    before_state = {
        "affiliate_url": link.affiliate_url,
        "original_url": link.original_url,
        "campaign_id": link.campaign_id,
        "sub_id_1": link.sub_id_1,
        "link_status": link.link_status,
    }

    if clean_aff != link.affiliate_url:
        history = list(link.link_history_json or [])
        history.insert(
            0,
            {
                "old_affiliate_url": link.affiliate_url,
                "new_affiliate_url": clean_aff,
                "changed_at": datetime.now(timezone.utc).isoformat(),
                "changed_by_id": user_id,
                "changed_by_email": user_email,
            },
        )
        link.link_history_json = history[:50]
        link.affiliate_url = clean_aff

    if original_url is not None and original_url.strip():
        link.original_url = original_url.strip()
    if campaign_id is not None:
        link.campaign_id = sanitize_text(campaign_id)[:100]
    if sub_id_1 is not None:
        link.sub_id_1 = sanitize_text(sub_id_1)[:100]
    if sub_id_2 is not None:
        link.sub_id_2 = sanitize_text(sub_id_2)[:100]
    if sub_id_3 is not None:
        link.sub_id_3 = sanitize_text(sub_id_3)[:100]
    if link_status in ("active", "broken", "expired", "needs_check"):
        link.link_status = link_status

    link.updated_by = user_id
    link.updated_at = datetime.now(timezone.utc)

    db.add(
        AuditLog(
            user_id=user_id,
            action="update_affiliate_link",
            entity_type="affiliate_link",
            entity_id=link.id,
            before_json=before_state,
            after_json={
                "affiliate_url": link.affiliate_url,
                "original_url": link.original_url,
                "campaign_id": link.campaign_id,
                "sub_id_1": link.sub_id_1,
                "link_status": link.link_status,
            },
            ip_anon=anonymize_ip(ip_addr),
        )
    )
    db.commit()
    db.refresh(link)
    return link


def record_click_and_resolve_target(
    db: Session,
    slug: str,
    referrer: str = "",
    cta_position: str = "product_detail",
    utm_source: str = "",
    utm_medium: str = "",
    utm_campaign: str = "",
    sub_id: str = "",
    user_agent: str = "",
    client_ip: str = "",
    variant_id: Optional[int] = None,
) -> Tuple[Optional[str], Optional[Product]]:
    """
    Logs an anonymized affiliate click event and returns the verified target affiliate URL.
    Supports optional variant-specific affiliate_url when a verified ProductVariant is selected.
    """
    from app.models.entities import ProductVariant

    product = db.query(Product).filter((Product.slug == slug) | (Product.code == slug.upper())).first()
    if not product:
        return None, None

    link = get_primary_affiliate_link(db, product.id)
    target_affiliate_url = link.affiliate_url if link else ""

    if variant_id:
        variant = (
            db.query(ProductVariant)
            .filter(ProductVariant.id == variant_id, ProductVariant.product_id == product.id)
            .first()
        )
        if variant and variant.affiliate_url and is_valid_http_url(variant.affiliate_url):
            target_affiliate_url = variant.affiliate_url

    if not target_affiliate_url or not is_valid_http_url(target_affiliate_url):
        return None, product

    effective_sub = sanitize_text(sub_id or (link.sub_id_1 if link else ""))[:120]
    effective_campaign = sanitize_text(utm_campaign or (link.campaign_id if link else ""))[:120]

    click = AffiliateClick(
        product_id=product.id,
        affiliate_link_id=link.id if link else None,
        slug=product.slug,
        referrer=sanitize_text(referrer)[:500],
        utm_source=sanitize_text(utm_source)[:120],
        utm_medium=sanitize_text(utm_medium)[:120],
        utm_campaign=effective_campaign,
        cta_position=sanitize_text(cta_position or "product_detail")[:100],
        sub_id=effective_sub,
        user_agent_family=_detect_ua_family(user_agent),
        ip_hash_anon=anonymize_ip(client_ip),
    )
    db.add(click)
    if link:
        link.click_count = (link.click_count or 0) + 1
    db.commit()

    return target_affiliate_url, product
