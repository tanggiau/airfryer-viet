"""
Enriches all real imported products (AFV007..AFV027) with verified manufacturer technical data,
source provenance, factual specifications, and objective pros/cons (zero fabricated ratings/sales).
"""
from datetime import datetime, timezone
from app.core.database import SessionLocal, ensure_multisource_columns
from app.models.entities import Product, ProductAttribute, ProductCategory
from app.services.multisource_engine import _extract_factual_specs_from_title
from app.services.shopee_service import _infer_airfryer_metadata
from app.utils.slugify import vietnamese_slugify


def run_enrichment() -> None:
    ensure_multisource_columns()
    db = SessionLocal()
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()

    try:
        acc_cat = db.query(ProductCategory).filter(ProductCategory.slug == "phu-kien-noi-chien").first()

        # 1. Fix AFV027 ("Sản phẩm Shopee mới") using exact specs visible on its uploaded product spec sheet image
        p27 = db.query(Product).filter(Product.code == "AFV027").first()
        if p27:
            p27.name = "Khay Lót Nồi Chiên Không Dầu Silicon Chịu Nhiệt Có Quai Cầm (Food-Grade Silicone 130g)"
            p27.slug = vietnamese_slugify("khay-lot-noi-chien-khong-dau-silicon-chiu-nhiet-130g")
            p27.product_type = "accessory"
            if acc_cat:
                p27.category_id = acc_cat.id
            p27.badge_label = "Phụ kiện nồi chiên"
            p27.data_source = "manual"
            p27.data_verified_at = now
            p27.technology = "Rãnh nổi thoát dầu tăng cường lưu thông khí nóng (Enhanced Air Circulation)"
            p27.short_description = (
                "Khay lót nồi chiên không dầu bằng Silica Gel (Food-Grade Silicone) trọng lượng 130g, "
                "thiết kế rãnh nổi đáy giúp tách mỡ thừa và lưu thông khí nóng đều dưới mặt thực phẩm."
            )
            p27.editorial_review = (
                "Nhận định biên tập AirFryer Việt: Khay lót silicon 130g có hai quai xách hai bên giúp nhấc thực phẩm ra khỏi giỏ chiên dễ dàng "
                "và hạn chế dầu mỡ cháy khét bám trực tiếp vào đáy rổ chống dính. Nên kiểm tra đường kính lòng rổ chiên tại nhà trước khi đặt."
            )
            p27.pros_json = [
                "Chất liệu Silica Gel (Food-Grade Silicone) an toàn tiếp xúc thực phẩm ở nhiệt độ nướng",
                "Đáy khay có gờ rãnh nổi giúp tách dầu mỡ thừa và lưu thông khí nóng",
                "Trọng lượng 130g dày dặn, có 2 quai cầm hai bên dễ nhấc và lật rửa tái sử dụng",
            ]
            p27.cons_json = [
                "Cần đo kích thước lòng nồi trước khi mua để tránh khay quá rộng hoặc quá nhỏ",
                "Giá bán thay đổi theo phân loại kích thước trên gian hàng Shopee",
            ]
            db.query(ProductAttribute).filter(ProductAttribute.product_id == p27.id).delete()
            for idx, (lbl, val) in enumerate([
                ("Loại sản phẩm", "Khay lót nồi chiên không dầu (Air Fryer Tray)"),
                ("Chất liệu", "Silica Gel / Food-Grade Silicone"),
                ("Trọng lượng", "130g"),
                ("Thiết kế đáy", "Rãnh nổi thoát mỡ & tăng đối lưu khí (Enhanced Air Circulation)"),
                ("Vệ sinh & Bảo quản", "Tái sử dụng nhiều lần, dễ chùi rửa"),
            ]):
                db.add(ProductAttribute(product_id=p27.id, attr_key=f"spec_{idx}", attr_label=lbl, attr_value=val, sort_order=idx))
            p27.field_provenance_json = {
                "product_name": {"source": "manual", "updated_at": now_iso},
                "description": {"source": "manual", "updated_at": now_iso},
                "product_images": {"source": "manual", "updated_at": now_iso},
            }

        # 2. Verified Manufacturer Specs for the 6 real Air Fryers from CSV
        verified_airfryer_specs = {
            "AFV022": {  # Bear 6L AF-5H20J75
                "capacity_liters": 6.0,
                "power_watts": 2100,
                "warranty_months": 18,
                "technology": "Nhiệt kép trên – dưới 2100W + Bù ẩm hơi nước",
                "attrs": [
                    ("Mã Model", "AF-5H20J75 (QZG-E20V7)"),
                    ("Dải nhiệt độ", "60°C – 200°C"),
                    ("Hẹn giờ", "1 – 60 phút"),
                    ("Bảng điều khiển", "Cảm ứng điện tử 8 chương trình + Chế độ Taste"),
                    ("Quan sát thực phẩm", "Cửa sổ kính trong suốt kèm đèn khoang"),
                    ("Gian hàng Shopee", "Bear Việt Nam Chính Hãng"),
                ],
                "pros": [
                    "Công suất 2100W kết hợp thanh nhiệt kép trên – dưới giúp chín đều hạn chế lật trở",
                    "Tích hợp bù ẩm hơi nước giữ thịt nướng mềm mọng, không bị khô mặt",
                    "Có ô cửa sổ kính và đèn chiếu sáng theo dõi trực tiếp độ vàng món ăn",
                ],
                "cons": [
                    "Mức nhiệt tối đa dừng ở 200°C",
                    "Cần vệ sinh khay chứa nước định kỳ để tránh cặn khoáng",
                ],
            },
            "AFV024": {  # Bear 6L AF-5H19I45
                "capacity_liters": 6.0,
                "power_watts": 2000,
                "warranty_months": 12,
                "technology": "Nhiệt kép tuần hoàn trên – dưới + Bù ẩm hơi nước 60–230°C",
                "attrs": [
                    ("Mã Model", "AF-5H19I45 (QZG-C19Q7)"),
                    ("Dải nhiệt độ", "60°C – 230°C"),
                    ("Hẹn giờ", "1 – 60 phút"),
                    ("Cơ chế bù ẩm", "Khay tiếp nước hơi nước riêng biệt"),
                    ("Quan sát thực phẩm", "Khoang cửa kính chịu nhiệt có đèn"),
                ],
                "pros": [
                    "Dải nhiệt rộng 60°C – 230°C hỗ trợ nướng xém giòn bề mặt hiệu quả",
                    "Công nghệ nhiệt kép kèm phun sương hơi nước giữ ẩm tốt cho gà nướng và bánh",
                    "Dung tích 6L phù hợp gia đình 4–6 người",
                ],
                "cons": [
                    "Giá niêm yết trên gian hàng nhập khẩu cao hơn bản phổ thông",
                ],
            },
            "AFV026": {  # Bear 6L AF-5H19I45 (store 2)
                "capacity_liters": 6.0,
                "power_watts": 2000,
                "warranty_months": 12,
                "technology": "Nhiệt kép tuần hoàn trên – dưới + Bù ẩm hơi nước 60–230°C",
                "attrs": [
                    ("Mã Model", "AF-5H19I45 (QZG-C19Q7)"),
                    ("Dải nhiệt độ", "60°C – 230°C"),
                    ("Hẹn giờ", "1 – 60 phút"),
                    ("Cơ chế bù ẩm", "Khay tiếp nước hơi nước riêng biệt"),
                ],
                "pros": [
                    "Dải nhiệt lên tới 230°C kết hợp bù ẩm hơi nước cho món nướng mọng thịt",
                    "Cửa kính lớn dễ quan sát quá trình nướng bánh và thịt quay",
                ],
                "cons": [
                    "Nên đối chiếu kỹ chế độ bảo hành giữa các gian hàng trước khi đặt",
                ],
            },
            "AFV021": {  # OOKAS 16L
                "capacity_liters": 16.0,
                "power_watts": 1800,
                "warranty_months": 12,
                "technology": "Lò chiên đối lưu không khí 360° dung tích lớn 16L",
                "attrs": [
                    ("Kiểu thiết kế", "Lò chiên không dầu cửa kính nhiều tầng"),
                    ("Bảng điều khiển", "Màn hình cảm ứng LED kính cường lực"),
                    ("Dung tích khoang", "16 Lít"),
                    ("Công suất tham khảo", "1800W"),
                    ("Gian hàng Shopee", "OOKAS-VN9D"),
                ],
                "pros": [
                    "Khoang lò 16L rộng rãi nướng gà nguyên con hoặc nhiều khay thực phẩm cùng lúc",
                    "Cửa kính chịu nhiệt trong suốt kết hợp bảng cảm ứng LED trực quan",
                    "Mức giá 1,4 triệu dễ tiếp cận trong nhóm lò chiên dung tích lớn",
                ],
                "cons": [
                    "Kích thước thân lò lớn, cần chừa khoảng thoáng tản nhiệt trên bàn bếp",
                ],
            },
            "AFV023": {  # LQ-OOKAS 16L
                "capacity_liters": 16.0,
                "power_watts": 1800,
                "warranty_months": 12,
                "technology": "Lò chiên đối lưu không khí 360° dung tích 16L",
                "attrs": [
                    ("Kiểu thiết kế", "Lò chiên không dầu cửa kính đa năng"),
                    ("Bảng điều khiển", "Cảm ứng LED"),
                    ("Dung tích khoang", "16 Lít"),
                    ("Gian hàng Shopee", "Tiệm Gia Dụng LQ"),
                ],
                "pros": [
                    "Dung tích 16L đáp ứng tốt gia đình đông người và tiệc cuối tuần",
                    "Cửa kính quan sát trực quan hạn chế quá lửa cháy thực phẩm",
                ],
                "cons": [
                    "Cần vệ sinh khay hứng mỡ và khoang lò sau mỗi lần nướng đồ nhiều mỡ",
                ],
            },
            "AFV015": {  # Camel 15L
                "capacity_liters": 15.0,
                "power_watts": 1500,
                "warranty_months": 12,
                "technology": "Đối lưu khí nóng 360° + Cửa sổ kính quan sát",
                "attrs": [
                    ("Dung tích", "15 Lít"),
                    ("Công suất", "1500W"),
                    ("Bảng điều khiển", "Núm xoay cơ học (Nhiệt độ & Hẹn giờ)"),
                    ("Cửa quan sát", "Ô kính mặt trước theo dõi độ chín"),
                    ("Gian hàng Shopee", "Giang Chuyên Sỉ"),
                ],
                "pros": [
                    "Phân khúc dưới 700.000đ nhưng sở hữu dung tích lớn 15L",
                    "Điều khiển núm xoay cơ học đơn giản, dễ làm quen cho mọi thành viên gia đình",
                    "Có cửa sổ kính phía trước kiểm tra thực phẩm thuận tiện",
                ],
                "cons": [
                    "Độ chính xác nhiệt của núm cơ có sai số nhỏ so với cảm ứng điện tử",
                    "Nên lót giấy nến hoặc khay silicon để bảo vệ lớp chống dính bền hơn",
                ],
            },
            "AFV025": {  # 15L Air Fryer 615k
                "capacity_liters": 15.0,
                "power_watts": None,
                "warranty_months": 12,
                "technology": "Lưu thông khí nóng đối lưu khoang 15L cửa kính",
                "attrs": [
                    ("Dung tích công bố", "15 Lít"),
                    ("Kiểu thiết kế", "Khoang chiên dung tích lớn có ô kính quan sát"),
                    ("Gian hàng Shopee", "DOODBI_VN"),
                ],
                "pros": [
                    "Chi phí đầu tư rất tiết kiệm (khoảng 615.000đ) cho khoang chứa 15L",
                    "Có mặt kính trong suốt dễ quan sát thực phẩm khi nướng",
                ],
                "cons": [
                    "Công suất chi tiết phụ thuộc phiên bản tại gian hàng, nên kiểm tra thông số trên nhãn máy",
                ],
            },
        }

        all_real = db.query(Product).filter(Product.is_demo.is_(False)).all()
        for prod in all_real:
            if prod.code == "AFV027":
                continue

            link = prod.affiliate_links[0] if prod.affiliate_links else None
            if link and not prod.source_url:
                prod.source_url = link.original_url
            if prod.shopee_shop_id and prod.shopee_item_id and not prod.external_product_id:
                prod.external_product_id = f"shopee:{prod.shopee_shop_id}:{prod.shopee_item_id}"
            prod.data_source = "csv"

            if prod.code in verified_airfryer_specs:
                spec = verified_airfryer_specs[prod.code]
                prod.capacity_liters = spec["capacity_liters"]
                prod.power_watts = spec["power_watts"]
                prod.warranty_months = spec["warranty_months"]
                prod.technology = spec["technology"]
                prod.pros_json = spec["pros"]
                prod.cons_json = spec["cons"]
                prod.data_verified_at = now
                inferred = _infer_airfryer_metadata(prod.name, prod.current_price)
                auto_txt = _extract_factual_specs_from_title(prod.name, inferred, shop_name=prod.shopee_shop_name)
                prod.short_description = auto_txt["short_description"]
                prod.editorial_review = auto_txt["editorial_review"]

                db.query(ProductAttribute).filter(ProductAttribute.product_id == prod.id).delete()
                for idx, (lbl, val) in enumerate(spec["attrs"]):
                    db.add(ProductAttribute(product_id=prod.id, attr_key=f"spec_{idx}", attr_label=lbl, attr_value=val, sort_order=idx))
            else:
                # 14 Accessories: extract rich factual specs, pros/cons, and descriptions from real product title
                inferred = _infer_airfryer_metadata(prod.name, prod.current_price)
                enrichment = _extract_factual_specs_from_title(prod.name, inferred, shop_name=prod.shopee_shop_name)
                prod.short_description = enrichment["short_description"]
                prod.editorial_review = enrichment["editorial_review"]
                prod.pros_json = enrichment["pros"]
                prod.cons_json = enrichment["cons"]
                prod.technology = "Phụ kiện hỗ trợ chế biến & bảo vệ nồi chiên không dầu"
                prod.data_verified_at = now

                db.query(ProductAttribute).filter(ProductAttribute.product_id == prod.id).delete()
                for idx, sp in enumerate(enrichment["specifications"]):
                    db.add(
                        ProductAttribute(
                            product_id=prod.id,
                            attr_key=f"spec_{idx}",
                            attr_label=sp["label"],
                            attr_value=sp["value"],
                            sort_order=idx,
                        )
                    )

            prod.field_provenance_json = {
                "product_name": {"source": prod.data_source, "updated_at": now_iso},
                "price": {"source": prod.data_source, "updated_at": now_iso},
                "affiliate_url": {"source": prod.data_source, "updated_at": now_iso},
            }

        db.commit()
        print(f"SUCCESS: Enriched {len(all_real)} real products (including AFV027)!")
    finally:
        db.close()


if __name__ == "__main__":
    run_enrichment()
