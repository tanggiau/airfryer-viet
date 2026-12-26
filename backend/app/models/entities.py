from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# 1. roles
class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(String(255), default="")
    permissions_json: Mapped[List[str]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    users: Mapped[List["User"]] = relationship("User", back_populates="role")


# 2. users
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(180), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    role: Mapped["Role"] = relationship("Role", back_populates="users")
    articles: Mapped[List["Article"]] = relationship("Article", back_populates="author", foreign_keys="Article.author_id")


# 3. brands
class Brand(Base):
    __tablename__ = "brands"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(140), unique=True, nullable=False, index=True)
    country: Mapped[str] = mapped_column(String(100), default="")
    logo_url: Mapped[str] = mapped_column(String(500), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    is_featured: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    products: Mapped[List["Product"]] = relationship("Product", back_populates="brand")


# 4. product_categories
class ProductCategory(Base):
    __tablename__ = "product_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    slug: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    parent_id: Mapped[Optional[int]] = mapped_column(ForeignKey("product_categories.id", ondelete="SET NULL"), nullable=True)
    icon: Mapped[str] = mapped_column(String(80), default="flame")
    filter_preset_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    products: Mapped[List["Product"]] = relationship("Product", back_populates="category")


# 5. products
class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint("shopee_shop_id", "shopee_item_id", name="uq_products_shopee_shop_item"),
        Index("ix_products_status_featured", "status", "is_featured"),
        Index("ix_products_price_capacity", "current_price", "capacity_liters"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    slug: Mapped[str] = mapped_column(String(320), unique=True, nullable=False, index=True)
    sku_internal: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)

    shopee_item_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    shopee_shop_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    shopee_shop_name: Mapped[str] = mapped_column(String(200), default="")

    brand_id: Mapped[Optional[int]] = mapped_column(ForeignKey("brands.id", ondelete="SET NULL"), nullable=True, index=True)
    category_id: Mapped[Optional[int]] = mapped_column(ForeignKey("product_categories.id", ondelete="SET NULL"), nullable=True, index=True)

    # active | draft | hidden | needs_review
    status: Mapped[str] = mapped_column(String(30), default="active", nullable=False, index=True)
    # single_basket | dual_basket | oven_glass | steam_fryer | accessory
    product_type: Mapped[str] = mapped_column(String(40), default="single_basket", index=True)

    capacity_liters: Mapped[Optional[float]] = mapped_column(Float, nullable=True, index=True)
    power_watts: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    technology: Mapped[str] = mapped_column(String(200), default="")
    warranty_months: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    model_code: Mapped[str] = mapped_column(String(120), default="")
    color: Mapped[str] = mapped_column(String(100), default="")
    usage_guide: Mapped[str] = mapped_column(Text, default="")
    faq_json: Mapped[List[Dict[str, str]]] = mapped_column(JSON, default=list)

    current_price: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    original_price: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    currency: Mapped[str] = mapped_column(String(10), default="VND")
    price_updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Only populated when real verified source data exists (never fabricated!)
    official_rating: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    official_sold_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    badge_label: Mapped[str] = mapped_column(String(100), default="")
    short_description: Mapped[str] = mapped_column(Text, default="")
    supplier_description: Mapped[str] = mapped_column(Text, default="")
    editorial_review: Mapped[str] = mapped_column(Text, default="")
    editorial_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pros_json: Mapped[List[str]] = mapped_column(JSON, default=list)
    cons_json: Mapped[List[str]] = mapped_column(JSON, default=list)

    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    is_top_rated: Mapped[bool] = mapped_column(Boolean, default=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)

    # Multi-Source Product Sync Engine & Provenance Fields
    external_product_id: Mapped[Optional[str]] = mapped_column(String(160), nullable=True, index=True)
    # shopee_api | manual | csv | external_api
    data_source: Mapped[str] = mapped_column(String(40), default="manual", index=True)
    source_url: Mapped[str] = mapped_column(String(1000), default="")
    # in_stock | out_of_stock | unknown | discontinued
    availability_status: Mapped[str] = mapped_column(String(40), default="in_stock")
    data_verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    # Stores {"price": {"source": "csv", "updated_at": "..."}, "product_name": {"source": "manual", ...}}
    field_provenance_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)

    # synced | manual | error | needs_check
    sync_status: Mapped[str] = mapped_column(String(30), default="manual")
    last_synced_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    brand: Mapped[Optional["Brand"]] = relationship("Brand", back_populates="products")
    category: Mapped[Optional["ProductCategory"]] = relationship("ProductCategory", back_populates="products")
    images: Mapped[List["ProductImage"]] = relationship(
        "ProductImage", back_populates="product", cascade="all, delete-orphan", order_by="ProductImage.sort_order"
    )
    attributes: Mapped[List["ProductAttribute"]] = relationship(
        "ProductAttribute", back_populates="product", cascade="all, delete-orphan", order_by="ProductAttribute.sort_order"
    )
    affiliate_links: Mapped[List["AffiliateLink"]] = relationship(
        "AffiliateLink", back_populates="product", cascade="all, delete-orphan"
    )
    price_history: Mapped[List["ProductPriceHistory"]] = relationship(
        "ProductPriceHistory", back_populates="product", cascade="all, delete-orphan", order_by="ProductPriceHistory.recorded_at.desc()"
    )
    variants: Mapped[List["ProductVariant"]] = relationship(
        "ProductVariant", back_populates="product", cascade="all, delete-orphan", order_by="ProductVariant.sort_order"
    )


