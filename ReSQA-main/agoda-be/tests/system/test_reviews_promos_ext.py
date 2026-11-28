"""System tests for rating/text partitions, statistics and campaign conditions."""
import re

import pytest

from .conftest import ADMIN, FE, api, api_token, db_execute, db_query, login_admin, login_fe, row, visible_errors
from .test_reviews_promos import write_review

REV = "1. Login as customer\n2. Open the hotel page, section 'Đánh giá'\n3. Rate, type the comment\n4. Click 'Gửi đánh giá'"


def open_reviews(page, data, login=True):
    if login:
        login_fe(page)
    page.goto(data["hotel_url"])
    page.wait_for_selector("text=Gửi đánh giá" if login else "text=Đánh giá")
    page.wait_for_timeout(1500)


def reviews(data):
    return db_query("SELECT rating, comment FROM reviews_review WHERE service_type=1 AND service_ref_id=?", (data["hotel"]["id"],))


@pytest.mark.parametrize("stars", [
    row(f"SYS-RVP-{7 + s:02d}", f"Review with {s} star(s)", "BVA (rating boundary)" if s in (1,5) else "Valid-domain enumeration (interior rating)", REV, f"rating {s}; comment 'Đánh giá {s} sao'",
        f"One review with rating {s} and exact comment Đánh giá {s} sao is displayed and saved", s) for s in range(1, 6)])
def test_rating_values(page, data, actual, stars):
    open_reviews(page, data)
    write_review(page, stars, f"Đánh giá {stars} sao")
    rows = reviews(data)
    shown = page.get_by_text(f"Đánh giá {stars} sao", exact=True).is_visible()
    actual["text"] = f"rows {rows}; comment visible={shown}"
    assert len(rows) == 1 and rows[0]["rating"] == stars and rows[0]["comment"] == f"Đánh giá {stars} sao" and shown


@pytest.mark.parametrize("comment", [
    row("SYS-RVP-13", "One-character comment", "BVA (min length)", REV, "comment 'A'; 5 stars", "Exactly one review stores comment A with rating 5; A appears in the review list", "A"),
    row("SYS-RVP-14", "Comment length 501 is limited to 500 by the visible UI contract", "BVA (500/501 UI limit)", REV, "501 characters A; 5 stars", "UI receives 500 characters, shows 500/500, and stores exactly 500 A characters", "A" * 501),
    row("SYS-RVP-15", "Comment with Vietnamese accents and emoji", "EP (unicode)", REV, "'Phòng đẹp, view biển 🌊'", "Exactly one review stores and displays Phòng đẹp, view biển 🌊 without character loss", "Phòng đẹp, view biển 🌊"),
    row("SYS-RVP-16", "Comment containing a script tag", "EP (literal markup / security sample)", REV, "<script>alert('x')</script>", "One review stores and displays the literal script-tag text; no JavaScript alert opens", "<script>alert('x')</script>"),
    row("SYS-RVP-17", "Comment of only spaces", "Appendix F - blank input", REV, "'     '", "Refused like an empty comment; no row", "     "),
])
def test_comment_values(page, data, actual, comment):
    """Validate literal text, UI maxLength, whitespace rejection, and non-execution."""
    open_reviews(page, data)
    # Inspect the actual browser value and counter BEFORE submission clears the form.
    textarea = page.locator("textarea[placeholder='Chia sẻ trải nghiệm của bạn về khách sạn...']")
    textarea.fill(comment)
    entered = textarea.input_value()
    maxlength = textarea.get_attribute("maxlength")
    counter_ok = bool(re.search(r"500\s*/\s*500", page.inner_text("body"))) if len(comment) == 501 else None
    assert entered == comment[:500]
    if len(comment) == 501:
        assert maxlength == "500" and counter_ok
    write_review(page, 5, comment)
    rows = reviews(data)
    expected_text = comment[:500].strip()
    shown = bool(expected_text) and page.get_by_text(expected_text, exact=True).count() > 0
    stored = rows[0]["comment"] if rows else ""
    actual["text"] = (f"sent={len(comment)}; entered={len(entered)}; UI maxlength={maxlength}; counter500={counter_ok}; stored={len(stored)}; "
                      f"exact_expected={stored == expected_text}; shown={shown}; alerts={page.dialogs}")
    if expected_text:
        assert len(rows) == 1 and rows[0]["rating"] == 5 and stored == expected_text and shown and not page.dialogs
    else:
        assert not rows and any("Vui lòng" in m for m in visible_errors(page))


