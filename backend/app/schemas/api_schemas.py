from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str
    role_name: str
    is_active: bool


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ImageInput(BaseModel):
    source_url: str
    alt_text: str = ""
    is_primary: bool = False
    sort_order: int = 0
    is_manual_override: bool = False


class AttributeInput(BaseModel):
    attr_key: str
    attr_label: str
    attr_value: str
    attr_unit: str = ""
    sort_order: int = 0


class SeoInput(BaseModel):
    meta_title: str = ""
    meta_description: str = ""
    canonical_url: str = ""
    og_title: str = ""
    og_description: str = ""
    og_image: str = ""
    robots_directive: str = "index,follow"
    focus_keyword: str = ""


class ProductCreateUpdate(BaseModel):
    code: Optional[str] = None
    name: str = Field(..., min_length=3, max_length=300)
    slug: Optional[str] = None
    shopee_item_id: Optional[str] = None
    shopee_shop_id: Optional[str] = None
    shopee_shop_name: str = ""
    brand_id: Optional[int] = None
    category_id: Optional[int] = None
    status: str = "active"
    product_type: str = "single_basket"
    capacity_liters: Optional[float] = Field(default=None, ge=0, le=100)
    power_watts: Optional[int] = Field(default=None, ge=0, le=10000)
    technology: str = ""
    warranty_months: Optional[int] = Field(default=None, ge=0, le=120)
    current_price: Optional[int] = Field(default=None, ge=0)
    original_price: Optional[int] = Field(default=None, ge=0)
    official_rating: Optional[float] = Field(default=None, ge=0, le=5)
    official_sold_count: Optional[int] = Field(default=None, ge=0)
    badge_label: str = ""
    short_description: str = ""
    supplier_description: str = ""
    editorial_review: str = ""
    editorial_score: Optional[float] = Field(default=None, ge=0, le=10)
    pros: List[str] = Field(default_factory=list)
    cons: List[str] = Field(default_factory=list)
    is_featured: bool = False
    is_top_rated: bool = False
    is_demo: bool = False
    original_url: str = ""
    affiliate_url: str = ""
    campaign_id: str = ""
    sub_id_1: str = ""
    images: Optional[List[ImageInput]] = None
    attributes: Optional[List[AttributeInput]] = None
    seo: Optional[SeoInput] = None


class BulkProductActionRequest(BaseModel):
    product_ids: List[int] = Field(..., min_length=1)
    action: str  # activate | hide | feature | unfeature | assign_category | assign_brand | delete
    category_id: Optional[int] = None
    brand_id: Optional[int] = None
    confirm_delete: bool = False


class ShopeeConfigInput(BaseModel):
    app_id: str = ""
    api_secret: str = ""
    endpoint: str = "https://open-api.affiliate.shopee.vn/graphql"
    default_sub_id: str = "airfryerviet"
    auto_shortlink: bool = True


class ShopeeUrlImportItem(BaseModel):
    url: str
    affiliate_url: str = ""
    name: str = ""
    current_price: Optional[int] = None
    original_price: Optional[int] = None
    image_url: str = ""
    brand_name: str = ""
    category_slug: str = ""
    capacity_liters: Optional[float] = None
    power_watts: Optional[int] = None
    campaign_id: str = ""
    sub_id_1: str = ""


class ShopeeBatchUrlImportRequest(BaseModel):
    urls: List[str] = Field(default_factory=list)
    items: List[ShopeeUrlImportItem] = Field(default_factory=list)
    default_category_id: Optional[int] = None
    sub_id_1: str = "import_web"


class AffiliateLinkUpdateRequest(BaseModel):
    affiliate_url: str = Field(..., min_length=10)
    original_url: Optional[str] = None
    campaign_id: Optional[str] = None
    sub_id_1: Optional[str] = None
    sub_id_2: Optional[str] = None
    sub_id_3: Optional[str] = None
    link_status: str = "active"


class SyncTriggerRequest(BaseModel):
    job_type: str = "full_sync"  # price_sync | link_check | product_info_sync | image_check | full_sync | single_product
    product_ids: List[int] = Field(default_factory=list)


class SyncScheduleUpdateRequest(BaseModel):
    price_sync_hours: int = Field(default=6, ge=1, le=168)
    link_check_hours: int = Field(default=12, ge=1, le=168)
    product_info_hours: int = Field(default=24, ge=1, le=168)
    image_check_hours: int = Field(default=24, ge=1, le=168)
    sync_paused: bool = False
    rate_limit_per_minute: int = Field(default=30, ge=5, le=120)


class ArticleCreateUpdate(BaseModel):
    title: str = Field(..., min_length=3, max_length=300)
    slug: Optional[str] = None
    excerpt: str = ""
    content_markdown: str = ""
    cover_image: str = ""
    category_id: Optional[int] = None
    article_type: str = "guide"
    status: str = "draft"
    is_ai_generated: bool = False
    related_product_ids: List[int] = Field(default_factory=list)
    faq_items: List[Dict[str, str]] = Field(default_factory=list)
    recipe_meta: Dict[str, Any] = Field(default_factory=dict)
    is_featured: bool = False
    seo: Optional[SeoInput] = None


class BannerCreateUpdate(BaseModel):
    title: str
    subtitle: str = ""
    badge_text: str = ""
    image_url: str = ""
    cta_primary_label: str = "Khám phá sản phẩm"
    cta_primary_url: str = "/noi-chien-khong-dau"
    cta_secondary_label: str = "Xem đánh giá"
    cta_secondary_url: str = "/blog"
    placement: str = "home_hero"
    sort_order: int = 0
    is_active: bool = True


class CategoryCreateUpdate(BaseModel):
    name: str
    slug: Optional[str] = None
    description: str = ""
    icon: str = "flame"
    filter_preset: Dict[str, Any] = Field(default_factory=dict)
    sort_order: int = 0
    is_active: bool = True


class BrandCreateUpdate(BaseModel):
    name: str
    slug: Optional[str] = None
    country: str = ""
    logo_url: str = ""
    description: str = ""
    is_featured: bool = True


class AIAssistRequest(BaseModel):
    task: str  # seo_title | product_description | review_outline | keywords | related_topics | grounded_faq | save_draft_article
    product_id: Optional[int] = None
    topic: str = ""
    save_as_draft: bool = True


class ClickTrackInput(BaseModel):
    referrer: str = ""
    cta_position: str = "product_detail"
    utm_source: str = ""
    utm_medium: str = ""
    utm_campaign: str = ""
    sub_id: str = ""
    variant_id: Optional[int] = None


class GalleryImageCreateUpdate(BaseModel):
    image_url: str = Field(..., min_length=2, max_length=1000)
    thumbnail_url: str = ""
    alt_text: str = ""
    display_order: Optional[int] = None
    is_primary: bool = False
    # shopee_api | admin_upload | supplier_licensed | self_produced
    source: str = "admin_upload"
    license_verified: bool = False


class GalleryReorderRequest(BaseModel):
    image_ids: List[int] = Field(..., min_length=1)


class ProductVariantCreateUpdate(BaseModel):
    variant_name: str = Field(..., min_length=1, max_length=160)
    variant_group: str = "Phân loại"
    sku_model: str = ""
    color: str = ""
    capacity_liters: Optional[float] = None
    power_watts: Optional[int] = None
    price: Optional[int] = Field(default=None, ge=0)
    original_price: Optional[int] = Field(default=None, ge=0)
    image_url: str = ""
    affiliate_url: str = ""
    availability_status: str = "in_stock"
    sort_order: int = 0
    is_default: bool = False
