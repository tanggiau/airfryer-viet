from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.models.entities import (
    AffiliateLink,
    Article,
    ArticleCategory,
    Banner,
    Brand,
    Product,
    ProductAttribute,
    ProductCategory,
    ProductImage,
    ProductPriceHistory,
    Role,
    Setting,
    User,
)


def seed_initial_data(db: Session) -> None:
    """
    Idempotently initializes roles, initial admin account, categories, brands,
    and clearly-badged DEMO data (is_demo=True) with zero fabricated user review counts.
    """
    # 1. Roles
    roles_spec = {
        "admin": ("Quản trị viên toàn quyền", ["*"]),
        "editor": ("Biên tập viên nội dung & sản phẩm", ["products:write", "articles:write", "seo:write"]),
        "analyst": ("Chuyên viên phân tích dữ liệu", ["dashboard:read", "analytics:read"]),
    }
    role_map = {}
    for r_name, (desc, perms) in roles_spec.items():
        role = db.query(Role).filter(Role.name == r_name).first()
        if not role:
            role = Role(name=r_name, description=desc, permissions_json=perms)
            db.add(role)
            db.flush()
        role_map[r_name] = role

    # 2. Initial Admin User
    admin_email = settings.INITIAL_ADMIN_EMAIL.lower().strip()
    admin_user = db.query(User).filter(User.email == admin_email).first()
    if not admin_user:
        admin_user = User(
            email=admin_email,
            password_hash=hash_password(settings.INITIAL_ADMIN_PASSWORD),
            full_name=settings.INITIAL_ADMIN_NAME,
            role_id=role_map["admin"].id,
            is_active=True,
        )
        db.add(admin_user)
        db.flush()

    # 3. Default Settings
    default_settings = [
        (
            "affiliate_disclosure",
            "compliance",
            "Công bố minh bạch: AirFryer Việt là chuyên trang đánh giá và tư vấn độc lập. Website sử dụng liên kết tiếp thị liên kết (Shopee Affiliate) và có thể nhận một khoản hoa hồng nhỏ khi bạn mua hàng qua liên kết mà không làm thay đổi mức giá bạn thanh toán.",
        ),
        ("sync_price_hours", "sync_schedule", "6"),
        ("sync_link_hours", "sync_schedule", "12"),
        ("sync_info_hours", "sync_schedule", "24"),
        ("sync_image_hours", "sync_schedule", "24"),
        ("sync_paused", "sync_schedule", "false"),
        ("sync_rate_limit_per_min", "sync_schedule", "30"),
    ]
    for s_key, s_grp, s_val in default_settings:
        if not db.query(Setting).filter(Setting.setting_key == s_key).first():
            db.add(Setting(setting_key=s_key, setting_group=s_grp, setting_value=s_val))

    if not settings.SEED_DEMO_DATA:
        db.commit()
        return

    if db.query(Product).count() > 0 or db.query(ProductCategory).count() > 0:
        db.commit()
        return

    # 4. Product Categories (6 required segments + Accessories)
    cats_data = [
        ("Nồi chiên dưới 1 triệu", "noi-chien-duoi-1-trieu", "Lựa chọn tiết kiệm cho sinh viên, người ở trọ và gia đình nhỏ.", "wallet", {"max_price": 1000000}, 1),
        ("Nồi chiên từ 1–2 triệu", "noi-chien-tu-1-2-trieu", "Phân khúc phổ biến nhất cho gia đình trẻ 3–5 thành viên.", "sparkles", {"min_price": 1000000, "max_price": 2000000}, 2),
        ("Nồi chiên từ 2–3 triệu", "noi-chien-tu-2-3-trieu", "Thương hiệu lớn, cảm ứng chuẩn nhiệt và chống dính cao cấp.", "award", {"min_price": 2000000, "max_price": 3000000}, 3),
        ("Nồi chiên cao cấp", "noi-chien-cao-cap", "Công nghệ đối lưu kép, hấp kết hợp chiên và độ bền lâu dài.", "crown", {"min_price": 3000000}, 4),
        ("Nồi chiên dung tích lớn", "noi-chien-dung-tich-lon", "Dung tích từ 6.5L – 15L nướng gà nguyên con và tiệc gia đình.", "maximize", {"min_capacity": 6.5}, 5),
        ("Nồi chiên hai ngăn", "noi-chien-hai-ngan", "2 giỏ chiên độc lập chế biến 2 món song song không lẫn vị.", "columns", {"product_type": "dual_basket"}, 6),
        ("Phụ kiện nồi chiên", "phu-kien-noi-chien", "Giấy nến, khay silicon, bình xịt dầu phun sương và vỉ nướng tầng.", "utensils", {"product_type": "accessory"}, 7),
    ]
    cat_map = {}
    for name, slug, desc, icon, preset, order in cats_data:
        c = ProductCategory(name=name, slug=slug, description=desc, icon=icon, filter_preset_json=preset, sort_order=order)
        db.add(c)
        db.flush()
        cat_map[slug] = c

    # 5. Brands
    brands_data = [
        ("Philips", "philips", "Hà Lan", "Thương hiệu tiên phong công nghệ Rapid Air đáy sao biển."),
        ("Cosori", "cosori", "Mỹ", "Thiết kế giỏ vuông hiện đại, bảng điều khiển kính nghiêng trực quan."),
        ("Tefal", "tefal", "Pháp", "Nổi tiếng với lớp chống dính bền bỉ và dòng kết hợp vỉ nướng nhôm đúc."),
        ("Ninja", "ninja", "Mỹ", "Dẫn đầu phân khúc nồi chiên hai ngăn độc lập DualZone."),
        ("Kalite", "kalite", "Việt Nam", "Đa dạng dòng lò chiên không dầu cửa kính dung tích lớn nhiều phụ kiện."),
        ("Xiaomi", "xiaomi", "Trung Quốc", "Thiết kế tối giản, kết nối ứng dụng thông minh Mi Home."),
        ("Gaabor", "gaabor", "Đức / Châu Á", "Phân khúc bình dân dễ tiếp cận với cửa sổ kính trực quan."),
    ]
    brand_map = {}
    for b_name, b_slug, country, desc in brands_data:
        b = Brand(name=b_name, slug=b_slug, country=country, description=desc, is_featured=True)
        db.add(b)
        db.flush()
        brand_map[b_slug] = b

    # 6. Home Hero Banner
    db.add(
        Banner(
            title="Chọn Đúng Nồi Chiên Không Dầu Cho Căn Bếp Hiện Đại.",
            subtitle="Đánh giá biên tập độc lập, đối chiếu thông số minh bạch và cập nhật mức giá chính hãng trên Shopee Mall cho gia đình Việt.",
            badge_text="CHUYÊN TRANG NỒI CHIÊN KHÔNG DẦU VIỆT NAM",
            image_url="/images/hero-airfryer-editorial.svg",
            cta_primary_label="Khám phá sản phẩm",
            cta_primary_url="/noi-chien-khong-dau",
            cta_secondary_label="Xem đánh giá",
            cta_secondary_url="/blog?category=review-san-pham",
            placement="home_hero",
            sort_order=1,
            is_active=True,
        )
    )

    # 7. Clearly marked DEMO Products (is_demo=True, no fabricated customer ratings!)
    now = datetime.now(timezone.utc)
    demo_products = [
        {
            "code": "AFV001",
            "name": "Nồi chiên không dầu Philips Essential XL HD9280/90 6.2L",
            "slug": "noi-chien-khong-dau-philips-hd9280-90-6-2l",
            "shopee_shop_id": "100001",
            "shopee_item_id": "928090001",
            "brand": "philips",
            "cat": "noi-chien-tu-2-3-trieu",
            "type": "single_basket",
            "cap": 6.2,
            "power": 2000,
            "tech": "Rapid Air đáy sao xoáy nhiệt đối lưu",
            "warranty": 24,
            "price": 2790000,
            "orig": 3690000,
            "badge": "DEMO • Đề xuất biên tập",
            "score": 9.3,
            "featured": True,
            "top_rated": True,
            "img": "/images/demo-philips-xl.svg",
            "short": "Mẫu nồi giỏ kéo 6.2L sử dụng thiết kế đáy sao Rapid Air giúp luồng khí nóng lưu thông mạnh dưới đáy rổ, phù hợp gia đình 4–6 người.",
            "supplier": "Thông tin từ nhà sản xuất: Dung tích tổng 6.2L (rổ chiên 1.2kg), công suất 2000W, màn hình cảm ứng LED 7 chế độ cài sẵn, kết nối ứng dụng công thức NutriU.",
            "editorial": "Góc nhìn biên tập AirFryer Việt (Dữ liệu Demo): Philips HD9280/90 tập trung vào hiệu suất gia nhiệt ổn định và lớp chống dính lòng rổ dễ vệ sinh. Điểm cần lưu ý là dòng máy này không trang bị ô cửa kính quan sát thực phẩm bên trong.",
            "pros": ["Công suất 2000W gia nhiệt nhanh, ít phải lật thực phẩm", "Giỏ chiên tháo rời bằng lẫy bấm chắc chắn", "Bảo hành chính hãng Philips 24 tháng"],
            "cons": ["Không có cửa sổ kính theo dõi độ vàng", "Vỏ nhựa bóng dễ bám vân tay nếu tay dính dầu"],
            "attrs": [("Điều khiển", "Cảm ứng LED + App NutriU"), ("Dải nhiệt", "80 – 200°C"), ("Hẹn giờ", "Tối đa 60 phút"), ("Chất liệu lòng nồi", "Hợp kim phủ chống dính không chứa PFOA")],
            "url": "https://shopee.vn/Philips-Official-HD9280-i.100001.928090001",
        },
        {
            "code": "AFV002",
            "name": "Nồi chiên không dầu Cosori CAF-L501 5.5L Giỏ Vuông",
            "slug": "noi-chien-khong-dau-cosori-caf-l501-5-5l",
            "shopee_shop_id": "100002",
            "shopee_item_id": "50100002",
            "brand": "cosori",
            "cat": "noi-chien-tu-1-2-trieu",
            "type": "single_basket",
            "cap": 5.5,
            "power": 1700,
            "tech": "Air Crisp gia nhiệt tối đa 230°C",
            "warranty": 24,
            "price": 1890000,
            "orig": 2590000,
            "badge": "DEMO • Tối ưu tầm trung",
            "score": 9.1,
            "featured": True,
            "top_rated": True,
            "img": "/images/demo-cosori-l501.svg",
            "short": "Thiết kế giỏ chiên vuông 5.5L tối ưu diện tích bề mặt xếp đồ ăn, bảng điều khiển kính cường lực đặt trên đỉnh máy giúp thao tác không cần cúi người.",
            "supplier": "Thông tin từ nhà sản xuất: Dung tích 5.5L, công suất 1700W, nhiệt độ 75°C – 230°C, 9 chương trình nấu tự động, khay chiên phủ chống dính tháo rời.",
            "editorial": "Góc nhìn biên tập AirFryer Việt (Dữ liệu Demo): Mức nhiệt trần 230°C giúp tạo lớp vỏ xém giòn cho cánh gà và thịt quay tốt hơn mức 200°C tiêu chuẩn. Giỏ vuông xếp sườn miếng hoặc bánh mì lát thuận tiện hơn giỏ tròn.",
            "pros": ["Dải nhiệt lên tới 230°C tạo độ xém mặt nhanh", "Bảng cảm ứng đặt mặt trên dễ quan sát", "Lòng nồi vuông tận dụng tốt diện tích đáy"],
            "cons": ["Không có ô kính quan sát trực tiếp"],
            "attrs": [("Điều khiển", "Cảm ứng mặt kính trên đỉnh nồi"), ("Dải nhiệt", "75 – 230°C"), ("Độ ồn công bố", "~55 dB"), ("Kiểu lòng nồi", "Giỏ vuông vỉ rời")],
            "url": "https://shopee.vn/Cosori-Official-CAF-L501-i.100002.50100002",
        },
        {
            "code": "AFV003",
            "name": "Nồi chiên không dầu hai ngăn Ninja Foodi DualZone AF300 7.6L",
            "slug": "noi-chien-hai-ngan-ninja-foodi-dualzone-af300-7-6l",
            "shopee_shop_id": "100003",
            "shopee_item_id": "30076003",
            "brand": "ninja",
            "cat": "noi-chien-hai-ngan",
            "type": "dual_basket",
            "cap": 7.6,
            "power": 2400,
            "tech": "DualZone 2 vùng nhiệt độc lập Smart Finish",
            "warranty": 12,
            "price": 3890000,
            "orig": 4790000,
            "badge": "DEMO • Hai ngăn cao cấp",
            "score": 9.4,
            "featured": True,
            "top_rated": True,
            "img": "/images/demo-ninja-dual.svg",
            "short": "Trang bị 2 ngăn kéo riêng biệt (3.8L x 2) cùng chế độ Smart Finish tự căn chỉnh để hai món chín hoàn tất cùng một thời điểm.",
            "supplier": "Thông tin từ nhà sản xuất: Tổng dung tích 7.6L (2 ngăn 3.8L), công suất 2400W, 6 chức năng chế biến (Max Crisp, Air Fry, Roast, Bake, Reheat, Dehydrate).",
            "editorial": "Góc nhìn biên tập AirFryer Việt (Dữ liệu Demo): Giải pháp lý tưởng cho gia đình bận rộn muốn nấu món mặn và rau củ/khoai tây cùng lúc mà không lẫn gia vị. Tuy nhiên bề ngang máy khá rộng và tổng dung tích chia đôi nên không nướng được gà nguyên con cỡ lớn trong 1 ngăn.",
            "pros": ["Chế biến 2 món khác nhiệt độ hoàn tất cùng lúc (Smart Finish)", "Chế độ Max Crisp 240°C chuyên cho thực phẩm đông lạnh", "Lòng phủ Ceramic dễ chùi rửa"],
            "cons": ["Chiều ngang lớn, chiếm diện tích mặt bàn bếp", "Mỗi ngăn đơn 3.8L không vừa gà nguyên con lớn"],
            "attrs": [("Cấu trúc ngăn", "2 ngăn độc lập (3.8L + 3.8L)"), ("Dải nhiệt", "40 – 240°C"), ("Tính năng đồng bộ", "Smart Finish & Match Cook"), ("Công suất tổng", "2400W")],
            "url": "https://shopee.vn/Ninja-DualZone-AF300-i.100003.30076003",
        },
        {
            "code": "AFV004",
            "name": "Lò chiên không dầu cửa kính Kalite Q10 10 Lít",
            "slug": "lo-chien-khong-dau-cua-kinh-kalite-q10-10-lit",
            "shopee_shop_id": "100004",
            "shopee_item_id": "10100004",
            "brand": "kalite",
            "cat": "noi-chien-dung-tich-lon",
            "type": "oven_glass",
            "cap": 10.0,
            "power": 1800,
            "tech": "Lò đối lưu cửa kính + Trục xiên quay 360°",
            "warranty": 12,
            "price": 2290000,
            "orig": 3190000,
            "badge": "DEMO • Lò chiên đa năng",
            "score": 8.8,
            "featured": True,
            "top_rated": False,
            "img": "/images/demo-kalite-q10.svg",
            "short": "Kết hợp nồi chiên không dầu và lò nướng mini 10L có cửa kính 2 lớp, đèn khoang lò và bộ xiên quay gà, lồng quay khoai tây.",
            "supplier": "Thông tin từ nhà sản xuất: Dung tích 10L, công suất 1800W, khoang lò thép không gỉ Inox 304, đi kèm khay hứng dầu, vỉ lưới, xiên quay và lồng quay.",
            "editorial": "Góc nhìn biên tập AirFryer Việt (Dữ liệu Demo): Phù hợp người thích quan sát thực phẩm qua cửa kính và tận dụng nhiều tầng khay. Do cấu trúc khoang vuông nhiều khe đỡ, người dùng nên lau khoang ngay sau khi lò nguội bớt để tránh dầu mỡ bám lâu trên lưới chắn quạt.",
            "pros": ["Khoang Inox 304 hạn chế nỗi lo bong chống dính thành lò", "Có đèn và cửa kính theo dõi trực tiếp", "Kèm trục quay gà và lồng đảo khoai tiện dụng"],
            "cons": ["Vệ sinh các khe rãnh trong khoang mất nhiều thời gian hơn nồi giỏ kéo"],
            "attrs": [("Chất liệu khoang", "Inox 304"), ("Cửa quan sát", "Kính chịu nhiệt 2 lớp tháo rời"), ("Phụ kiện", "Xiên quay, lồng quay, khay lưới, khay hứng mỡ"), ("Dải nhiệt", "80 – 200°C")],
            "url": "https://shopee.vn/Kalite-Official-Q10-i.100004.10100004",
        },
        {
            "code": "AFV005",
            "name": "Nồi chiên kết hợp nướng vỉ Tefal Easy Fry & Grill EY505815 4.2L",
            "slug": "noi-chien-ket-hop-nuong-tefal-ey505815-4-2l",
            "shopee_shop_id": "100005",
            "shopee_item_id": "50581505",
            "brand": "tefal",
            "cat": "noi-chien-tu-2-3-trieu",
            "type": "single_basket",
            "cap": 4.2,
            "power": 1550,
            "tech": "Extra Crisp + Vỉ nướng nhôm đúc nguyên khối",
            "warranty": 24,
            "price": 2150000,
            "orig": 2990000,
            "badge": "DEMO • 2 trong 1 Chiên & Nướng vỉ",
            "score": 8.9,
            "featured": True,
            "top_rated": True,
            "img": "/images/demo-tefal-grill.svg",
            "short": "Đi kèm vỉ nướng nhôm đúc dày giữ nhiệt sâu, giúp áp chảo bít tết, cá hồi và sườn nướng lên vân đẹp mà hạn chế khói trong bếp kín.",
            "supplier": "Thông tin từ nhà sản xuất: Dung tích 4.2L, công suất 1550W, 8 chương trình cảm ứng tự động, kèm 1 vỉ nướng nhôm đúc chống dính.",
            "editorial": "Góc nhìn biên tập AirFryer Việt (Dữ liệu Demo): Điểm khác biệt lớn nhất nằm ở tấm vỉ nhôm đúc truyền nhiệt trực tiếp tạo vết xém BBQ. Dung tích 4.2L vừa vặn cho gia đình 2–4 người trong căn hộ chung cư.",
            "pros": ["Vỉ nhôm đúc truyền nhiệt tốt cho món nướng áp chảo", "Lớp chống dính Tefal bền và an toàn", "Kiểu dáng gọn cho bếp chung cư"],
            "cons": ["Dung tích 4.2L khá khiêm tốn với gia đình trên 5 người"],
            "attrs": [("Vỉ nướng đi kèm", "Nhôm đúc nguyên khối phủ chống dính"), ("Chương trình cài sẵn", "8 chế độ cảm ứng"), ("Dải nhiệt", "80 – 200°C"), ("Bảo hành", "24 tháng chính hãng")],
            "url": "https://shopee.vn/Tefal-Official-EY505815-i.100005.50581505",
        },
        {
            "code": "AFV006",
            "name": "Nồi chiên không dầu cửa sổ kính Gaabor GA-M6A 5.5L Núm Cơ",
            "slug": "noi-chien-khong-dau-gaabor-ga-m6a-5-5l",
            "shopee_shop_id": "100006",
            "shopee_item_id": "60055006",
            "brand": "gaabor",
            "cat": "noi-chien-duoi-1-trieu",
            "type": "single_basket",
            "cap": 5.5,
            "power": 1500,
            "tech": "Đối lưu Cyclone Air + Ô kính quan sát",
            "warranty": 12,
            "price": 790000,
            "orig": 1290000,
            "badge": "DEMO • Ngân sách dưới 1 triệu",
            "score": 8.3,
            "featured": True,
            "top_rated": False,
            "img": "/images/demo-gaabor-55.svg",
            "short": "Mẫu nồi phổ thông dưới 1 triệu đồng trang bị 2 núm xoay cơ học dễ thao tác cho người lớn tuổi và có cửa sổ kính nhìn thực phẩm.",
            "supplier": "Thông tin từ nhà sản xuất: Dung tích 5.5L, công suất 1500W, điều khiển 2 núm xoay cơ học (nhiệt độ & hẹn giờ 30 phút), tự ngắt khi kéo giỏ.",
            "editorial": "Góc nhìn biên tập AirFryer Việt (Dữ liệu Demo): Phù hợp sinh viên hoặc người mới làm quen nồi chiên với chi phí thấp. Nên lót giấy nến đục lỗ hoặc vệ sinh bằng bọt biển mềm để duy trì tuổi thọ lớp chống dính.",
            "pros": ["Chi phí đầu tư dưới 1 triệu đồng rất dễ tiếp cận", "2 núm xoay cơ học trực quan, dễ dùng", "Có ô kính theo dõi món ăn"],
            "cons": ["Độ chính xác nhiệt độ núm cơ thấp hơn bảng điện tử", "Lớp chống dính mỏng hơn các dòng tầm trung - cao cấp"],
            "attrs": [("Điều khiển", "2 núm xoay cơ học"), ("Cửa sổ quan sát", "Có ô kính mặt trước"), ("Hẹn giờ", "0 – 30 phút"), ("Công suất", "1500W")],
            "url": "https://shopee.vn/Gaabor-Official-GA-M6A-i.100006.60055006",
        },
    ]

    created_prod_ids = []
    for item in demo_products:
        prod = Product(
            code=item["code"],
            name=item["name"],
            slug=item["slug"],
            shopee_shop_id=item["shopee_shop_id"],
            shopee_item_id=item["shopee_item_id"],
            shopee_shop_name=f"{brand_map[item['brand']].name} Official Store (Demo)",
            brand_id=brand_map[item["brand"]].id,
            category_id=cat_map[item["cat"]].id,
            status="active",
            product_type=item["type"],
            capacity_liters=item["cap"],
            power_watts=item["power"],
            technology=item["tech"],
            warranty_months=item["warranty"],
            current_price=item["price"],
            original_price=item["orig"],
            price_updated_at=now,
            official_rating=None,  # Explicitly None on demo data — zero fake ratings!
            official_sold_count=None,
            badge_label=item["badge"],
            short_description=item["short"],
            supplier_description=item["supplier"],
            editorial_review=item["editorial"],
            editorial_score=item["score"],
            pros_json=item["pros"],
            cons_json=item["cons"],
            is_featured=item["featured"],
            is_top_rated=item["top_rated"],
            is_demo=True,
            sync_status="manual",
        )
        db.add(prod)
        db.flush()
        created_prod_ids.append(prod.id)

        db.add(
            ProductImage(
                product_id=prod.id,
                source_url=item["img"],
                thumbnail_path=item["img"],
                alt_text=item["name"],
                is_primary=True,
                sort_order=0,
            )
        )
        for s_idx, (a_label, a_val) in enumerate(item["attrs"]):
            db.add(
                ProductAttribute(
                    product_id=prod.id,
                    attr_key=f"spec_{s_idx}",
                    attr_label=a_label,
                    attr_value=a_val,
                    sort_order=s_idx,
                )
            )
        db.add(
            AffiliateLink(
                product_id=prod.id,
                platform="shopee",
                original_url=item["url"],
                affiliate_url=item["url"],
                shopee_shop_id=item["shopee_shop_id"],
                shopee_item_id=item["shopee_item_id"],
                campaign_id="demo_launch",
                sub_id_1="airfryerviet_demo",
                link_status="active",
                is_primary=True,
                created_by=admin_user.id,
                updated_by=admin_user.id,
            )
        )
        db.add(
            ProductPriceHistory(
                product_id=prod.id,
                price=item["price"],
                original_price=item["orig"],
                source="manual",
            )
        )

    # 8. Article Categories (6 required blog categories)
    art_cats_spec = [
        ("Kinh nghiệm chọn nồi", "kinh-nghiem-chon-noi", "Cẩm nang chọn dung tích, công suất và chất liệu lòng nồi an toàn.", 1),
        ("Review sản phẩm", "review-san-pham", "Phân tích chuyên sâu thông số và ưu nhược điểm từng model.", 2),
        ("So sánh thương hiệu", "so-sanh-thuong-hieu", "Đặt lên bàn cân Philips, Cosori, Tefal, Ninja và Kalite.", 3),
        ("Công thức nấu ăn", "cong-thuc-nau-an", "Thực đơn món ngon chuẩn nhiệt độ & thời gian bằng nồi chiên không dầu.", 4),
        ("Mẹo sử dụng", "meo-su-dung", "Bí quyết nướng giòn đều, không khô thịt và tiết kiệm điện.", 5),
        ("Hướng dẫn vệ sinh", "huong-dan-ve-sinh", "Cách làm sạch mâm nhiệt mai-so và bảo vệ lớp chống dính bền lâu.", 6),
    ]
    art_cat_map = {}
    for ac_name, ac_slug, ac_desc, ac_ord in art_cats_spec:
        ac = ArticleCategory(name=ac_name, slug=ac_slug, description=ac_desc, sort_order=ac_ord)
        db.add(ac)
        db.flush()
        art_cat_map[ac_slug] = ac

    # 9. Editorial Articles (Guides, Reviews, Brand Comparisons, Recipes, Cleaning)
    demo_articles = [
        {
            "title": "Cách chọn nồi chiên không dầu chuẩn nhu cầu gia đình Việt: Dung tích, Kiểu nồi & Chất liệu",
            "slug": "cach-chon-noi-chien-khong-dau-chuan-nhu-cau-gia-dinh",
            "cat": "kinh-nghiem-chon-noi",
            "type": "guide",
            "featured": True,
            "excerpt": "Hướng dẫn thực tế cách tính dung tích thật của rổ chiên, chọn giữa giỏ kéo hay lò cửa kính và nhận biết lớp chống dính an toàn.",
            "content": """## 1. Đừng chỉ nhìn con số Lít tổng — Hãy xem diện tích đáy rổ chiên

Khi chọn nồi chiên không dầu, thực phẩm chín giòn nhờ luồng khí nóng đối lưu bao quanh bề mặt. Nếu xếp chồng đồ ăn quá dày, phần bên dưới sẽ bị hấp hơi thay vì chiên giòn.

- **Gia đình 1 – 3 người:** Nồi giỏ kéo **4L – 5L** là vừa gọn bàn bếp.
- **Gia đình 4 – 6 người:** Ưu tiên giỏ vuông **5.5L – 6.5L** hoặc nồi hai ngăn **7.6L**.
- **Nhu cầu quay gà nguyên con / sấy hoa quả nhiều khay:** Chọn lò chiên cửa kính **10L – 12L**.

## 2. Nên mua nồi giỏ kéo hay lò chiên cửa kính?

| Tiêu chí | Nồi chiên giỏ kéo | Lò chiên cửa kính |
|---|---|---|
| Giữ nhiệt & Tốc độ giòn | Nhanh hơn nhờ buồng đốt kín gọn | Cần thêm 3–5 phút gia nhiệt khoang |
| Quan sát món ăn | Đa số cần kéo giỏ kiểm tra (trừ bản có ô kính) | Nhìn trực tiếp qua kính + đèn khoang |
| Vệ sinh sau khi nấu | Rất nhanh — chỉ rửa rổ & khay hứng | Cần lau thêm thành khoang và lưới chắn quạt |

## 3. Lưu ý về công suất và chống dính

Ưu tiên lòng rổ có công bố **PFOA-free**, phủ Ceramic hoặc khay thép không gỉ Inox 304, đi kèm công suất từ **1500W – 2000W** để thịt se mặt nhanh mà vẫn giữ độ ẩm bên trong.""",
            "faqs": [
                {"question": "Nồi chiên không dầu có tốn điện không?", "answer": "Một mẻ nấu 15–20 phút với nồi 1800W tiêu thụ khoảng 0.45 – 0.6 kWh (chưa tới 1.800đ tiền điện mỗi lần nấu)."}
            ],
            "recipe_meta": {},
        },
        {
            "title": "Phân tích thông số Philips Essential XL HD9280/90 (6.2L): Vì sao dòng đáy sao vẫn giữ vị thế chuẩn mực?",
            "slug": "noi-chien-philips-hd9280-90",
            "cat": "review-san-pham",
            "type": "review",
            "featured": True,
            "excerpt": "Đánh giá biên tập dựa trên cấu trúc khí động học Rapid Air, thiết kế rổ rời 6.2L và những điểm cần cân nhắc trước khi đầu tư.",
            "content": """## 1. Khác biệt cốt lõi từ mâm đáy hình sao biển (Rapid Air)

Khác với các dòng nồi có đáy phẳng hoàn toàn, phần đáy nồi ngoài của **Philips HD9280/90** được dập nổi hình sao xoáy, giúp luồng gió nóng từ dây mai-so dội ngược từ dưới lên xuyên qua đáy lưới rổ chiên.

## 2. Phân tách thông tin hãng & Nhận định biên tập

- **Theo công bố nhà sản xuất:** Công suất 2000W, tổng dung tích 6.2L, kết nối Wi-Fi với ứng dụng NutriU.
- **Nhận định biên tập (Demo):** Đây là mẫu nồi thiên về hiệu quả làm chín đều và độ bền cơ khí hơn là chạy theo nhiều phụ kiện. Nếu bạn thích nhìn đồ ăn qua kính hoặc muốn xiên quay tự động, bạn nên cân nhắc dòng lò chiên cửa kính thay vì HD9280/90.""",
            "faqs": [],
            "recipe_meta": {},
        },
        {
            "title": "So sánh nồi chiên không dầu 4–5 Lít và trên 6 Lít: Chênh lệch kích thước có đáng nâng cấp?",
            "slug": "so-sanh-noi-chien-4-5-lit-va-tren-6-lit",
            "cat": "so-sanh-thuong-hieu",
            "type": "brand_comparison",
            "featured": False,
            "excerpt": "So sánh diện tích mặt bàn bếp, lượng thực phẩm nấu một mẻ và mức tiêu thụ điện giữa hai nhóm dung tích phổ biến nhất.",
            "content": """## Khi nào nồi 4.2L – 5L là đủ?

Nếu gian bếp chung cư có chiều sâu bàn đá hẹp và gia đình chỉ 2–3 người lớn, các mẫu 4.2L – 5.5L như Tefal EY505815 hoặc Cosori CAF-L501 cho tốc độ làm nóng khoang cực nhanh mà không cần làm nóng trước quá lâu.

## Khi nào nên chọn từ 6.2L trở lên?

Khi gia đình thường xuyên nướng cá nguyên con, gà ta 1.3–1.5kg hoặc muốn nướng 8–10 cánh gà trên cùng một mặt phẳng không chồng lên nhau.""",
            "faqs": [],
            "recipe_meta": {},
        },
        {
            "title": "Công thức Gà nướng mật ong da giòn bằng nồi chiên không dầu không bị khô thịt",
            "slug": "ga-nuong-mat-ong-noi-chien-khong-dau",
            "cat": "cong-thuc-nau-an",
            "type": "recipe",
            "featured": True,
            "excerpt": "Nguyên tắc nướng 2 giai đoạn nhiệt (160°C làm chín mềm bên trong – 195°C nổ giòn lớp da) áp dụng dễ dàng tại nhà.",
            "content": """## Nguyên liệu chuẩn bị (3–4 khẩu phần)

- 600g đùi gà góc tư hoặc cánh gà giữa (thấm thật khô bằng khăn giấy bếp).
- Gia vị ướp: 1 thìa canh nước tương, 1/2 thìa cà phê bột tỏi, 1/2 thìa dầu ăn.
- Hỗn hợp quét sau cùng: 1 thìa mật ong pha vài giọt cốt chanh.

## Quy trình 2 mức nhiệt chống cháy mật ong

1. **Làm nóng nồi:** 160°C trong 3 phút.
2. **Giai đoạn 1 (Chín mọng):** Đặt mặt da xuống dưới, nướng **160°C trong 14 phút**.
3. **Giai đoạn 2 (Vàng giòn):** Lật mặt da lên trên, quét lớp mật ong mỏng và đẩy nhiệt lên **195°C trong 4–5 phút** cuối (không quét mật ong từ đầu để tránh cháy đen).""",
            "faqs": [],
            "recipe_meta": {"prep_minutes": 15, "cook_minutes": 19, "temperature": "160°C → 195°C", "servings": "3-4 người"},
        },
        {
            "title": "Công thức Thịt ba chỉ quay giòn bì bằng nồi chiên không dầu với muối hạt",
            "slug": "thit-ba-chi-quay-gion-bi-noi-chien-khong-dau",
            "cat": "cong-thuc-nau-an",
            "type": "recipe",
            "featured": True,
            "excerpt": "Cách bọc giấy bạc tạo khuôn và phủ lớp muối hạt hút ẩm giúp bì nổ giòn rụm mà không bắn mỡ khắp thanh nhiệt.",
            "content": """## Mẹo quan trọng nhất: Bì phải thật khô

Luộc sơ mặt bì 5 phút, dùng nĩa xăm nhẹ đều bề mặt (không đâm sâu xuống lớp mỡ), lau khô hoàn toàn và quét giấm trắng.

## Chu trình nhiệt

- Bọc giấy bạc quanh 4 mặt thịt, chừa hở mặt bì, phủ kín 1 lớp muối hạt dày 3mm lên mặt bì rồi sấy ở **180°C trong 25 phút**.
- Gạt bỏ toàn bộ lớp muối, tăng nhiệt lên **200°C trong 15–18 phút** để bì nổ phồng đều.""",
            "faqs": [],
            "recipe_meta": {"prep_minutes": 25, "cook_minutes": 42, "temperature": "180°C → 200°C", "servings": "4 người"},
        },
        {
            "title": "Hướng dẫn vệ sinh dây thanh nhiệt (mai-so) nồi chiên không dầu an toàn tại nhà",
            "slug": "huong-dan-ve-sinh-day-mai-so-noi-chien-khong-dau",
            "cat": "huong-dan-ve-sinh",
            "type": "cleaning",
            "featured": True,
            "excerpt": "Các bước làm mềm vết dầu két trên mâm nhiệt bằng hơi nước chanh và bàn chải mềm giúp nồi hết khói khét.",
            "content": """## Vì sao nồi chiên bốc khói trắng hoặc có mùi khét sau vài tháng?

Dầu mỡ bắn lên mâm nhiệt phía trên lâu ngày bị đốt cháy lặp lại. Hãy vệ sinh định kỳ mỗi 2–3 tuần:

1. **Rút phích điện và chờ nồi nguội hoàn toàn** (ít nhất 30 phút).
2. Đặt một bát sứ chịu nhiệt chứa nước ấm + vài lát chanh vào nồi, bật 180°C trong 5 phút cho hơi nước làm mềm vết mỡ bám trên thanh nhiệt, sau đó rút điện chờ nguội ấm.
3. Lật nghiêng nhẹ thân nồi, dùng khăn sợi nhỏ ẩm và bàn chải lông mềm lau dọc theo vòng mai-so (tuyệt đối không xịt nước trực tiếp vào quạt gió).""",
            "faqs": [],
            "recipe_meta": {},
        },
    ]

    for a in demo_articles:
        db.add(
            Article(
                title=a["title"],
                slug=a["slug"],
                excerpt=a["excerpt"],
                content_markdown=a["content"],
                cover_image="/images/article-placeholder.svg",
                category_id=art_cat_map[a["cat"]].id,
                article_type=a["type"],
                status="published",
                is_ai_generated=False,
                related_product_ids_json=created_prod_ids[:3],
                faq_items_json=a["faqs"],
                recipe_meta_json=a["recipe_meta"],
                author_id=admin_user.id,
                reviewed_by=admin_user.id,
                published_at=now,
                is_featured=a["featured"],
                is_demo=True,
            )
        )

    db.commit()