@pytest.mark.parametrize("check", [
    row("SYS-RVP-25", "New review appears with its saved author's name", "Use Case (content)", REV, "5 stars; author=customer; name fields read from DB", "The created review displays the saved author's surname and given name", "author"),
    row("SYS-RVP-26", "Hotel review count matches stored reviews", "Use Case + CheckDB", REV, "5 stars", "hotels_hotel.review_count = number of reviews_review rows of the hotel", "count"),
    row("SYS-RVP-27", "Hotel average rating is recalculated", "Use Case + CheckDB (McCall Correctness)", REV, "5 stars",
        "For this isolated fixture, one saved 5-star review gives review_count=1 and avg_star=5; average equals the arithmetic mean of the saved hotel reviews", "avg"),
])
def test_review_effects(page, data, actual, check):
    """Assert the author on the review itself and recompute hotel statistics from rows."""
    before = db_query("SELECT review_count, avg_star FROM hotels_hotel WHERE id=?", (data["hotel"]["id"],))[0]
    open_reviews(page, data)
    comment = "Review statistics probe"
    write_review(page, 5, comment)
    rows = reviews(data)
    after = db_query("SELECT review_count, avg_star FROM hotels_hotel WHERE id=?", (data["hotel"]["id"],))[0]
    assert len(rows) == 1 and rows[0]["comment"] == comment
    if check == "author":
        review_card = page.get_by_text(comment, exact=True).locator("..")
        author = db_query("SELECT first_name,last_name FROM accounts_customuser WHERE username='customer'")[0]
        expected_name = f"{author['last_name']} {author['first_name']}".strip()
        ok, info = expected_name in review_card.inner_text(), (author, expected_name, review_card.inner_text())
    elif check == "count":
        ok, info = after["review_count"] == len(rows), (after, len(rows))
    else:
        average = sum(r["rating"] for r in rows) / len(rows)
        ok, info = abs(after["avg_star"] - average) < 0.000001 and after["review_count"] == len(rows), (before, after, average)
    actual["text"] = f"{check}: {info}"
    assert ok


@pytest.mark.parametrize("dummy", [
    row("SYS-RVP-18", "Reviews are visible to guests", "EP (anonymous reader)", "Precondition: 1 review written by customer\n1. Open the hotel page without logging in\n2. Read 'Đánh giá'",
        "anonymous", "The review text is shown", 0),
])
def test_guest_reads_reviews(page, data, actual, dummy):
    login_fe(page)
    page.goto(data["hotel_url"])
    page.wait_for_selector("text=Gửi đánh giá")
    write_review(page, 4, "Khách sạn sạch sẽ")
    page.context.clear_cookies()
    page.evaluate("localStorage.clear()")
    page.goto(data["hotel_url"])
    page.wait_for_timeout(3500)
    shown = "Khách sạn sạch sẽ" in page.inner_text("body")
    actual["text"] = f"review visible to guest: {shown}"
    assert shown


@pytest.mark.parametrize("dummy", [
    row("SYS-RVP-19", "Review of one hotel is not shown on another hotel", "EP (data isolation)", "Precondition: review on hotel A\n1. Open hotel B",
        "two hotels", "Hotel B does not show hotel A's review", 0),
])
def test_review_isolation(page, data, actual, dummy):
    open_reviews(page, data)
    write_review(page, 5, "Chỉ dành cho khách sạn A")
    other = db_query("SELECT id, name FROM hotels_hotel WHERE id<>? ORDER BY id LIMIT 1", (data["hotel"]["id"],))[0]
    from .conftest import slugify
    page.goto(f"{FE}/hotel/{slugify(other['name'], other['id'])}")
    page.wait_for_timeout(3500)
    leaked = "Chỉ dành cho khách sạn A" in page.inner_text("body")
    actual["text"] = f"leaked to {other['name']}: {leaked}"
    assert not leaked


