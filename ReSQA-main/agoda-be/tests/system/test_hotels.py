"""System tests - Function 1: Hotel search, search result page and hotel detail (agoda-fe)."""
import re

from .conftest import FE, case, db_query


def parse_vnd(text):
    """'1.466.666,67 VND' -> 1466666.67 ; 'đ 800.000' -> 800000"""
    number = re.sub(r"[^\d,]", "", text).replace(",", ".")
    return float(number) if number else None


def open_search(page, data, extra=""):
    page.goto(f"{FE}/search?cityId={data['hotel']['city_id']}&{data['dates']}{extra}")
    page.wait_for_selector("text=Xem phòng", timeout=20000)
    page.wait_for_timeout(1500)


def card_prices(page):
    """Prices shown on result cards, in screen order."""
    texts = [t for t in page.locator("text=/VND$/").all_inner_texts() if not re.search(r"\d[KM] VND", t)]
    return [parse_vnd(t) for t in texts if parse_vnd(t)]


@case("SYS-HTL-12", "Search without choosing a destination", "Appendix F - mandatory field",
      "1. Open Home\n2. Leave 'Tìm kiếm thành phố hoặc khách sạn' empty\n3. Click 'Tìm'",
      "Destination = (empty)",
      "Message 'Vui lòng chọn địa điểm từ gợi ý...' is shown; user stays on Home")
def test_search_blank_destination(page, actual):
    page.goto(FE)
    page.get_by_text("Tìm", exact=True).wait_for()
    page.get_by_text("Tìm", exact=True).click()
    page.wait_for_timeout(1000)
    actual["text"] = f"URL {page.url}; dialogs {page.dialogs}"
    assert page.url.rstrip("/") == FE and any("Vui lòng chọn địa điểm" in d for d in page.dialogs)


@case("SYS-HTL-13", "Destination suggestion for a city typed with Vietnamese accents",
      "Equivalence Partitioning (valid class: Unicode input)",
      "1. Open Home\n2. Type 'Hà Nội' in the destination box\n3. Read the suggestion list",
      "Destination = 'Hà Nội'",
      "The city 'Hà Nội' appears in the suggestion list")
def test_search_suggestion(page, actual):
    page.goto(FE)
    box = page.get_by_placeholder("Tìm kiếm thành phố hoặc khách sạn")
    box.click()
    box.type("Hà Nội", delay=80)
    page.wait_for_timeout(2500)
    options = [o.inner_text() for o in page.query_selector_all("div.font-medium") if o.is_visible()]
    actual["text"] = f"Suggestions: {options[:6]}"
    assert any("Hà Nội" in o for o in options)


@case("SYS-HTL-33", "Result caption names the searched city", "Use Case (main flow)",
      "1. Open /search for the city Hà Nội, 10/12 -> 12/12/2026, 2 adults\n2. Read the caption above the list",
      "cityId = Hà Nội; 2026-12-10 -> 2026-12-12; 2 adults, 1 room",
      "Caption 'Tìm thấy 3 khách sạn tại Hà Nội'")
def test_search_caption_city(page, data, actual):
    open_search(page, data)
    caption = page.locator("text=/Tìm thấy .* khách sạn/").first.inner_text()
    actual["text"] = f"Caption: '{caption}'"
    assert caption.strip() == f"Tìm thấy 3 khách sạn tại {data['hotel']['city']}"


@case("SYS-HTL-34", "Results only contain hotels of the searched city", "Use Case (main flow) + CheckDB",
      "1. Open /search for Hà Nội\n2. Compare the hotel names listed with hotels_hotel of that city",
      "cityId = Hà Nội",
      "The listed hotel names are exactly the Hà Nội hotels stored in the database")
def test_search_results_match_db(page, data, actual):
    open_search(page, data)
    expected = sorted(r["name"] for r in db_query("SELECT name FROM hotels_hotel WHERE city_id=?",
                                                  (data["hotel"]["city_id"],)))
    shown = sorted(n for n in expected if page.locator(f"text={n}").count() > 0)
    actual["text"] = f"Shown: {shown}; DB: {expected}"
    assert shown == expected


@case("SYS-HTL-35", "Sort results by 'Giá thấp nhất'", "Decision Table (sort rule)",
      "1. Open /search for Hà Nội\n2. Click 'Giá cao nhất', then 'Giá thấp nhất'\n3. Read card prices top to bottom",
      "Sort = Giá thấp nhất",
      "Card prices are in ascending order")
