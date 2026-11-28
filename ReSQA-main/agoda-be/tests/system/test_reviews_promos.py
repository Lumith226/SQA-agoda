"""System tests - Function 4: Reviews and Promotions (agoda-fe + agoda-admin)."""
import re

from .conftest import ADMIN, FE, case, db_execute, db_query, login_admin, login_fe, visible_errors


def open_reviews(page, data):
    page.goto(data["hotel_url"])
    page.wait_for_selector("button:has-text('Gửi đánh giá')")
    page.locator("button:has-text('Gửi đánh giá')").scroll_into_view_if_needed()
    page.wait_for_timeout(800)


def write_review(page, stars, comment):
    if stars:
        page.locator(".ant-rate:not(.ant-rate-disabled)").first.locator(".ant-rate-star").nth(stars - 1).locator("div").first.click()
    if comment:
        page.fill("textarea[placeholder='Chia sẻ trải nghiệm của bạn về khách sạn...']", comment)
    page.click("button:has-text('Gửi đánh giá')")
    page.wait_for_timeout(2500)


@case("SYS-RVP-21", "Customer submits a 5-star review", "Use Case (main flow) + CheckDB",
      "1. Login as customer\n2. Open the hotel page, section 'Đánh giá'\n3. Choose 5 stars, type a comment\n4. Click 'Gửi đánh giá'",
      "Rating 5; comment 'Phòng sạch, nhân viên thân thiện'",
      "Success message; the review appears in the list; 1 row in reviews_review (rating 5, service_type 1)")
def test_submit_review(page, data, actual):
    login_fe(page)
    open_reviews(page, data)
    write_review(page, 5, "Phòng sạch, nhân viên thân thiện")
    rows = db_query("SELECT rating, comment FROM reviews_review WHERE service_ref_id=? AND service_type=1",
                    (data["hotel"]["id"],))
    shown = page.locator("text=Phòng sạch, nhân viên thân thiện").count()
    messages = visible_errors(page)
    actual["text"] = f"DB rows {rows}; shown in list {shown}; messages {messages}"
    assert len(rows) == 1 and rows[0]["rating"] == 5 and shown >= 1 and any("thành công" in m.lower() or "success" in m.lower() for m in messages)


@case("SYS-RVP-06", "Submit a review without a comment", "Appendix F - mandatory field",
      "1. Login as customer\n2. Choose 4 stars, leave the comment empty\n3. Click 'Gửi đánh giá'",
      "Rating 4; comment = (empty)",
      "Message 'Vui lòng điền đầy đủ thông tin và chọn số sao'; no row in reviews_review")
def test_review_without_comment(page, data, actual):
    login_fe(page)
    open_reviews(page, data)
    write_review(page, 4, "")
    rows = db_query("SELECT COUNT(*) AS n FROM reviews_review")[0]["n"]
    messages = visible_errors(page)
    actual["text"] = f"Messages {messages}; review rows {rows}"
    assert any("Vui lòng điền đầy đủ" in m for m in messages) and rows == 0


@case("SYS-RVP-07", "Guest (not logged in) tries to submit a review", "Equivalence Partitioning (unauthenticated user)",
      "1. Open the hotel page without logging in\n2. Go to the 'Đánh giá' section\n"
      "3. If a review form is shown, rate 5 stars, type a comment and click 'Gửi đánh giá'",
      "Anonymous user; rating 5; comment 'Tốt'",
      "A guest cannot submit: the review form is hidden or the user is asked to log in; no review row")
def test_review_as_guest(page, data, actual):
    page.goto(data["hotel_url"])
    page.wait_for_selector("text=Đánh giá")
    page.wait_for_timeout(3000)
    form = page.locator("textarea[placeholder='Chia sẻ trải nghiệm của bạn về khách sạn...']").count()
    if form:
        write_review(page, 5, "Tốt")
    rows = db_query("SELECT COUNT(*) AS n FROM reviews_review")[0]["n"]
    messages = visible_errors(page) + page.dialogs
    actual["text"] = f"Review form visible to guest: {bool(form)}; messages {messages}; review rows {rows}"
    assert rows == 0 and (not form or "/login" in page.url or any("đăng nhập" in m.lower() for m in messages))


