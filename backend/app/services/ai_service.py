from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.models.entities import Article, Product
from app.utils.slugify import vietnamese_slugify


def _family_recommendation(capacity: Optional[float]) -> str:
    if capacity is None:
        return "Tùy thuộc vào dung tích thực tế theo công bố của hãng"
    if capacity < 4.5:
        return "Phù hợp cá nhân, sinh viên hoặc gia đình nhỏ 1–3 người"
    if capacity <= 6.5:
        return "Phù hợp gia đình tiêu chuẩn 3–5 người"
    return "Phù hợp gia đình đông 5–8 người hoặc nhu cầu nướng gà nguyên con, nhiều khay"


def generate_grounded_ai_content(
    db: Session,
    task: str,
    product_id: Optional[int] = None,
    topic: str = "",
    save_as_draft: bool = True,
    author_id: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Hybrid Local AI Content Assistant ($0/month cost, zero external paid API lock-in).
    Strictly grounded in verified DB fields:
    - Never fabricates personal usage claims ("chúng tôi đã dùng thử 6 tháng...").
    - Never fabricates missing technical specifications (marks unknown fields clearly for Editor review).
    - Any generated article is strictly saved as status='draft' and is_ai_generated=True.
    """
    product: Optional[Product] = None
    if product_id:
        product = db.query(Product).filter(Product.id == product_id).first()

    p_name = product.name if product else (topic.strip() or "Nồi chiên không dầu")
    brand_name = (product.brand.name if product and product.brand else "Thương hiệu chính hãng")
    cap_str = f"{product.capacity_liters:g} lít" if (product and product.capacity_liters) else "[Cần bổ sung dung tích từ hãng]"
    pow_str = f"{product.power_watts}W" if (product and product.power_watts) else "[Cần bổ sung công suất từ hãng]"
    tech_str = (product.technology if product and product.technology else "[Cần đối chiếu công nghệ gia nhiệt từ tài liệu hãng]")
    price_str = f"{product.current_price:,}đ".replace(",", ".") if (product and product.current_price) else "[Xem giá cập nhật tại Shopee]"
    warranty_str = f"{product.warranty_months} tháng" if (product and product.warranty_months) else "[Theo chính sách gian hàng]"
    type_map = {
        "single_basket": "Nồi chiên giỏ kéo đơn",
        "dual_basket": "Nồi chiên hai ngăn độc lập",
        "oven_glass": "Lò chiên không dầu cửa kính",
        "steam_fryer": "Nồi chiên kết hợp hấp",
        "accessory": "Phụ kiện nồi chiên không dầu",
    }
    p_type_label = type_map.get(product.product_type if product else "", "Nồi chiên không dầu")

    result: Dict[str, Any] = {
        "task": task,
        "provider": "local_hybrid_grounded_v1",
        "requires_editorial_review": True,
        "disclaimer": "Bản nháp được tạo tự động dựa trên thông số có sẵn trong cơ sở dữ liệu. Biên tập viên bắt buộc kiểm tra đối chiếu trước khi xuất bản.",
    }

    if task == "seo_title":
        result["suggestions"] = [
            f"Đánh giá {p_name}: Phân tích thông số, Ưu nhược điểm & Giá bán mới nhất",
            f"{p_name} có phù hợp cho gia đình bạn? So sánh thông số & Nơi mua uy tín",
            f"Tìm hiểu {p_name} ({cap_str}): Chi tiết cấu hình và lưu ý trước khi mua",
        ]

    elif task == "keywords":
        base_kw = p_name.lower()
        result["keywords"] = {
            "primary": [base_kw, f"đánh giá {base_kw}", f"giá {base_kw}"],
            "secondary": [
                f"nồi chiên không dầu {brand_name.lower()}",
                f"nồi chiên không dầu {cap_str}" if product and product.capacity_liters else "nồi chiên không dầu gia đình",
                f"mua {base_kw} chính hãng",
                "cách vệ sinh nồi chiên không dầu",
            ],
        }

    elif task == "related_topics":
        result["related_articles"] = [
            f"So sánh các dòng nồi chiên không dầu {brand_name} theo dung tích",
            f"Hướng dẫn vệ sinh lòng nồi và thanh nhiệt cho {p_type_label.lower()}",
            "5 lưu ý chọn giấy nến và khay silicon an toàn cho nồi chiên không dầu",
            "Bảng nhiệt độ & thời gian nướng chuẩn cho 10 món gia đình Việt",
        ]

    elif task == "grounded_faq":
        faqs: List[Dict[str, str]] = [
            {
                "question": f"{p_name} có dung tích và công suất bao nhiêu?",
                "answer": f"Theo dữ liệu sản phẩm ghi nhận trên hệ thống, {p_name} thuộc dòng {p_type_label.lower()}, dung tích {cap_str} và công suất {pow_str}.",
            },
            {
                "question": f"{p_name} phù hợp với gia đình bao nhiêu người?",
                "answer": f"{_family_recommendation(product.capacity_liters if product else None)}.",
            },
            {
                "question": f"Giá tham khảo hiện tại của {p_name} là bao nhiêu?",
                "answer": f"Mức giá đồng bộ gần nhất trên hệ thống là {price_str}. Giá trên Shopee có thể thay đổi tùy khung giờ khuyến mãi và voucher của gian hàng.",
            },
            {
                "question": f"Chế độ bảo hành của {p_name} như thế nào?",
                "answer": f"Thông tin bảo hành ghi nhận: {warranty_str}. Người mua nên kiểm tra nhãn Shopee Mall / Official Store trước khi đặt hàng.",
            },
        ]
        result["faq_items"] = faqs

    elif task == "product_description":
        result["draft_markdown"] = (
            f"**{p_name}** là mẫu {p_type_label.lower()} đến từ thương hiệu **{brand_name}**, "
            f"sở hữu dung tích **{cap_str}** cùng mức công suất **{pow_str}**.\n\n"
            f"- **Phân loại thiết kế:** {p_type_label}\n"
            f"- **Công nghệ gia nhiệt:** {tech_str}\n"
            f"- **Đối tượng sử dụng gợi ý:** {_family_recommendation(product.capacity_liters if product else None)}\n"
            f"- **Giá đồng bộ tham khảo:** {price_str}\n\n"
            f"*Lưu ý biên tập: Vui lòng đối chiếu thêm chất liệu chống dính và phụ kiện đi kèm từ thông số nhà sản xuất trước khi đăng.*"
        )

    else:
        # review_outline or save_draft_article
        outline_md = f"""## 1. Tổng quan thông số nhà sản xuất công bố

- **Sản phẩm:** {p_name}
- **Thương hiệu:** {brand_name}
- **Kiểu thiết kế:** {p_type_label}
- **Dung tích:** {cap_str}
- **Công suất:** {pow_str}
- **Công nghệ:** {tech_str}
- **Bảo hành tham khảo:** {warranty_str}
- **Mức giá ghi nhận:** {price_str}

## 2. Phân tích đối tượng sử dụng phù hợp

{_family_recommendation(product.capacity_liters if product else None)}. Thiết kế dạng **{p_type_label.lower()}** hướng tới nhu cầu chế biến giảm dầu mỡ hằng ngày trong gian bếp gia đình.

## 3. Điểm mạnh & Điểm cần lưu ý (Dành cho Biên tập viên kiểm duyệt)

### Ưu điểm dựa trên cấu hình
{chr(10).join(f"- {p}" for p in (product.pros_json if product and product.pros_json else ["[Biên tập viên bổ sung ưu điểm xác thực từ thông số]"]))}

### Điểm cần cân nhắc trước khi mua
{chr(10).join(f"- {c}" for c in (product.cons_json if product and product.cons_json else ["[Biên tập viên bổ sung giới hạn về kích thước/phụ kiện]"]))}

## 4. Kết luận & Khuyến nghị mua hàng minh bạch

Trước khi quyết định đặt mua **{p_name}**, bạn nên kiểm tra kỹ gian hàng chính hãng trên Shopee và đối chiếu kích thước bàn bếp thực tế.
"""
        result["draft_markdown"] = outline_md
        if save_as_draft:
            title = f"[Bản nháp AI] Phân tích & Tư vấn chọn mua {p_name}"
            base_slug = vietnamese_slugify(f"phan-tich-{p_name}")
            slug = base_slug
            idx = 2
            while db.query(Article).filter(Article.slug == slug).first():
                slug = f"{base_slug}-{idx}"
                idx += 1

            draft = Article(
                title=title,
                slug=slug,
                excerpt=f"Bản nháp phân tích thông số kỹ thuật và tư vấn chọn mua {p_name} chờ biên tập viên phê duyệt.",
                content_markdown=outline_md,
                article_type="review" if product else "guide",
                status="draft",  # MANDATORY: never auto-publish AI content!
                is_ai_generated=True,
                related_product_ids_json=[product.id] if product else [],
                author_id=author_id,
            )
            db.add(draft)
            db.commit()
            db.refresh(draft)
            result["saved_draft_article"] = {
                "id": draft.id,
                "title": draft.title,
                "slug": draft.slug,
                "status": draft.status,
            }

    return result
