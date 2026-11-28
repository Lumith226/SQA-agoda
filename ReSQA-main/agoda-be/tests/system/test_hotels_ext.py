"""System tests - Hotel search & detail, data-driven part (SYS-HTL-15 .. SYS-HTL-49)."""
import re
import time

import pytest

from .conftest import FE, db_query, row, slugify
from .test_hotels import card_prices, parse_vnd

DATES = "startDate=2026-12-10&endDate=2026-12-12&adult=2&child=0&room=1&stay_type=overnight"
CITIES = ["Hà Nội", "Hồ Chí Minh", "Đà Nẵng", "Đà Lạt", "Nha Trang", "Phú Quốc", "Hội An", "Huế", "Hạ Long", "Seoul"]


def city_id(name):
    return db_query("SELECT id FROM cities_city WHERE name=?", (name,))[0]["id"]


def open_search(page, cid, extra=""):
    page.goto(f"{FE}/search?cityId={cid}&{DATES}{extra}")
    page.wait_for_timeout(3500)


@pytest.mark.parametrize("city", [
    row(f"SYS-HTL-{15 + i:02d}", f"Search results for {c}", "Use Case + CheckDB (EP: one class per city)",
        f"1. Open /search for {c}, 10/12 -> 12/12/2026, 2 adults\n2. Compare the listed hotels with hotels_hotel",
        f"city = {c}", f"Exactly the hotels of {c} stored in the DB are listed", c)
    for i, c in enumerate(CITIES)])
def test_results_per_city(page, actual, city):
    open_search(page, city_id(city))
    expected = sorted(r["name"] for r in db_query(
        "SELECT h.name FROM hotels_hotel h JOIN cities_city c ON c.id=h.city_id WHERE c.name=?", (city,)))
    body = page.inner_text("body")
    shown = sorted(n for n in expected if n in body)
    others = [r["name"] for r in db_query("SELECT h.name FROM hotels_hotel h JOIN cities_city c ON c.id=h.city_id WHERE c.name<>?", (city,))
              if r["name"] in body]
    actual["text"] = f"shown {shown}; other cities' hotels shown {others}"
    assert shown == expected and not others


@pytest.fixture
def hotel(data):
    return data["hotel"]


def open_detail(page, data):
    page.goto(f"{data['hotel_url']}?{DATES}")
    page.wait_for_selector("button:has-text('Đặt ngay')")
    page.wait_for_timeout(1000)
    return page.inner_text("body")


