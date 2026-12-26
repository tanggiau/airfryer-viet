import re
import unicodedata
from typing import Optional, Tuple
from urllib.parse import urlparse

_VIETNAMESE_D_RE = re.compile(r"[đĐ]")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")

# Shopee Vietnam product URL patterns:
# 1) https://shopee.vn/Ten-San-Pham-i.52377417.6309028319
# 2) https://shopee.vn/product/52377417/6309028319
# 3) https://shopee.vn/opaanlp/52377417/6309028319
_PATTERN_I_DOT = re.compile(r"-i\.(\d+)\.(\d+)(?:[/?#]|$)", re.I)
_PATTERN_PRODUCT_PATH = re.compile(r"/(?:product|opaanlp)/(\d+)/(\d+)(?:[/?#]|$)", re.I)

ALLOWED_SHOPEE_HOSTS = {
    "shopee.vn",
    "www.shopee.vn",
    "s.shopee.vn",
    "shope.ee",
    "vn.shp.ee",
}


def vietnamese_slugify(text: str) -> str:
    if not text:
        return "san-pham"
    s = _VIETNAMESE_D_RE.sub(lambda m: "d" if m.group(0) == "đ" else "D", text)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.lower()
    s = _NON_ALNUM_RE.sub("-", s).strip("-")
    return s or "san-pham"


def parse_shopee_url(url: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """
    Extract (shop_id, item_id, guessed_title) from a Shopee Vietnam product URL.
    Returns (None, None, None) if IDs are not embedded in the URL (e.g. shortlinks).
    """
    if not url:
        return None, None, None
    cleaned = url.strip()
    m1 = _PATTERN_I_DOT.search(cleaned)
    if m1:
        shop_id, item_id = m1.group(1), m1.group(2)
        parsed = urlparse(cleaned)
        path_slug = parsed.path.lstrip("/")
        title_part = re.sub(r"-i\.\d+\.\d+.*$", "", path_slug)
        guessed = title_part.replace("-", " ").strip() if title_part else None
        return shop_id, item_id, guessed

    m2 = _PATTERN_PRODUCT_PATH.search(cleaned)
    if m2:
        return m2.group(1), m2.group(2), None

    return None, None, None


def is_valid_http_url(url: str) -> bool:
    if not url or not isinstance(url, str):
        return False
    try:
        parsed = urlparse(url.strip())
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False


def is_valid_shopee_or_affiliate_url(url: str) -> bool:
    if not is_valid_http_url(url):
        return False
    host = (urlparse(url.strip()).hostname or "").lower()
    return host in ALLOWED_SHOPEE_HOSTS or host.endswith(".shopee.vn")
