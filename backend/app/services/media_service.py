import io
import secrets
from pathlib import Path
from typing import Dict

from PIL import Image
from app.core.config import MEDIA_DIR, THUMB_DIR

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_UPLOAD_BYTES = 8 * 1024 * 1024  # 8 MB


def save_uploaded_image_with_webp_thumb(filename: str, raw_bytes: bytes) -> Dict[str, str]:
    """
    Validates admin-uploaded image using Pillow, converts/optimizes to WebP + generates
    a 480x480 WebP thumbnail. Never downloads or re-hosts Shopee copyrighted images without permission.
    """
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError("Dung lượng ảnh vượt quá giới hạn 8MB.")

    ext = Path(filename or "upload.jpg").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError("Định dạng ảnh không được hỗ trợ. Chỉ chấp nhận JPG, PNG, WEBP.")

    try:
        img = Image.open(io.BytesIO(raw_bytes))
        img.verify()
        img = Image.open(io.BytesIO(raw_bytes))
    except Exception as exc:
        raise ValueError(f"Tệp tải lên không phải hình ảnh hợp lệ: {exc}")

    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGBA" if "A" in img.getbands() else "RGB")

    token = secrets.token_hex(8)
    main_name = f"afv_{token}.webp"
    thumb_name = f"afv_{token}_thumb.webp"

    main_copy = img.copy()
    main_copy.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
    main_path = MEDIA_DIR / main_name
    main_copy.save(main_path, format="WEBP", quality=86, method=4)

    thumb_copy = img.copy()
    thumb_copy.thumbnail((480, 480), Image.Resampling.LANCZOS)
    thumb_path = THUMB_DIR / thumb_name
    thumb_copy.save(thumb_path, format="WEBP", quality=82, method=4)

    return {
        "source_url": f"/media/{main_name}",
        "local_path": str(main_path),
        "thumbnail_path": f"/media/thumbs/{thumb_name}",
    }