@pytest.mark.parametrize("check", [
    row("SYS-HTL-38", "Hotel name on the detail page", "Use Case + CheckDB", "1. Open the hotel page\n2. Read the title block", "first Hà Nội hotel", "Name equals hotels_hotel.name", "name"),
    row("SYS-HTL-39", "Hotel address on the detail page", "Use Case + CheckDB", "1. Open the hotel page\n2. Read the address line", "first Hà Nội hotel", "Address equals hotels_hotel.location", "location"),
    row("SYS-HTL-40", "Star rating on the detail page", "Use Case + CheckDB", "1. Open the hotel page\n2. Read 'x sao'", "first Hà Nội hotel", "Rating equals hotels_hotel.avg_star", "star"),
    row("SYS-HTL-41", "Every room type is listed", "Use Case + CheckDB", "1. Open the hotel page\n2. Read 'Loại phòng' blocks", "3 rooms in DB", "3 room types equal rooms_room", "rooms"),
    row("SYS-HTL-42", "Nightly price of every room", "Use Case + CheckDB", "1. Open the hotel page\n2. Read the price of each room", "800.000 / 1.400.000 / 2.200.000", "Each price shown equals rooms_room.price_per_night", "prices"),
    row("SYS-HTL-43", "Amenities of the first room", "Use Case + CheckDB", "1. Open the hotel page\n2. Read the amenities of the first room", "rooms_roomamenity", "All its amenities are shown", "amenities"),
    row("SYS-HTL-03", "Hotel images are displayed", "Appendix D - graphics", "1. Open the hotel page\n2. Count the gallery images", "4 images in DB", "At least the 4 stored images are rendered", "images"),
    row("SYS-HTL-04", "Browser title of the hotel page", "Appendix D - GUI (title)", "1. Open the hotel page\n2. Read the tab title", "first Hà Nội hotel", "Title contains the hotel name", "title"),
    row("SYS-HTL-05", "Language of the hotel page", "Appendix D - GUI (text)", "1. Open the hotel page\n2. Look for English labels", "first Hà Nội hotel", "No English labels such as 'Domestic Deal'", "english"),
    row("SYS-HTL-44", "Host block shows the owner's real numbers", "Use Case + CheckDB", "1. Open the hotel page\n2. Read the host block", "owner has 30 hotels", "'30 bất động sản' (not 0)", "host"),
])
def test_detail_checks(page, data, actual, check):
    body = open_detail(page, data)
    h = db_query("SELECT name, location, avg_star FROM hotels_hotel WHERE id=?", (data["hotel"]["id"],))[0]
    rooms = data["rooms"]
    if check == "name":
        ok, info = h["name"] in body, h["name"]
    elif check == "location":
        ok, info = h["location"] in body, h["location"]
    elif check == "star":
        ok, info = f"{h['avg_star']} sao" in body, f"{h['avg_star']} sao"
    elif check == "rooms":
        shown = [t.replace("Loại phòng: ", "") for t in page.locator("text=/^Loại phòng:/").all_inner_texts()]
        ok, info = sorted(shown) == sorted(r["room_type"] for r in rooms), shown
    elif check == "prices":
        missing = [r["price_per_night"] for r in rooms if f"{int(r['price_per_night']):,}".replace(",", ".") not in body]
        ok, info = not missing, f"missing {missing}"
    elif check == "amenities":
        names = [a["name"] for a in db_query("SELECT name FROM rooms_roomamenity WHERE room_id=?", (rooms[0]["id"],))]
        ok, info = all(n in body for n in names), names
    elif check == "images":
        n = page.locator("img[src*='hotel_images']").count()
        ok, info = n >= 4, f"{n} hotel images"
    elif check == "title":
        ok, info = h["name"] in page.title(), page.title()
    elif check == "english":
        found = [w for w in ("Domestic Deal", "Read more", "Book now") if w in body]
        ok, info = not found, found
    else:
        m = re.search(r"(\d+) bất động sản", body)
        ok, info = bool(m) and m.group(1) == "30", m.group(0) if m else None
    actual["text"] = f"{check}: {info}"
    assert ok


@pytest.mark.parametrize("sort_label,key,reverse", [
    row("SYS-HTL-45", "Sort by best rating", "Decision Table (sort rule)", "1. Open /search for Hà Nội\n2. Click 'Đánh giá tốt nhất'",
        "Sort = Đánh giá tốt nhất", "Hotels ordered by avg_star descending (DB)", "Đánh giá tốt nhất", "avg_star", True),
    row("SYS-HTL-46", "Default 'Khuyến nghị' order", "Decision Table (sort rule)", "1. Open /search for Hà Nội\n2. Keep 'Khuyến nghị'",
        "Default sort", "Hotels ordered by total_weighted_score descending (DB)", None, "total_weighted_score", True),
])
def test_sort_by_db(page, data, actual, sort_label, key, reverse):
    open_search(page, data["hotel"]["city_id"])
    if sort_label:
        page.click(f"text={sort_label}")
        page.wait_for_timeout(2000)
    names = [r["name"] for r in db_query(f"SELECT name FROM hotels_hotel WHERE city_id=? ORDER BY {key} {'DESC' if reverse else 'ASC'}",
                                         (data["hotel"]["city_id"],))]
    body = page.inner_text("body")
    order = sorted(names, key=lambda n: body.find(n))
    actual["text"] = f"screen order {order}; expected {names}"
    assert order == names