def promo_ids():
    return {r["promotion_type"]: r["id"] for r in db_query("SELECT id, promotion_type FROM promotions_promotion")}


@pytest.mark.parametrize("ptype,label", [
    row(f"SYS-RVP-{28 + i:02d}", f"Promotion page of the {label} campaign", "Use Case + CheckDB", "1. Open /promotions/<id>",
        f"promotion type {label}", "Page loads and shows the promotion title from the DB", t, label)
    for i, (t, label) in enumerate([(1, "hotel"), (2, "flight"), (3, "activity"), (4, "car")])])
def test_promotion_pages(page, actual, ptype, label):
    pid = promo_ids()[ptype]
    title = db_query("SELECT title FROM promotions_promotion WHERE id=?", (pid,))[0]["title"]
    page.goto(f"{FE}/promotions/{pid}")
    page.wait_for_timeout(3500)
    body = page.inner_text("body")
    actual["text"] = f"title '{title}' shown: {title in body}"
    assert title in body


@pytest.mark.parametrize("dummy", [
    row("SYS-RVP-32", "Every discounted price on the promotion page is 90 %", "Use Case (calculation)", "1. Open the hotel promotion page\n2. Compare original and discounted prices",
        "10 % campaign", "discounted = original x 0.9 for every card", 0),
])
def test_promotion_math(page, actual, dummy):
    page.goto(f"{FE}/promotions/{promo_ids()[1]}")
    page.wait_for_selector("text=/\\(\\d+ khách sạn\\)/")
    prices = [float(re.sub(r"[^\d,]", "", p).replace(",", ".")) for p in page.locator("text=/^đ /").all_inner_texts()]
    pairs = list(zip(prices[0::2], prices[1::2]))
    wrong = [(a, b) for a, b in pairs if abs(a * 0.9 - b) > 1]
    count = int(re.search(r"\((\d+) khách sạn\)", page.inner_text("body")).group(1))
    actual["text"] = f"header {count}; all {len(pairs)} hotel cards checked; pairs {pairs[:3]}; wrong {wrong}"
    assert len(prices) == 2 * count and len(pairs) == count and pairs and not wrong


@pytest.mark.parametrize("change,label", [
    row("SYS-RVP-33", "Inactive promotion page", "State (inactive)", "Precondition: is_active = 0 (restored after the test)\n1. Open /promotions/<id>",
        "is_active = 0", "An inactive campaign must not display an active percentage-discount badge on its promotion page", "is_active=0", "inactive"),
    row("SYS-RVP-34", "Expired promotion page", "State (expired)", "Precondition: end_date = yesterday\n1. Open /promotions/<id>",
        "end_date = yesterday", "An expired campaign must not display an active percentage-discount badge on its promotion page", "end_date=datetime('now','-1 day')", "expired"),
])
def test_promotion_state_pages(page, actual, change, label):
    pid = promo_ids()[1]
    db_execute(f"UPDATE promotions_promotion SET {change} WHERE id=?", (pid,))
    page.goto(f"{FE}/promotions/{pid}")
    page.wait_for_timeout(3500)
    body = page.inner_text("body")
    discounted = bool(re.search(r"\d+%\s*\n?\s*giảm giá", body))
    actual["text"] = f"discount badges shown: {discounted}"
    assert not discounted


@pytest.mark.parametrize("dummy", [
    row("SYS-RVP-35", "Promotion period on the room equals the DB", "Use Case + CheckDB", "1. Open the hotel page\n2. Read '(Từ ... đến ...)' of the promoted room",
        "10 % campaign", "Dates equal promotions_promotion start/end dates", 0),
])
def test_promo_period(page, data, actual, dummy):
    page.goto(data["hotel_url"])
    page.wait_for_selector("button:has-text('Đặt ngay')")
    p = db_query("SELECT date(start_date) AS s, date(end_date) AS e FROM promotions_promotion WHERE id=?", (data["promo"]["id"],))[0]
    body = page.inner_text("body")
    actual["text"] = f"expected Từ {p['s']} đến {p['e']}"
    assert f"Từ {p['s']} đến {p['e']}" in body