@case("SYS-RVP-22", "Room with an active 10 % promotion shows both prices", "Use Case + CheckDB",
      "1. Open the hotel page of the first Hà Nội hotel\n2. Read the price box of 'Phòng Tiêu chuẩn'",
      "Room 800.000 ₫; promotion 'Giảm 10% đặt phòng' active",
      "Original 'đ 800.000' and discounted 'đ 720.000' are shown with the promotion name")
def test_promo_price_on_room(page, data, actual):
    page.goto(f"{data['hotel_url']}?{data['dates']}")
    page.wait_for_selector("button:has-text('Đặt ngay')")
    body = page.inner_text("body")
    checks = {k: k in body for k in ("đ 800.000", "đ 720.000", data["promo"]["title"])}
    actual["text"] = f"Found: {checks}"
    assert all(checks.values())


@case("SYS-RVP-23", "Expired promotion is no longer applied", "State Transition (active -> expired) + CheckDB",
      "Precondition: set end_date of the 10 % promotion to yesterday (restored after the test)\n1. Open the hotel page\n2. Read the price box of 'Phòng Tiêu chuẩn'",
      "Promotion end_date = yesterday",
      "Only 'đ 800.000' is shown; no discounted price and no promotion label")
def test_expired_promo_hidden(page, data, actual):
    db_execute("UPDATE promotions_promotion SET end_date=datetime('now','-1 day') WHERE id=?", (data["promo"]["id"],))
    page.goto(f"{data['hotel_url']}?{data['dates']}")
    page.wait_for_selector("button:has-text('Đặt ngay')")
    body = page.inner_text("body")
    actual["text"] = f"'đ 720.000' shown: {'đ 720.000' in body}; promo title shown: {data['promo']['title'] in body}"
    assert re.search(r"800[.,]000", body) and "đ 720.000" not in body and data["promo"]["title"] not in body


@case("SYS-RVP-24", "Promotion page lists the hotels of the campaign", "Use Case + CheckDB",
      "1. Open /promotions/<id> of 'Giảm 10% đặt phòng'\n2. Read the counter '(N khách sạn)'\n3. Compare with the DB",
      "Promotion 'Giảm 10% đặt phòng'",
      "N = number of distinct hotels whose rooms are linked to the promotion")
def test_promotion_page_hotel_count(page, data, actual):
    page.goto(f"{FE}/promotions/{data['promo']['id']}")
    page.wait_for_selector("text=/\\(\\d+ khách sạn\\)/")
    shown = int(re.search(r"\((\d+) khách sạn\)", page.inner_text("body")).group(1))
    expected = db_query("SELECT COUNT(DISTINCT r.hotel_id) AS n FROM promotions_roompromotion rp "
                        "JOIN rooms_room r ON r.id=rp.room_id WHERE rp.promotion_id=?", (data["promo"]["id"],))[0]["n"]
    actual["text"] = f"Shown {shown}; DB {expected}"
    assert shown == expected


@case("SYS-RVP-01", "Price format on the promotion page", "Appendix D - GUI (consistent formats)",
      "1. Open /promotions/<id>\n2. Read the original and discounted prices of the hotel cards",
      "Promotion page",
      "Same VND format as the rest of the site: 'đ 1.320.000' (dot separators, no decimals)")
def test_promotion_price_format(page, data, actual):
    page.goto(f"{FE}/promotions/{data['promo']['id']}")
    page.wait_for_selector("text=/\\(\\d+ khách sạn\\)/")
    prices = page.locator("text=/^đ /").all_inner_texts()[:6]
    actual["text"] = f"Prices: {prices}"
    assert prices and all(re.fullmatch(r"đ \d{1,3}(\.\d{3})*", p.strip()) for p in prices)




@case("SYS-RVP-38", "Admin room-promotion list shows the campaigns", "Use Case (admin) + CheckDB",
      "1. Login to agoda-admin as admin\n2. Open 'Khuyến mãi phòng'",
      "admin / 123456",
      "The list shows the hotel promotion 'Giảm 10% đặt phòng' stored in the DB")
def test_admin_room_promotion_list(page, data, actual):
    login_admin(page)
    page.goto(f"{ADMIN}/room-promotion")
    page.wait_for_timeout(3500)
    body = page.inner_text("body")
    actual["text"] = f"'{data['promo']['title']}' listed: {data['promo']['title'] in body}"
    assert data["promo"]["title"] in body