@pytest.mark.parametrize("stars", [
    row("SYS-HTL-25", "Star filter '4 sao'", "EP (filter class)", "1. Open /search for Hà Nội\n2. Tick the 4-star checkbox in 'Xếp hạng sao'", "4 sao",
        "Only hotels with 4 <= avg_star < 5", 4),
    row("SYS-HTL-26", "Star filter '3 sao'", "EP (filter class)", "1. Open /search for Hà Nội\n2. Tick the 3-star checkbox in 'Xếp hạng sao'", "3 sao",
        "Only hotels with 3 <= avg_star < 4", 3),
])
def test_star_filter(page, data, actual, stars):
    open_search(page, data["hotel"]["city_id"])
    # each checkbox label shows N full star icons (no text): pick the one with `stars` full stars
    labels = page.locator("h4:has-text('Xếp hạng sao') + div label.ant-checkbox-wrapper")
    target = next(i for i in range(labels.count())
                  if labels.nth(i).locator(".ant-rate-star-full").count() == stars)
    labels.nth(target).click()
    page.wait_for_timeout(2000)
    rows_ = db_query("SELECT name, avg_star FROM hotels_hotel WHERE city_id=?", (data["hotel"]["city_id"],))
    body = page.inner_text("body")
    shown = sorted(r["name"] for r in rows_ if r["name"] in body)
    expected = sorted(r["name"] for r in rows_ if stars <= r["avg_star"] < stars + 1)
    actual["text"] = f"shown {shown}; expected {expected}"
    assert shown == expected


@pytest.mark.parametrize("width", [
    row("SYS-HTL-06", "Home page at tablet width", "Appendix D - GUI (resize)", "1. Open Home at 768 px width\n2. Check horizontal scrolling",
        "Viewport 768 x 1024", "No horizontal scroll bar (page width <= viewport)", 768),
    row("SYS-HTL-07", "Home page at mobile width", "Appendix D - GUI (resize)", "1. Open Home at 390 px width\n2. Check horizontal scrolling",
        "Viewport 390 x 844", "No horizontal scroll bar", 390),
])
def test_responsive_home(page, actual, width):
    page.set_viewport_size({"width": width, "height": 900})
    page.goto(FE)
    page.wait_for_timeout(3000)
    scroll = page.evaluate("document.documentElement.scrollWidth")
    actual["text"] = f"scrollWidth {scroll} vs viewport {width}"
    assert scroll <= width + 1


@pytest.mark.parametrize("path,limit_ms", [
    row("SYS-HTL-50", "Home page load time", "Non-functional (Efficiency - McCall)", "1. Open Home\n2. Measure time to 'load'", "Home", "< 5000 ms", "/", 5000),
    row("SYS-HTL-51", "Search page load time", "Non-functional (Efficiency - McCall)", "1. Open /search for Hà Nội\n2. Measure until results appear", "Search", "< 5000 ms", "search", 5000),
    row("SYS-HTL-52", "Hotel page load time", "Non-functional (Efficiency - McCall)", "1. Open the hotel page\n2. Measure until rooms appear", "Hotel page", "< 5000 ms", "detail", 5000),
])
def test_load_time(page, data, actual, path, limit_ms):
    start = time.time()
    if path == "/":
        page.goto(FE, wait_until="load")
        page.wait_for_selector("text=Các điểm đến thu hút nhất Việt Nam")
    elif path == "search":
        page.goto(f"{FE}/search?cityId={data['hotel']['city_id']}&{DATES}")
        page.wait_for_selector("text=Xem phòng")
    else:
        page.goto(f"{data['hotel_url']}?{DATES}")
        page.wait_for_selector("button:has-text('Đặt ngay')")
    elapsed = int((time.time() - start) * 1000)
    actual["text"] = f"{elapsed} ms"
    assert elapsed < limit_ms


@pytest.mark.parametrize("dummy", [
    row("SYS-HTL-08", "Default values of the home search box", "Appendix D - default values", "1. Open Home\n2. Read Phòng / Người lớn / Trẻ em",
        "Home", "Phòng 1, Người lớn 1 (or 2), Trẻ em 0", 0),
])
def test_default_guest_values(page, actual, dummy):
    page.goto(FE)
    page.wait_for_timeout(2500)
    numbers = [e.input_value() for e in page.query_selector_all("input") if e.is_visible() and e.input_value().isdigit()]
    vals = numbers[:3] if len(numbers) >= 3 else None
    actual["text"] = f"values {vals}"
    assert vals and vals[0] == "1" and vals[1] in ("1", "2") and vals[2] == "0"


