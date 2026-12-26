export interface BrandDTO {
  id: number;
  name: string;
  slug: string;
  country: string;
  logo_url: string;
  description: string;
  is_featured: boolean;
}

export interface CategoryDTO {
  id: number;
  name: string;
  slug: string;
  description: string;
  icon: string;
  filter_preset: Record<string, unknown>;
  sort_order: number;
  is_active: boolean;
}

export interface ProductCardDTO {
  id: number;
  code: string;
  name: string;
  slug: string;
  status: string;
  product_type: string;
  brand: BrandDTO | null;
  category: CategoryDTO | null;
  primary_image: string;
  capacity_liters: number | null;
  power_watts: number | null;
  technology: string;
  warranty_months: number | null;
  current_price: number | null;
  original_price: number | null;
  discount_percent: number | null;
  currency: string;
  price_updated_at: string | null;
  official_rating: number | null;
  official_sold_count: number | null;
  editorial_score: number | null;
  badge_label: string;
  short_description: string;
  pros: string[];
  cons: string[];
  is_featured: boolean;
  is_top_rated: boolean;
  is_demo: boolean;
  external_product_id?: string | null;
  data_source?: string;
  source_url?: string;
  availability_status?: string;
  data_verified_at?: string | null;
  field_provenance?: Record<string, { source?: string; updated_at?: string }>;
  sync_status: string;
  last_synced_at: string | null;
  go_url: string;
  has_affiliate_link: boolean;
  click_count: number;
}

export interface ProductDetailDTO extends ProductCardDTO {
  shopee_item_id: string | null;
  shopee_shop_id: string | null;
  shopee_shop_name: string;
  supplier_description: string;
  editorial_review: string;
  images: Array<{
    id: number;
    source_url: string;
    thumbnail_path: string;
    alt_text: string;
    is_primary: boolean;
    sort_order: number;
    is_manual_override: boolean;
    status: string;
  }>;
  attributes: Array<{
    id: number;
    attr_key: string;
    attr_label: string;
    attr_value: string;
    attr_unit: string;
    sort_order: number;
  }>;
  price_history: Array<{
    price: number;
    original_price: number | null;
    source: string;
    recorded_at: string | null;
  }>;
  seo: {
    meta_title: string;
    meta_description: string;
    canonical_url: string;
    og_title: string;
    og_description: string;
    og_image: string;
    robots_directive: string;
    focus_keyword: string;
    schema_json: Record<string, unknown>;
  };
  similar_products?: ProductCardDTO[];
  same_segment_products?: ProductCardDTO[];
  affiliate_link?: {
    id: number;
    original_url: string;
    affiliate_url: string;
    campaign_id: string;
    sub_id_1: string;
    link_status: string;
    click_count: number;
    link_history: Array<Record<string, unknown>>;
  } | null;
}

export interface ArticleDTO {
  id: number;
  title: string;
  slug: string;
  url_path: string;
  excerpt: string;
  cover_image: string;
  article_type: string;
  status: string;
  is_ai_generated: boolean;
  is_featured: boolean;
  is_demo: boolean;
  category: { id: number; name: string; slug: string } | null;
  author_name: string;
  published_at: string | null;
  updated_at: string | null;
  recipe_meta: Record<string, string | number>;
  content_markdown?: string;
  faq_items?: Array<{ question: string; answer: string }>;
  related_products?: ProductCardDTO[];
  seo?: {
    meta_title: string;
    meta_description: string;
    canonical_url: string;
    og_title: string;
    og_description: string;
    og_image: string;
    schema_json: Record<string, unknown>;
    faq_schema_json?: Record<string, unknown> | null;
  };
}

export function getBackendBaseUrl(): string {
  if (typeof window === "undefined") {
    return process.env.BACKEND_INTERNAL_URL || "http://127.0.0.1:8000";
  }
  return "";
}

export async function fetchServerJson<T>(path: string, revalidateSeconds = 120): Promise<T | null> {
  const base = getBackendBaseUrl();
  try {
    const res = await fetch(`${base}${path}`, {
      next: { revalidate: revalidateSeconds },
    });
    if (!res.ok) return null;
    return (await res.json()) as T;
  } catch {
    return null;
  }
}

export async function adminFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = typeof window !== "undefined" ? localStorage.getItem("afv_token") : null;
  const headers = new Headers(init.headers || {});
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const res = await fetch(path, {
    ...init,
    headers,
    credentials: "include",
  });
  if (!res.ok) {
    let errMsg = `HTTP ${res.status}`;
    try {
      const data = await res.json();
      errMsg = data.detail || errMsg;
    } catch {
      /* ignore */
    }
    throw new Error(errMsg);
  }
  return (await res.json()) as T;
}