@pytest.mark.parametrize("dummy", [
    row("SYS-RVP-36", "Promoted hotels show a discount badge in search", "Use Case (content)", "1. Open /search for Hà Nội\n2. Look at the cards",
        "10 % campaign", "Cards of promoted hotels show the discount", 0),
])
def test_search_badge(page, data, actual, dummy):
    page.goto(f"{FE}/search?cityId={data['hotel']['city_id']}&{data['dates']}")
    hotel_name = page.get_by_text(data["hotel"]["name"], exact=True)
    hotel_name.wait_for()
    card = page.locator(".ant-card").filter(has=hotel_name).first
    text = card.inner_text()
    actual["text"] = f"Promoted hotel={data['hotel']['name']}; card has 10% badge={'10%' in text}"
    assert "10%" in text


def admin_room_promotions(page):
    login_admin(page)
    page.goto(f"{ADMIN}/room-promotion")
    page.wait_for_timeout(3500)


@pytest.mark.parametrize("check", [
    row("SYS-RVP-39", "Admin room-promotion list count", "Use Case (admin) + CheckDB", "1. Admin opens 'Khuyến mãi phòng'", "1 hotel promotion in DB", "Total shown = number of HOTEL promotions", "count"),
    row("SYS-RVP-04", "Admin 'Thêm mới' opens the promotion form", "Appendix D - GUI (dialog)", "1. Admin opens 'Khuyến mãi phòng'\n2. Click 'Thêm mới'", "button", "A form/dialog with the promotion fields opens", "form"),
    row("SYS-RVP-20", "Admin saves an empty promotion form", "Appendix F - mandatory", "1. Click 'Thêm mới'\n2. Click save without data", "empty form", "Required-field messages; no row", "empty"),
    row("SYS-RVP-05", "Admin 'Làm lại' clears the search", "Appendix D - controls", "1. Type in the search box\n2. Click 'Làm lại'", "search text", "Search box empty again", "reset"),
])
def test_admin_promo_checks(page, actual, check):
    admin_room_promotions(page)
    body = page.inner_text("body")
    before = db_query("SELECT COUNT(*) AS n FROM promotions_promotion")[0]["n"]
    if check == "count":
        m = re.search(r"(\d+)\s*(?:mục|items|bản ghi|kết quả)", body)
        hotel_promos = db_query("SELECT COUNT(*) AS n FROM promotions_promotion WHERE promotion_type=1")[0]["n"]
        ok, info = bool(m) and int(m.group(1)) == hotel_promos, (m.group(0) if m else None, hotel_promos)
    elif check == "form":
        page.click("button:has-text('Thêm mới')")
        page.wait_for_timeout(1500)
        dialog = page.get_by_role("dialog")
        ok, info = dialog.is_visible() and all(t in dialog.inner_text() for t in ["Tiêu đề", "Giảm giá", "Thời gian", "Trạng thái"]), dialog.inner_text()
    elif check == "empty":
        page.click("button:has-text('Thêm mới')")
        page.wait_for_timeout(1500)
        page.locator(".ant-modal button.ant-btn-primary, .ant-drawer button.ant-btn-primary").last.click()
        page.wait_for_timeout(1500)
        after = db_query("SELECT COUNT(*) AS n FROM promotions_promotion")[0]["n"]
        ok, info = bool(visible_errors(page)) and after == before, visible_errors(page)
    elif check == "language":
        bad = [t for t in ("Charts", "UI Elements", "Sign In", "Search", "Create") if t in body]
        ok, info = not bad, bad
    else:
        box = page.locator("input[placeholder='nhập dữ liệu']").first
        box.fill("abc")
        page.click("button:has-text('Làm lại')")
        page.wait_for_timeout(1000)
        ok, info = box.input_value() == "", box.input_value()
    actual["text"] = f"{check}: {info}"
    assert ok