@pytest.mark.parametrize("dummy", [
    row("SYS-HTL-27", "Past days are disabled in the date picker", "BVA (date < today)", "1. Open Home\n2. Open 'Start date'\n3. Inspect yesterday",
        "Yesterday", "Past days are disabled", 0),
])
def test_past_dates_disabled(page, actual, dummy):
    page.goto(FE)
    page.get_by_placeholder("Start date").click()
    page.wait_for_timeout(800)
    disabled = page.locator(".ant-picker-cell-disabled").count()
    actual["text"] = f"disabled day cells: {disabled}"
    assert disabled > 0


@pytest.mark.parametrize("city", [
    row("SYS-HTL-47", "Destination card shows the right number of hotels", "Use Case + CheckDB", "1. Open Home\n2. Read 'N chỗ ở' under 'Hà Nội'",
        "Card Hà Nội", "N equals hotels of Hà Nội in DB (3)", "Hà Nội"),
])
def test_destination_count(page, actual, city):
    page.goto(FE)
    page.wait_for_selector("text=Các điểm đến thu hút nhất Việt Nam")
    card = page.locator(f"p.font-bold.text-center:text-is('{city}')").first.locator("xpath=..")
    text = card.inner_text()
    n_db = db_query("SELECT COUNT(*) AS n FROM hotels_hotel h JOIN cities_city c ON c.id=h.city_id WHERE c.name=?", (city,))[0]["n"]
    actual["text"] = f"card '{text}'; DB {n_db}"
    assert f"{n_db} chỗ ở" in text


@pytest.mark.parametrize("dummy", [
    row("SYS-HTL-09", "Destination card opens the city page", "Appendix D - links", "1. Open Home\n2. Click the 'Hà Nội' card",
        "Card Hà Nội", "City page of Hà Nội opens and lists its hotels", 0),
])
def test_destination_click(page, data, actual, dummy):
    page.goto(FE)
    page.wait_for_selector("text=Các điểm đến thu hút nhất Việt Nam")
    page.locator("p.font-bold.text-center:text-is('Hà Nội')").first.click()
    page.wait_for_timeout(3000)
    actual["text"] = f"URL {page.url}; hotel shown {data['hotel']['name'] in page.inner_text('body')}"
    assert "/city/" in page.url and data["hotel"]["name"] in page.inner_text("body")


@pytest.mark.parametrize("dummy", [
    row("SYS-HTL-10", "Result images have alternative text", "Appendix D - graphics (alt text)", "1. Open /search for Hà Nội\n2. Inspect the hotel images",
        "Search page", "Every hotel image has a non-empty alt attribute", 0),
])
def test_alt_text(page, data, actual, dummy):
    open_search(page, data["hotel"]["city_id"])
    imgs = page.locator("img[src*='hotel_images']")
    missing = sum(1 for i in range(imgs.count()) if not (imgs.nth(i).get_attribute("alt") or "").strip())
    actual["text"] = f"{imgs.count()} images, {missing} without alt"
    assert imgs.count() and missing == 0


@pytest.mark.parametrize("dummy", [
    row("SYS-HTL-11", "Footer text belongs to this website", "Appendix D - content", "1. Open Home\n2. Read the footer",
        "Home footer", "No copied third-party copyright ('Công ty TNHH Tư nhân Agoda', 'Booking Holdings')", 0),
])
def test_footer_brand(page, actual, dummy):
    page.goto(FE)
    page.wait_for_timeout(2500)
    body = page.inner_text("body")
    copied = [t for t in ("Công ty TNHH Tư nhân Agoda", "Booking Holdings") if t in body]
    actual["text"] = f"copied texts: {copied}"
    assert not copied


@pytest.mark.parametrize("path", [
    row("SYS-HTL-28", "Unknown page address", "Appendix F - invalid navigation", "1. Open /trang-khong-ton-tai", "/trang-khong-ton-tai",
        "A Vietnamese 'not found' page with a link Home", "/trang-khong-ton-tai"),
])
def test_unknown_route(page, actual, path):
    page.goto(FE + path)
    page.wait_for_timeout(2000)
    body = page.inner_text("body")
    actual["text"] = f"excerpt {body[:200]!r}"
    assert "không tìm thấy" in body.lower() or "404" in body