# 6. product_images
class ProductImage(Base):
    __tablename__ = "product_images"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    source_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    local_path: Mapped[str] = mapped_column(String(500), default="")
    thumbnail_path: Mapped[str] = mapped_column(String(500), default="")
    alt_text: Mapped[str] = mapped_column(String(300), default="")
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    # shopee_api | admin_upload | supplier_licensed | self_produced
    source: Mapped[str] = mapped_column(String(50), default="admin_upload")
    license_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    is_manual_override: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(30), default="ok")
    last_checked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    product: Mapped["Product"] = relationship("Product", back_populates="images")


# 6b. product_variants (Verified Product Classifications / Variants)
class ProductVariant(Base):
    __tablename__ = "product_variants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    variant_name: Mapped[str] = mapped_column(String(160), nullable=False)
    variant_group: Mapped[str] = mapped_column(String(80), default="Phân loại")
    sku_model: Mapped[str] = mapped_column(String(120), default="")
    color: Mapped[str] = mapped_column(String(80), default="")
    capacity_liters: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    power_watts: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    price: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    original_price: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    image_url: Mapped[str] = mapped_column(String(1000), default="")
    affiliate_url: Mapped[str] = mapped_column(String(1000), default="")
    # in_stock | out_of_stock | unknown
    availability_status: Mapped[str] = mapped_column(String(40), default="in_stock")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    product: Mapped["Product"] = relationship("Product", back_populates="variants")


# 7. product_attributes
class ProductAttribute(Base):
    __tablename__ = "product_attributes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    attr_key: Mapped[str] = mapped_column(String(80), nullable=False)
    attr_label: Mapped[str] = mapped_column(String(120), nullable=False)
    attr_value: Mapped[str] = mapped_column(String(300), nullable=False)
    attr_unit: Mapped[str] = mapped_column(String(40), default="")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    product: Mapped["Product"] = relationship("Product", back_populates="attributes")


# 8. affiliate_links
class AffiliateLink(Base):
    __tablename__ = "affiliate_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    platform: Mapped[str] = mapped_column(String(40), default="shopee", index=True)
    original_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    affiliate_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    shopee_item_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    shopee_shop_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    campaign_id: Mapped[str] = mapped_column(String(100), default="")
    sub_id_1: Mapped[str] = mapped_column(String(100), default="")
    sub_id_2: Mapped[str] = mapped_column(String(100), default="")
    sub_id_3: Mapped[str] = mapped_column(String(100), default="")
    # active | broken | expired | needs_check
    link_status: Mapped[str] = mapped_column(String(30), default="active")
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True)
    click_count: Mapped[int] = mapped_column(Integer, default=0)
    last_checked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    link_history_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    product: Mapped["Product"] = relationship("Product", back_populates="affiliate_links")