@pytest.mark.parametrize("dummy", [
    row("SYS-RVP-02", "Home promotion section links to a promotion page", "Appendix D - links", "1. Open Home\n2. Click the first image in 'Chương trình khuyến mại chỗ ở'",
        "Home", "A /promotions/<id> page opens", 0),
])
def test_home_promo_link(page, actual, dummy):
    page.goto(FE)
    page.wait_for_selector("text=Chương trình khuyến mại chỗ ở")
    page.locator("a[href*='/promotions/']").first.click()
    page.wait_for_timeout(2500)
    actual["text"] = f"URL {page.url}"
    assert "/promotions/" in page.url


@pytest.mark.parametrize("dummy", [
    row("SYS-RVP-37", "Edit own review", "Use Case (alternative flow)", "1. Submit a review\n2. Click edit, change the comment\n3. Save",
        "comment 'Đã sửa'", "Updated comment stored and shown", 0),
])
def test_edit_review(page, data, actual, dummy):
    open_reviews(page, data)
    write_review(page, 4, "Bản gốc")
    before = db_query("SELECT id,user_id,service_ref_id,rating,comment FROM reviews_review WHERE service_ref_id=? AND service_type=1", (data["hotel"]["id"],))
    assert len(before) == 1
    page.locator("button:has(span[aria-label=edit])").first.click()
    page.locator(".ant-modal textarea").fill("Đã sửa")
    page.locator(".ant-modal button.ant-btn-primary").click()
    page.wait_for_timeout(1200)
    after = db_query("SELECT id,user_id,service_ref_id,rating,comment FROM reviews_review WHERE service_ref_id=? AND service_type=1", (data["hotel"]["id"],))
    actual["text"] = f"before={before}; after={after}"
    assert len(after) == len(before) == 1
    assert after[0]["id"] == before[0]["id"] and after[0]["user_id"] == before[0]["user_id"]
    assert after[0]["service_ref_id"] == before[0]["service_ref_id"] and after[0]["comment"] == "Đã sửa"
    assert page.locator("p").filter(has_text=re.compile(r"^Đã sửa$")).first.is_visible()


@pytest.mark.parametrize("dummy", [
    row("SYS-RVP-40", "Another user cannot edit my review", "Security (ownership)", "Precondition: review by customer\n1. Login as owner\n2. Open the hotel reviews",
        "viewer owner", "No edit/delete controls on the customer's review", 0),
])
def test_no_edit_for_others(page, data, actual, dummy):
    open_reviews(page, data)
    write_review(page, 4, "Của customer")
    page.evaluate("localStorage.clear()")
    page.context.clear_cookies()
    login_fe(page, "owner")
    page.goto(data["hotel_url"])
    page.wait_for_timeout(3500)
    controls = page.locator("button:has(span[aria-label=edit]), button:has(span[aria-label=delete])").count()
    actual["text"] = f"edit/delete controls visible: {controls}"
    assert controls == 0


@pytest.mark.parametrize("dummy", [
    row("SYS-RVP-41", "Promotion page load time", "Non-functional (Efficiency)", "1. Open the hotel promotion page\n2. Measure until the list appears", "promotion page", "< 5000 ms", 0),
])
def test_promotion_load_time(page, actual, dummy):
    import time
    start = time.perf_counter()
    page.goto(f"{FE}/promotions/{promo_ids()[1]}", wait_until="domcontentloaded")
    page.locator("text=/^đ /").first.wait_for(state="visible")
    ms = round((time.perf_counter() - start) * 1000)
    actual["text"] = f"navigation start to first rendered price: {ms} ms; local, fresh browser context"
    assert ms < 5000


@pytest.mark.parametrize("dummy", [
    row("SYS-RVP-03", "Promotion page on a phone screen", "Appendix D - GUI (resize)", "1. Open the promotion page at 390 px", "390 x 844", "No horizontal scrolling", 0),
])
def test_promotion_mobile(page, actual, dummy):
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(f"{FE}/promotions/{promo_ids()[1]}")
    page.wait_for_timeout(3500)
    w = page.evaluate("document.documentElement.scrollWidth")
    actual["text"] = f"scrollWidth {w}"
    assert w <= 391