@pytest.mark.parametrize("query", [
    row("SYS-HTL-29", "Check-out before check-in in the address bar", "EP (invalid dates)", "1. Open /search with endDate < startDate",
        "startDate 2026-12-12, endDate 2026-12-10", "Message about the dates; no normal result list", "cityId={c}&startDate=2026-12-12&endDate=2026-12-10&adult=2&child=0&room=1&stay_type=overnight"),
    row("SYS-HTL-30", "Zero adults in the address bar", "BVA (adults 0)", "1. Open /search with adult=0",
        "adult = 0", "Value corrected to 1 or a message; never a search for 0 guests", "cityId={c}&startDate=2026-12-10&endDate=2026-12-12&adult=0&child=0&room=1&stay_type=overnight"),
    row("SYS-HTL-31", "Search dates in the past in the address bar", "EP (past dates)", "1. Open /search with 2020 dates",
        "2020-01-01 -> 2020-01-03", "Message that dates are in the past; no bookable results", "cityId={c}&startDate=2020-01-01&endDate=2020-01-03&adult=2&child=0&room=1&stay_type=overnight"),
])
def test_invalid_search_urls(page, data, actual, query):
    page.goto(f"{FE}/search?{query.format(c=data['hotel']['city_id'])}")
    page.wait_for_timeout(3500)
    body = page.inner_text("body")
    has_results = "Xem phòng" in body
    actual["text"] = f"results listed: {has_results}; dialogs {page.dialogs}"
    assert not has_results or page.dialogs


@pytest.mark.parametrize("dummy", [
    row("SYS-HTL-48", "Search card opens the hotel page with the same dates", "Use Case (navigation)", "1. Open /search for Hà Nội\n2. Click 'Xem phòng' on the first card",
        "10/12 -> 12/12/2026", "Hotel page opens; startDate/endDate kept in the URL", 0),
])
def test_card_to_detail(page, data, actual, dummy):
    open_search(page, data["hotel"]["city_id"])
    try:
        with page.context.expect_page(timeout=5000) as tab_info:
            page.locator("text=Xem phòng").first.click()
        tab = tab_info.value
        tab.wait_for_load_state()
    except Exception:  # the card opened the hotel in the same tab
        page.wait_for_timeout(1500)
        tab = page
    actual["text"] = f"URL {tab.url}"
    assert "/hotel/" in tab.url and "startDate=2026-12-10" in tab.url



# ---------------------------------------------------------------- search box on the city page (/city/<id>)
@pytest.mark.parametrize("dummy", [
    row("SYS-HTL-32", "Destination suggestion on the city page", "Equivalence Partitioning (valid class: exact city name)",
        "1. Open the city page /city/<id of Hà Nội>\n2. Click the 'Chọn điểm đến' box\n3. Type 'Hà Nội'\n4. Read the suggestion list",
        "Destination = 'Hà Nội' (exact name, with accents)", "The suggestion list 'Điểm đến gợi ý' shows 'Hà Nội'", 0),
])
def test_city_page_suggestion(page, data, actual, dummy):
    page.goto(f"{FE}/city/{data['hotel']['city_id']}")
    box = page.locator("input[placeholder='Chọn điểm đến']").first
    box.click()
    box.type("Hà Nội", delay=120)
    page.wait_for_timeout(2500)
    shown = page.locator(".ant-popover:not(.ant-popover-hidden)")
    text = shown.first.inner_text() if shown.count() else ""
    actual["text"] = f"visible suggestion popup: {text.replace(chr(10), ' | ')!r}"
    assert "Hà Nội" in text.replace("Điểm đến gợi ý", "")


@pytest.mark.parametrize("dummy", [
    row("SYS-HTL-49", "'Tìm kiếm' on the city page", "Use Case (main flow) + error handling",
        "1. Open the city page /city/<id of Hà Nội>\n2. Keep the default values (1 adult, 1 room)\n3. Click 'Tìm kiếm'",
        "city page search box, button 'Tìm kiếm'", "Search results open (or a validation message); no runtime error", 0),
])
def test_city_page_search_button(page, data, actual, dummy):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{FE}/city/{data['hotel']['city_id']}")
    page.wait_for_selector("button:has-text('Tìm kiếm')")
    start = page.url
    page.click("button:has-text('Tìm kiếm')")
    page.wait_for_timeout(2000)
    actual["text"] = f"URL before {start}, after {page.url}; runtime errors {errors[:2]}"
    assert not errors