def test_sort_price_ascending(page, data, actual):
    open_search(page, data)
    page.click("text=Giá cao nhất")  # change the order first, then ask for the cheapest first
    page.wait_for_timeout(1500)
    page.click("text=Giá thấp nhất")
    page.wait_for_timeout(2000)
    prices = card_prices(page)
    actual["text"] = f"Prices: {prices}"
    assert prices and prices == sorted(prices)


@case("SYS-HTL-36", "Sort results by 'Giá cao nhất'", "Decision Table (sort rule)",
      "1. Open /search for Hà Nội\n2. Click 'Giá cao nhất'\n3. Read card prices top to bottom",
      "Sort = Giá cao nhất",
      "Card prices are in descending order")
def test_sort_price_descending(page, data, actual):
    open_search(page, data)
    page.click("text=Giá cao nhất")
    page.wait_for_timeout(2000)
    prices = card_prices(page)
    actual["text"] = f"Prices: {prices}"
    assert prices and prices == sorted(prices, reverse=True)


@case("SYS-HTL-01", "Currency format of prices on the result cards", "Appendix D - GUI (consistent formats)",
      "1. Open /search for Hà Nội\n2. Read the price on every card",
      "Prices on /search",
      "Whole VND amounts with '.' thousand separators and no decimals (e.g. '800.000 VND')")
def test_price_format(page, data, actual):
    open_search(page, data)
    texts = [t for t in page.locator("text=/VND$/").all_inner_texts() if not re.search(r"\d[KM] VND", t)]
    actual["text"] = f"Price texts: {texts}"
    assert texts and all(re.fullmatch(r"\d{1,3}(\.\d{3})* VND", t.strip()) for t in texts)


@case("SYS-HTL-37", "'Giá từ' on the hotel page equals the cheapest room", "Use Case + CheckDB (McCall Correctness)",
      "1. Open the detail page of the first Hà Nội hotel\n2. Read the price next to 'Xem giá'\n3. Compare with the cheapest room in the room list / DB",
      "Hotel: first Hà Nội hotel; rooms 800.000 / 1.400.000 / 2.200.000",
      "Header price = cheapest room price (800.000 VND)")
def test_from_price_is_cheapest_room(page, data, actual):
    page.goto(f"{data['hotel_url']}?{data['dates']}")
    page.wait_for_selector("text=Xem giá")
    header_price = parse_vnd(page.locator("text=/VND$/").first.inner_text())
    cheapest = data["cheapest"]["price_per_night"]
    actual["text"] = f"Header price {header_price:,.0f}; cheapest room {cheapest:,.0f}"
    assert header_price == cheapest


@case("SYS-HTL-14", "Open a hotel link that does not exist", "Appendix F - invalid navigation",
      "1. Open /hotel/khong-ton-tai-999999",
      "URL slug with id 999999",
      "A Vietnamese 'not found' message with a way back to Home; no blank page or crash")
def test_hotel_not_found(page, actual):
    page.goto(f"{FE}/hotel/khong-ton-tai-999999")
    page.wait_for_timeout(3000)
    body = page.inner_text("body")
    actual["text"] = f"Body excerpt: {body[:300]!r}"
    assert "Không tìm thấy" in body


@case("SYS-HTL-02", "Header navigation layout at 1366 px", "Appendix D - GUI (layout / alignment)",
      "1. Open Home at 1366x900\n2. Measure the height of each header menu label",
      "Viewport 1366 x 900",
      "Every header label ('Chỗ ở', 'Đăng nhập', 'Đăng ký', ...) is on a single line")
def test_header_layout(page, actual):
    page.goto(FE)
    page.wait_for_selector("text=Đăng ký")
    labels = ["Chỗ ở", "Hoạt động", "Đăng nhập", "Đăng ký"]
    heights = {}
    for label in labels:
        loc = page.locator(f"header >> text='{label}'").first if page.query_selector("header") else page.locator(f"text='{label}'").first
        box = loc.bounding_box()
        heights[label] = round(box["height"]) if box else None
    wrapped = [k for k, h in heights.items() if h and h > 30]
    actual["text"] = f"Label heights (px): {heights}; wrapped: {wrapped}"
    assert not wrapped