# 9. affiliate_clicks
class AffiliateClick(Base):
    __tablename__ = "affiliate_clicks"
    __table_args__ = (
        Index("ix_affiliate_clicks_clicked_at_product", "clicked_at", "product_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    affiliate_link_id: Mapped[Optional[int]] = mapped_column(ForeignKey("affiliate_links.id", ondelete="SET NULL"), nullable=True)
    slug: Mapped[str] = mapped_column(String(320), default="")
    referrer: Mapped[str] = mapped_column(String(500), default="")
    utm_source: Mapped[str] = mapped_column(String(120), default="")
    utm_medium: Mapped[str] = mapped_column(String(120), default="")
    utm_campaign: Mapped[str] = mapped_column(String(120), default="")
    cta_position: Mapped[str] = mapped_column(String(100), default="product_detail")
    sub_id: Mapped[str] = mapped_column(String(120), default="")
    user_agent_family: Mapped[str] = mapped_column(String(120), default="")
    ip_hash_anon: Mapped[str] = mapped_column(String(32), default="anon")
    clicked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


# 10. sync_jobs
class SyncJob(Base):
    __tablename__ = "sync_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    trigger_source: Mapped[str] = mapped_column(String(30), default="manual")
    status: Mapped[str] = mapped_column(String(30), default="queued", index=True)
    total_items: Mapped[int] = mapped_column(Integer, default=0)
    success_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_count: Mapped[int] = mapped_column(Integer, default=0)
    skipped_count: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    triggered_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    error_summary: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    logs: Mapped[List["SyncLog"]] = relationship("SyncLog", back_populates="sync_job", cascade="all, delete-orphan")


# 11. sync_logs
class SyncLog(Base):
    __tablename__ = "sync_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sync_job_id: Mapped[int] = mapped_column(ForeignKey("sync_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id: Mapped[Optional[int]] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    level: Mapped[str] = mapped_column(String(20), default="info")
    action: Mapped[str] = mapped_column(String(80), default="")
    old_data_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    new_data_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    message: Mapped[str] = mapped_column(Text, default="")
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    sync_job: Mapped["SyncJob"] = relationship("SyncJob", back_populates="logs")


# 12. product_price_history
class ProductPriceHistory(Base):
    __tablename__ = "product_price_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    price: Mapped[int] = mapped_column(Integer, nullable=False)
    original_price: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    source: Mapped[str] = mapped_column(String(40), default="manual")
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)

    product: Mapped["Product"] = relationship("Product", back_populates="price_history")


# 13. article_categories
class ArticleCategory(Base):
    __tablename__ = "article_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    slug: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    articles: Mapped[List["Article"]] = relationship("Article", back_populates="category")


# 14. articles
class Article(Base):
    __tablename__ = "articles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    slug: Mapped[str] = mapped_column(String(320), unique=True, nullable=False, index=True)
    excerpt: Mapped[str] = mapped_column(Text, default="")
    content_markdown: Mapped[str] = mapped_column(Text, default="")
    cover_image: Mapped[str] = mapped_column(String(500), default="")
    category_id: Mapped[Optional[int]] = mapped_column(ForeignKey("article_categories.id", ondelete="SET NULL"), nullable=True, index=True)
    # guide | review | brand_comparison | recipe | tips | cleaning | static_page
    article_type: Mapped[str] = mapped_column(String(40), default="guide", index=True)
    # draft | pending_review | published | archived
    status: Mapped[str] = mapped_column(String(30), default="draft", index=True)
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, default=False)
    related_product_ids_json: Mapped[List[int]] = mapped_column(JSON, default=list)
    faq_items_json: Mapped[List[Dict[str, str]]] = mapped_column(JSON, default=list)
    recipe_meta_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    author_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    category: Mapped[Optional["ArticleCategory"]] = relationship("ArticleCategory", back_populates="articles")
    author: Mapped[Optional["User"]] = relationship("User", back_populates="articles", foreign_keys=[author_id])


# 15. seo_metadata
class SeoMetadata(Base):
    __tablename__ = "seo_metadata"
    __table_args__ = (
        UniqueConstraint("entity_type", "entity_id", name="uq_seo_entity"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    page_key: Mapped[str] = mapped_column(String(160), default="", index=True)
    meta_title: Mapped[str] = mapped_column(String(255), default="")
    meta_description: Mapped[str] = mapped_column(String(500), default="")
    canonical_url: Mapped[str] = mapped_column(String(500), default="")
    og_title: Mapped[str] = mapped_column(String(255), default="")
    og_description: Mapped[str] = mapped_column(String(500), default="")
    og_image: Mapped[str] = mapped_column(String(500), default="")
    robots_directive: Mapped[str] = mapped_column(String(60), default="index,follow")
    schema_type: Mapped[str] = mapped_column(String(60), default="Product")
    schema_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    focus_keyword: Mapped[str] = mapped_column(String(150), default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


# 16. banners
class Banner(Base):
    __tablename__ = "banners"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    subtitle: Mapped[str] = mapped_column(Text, default="")
    badge_text: Mapped[str] = mapped_column(String(100), default="")
    image_url: Mapped[str] = mapped_column(String(500), default="")
    cta_primary_label: Mapped[str] = mapped_column(String(100), default="Khám phá sản phẩm")
    cta_primary_url: Mapped[str] = mapped_column(String(300), default="/noi-chien-khong-dau")
    cta_secondary_label: Mapped[str] = mapped_column(String(100), default="Xem đánh giá")
    cta_secondary_url: Mapped[str] = mapped_column(String(300), default="/blog?category=review-san-pham")
    placement: Mapped[str] = mapped_column(String(50), default="home_hero", index=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# 17. settings
class Setting(Base):
    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    setting_key: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    setting_group: Mapped[str] = mapped_column(String(60), default="general", index=True)
    setting_value: Mapped[str] = mapped_column(Text, default="")
    is_encrypted: Mapped[bool] = mapped_column(Boolean, default=False)
    description: Mapped[str] = mapped_column(String(300), default="")
    updated_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


# 18. audit_logs
class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    before_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    after_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    ip_anon: Mapped[str] = mapped_column(String(32), default="anon")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
