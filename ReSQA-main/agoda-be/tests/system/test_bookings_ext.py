"""System tests - Booking, data-driven part (SYS-BKG-11 .. SYS-BKG-66)."""
import re
import time

import pytest

from .conftest import FE, api, api_token, db_execute, db_query, login_fe, row, visible_errors

PRE = "Precondition: PENDING booking created for 'customer' via the API (the UI 'Đặt ngay' is blocked by DEF-21)\n"


def make_booking(data, room_idx=0, nights=2, count=1, guests=2, user="customer"):
    room = data["rooms"][room_idx]
    token = api_token(user)
    res = api("POST", "/bookings/", {"service_type": 1, "room_details": {
        "room": room["id"], "check_in": "2026-12-10T00:00:00", "check_out": f"2026-12-{10 + nights:02d}T00:00:00",
        "num_guests": guests, "room_count": count}}, token)
    return dict(id=res["booking_id"], code=res["booking_code"], room=room,
                url=f"{FE}/book?booking_id={res['booking_id']}&type=1&ref={res['data']['id']}")


def open_book(page, bk, user="customer"):
    login_fe(page, user)
    page.goto(bk["url"])
    page.wait_for_selector("text=Tổng quý khách trả", timeout=15000)
    page.wait_for_timeout(800)
    return page.inner_text("body")


def money(n):
    return f"{int(round(n)):,}".replace(",", ".") + " ₫"


def final_of(bk):
    return db_query("SELECT total_price, discount_amount, final_price FROM bookings_booking WHERE id=?", (bk["id"],))[0]


@pytest.mark.parametrize("room_idx,query", [
    row("SYS-BKG-11", "'Đặt ngay' for 1 adult (Phòng Tiêu chuẩn)", "EP (guests class 1)", "1. Login\n2. Open the hotel page with adult=1\n3. Click 'Đặt ngay' on Phòng Tiêu chuẩn",
        "1 adult, 0 child", "Booking page /book opens", 0, "adult=1&child=0"),
    row("SYS-BKG-12", "'Đặt ngay' for 2 adults + 1 child (Phòng Deluxe)", "EP (guests with child)", "1. Login\n2. Open the hotel page with adult=2&child=1\n3. Click 'Đặt ngay' on Phòng Deluxe",
        "2 adults, 1 child", "Booking page /book opens", 1, "adult=2&child=1"),
    row("SYS-BKG-13", "'Đặt ngay' for 4 adults (Phòng Gia đình)", "EP (family)", "1. Login\n2. Open the hotel page with adult=4\n3. Click 'Đặt ngay' on Phòng Gia đình",
        "4 adults", "Booking page /book opens", 2, "adult=4&child=0"),
])
def test_book_now_variants(page, data, actual, room_idx, query):
    login_fe(page)
    page.goto(f"{data['hotel_url']}?startDate=2026-12-10&endDate=2026-12-12&{query}&room=1&stay_type=overnight")
    page.wait_for_selector("button:has-text('Đặt ngay')")
    page.wait_for_timeout(1000)
    target = data["rooms"][room_idx]["room_type"]
    block = page.locator(f"div.room-option:has-text('Loại phòng: {target}')").first
    try:
        with page.context.expect_page(timeout=8000) as tab:
            block.locator("button:has-text('Đặt ngay')").click()
        url = tab.value.url
    except Exception:
        url = None
    actual["text"] = f"new tab: {url}; dialogs {page.dialogs}"
    assert url and "/book?" in url


@pytest.mark.parametrize("room_idx", [
    row(f"SYS-BKG-{14 + i:02d}", f"Summary of a booking for room #{i + 1} (by price)", "EP (room class) + CheckDB", PRE + "1. Open /book\n2. Read the summary",
        f"room #{i + 1}, 2 nights", "Room type, 2 nights price and total equal the DB", i) for i in range(1, 3)])
def test_summary_per_room(page, data, actual, room_idx):
    bk = make_booking(data, room_idx)
    body = open_book(page, bk)
    f = final_of(bk)
    checks = {bk["room"]["room_type"]: bk["room"]["room_type"] in body, money(f["total_price"]): money(f["total_price"]) in body,
              money(f["final_price"]): money(f["final_price"]) in body}
    actual["text"] = f"found {checks}"
    assert all(checks.values())


@pytest.mark.parametrize("nights,count", [
    row("SYS-BKG-17", "Summary for 1 night", "BVA (min nights)", PRE + "1. Open /book", "1 night, 1 room", "Room price = 1 x nightly price", 1, 1),
    row("SYS-BKG-18", "Summary for 5 nights", "EP (long stay)", PRE + "1. Open /book", "5 nights, 1 room", "Room price = 5 x nightly price", 5, 1),
    row("SYS-BKG-19", "Summary for 2 rooms", "EP (multi-room)", PRE + "1. Open /book", "2 nights, 2 rooms", "Room price = 2 x 2 x nightly price; '2 phòng' shown", 2, 2),
])
def test_summary_amounts(page, data, actual, nights, count):
    bk = make_booking(data, 1, nights=nights, count=count)
    body = open_book(page, bk)
    expected = bk["room"]["price_per_night"] * nights * count
    actual["text"] = f"expected {money(expected)} shown: {money(expected) in body}"
    assert money(expected) in body and (count == 1 or "2 phòng" in body)


@pytest.mark.parametrize("field,expected", [
    row("SYS-BKG-02", "Family name pre-filled from the profile", "Appendix D - default values", PRE + "1. Open /book\n2. Read the 'Họ' field", "profile Nguyễn Văn A", "'Họ' = Nguyễn", "Họ", "Nguyễn"),
    row("SYS-BKG-03", "E-mail pre-filled from the profile", "Appendix D - default values", PRE + "1. Open /book\n2. Read the e-mail field", "customer@agoda.local", "E-mail = customer@agoda.local", "email", "customer@agoda.local"),
])
def test_prefill(page, data, actual, field, expected):
    open_book(page, make_booking(data))
    if field == "email":
        value = page.input_value("input[type=email]")
    else:
        value = page.locator(f"xpath=//*[contains(text(),'{field}')]/following::input[1]").first.input_value()
    actual["text"] = f"{field} = {value!r}"
    assert value == expected


def continue_to_payment(page, phone="0901234567"):
    if phone is not None:
        page.fill("input[type=tel]", phone)
    page.click("button:has-text('Tiếp tục đến thanh toán')")
    page.wait_for_timeout(2500)


@pytest.mark.parametrize("request_text", [
    row("SYS-BKG-45", "Special request is saved", "Use Case + CheckDB", PRE + "1. Open /book\n2. Type a special request, phone\n3. Continue", "'Giường đôi, tầng cao'", "bookings_guestinfo.special_request = the text", "Giường đôi, tầng cao"),
    row("SYS-BKG-20", "Special request of 1000 characters", "BVA (long text)", PRE + "1. Open /book\n2. Type 1000 characters\n3. Continue", "'x' x 1000", "All 1000 characters stored", "x" * 1000),
    row("SYS-BKG-21", "Special request containing a script tag", "Appendix F - security input", PRE + "1. Open /book\n2. Type '<script>alert(1)</script>'\n3. Continue", "<script>alert(1)</script>", "Stored as plain text; no script runs (no alert)", "<script>alert(1)</script>"),
])
def test_special_request(page, data, actual, request_text):
    bk = make_booking(data)
    open_book(page, bk)
    page.fill("input[placeholder='Ví dụ: Giường đôi, tầng cao, v.v.']", request_text)
    continue_to_payment(page)
    stored = db_query("SELECT special_request FROM bookings_guestinfo WHERE booking_id=?", (bk["id"],))
    actual["text"] = f"stored {(stored[0]['special_request'] or '')[:40]!r}... len {len(stored[0]['special_request'] or '') if stored else 0}; dialogs {page.dialogs}"
    assert stored and stored[0]["special_request"] == request_text and not page.dialogs


@pytest.mark.parametrize("country,prefix", [
    row("SYS-BKG-22", "Phone stored with the Korean code", "EP (country code)", PRE + "1. Open /book\n2. Choose 'Hàn Quốc (+82)'\n3. Enter 0901234567\n4. Continue", "+82", "phone starts with '+82'", "Hàn Quốc (+82)", "+82"),
    row("SYS-BKG-23", "Phone stored with the Japanese code", "EP (country code)", PRE + "1. Open /book\n2. Choose 'Nhật Bản (+81)'\n3. Enter 0901234567\n4. Continue", "+81", "phone starts with '+81'", "Nhật Bản (+81)", "+81"),
])
def test_country_code(page, data, actual, country, prefix):
    bk = make_booking(data)
    open_book(page, bk)
    page.locator("select").first.select_option(label=country)
    continue_to_payment(page)
    stored = db_query("SELECT phone, country FROM bookings_guestinfo WHERE booking_id=?", (bk["id"],))
    actual["text"] = f"stored {stored}"
    assert stored and stored[0]["phone"].startswith(prefix)


@pytest.mark.parametrize("phone,clear_field", [
    row("SYS-BKG-24", "Phone number with letters", "EP (invalid phone)", PRE + "1. Open /book\n2. Enter phone 'abcdefghij'\n3. Continue", "abcdefghij", "Error; stays on /book; nothing saved", "abcdefghij", None),
    row("SYS-BKG-25", "Phone number of 3 digits", "BVA (too short)", PRE + "1. Open /book\n2. Enter phone '123'\n3. Continue", "123", "Error; stays on /book; nothing saved", "123", None),
    row("SYS-BKG-26", "Phone number of 20 digits", "BVA (too long)", PRE + "1. Open /book\n2. Enter 20 digits\n3. Continue", "9 x 20", "Error; stays on /book; nothing saved", "9" * 20, None),
    row("SYS-BKG-27", "E-mail cleared", "Appendix F - mandatory", PRE + "1. Open /book\n2. Clear the e-mail, enter phone\n3. Continue", "Email empty", "Error; stays on /book; nothing saved", "0901234567", "input[type=email]"),
])
def test_contact_invalid(page, data, actual, phone, clear_field):
    bk = make_booking(data)
    open_book(page, bk)
    if clear_field:
        page.fill(clear_field, "")
    continue_to_payment(page, phone)
    saved = db_query("SELECT COUNT(*) AS n FROM bookings_guestinfo WHERE booking_id=?", (bk["id"],))[0]["n"]
    actual["text"] = f"URL {page.url}; messages {visible_errors(page) + page.dialogs}; guest rows {saved}"
    assert "/book?" in page.url and saved == 0


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-64", "Another user opens the customer's booking page", "Security (access control)", PRE + "1. Login as 'owner'\n2. Open the customer's /book link",
        "booking of customer, viewer owner", "Access refused / not found; the booking is not shown", 0),
])
def test_other_user_booking(page, data, actual, dummy):
    bk = make_booking(data)
    login_fe(page, "owner")
    page.goto(bk["url"])
    page.wait_for_timeout(3500)
    shown = "Tổng quý khách trả" in page.inner_text("body")
    actual["text"] = f"booking summary visible to owner: {shown}"
    assert not shown


@pytest.mark.parametrize("url", [
    row("SYS-BKG-28", "Booking page with an unknown booking id", "Appendix F - invalid navigation", "1. Login\n2. Open /book?booking_id=999999",
        "booking_id 999999", "Message 'không tìm thấy đơn đặt'", "/book?booking_id=999999&type=1&ref=999999"),
])
def test_unknown_booking_page(page, actual, url):
    login_fe(page)
    page.goto(FE + url)
    page.wait_for_timeout(3000)
    body = page.inner_text("body")
    actual["text"] = f"excerpt {body[300:500]!r}"
    assert "không tìm thấy" in body.lower()


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-65", "Booking page without logging in", "Security (protected page)", PRE + "1. Do not log in\n2. Open the /book link",
        "anonymous", "Redirect to /login or a login prompt; the booking is not shown", 0),
])
def test_book_without_login(page, data, actual, dummy):
    bk = make_booking(data)
    page.goto(bk["url"])
    page.wait_for_timeout(3500)
    shown = "Tổng quý khách trả" in page.inner_text("body")
    actual["text"] = f"URL {page.url}; summary visible: {shown}"
    assert not shown


@pytest.mark.parametrize("check", [
    row("SYS-BKG-46", "Summary names the hotel", "Use Case (content)", PRE + "1. Open /book\n2. Read 'Tóm tắt đơn đặt'", "first Hà Nội hotel", "The hotel name is shown", "hotel"),
    row("SYS-BKG-47", "Summary rating equals the hotel rating", "Use Case + CheckDB", PRE + "1. Open /book\n2. Read the rating", "hotels_hotel.avg_star", "Rating equals DB", "rating"),
    row("SYS-BKG-48", "Summary review count equals the hotel", "Use Case + CheckDB", PRE + "1. Open /book\n2. Read 'lượt đánh giá'", "hotels_hotel.review_count", "Count equals DB", "reviews"),
    row("SYS-BKG-04", "Language of the booking page", "Appendix D - GUI (text)", PRE + "1. Open /book\n2. Look for English or misspelled text", "/book", "No English and no typos ('hoàn đồng')", "language"),
    row("SYS-BKG-05", "Mandatory fields are marked", "Appendix D - GUI (labels)", PRE + "1. Open /book\n2. Read the labels", "/book", "Name, e-mail, phone labels end with '*'", "stars"),
])
def test_summary_checks(page, data, actual, check):
    bk = make_booking(data)
    body = open_book(page, bk)
    h = db_query("SELECT name, avg_star, review_count FROM hotels_hotel WHERE id=?", (data["hotel"]["id"],))[0]
    if check == "hotel":
        ok, info = h["name"] in body, h["name"]
    elif check == "rating":
        ok, info = str(h["avg_star"]) in body, h["avg_star"]
    elif check == "reviews":
        ok, info = f"{h['review_count']} lượt đánh giá" in body, h["review_count"]
    elif check == "language":
        bad = [t for t in ("hoàn đồng", "Online Payment", "Free cancellation") if t in body]
        ok, info = not bad, bad
    else:
        labels = ["Tên *", "Họ (vd: Nguyễn) *", "Email ID *", "Số điện thoại *"]
        ok, info = all(lbl in body for lbl in labels), labels
    actual["text"] = f"{check}: {info} -> {ok}"
    assert ok


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-50", "Changed e-mail is saved", "Use Case + CheckDB", PRE + "1. Open /book\n2. Replace the e-mail with new@test.vn, enter phone\n3. Continue", "new@test.vn", "guestinfo.email = new@test.vn", 0),
])
def test_email_change_saved(page, data, actual, dummy):
    bk = make_booking(data)
    open_book(page, bk)
    page.fill("input[type=email]", "new@test.vn")
    continue_to_payment(page)
    stored = db_query("SELECT email FROM bookings_guestinfo WHERE booking_id=?", (bk["id"],))
    actual["text"] = f"stored {stored}"
    assert stored and stored[0]["email"] == "new@test.vn"


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-31", "Double click on 'Tiếp tục đến thanh toán'", "Appendix F - double submit", PRE + "1. Open /book, enter phone\n2. Double-click the continue button", "dblclick", "Exactly one guest info row", 0),
])
def test_double_submit(page, data, actual, dummy):
    bk = make_booking(data)
    open_book(page, bk)
    page.fill("input[type=tel]", "0901234567")
    page.dblclick("button:has-text('Tiếp tục đến thanh toán')")
    page.wait_for_timeout(3000)
    n = db_query("SELECT COUNT(*) AS n FROM bookings_guestinfo WHERE booking_id=?", (bk["id"],))[0]["n"]
    actual["text"] = f"guest rows {n}"
    assert n == 1


@pytest.mark.parametrize("state", [
    row("SYS-BKG-51", "Booking page of a CANCELLED booking", "State transition (invalid)", PRE + "1. Cancel the booking via the API\n2. Open /book and try to continue", "status CANCELLED", "Page says the booking is cancelled; cannot continue to payment", "cancelled"),
    row("SYS-BKG-52", "Booking page of a CONFIRMED booking", "State transition (invalid)", PRE + "1. Confirm it with pay-at-hotel via the API\n2. Open /book and try to continue", "status CONFIRMED", "Page says it is already confirmed; cannot pay again", "confirmed"),
])
def test_book_page_wrong_state(page, data, actual, state):
    bk = make_booking(data)
    if state == "cancelled":
        api("POST", f"/bookings/{bk['id']}/cancel/")
    else:
        api("PATCH", f"/bookings/{bk['id']}/", {"guest_info": {"full_name": "Nguyễn Văn A", "email": "customer@agoda.local", "phone": "+84901234567"}})
        p = api("POST", "/payments/", {"booking_id": bk["id"], "method": 2})
        api("POST", f"/payments/{p['id']}/confirm_cash/")
    login_fe(page)
    page.goto(bk["url"])
    page.wait_for_timeout(3000)
    reached_payment = False
    if page.locator("button:has-text('Tiếp tục đến thanh toán')").count():
        continue_to_payment(page)
        reached_payment = "/book/payment" in page.url
    actual["text"] = f"reached payment step: {reached_payment}"
    assert not reached_payment


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-53", "Reload keeps the booking summary", "State (reload)", PRE + "1. Open /book\n2. Press F5", "reload", "Summary still shows the same total", 0),
])
def test_reload_keeps_summary(page, data, actual, dummy):
    bk = make_booking(data)
    open_book(page, bk)
    page.reload()
    page.wait_for_selector("text=Tổng quý khách trả")
    ok = money(final_of(bk)["final_price"]) in page.inner_text("body")
    actual["text"] = f"total shown after reload: {ok}"
    assert ok


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-54", "Back from payment returns to the contact step", "State (navigation)", PRE + "1. Continue to payment\n2. Press Back", "browser Back", "Contact step shown with the phone still filled", 0),
])
def test_back_from_payment(page, data, actual, dummy):
    bk = make_booking(data)
    open_book(page, bk)
    continue_to_payment(page)
    page.go_back()
    page.wait_for_timeout(2500)
    phone = page.input_value("input[type=tel]") if page.locator("input[type=tel]").count() else None
    actual["text"] = f"URL {page.url}; phone {phone!r}"
    assert "/book?" in page.url and phone


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-06", "Keyboard order of the contact form", "Appendix D - GUI (tab order)", PRE + "1. Focus the first name field\n2. Press Tab 3 times", "Tab x3",
        "Focus moves name -> family name -> e-mail -> country/phone", 0),
])
def test_contact_tab_order(page, data, actual, dummy):
    open_book(page, make_booking(data))
    page.locator("input[type=text]").first.focus()
    order = []
    for _ in range(3):
        page.keyboard.press("Tab")
        order.append(page.evaluate("document.activeElement.type || document.activeElement.tagName"))
    actual["text"] = f"focus order {order}"
    assert order[:2] == ["text", "email"]


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-07", "Booking page on a phone screen", "Appendix D - GUI (resize)", PRE + "1. Open /book at 390 px width", "390 x 844", "No horizontal scrolling", 0),
])
def test_book_mobile(page, data, actual, dummy):
    bk = make_booking(data)
    page.set_viewport_size({"width": 390, "height": 844})
    open_book(page, bk)
    width = page.evaluate("document.documentElement.scrollWidth")
    actual["text"] = f"scrollWidth {width}"
    assert width <= 391


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-66", "Booking page load time", "Non-functional (Efficiency)", PRE + "1. Open /book\n2. Measure until the total appears", "/book", "< 5000 ms", 0),
])
def test_book_load_time(page, data, actual, dummy):
    bk = make_booking(data)
    login_fe(page)
    start = time.time()
    page.goto(bk["url"])
    page.wait_for_selector("text=Tổng quý khách trả")
    ms = int((time.time() - start) * 1000)
    actual["text"] = f"{ms} ms"
    assert ms < 5000


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-14", "Continue with the name fields cleared", "Appendix F - mandatory field",
        PRE + "1. Open /book\n2. Clear 'Tên *' and 'Họ (vd: Nguyễn) *'\n3. Enter phone 0901234567\n4. Click 'Tiếp tục đến thanh toán'",
        "Tên = (empty); Họ = (empty); phone 0901234567", "Error for the name; stays on /book; no bookings_guestinfo row", 0),
])
def test_contact_name_required(page, data, actual, dummy):
    bk = make_booking(data)
    open_book(page, bk)
    for label in ("Tên *", "Họ (vd: Nguyễn) *"):
        page.locator(f"xpath=//*[normalize-space(text())='{label}']/following::input[1]").first.fill("")
    continue_to_payment(page)
    saved = db_query("SELECT full_name FROM bookings_guestinfo WHERE booking_id=?", (bk["id"],))
    actual["text"] = f"URL {page.url}; messages {visible_errors(page) + page.dialogs}; guest rows {saved}"
    assert "/book?" in page.url and not saved


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-29", "Sold-out room is not offered", "BVA (available_rooms = 0)",
        "Precondition: rooms_room.available_rooms = 0 for 'Phòng Tiêu chuẩn' of the hotel\n1. Open the hotel page for 10/12 -> 12/12/2026, 2 adults\n2. Read the rooms offered with 'Đặt ngay'",
        "available_rooms = 0 (Phòng Tiêu chuẩn)", "'Phòng Tiêu chuẩn' is not offered (or shown as sold out without 'Đặt ngay')", 0),
])
def test_sold_out_room(page, data, actual, dummy):
    room = data["rooms"][0]
    db_execute("UPDATE rooms_room SET available_rooms=0 WHERE id=?", (room["id"],))
    page.goto(f"{data['hotel_url']}?{data['dates']}")
    page.wait_for_selector("button:has-text('Đặt ngay')")
    page.wait_for_timeout(1500)
    bookable = page.locator(f"div.room-option:has-text('Loại phòng: {room['room_type']}') button:has-text('Đặt ngay')").count()
    actual["text"] = f"'Đặt ngay' buttons for sold-out {room['room_type']}: {bookable}"
    assert bookable == 0


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-30", "5 adults in 1 room (above every room capacity)", "BVA (guests > max capacity 4)",
        "1. Open the hotel page with adult=5, room=1\n2. Read the rooms offered with 'Đặt ngay'",
        "5 adults, 1 room; max adults_capacity = 4", "No room is offered for 1 room", 0),
])
def test_guests_above_capacity(page, data, actual, dummy):
    page.goto(f"{data['hotel_url']}?{data['dates'].replace('adult=2', 'adult=5')}")
    page.wait_for_timeout(4000)
    shown = [t.replace("Loại phòng: ", "") for t in page.locator("text=/^Loại phòng:/").all_inner_texts()]
    actual["text"] = f"Rooms offered for 5 adults: {shown}; max adults_capacity {max(r['adults_capacity'] for r in data['rooms'])}"
    assert not shown


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-49", "Customer cancels a paid booking from the trip history", "Use Case (alternative flow) + CheckDB",
        "Precondition: booking with guest info and a SUCCESS payment (online payment completed)\n1. Login as customer\n2. Open 'Chuyến đi' (/profile/hotel), tab 'Sắp tới'\n3. Click 'Hủy đặt phòng' -> 'Xác nhận'",
        "booking 10/12 -> 12/12/2026, payment SUCCESS", "Toast 'Hủy đặt phòng thành công!'; bookings_booking.status = 3 (CANCELLED); booking moves to tab 'Đã hủy'", 0),
])
def test_cancel_from_trip_history(page, data, actual, dummy):
    bk = make_booking(data)
    api("PATCH", f"/bookings/{bk['id']}/", {"guest_info": {"full_name": "Nguyễn Văn A", "email": "customer@agoda.local", "phone": "+84901234567"}})
    p = api("POST", "/payments/", {"booking_id": bk["id"], "method": 2})
    api("POST", f"/payments/{p['id']}/confirm_cash/")
    db_execute("UPDATE payments_payment SET status=2 WHERE id=?", (p["id"],))
    db_execute("UPDATE bookings_booking SET payment_status=2 WHERE id=?", (bk["id"],))
    login_fe(page)
    page.goto(f"{FE}/profile/hotel")
    page.wait_for_timeout(3500)
    buttons = page.locator("button:has-text('Hủy đặt phòng')")
    if buttons.count():
        buttons.first.click()
        page.click(".ant-popconfirm button:has-text('Xác nhận')")
        page.wait_for_timeout(2500)
    status = db_query("SELECT status FROM bookings_booking WHERE id=?", (bk["id"],))[0]["status"]
    actual["text"] = f"cancel buttons {buttons.count()}; booking status {status}; toast {'Hủy đặt phòng thành công' in page.inner_text('body')}"
    assert status == 3


def paid_booking(data, count=1):
    """Precondition helper: booking with guest info and a SUCCESS payment (online payment completed)."""
    bk = make_booking(data, count=count)
    api("PATCH", f"/bookings/{bk['id']}/", {"guest_info": {"full_name": "Nguyễn Văn A", "email": "customer@agoda.local", "phone": "+84901234567"}})
    p = api("POST", "/payments/", {"booking_id": bk["id"], "method": 2})
    api("POST", f"/payments/{p['id']}/confirm_cash/")
    db_execute("UPDATE payments_payment SET status=2 WHERE id=?", (p["id"],))
    db_execute("UPDATE bookings_booking SET payment_status=2 WHERE id=?", (bk["id"],))
    return bk


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-32", "Continue with only 'Tên' cleared", "EP (one mandatory field empty)",
        PRE + "1. Open /book\n2. Clear 'Tên *' only (Họ kept)\n3. Enter phone 0901234567\n4. Click 'Tiếp tục đến thanh toán'",
        "Tên = (empty); Họ = Nguyễn; phone 0901234567", "Error for 'Tên'; stays on /book; no bookings_guestinfo row", 0),
])
def test_contact_first_name_required(page, data, actual, dummy):
    bk = make_booking(data)
    open_book(page, bk)
    page.locator("xpath=//*[normalize-space(text())='Tên *']/following::input[1]").first.fill("")
    continue_to_payment(page)
    saved = db_query("SELECT full_name FROM bookings_guestinfo WHERE booking_id=?", (bk["id"],))
    actual["text"] = f"URL {page.url}; messages {visible_errors(page) + page.dialogs}; guest rows {saved}"
    assert "/book?" in page.url and not saved


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-33", "2 adults + 3 children in 1 room (children above every room capacity)", "BVA (children > max capacity 2)",
        "1. Open the hotel page with adult=2, child=3, room=1\n2. Read the rooms offered with 'Đặt ngay'",
        "2 adults, 3 children; children capacity: Tiêu chuẩn 0, Deluxe 1, Gia đình 2", "No room is offered", 0),
])
def test_children_above_capacity(page, data, actual, dummy):
    page.goto(f"{data['hotel_url']}?{data['dates'].replace('child=0', 'child=3')}")
    page.wait_for_timeout(4000)
    shown = [t.replace("Loại phòng: ", "") for t in page.locator("text=/^Loại phòng:/").all_inner_texts()]
    actual["text"] = f"Rooms offered for 2 adults + 3 children: {shown}; max children_capacity {max(r['children_capacity'] for r in data['rooms'])}"
    assert not shown


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-55", "Room fully booked for 10-12/12 is still offered for other dates", "Decision Table (dates x availability) + CheckDB",
        "Precondition: all 10 'Phòng Tiêu chuẩn' booked via the API for 10/12 -> 12/12/2026\n1. Open the hotel page for 20/12 -> 22/12/2026, 2 adults\n2. Read the rooms offered",
        "room_count 10 booked for 10-12/12; search 20-22/12", "'Phòng Tiêu chuẩn' is offered with 'Đặt ngay' for 20-22/12 (no overlap)", 0),
])
def test_availability_per_date(page, data, actual, dummy):
    room = data["rooms"][0]
    avail = db_query("SELECT available_rooms FROM rooms_room WHERE id=?", (room["id"],))[0]["available_rooms"]
    make_booking(data, 0, count=avail)
    left = db_query("SELECT available_rooms FROM rooms_room WHERE id=?", (room["id"],))[0]["available_rooms"]
    page.goto(f"{data['hotel_url']}?{data['dates'].replace('2026-12-10', '2026-12-20').replace('2026-12-12', '2026-12-22')}")
    page.wait_for_selector("button:has-text('Đặt ngay')")
    page.wait_for_timeout(1500)
    bookable = page.locator(f"div.room-option:has-text('Loại phòng: {room['room_type']}') button:has-text('Đặt ngay')").count()
    actual["text"] = f"booked all {avail} available rooms for 10-12/12 -> rooms_room.available_rooms {left}; 'Đặt ngay' for {room['room_type']} on 20-22/12: {bookable}"
    assert bookable > 0


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-56", "Dismissing the cancel confirmation keeps the booking", "State transition (cancel aborted)",
        "Precondition: booking with guest info and a SUCCESS payment\n1. Open 'Chuyến đi' (/profile/hotel)\n2. Click 'Hủy đặt phòng'\n3. Click 'Hủy' in the confirmation",
        "Popconfirm -> 'Hủy'", "Booking still listed in 'Sắp tới'; bookings_booking.status stays 2 (CONFIRMED)", 0),
])
def test_cancel_dismissed(page, data, actual, dummy):
    bk = paid_booking(data)
    login_fe(page)
    page.goto(f"{FE}/profile/hotel")
    page.wait_for_selector("button:has-text('Hủy đặt phòng')", timeout=10000)
    page.click("button:has-text('Hủy đặt phòng')")
    page.click(".ant-popconfirm .ant-btn:not(.ant-btn-primary)")
    page.wait_for_timeout(1500)
    status = db_query("SELECT status FROM bookings_booking WHERE id=?", (bk["id"],))[0]["status"]
    listed = bk["code"] in page.inner_text("body") or page.locator("button:has-text('Hủy đặt phòng')").count() > 0
    actual["text"] = f"booking status {status}; still listed: {listed}"
    assert status == 2 and listed


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-57", "Cancelling a booking gives the rooms back", "Use Case + CheckDB (stock)",
        "Precondition: paid booking of 2 'Phòng Tiêu chuẩn'\n1. Open 'Chuyến đi'\n2. Click 'Hủy đặt phòng' -> 'Xác nhận'\n3. Read rooms_room.available_rooms",
        "room_count 2; available_rooms before booking = N", "Booking CANCELLED and rooms_room.available_rooms back to N", 0),
])
def test_cancel_restores_stock(page, data, actual, dummy):
    room = data["rooms"][0]
    stock = lambda: db_query("SELECT available_rooms FROM rooms_room WHERE id=?", (room["id"],))[0]["available_rooms"]
    before = stock()
    bk = paid_booking(data, count=2)
    after_booking = stock()
    login_fe(page)
    page.goto(f"{FE}/profile/hotel")
    page.wait_for_selector("button:has-text('Hủy đặt phòng')", timeout=10000)
    page.click("button:has-text('Hủy đặt phòng')")
    page.click(".ant-popconfirm button:has-text('Xác nhận')")
    page.wait_for_timeout(2500)
    status = db_query("SELECT status FROM bookings_booking WHERE id=?", (bk["id"],))[0]["status"]
    actual["text"] = f"available_rooms: before {before}, after booking {after_booking}, after cancel {stock()}; booking status {status}"
    assert status == 3 and stock() == before


# ---------------------------------------------------------------- rebook ('Đặt lại') and refund timing
def cancelled_booking(data, count=1):
    """Precondition helper: paid booking cancelled via the API -> payment REFUNDED, listed in tab 'Đã hủy'."""
    bk = paid_booking(data, count=count)
    api("POST", f"/bookings/{bk['id']}/cancel/")
    return bk


def click_rebook(page):
    login_fe(page)
    page.goto(f"{FE}/profile/hotel")
    page.click("div.ant-tabs-tab:has-text('Đã hủy')")
    page.wait_for_selector("button:has-text('Đặt lại')", timeout=10000)
    page.click("button:has-text('Đặt lại') >> nth=0")
    page.wait_for_timeout(3000)


def bookings_after(last_id):
    return db_query("SELECT b.id, b.status, d.check_in, d.room_count FROM bookings_booking b "
                    "LEFT JOIN rooms_roombookingdetail d ON d.booking_id=b.id WHERE b.id>?", (last_id,))


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-58", "Rebook a cancelled booking from the trip history", "Use Case (alternative flow) + CheckDB",
        "Precondition: paid booking cancelled (payment REFUNDED)\n1. Open 'Chuyến đi' -> tab 'Đã hủy'\n2. Click 'Đặt lại'",
        "cancelled booking 10/12 -> 12/12/2026, Phòng Tiêu chuẩn",
        "/book opens for a NEW PENDING booking with the same room and dates; old booking marked REBOOKED (status 5)", 0),
])
def test_rebook(page, data, actual, dummy):
    bk = cancelled_booking(data)
    click_rebook(page)
    new = bookings_after(bk["id"])
    old = db_query("SELECT status FROM bookings_booking WHERE id=?", (bk["id"],))[0]["status"]
    actual["text"] = f"URL {page.url}; new bookings {new}; old status {old}"
    assert ("/book?" in page.url and len(new) == 1 and new[0]["status"] == 1
            and str(new[0]["check_in"]).startswith("2026-12-10") and old == 5)


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-59", "A rebooked booking cannot be rebooked again", "State transition (repeat action)",
        "Precondition: paid booking cancelled\n1. 'Đã hủy' -> 'Đặt lại'\n2. Open 'Chuyến đi' -> 'Đã hủy' again\n3. Look for 'Đặt lại' on the old booking",
        "old booking after one rebook", "Old booking no longer offers 'Đặt lại' (status REBOOKED); only 1 new booking", 0),
])
def test_rebook_twice(page, data, actual, dummy):
    bk = cancelled_booking(data)
    click_rebook(page)
    page.goto(f"{FE}/profile/hotel")
    page.click("div.ant-tabs-tab:has-text('Đã hủy')")
    page.wait_for_timeout(3000)
    again = page.locator(f"div.ant-card:has-text('{bk['code']}') button:has-text('Đặt lại')").count()
    new = bookings_after(bk["id"])
    actual["text"] = f"'Đặt lại' still offered for {bk['code']}: {again}; new bookings {len(new)}"
    assert again == 0 and len(new) == 1


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-60", "Rebook when the room is sold out", "Decision Table (rebook x availability)",
        "Precondition: paid booking cancelled; then rooms_room.available_rooms = 0\n1. 'Đã hủy' -> 'Đặt lại'",
        "available_rooms = 0", "Rebook refused ('hết phòng'); no new booking", 0),
])
def test_rebook_sold_out(page, data, actual, dummy):
    bk = cancelled_booking(data)
    db_execute("UPDATE rooms_room SET available_rooms=0 WHERE id=?", (data["rooms"][0]["id"],))
    click_rebook(page)
    new = bookings_after(bk["id"])
    actual["text"] = f"URL {page.url}; new bookings {new}; messages {visible_errors(page)}"
    assert not new


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-34", "Rebook a booking whose stay is already in the past", "BVA (check-in < today)",
        "Precondition: paid booking cancelled; its stay moved to 10/12 -> 12/12/2025 (past)\n1. 'Đã hủy' -> 'Đặt lại'",
        "check_in 2025-12-10 < today", "Rebook refused (date in the past); no new booking", 0),
])
def test_rebook_past(page, data, actual, dummy):
    bk = cancelled_booking(data)
    db_execute("UPDATE rooms_roombookingdetail SET check_in=replace(check_in,'2026-','2025-'), "
               "check_out=replace(check_out,'2026-','2025-') WHERE booking_id=?", (bk["id"],))
    click_rebook(page)
    new = bookings_after(bk["id"])
    actual["text"] = f"URL {page.url}; new bookings {new}"
    assert not new


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-35", "Late cancellation under a '100 % refund if cancelled 48 h before' policy", "BVA (cancel time < policy hours)",
        "Precondition: active hotel refund policy FULL_REFUND, hours_before_start = 48; paid booking with check-in TOMORROW\n"
        "1. 'Chuyến đi' -> 'Hủy đặt phòng' -> 'Xác nhận'\n2. Read bookings_booking.refund_amount",
        "cancel ~24 h before check-in; policy needs >= 48 h",
        "Booking CANCELLED; refund_amount < final_price (100 % refund not granted)", 0),
])
def test_late_cancel_refund(page, data, actual, dummy):
    import datetime as dt
    db_execute("INSERT INTO bookings_refundpolicy(service_type,name,description,policy_type,refund_percentage,refund_amount,"
               "hours_before_start,is_active,created_at,updated_at) VALUES(1,'Hoàn 100% nếu hủy trước 48h','',1,NULL,NULL,48,1,"
               "datetime('now'),datetime('now'))")
    d1 = (dt.date.today() + dt.timedelta(days=1)).isoformat()
    d2 = (dt.date.today() + dt.timedelta(days=2)).isoformat()
    res = api("POST", "/bookings/", {"service_type": 1, "room_details": {
        "room": data["rooms"][0]["id"], "check_in": f"{d1}T12:00:00", "check_out": f"{d2}T12:00:00",
        "num_guests": 2, "room_count": 1}}, api_token("customer"))
    bid = res["booking_id"]
    api("PATCH", f"/bookings/{bid}/", {"guest_info": {"full_name": "Nguyễn Văn A", "email": "customer@agoda.local", "phone": "+84901234567"}})
    p = api("POST", "/payments/", {"booking_id": bid, "method": 2})
    api("POST", f"/payments/{p['id']}/confirm_cash/")
    db_execute("UPDATE payments_payment SET status=2 WHERE id=?", (p["id"],))
    db_execute("UPDATE bookings_booking SET payment_status=2 WHERE id=?", (bid,))
    login_fe(page)
    page.goto(f"{FE}/profile/hotel")
    page.wait_for_selector("button:has-text('Hủy đặt phòng')", timeout=10000)
    page.click("button:has-text('Hủy đặt phòng')")
    page.click(".ant-popconfirm button:has-text('Xác nhận')")
    page.wait_for_timeout(2500)
    b = db_query("SELECT status, final_price, refund_amount FROM bookings_booking WHERE id=?", (bid,))[0]
    actual["text"] = f"check-in {d1}; booking after cancel {b}"
    assert b["status"] == 3 and (b["refund_amount"] or 0) < b["final_price"]


# ---------------------------------------------------------------- non-functional
@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-67", "Two customers book the last room at the same moment", "Non-functional (Reliability - concurrency) + CheckDB",
        "Precondition: rooms_room.available_rooms = 1 for Phòng Tiêu chuẩn\n"
        "1. 'customer' and 'marketing' send the booking request at the same time (2 parallel requests)\n2. Count the bookings of the room",
        "available_rooms = 1; 2 simultaneous bookings of 1 room", "Exactly 1 booking accepted, the other refused (no overbooking)", 0),
])
def test_last_room_race(page, data, actual, dummy):
    import threading
    room = data["rooms"][0]
    before = db_query("SELECT COUNT(*) AS n FROM rooms_roombookingdetail WHERE room_id=?", (room["id"],))[0]["n"]
    db_execute("UPDATE rooms_room SET available_rooms=1 WHERE id=?", (room["id"],))
    tokens = [api_token("customer"), api_token("marketing")]
    gate, results = threading.Barrier(2), []

    def book(tok):
        gate.wait()
        try:
            api("POST", "/bookings/", {"service_type": 1, "room_details": {
                "room": room["id"], "check_in": "2026-12-10T00:00:00", "check_out": "2026-12-12T00:00:00",
                "num_guests": 2, "room_count": 1}}, tok)
            results.append("accepted")
        except Exception as exc:
            results.append(f"refused ({exc})")

    threads = [threading.Thread(target=book, args=(t,)) for t in tokens]
    [t.start() for t in threads]
    [t.join() for t in threads]
    created = db_query("SELECT COUNT(*) AS n FROM rooms_roombookingdetail WHERE room_id=?", (room["id"],))[0]["n"] - before
    page.goto(f"{data['hotel_url']}?{data['dates']}")
    actual["text"] = f"results {results}; new room booking details stored {created}"
    assert created == 1


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-68", "Booking page when the server cannot be reached", "Non-functional (Reliability - fault tolerance)",
        PRE + "1. Login\n2. Block every /api/ request (server down)\n3. Open /book",
        "all /api/ calls fail (network error)",
        "A clear error message (e.g. 'không thể kết nối, thử lại'); the page does not crash or show an empty form", 0),
])
def test_book_server_down(page, data, actual, dummy):
    bk = make_booking(data)
    login_fe(page)
    page.route("**/api/**", lambda route: route.abort())
    page.goto(bk["url"])
    page.wait_for_timeout(4000)
    body = page.inner_text("body")
    msgs = visible_errors(page) + page.dialogs + [w for w in ("lỗi", "thử lại", "kết nối") if w in body.lower()]
    actual["text"] = f"messages {msgs}; summary shown {'Tổng quý khách trả' in body}; body length {len(body)}"
    assert msgs


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-69", "Contact form fields have accessible labels", "Non-functional (Usability - accessibility, WCAG 1.3.1)",
        PRE + "1. Open /book\n2. Inspect the name, e-mail and phone inputs",
        "inputs: text, email, tel", "Every input is linked to its label (<label for>, aria-label or aria-labelledby)", 0),
])
def test_contact_labels(page, data, actual, dummy):
    open_book(page, make_booking(data))
    missing = page.evaluate(
        "() => [...document.querySelectorAll('input[type=text],input[type=email],input[type=tel]')]"
        ".filter(e => e.offsetParent && !(e.labels && e.labels.length) && !e.getAttribute('aria-label')"
        " && !e.getAttribute('aria-labelledby')).map(e => e.type + ':' + (e.placeholder || e.name || '?'))")
    actual["text"] = f"inputs without a label: {missing}"
    assert not missing


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-36", "Continue with only 'Họ' cleared", "EP (one mandatory field empty)",
        PRE + "1. Open /book\n2. Clear 'Họ (vd: Nguyễn) *' only (Tên kept)\n3. Enter phone 0901234567\n4. Click 'Tiếp tục đến thanh toán'",
        "Tên = Văn A; Họ = (empty); phone 0901234567", "Error for 'Họ'; stays on /book; no bookings_guestinfo row", 0),
])
def test_contact_last_name_required(page, data, actual, dummy):
    bk = make_booking(data)
    open_book(page, bk)
    page.locator("xpath=//*[normalize-space(text())='Họ (vd: Nguyễn) *']/following::input[1]").first.fill("")
    continue_to_payment(page)
    saved = db_query("SELECT full_name FROM bookings_guestinfo WHERE booking_id=?", (bk["id"],))
    actual["text"] = f"URL {page.url}; messages {visible_errors(page) + page.dialogs}; guest rows {saved}"
    assert "/book?" in page.url and not saved


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-37", "Continue with whitespace-only name and phone", "Appendix F - whitespace input",
        PRE + "1. Open /book\n2. Fill 'Tên *', 'Họ (vd: Nguyễn) *', phone with '   '\n3. Click 'Tiếp tục đến thanh toán'",
        "Tên = '   '; Họ = '   '; phone = '   '", "Validation error; stays on /book; no bookings_guestinfo row", 0),
])
def test_contact_whitespace_only(page, data, actual, dummy):
    bk = make_booking(data)
    open_book(page, bk)
    for label in ("Tên *", "Họ (vd: Nguyễn) *"):
        page.locator(f"xpath=//*[normalize-space(text())='{label}']/following::input[1]").first.fill("   ")
    continue_to_payment(page, "   ")
    saved = db_query("SELECT full_name, phone FROM bookings_guestinfo WHERE booking_id=?", (bk["id"],))
    actual["text"] = f"URL {page.url}; messages {visible_errors(page) + page.dialogs}; guest rows {saved}"
    assert "/book?" in page.url and not saved


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-61", "Rebooking decrements room stock and preserves promotion discount", "Use Case + CheckDB (stock & pricing)",
        "Precondition: paid booking (with 10% promotion) cancelled\n1. Open 'Chuyến đi' -> tab 'Đã hủy'\n2. Click 'Đặt lại'\n3. Check rooms_room.available_rooms and new booking final_price",
        "cancelled booking with final_price = 1.440.000", "available_rooms decreases by 1 and new booking keeps final_price = 1.440.000", 0),
])
def test_rebook_stock_and_discount(page, data, actual, dummy):
    room = data["rooms"][0]
    bk = cancelled_booking(data)
    old_final = final_of(bk)["final_price"]
    before_stock = db_query("SELECT available_rooms FROM rooms_room WHERE id=?", (room["id"],))[0]["available_rooms"]
    click_rebook(page)
    after_stock = db_query("SELECT available_rooms FROM rooms_room WHERE id=?", (room["id"],))[0]["available_rooms"]
    new = db_query("SELECT id, total_price, discount_amount, final_price FROM bookings_booking WHERE id>?", (bk["id"],))
    actual["text"] = f"stock {before_stock}->{after_stock}; old final_price {old_final}; new {new}"
    assert new and after_stock == before_stock - 1 and new[0]["final_price"] == old_final


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-62", "Search cancelled trips by booking code", "Use Case (search/filter)",
        "Precondition: paid booking cancelled (listed in tab 'Đã hủy')\n1. Open 'Chuyến đi' -> tab 'Đã hủy'\n2. Enter the booking code in 'Tìm kiếm theo mã đặt phòng'",
        "booking_code of the cancelled booking", "Only the matching cancelled booking is shown", 0),
])
def test_cancelled_search_by_code(page, data, actual, dummy):
    bk = cancelled_booking(data)
    login_fe(page)
    page.goto(f"{FE}/profile/hotel")
    page.click("div.ant-tabs-tab:has-text('Đã hủy')")
    page.wait_for_selector("input[placeholder='Tìm kiếm theo mã đặt phòng']", timeout=10000)
    page.fill("input[placeholder='Tìm kiếm theo mã đặt phòng']", bk["code"])
    page.wait_for_timeout(2000)
    cards = page.locator("div.ant-card").all_inner_texts()
    actual["text"] = f"code {bk['code']}; matching cards {len(cards)}"
    assert len(cards) == 1 and bk["code"] in cards[0]


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-63", "Back from payment and update contact details", "State (navigation + edit) + CheckDB",
        PRE + "1. Fill phone 0901234567 and continue to payment\n2. Press Back\n3. Change phone to 0912345678 and email to edited@test.vn, continue again",
        "phone 0912345678, email edited@test.vn", "Payment page opens; single bookings_guestinfo row updated with new phone and email", 0),
])
def test_back_and_update_contact(page, data, actual, dummy):
    bk = make_booking(data)
    open_book(page, bk)
    continue_to_payment(page, "0901234567")
    page.go_back()
    page.wait_for_selector("input[type=tel]", timeout=10000)
    page.fill("input[type=email]", "edited@test.vn")
    continue_to_payment(page, "0912345678")
    rows = db_query("SELECT email, phone FROM bookings_guestinfo WHERE booking_id=?", (bk["id"],))
    actual["text"] = f"URL {page.url}; guest rows {rows}"
    assert "/book/payment" in page.url and len(rows) == 1 and rows[0]["email"] == "edited@test.vn" and rows[0]["phone"] == "+84912345678"


@pytest.mark.parametrize("dummy", [
    row("SYS-BKG-38", "Same-day check-in (today) selected from hotel page", "BVA (check_in = today)",
        "1. Login as customer\n2. Open the hotel page with startDate = today, endDate = today + 2 (without adult/child to isolate from DEF-21)\n3. Click 'Đặt ngay' on the first available room",
        "startDate = today; endDate = today + 2; 1 room",
        "Booking succeeds and opens /book (today is selectable in the date picker)", 0),
])
def test_same_day_checkin(page, data, actual, dummy):
    import datetime as dt
    today = dt.date.today().isoformat()
    end = (dt.date.today() + dt.timedelta(days=2)).isoformat()
    login_fe(page)
    page.goto(f"{data['hotel_url']}?startDate={today}&endDate={end}&room=1&stay_type=overnight")
    page.wait_for_selector("button:has-text('Đặt ngay')")
    page.wait_for_timeout(1000)
    resp_info = {}
    with page.expect_response(lambda r: "/api/bookings/" in r.url and r.request.method == "POST", timeout=10000) as resp_box:
        page.click("button:has-text('Đặt ngay') >> nth=0")
    resp = resp_box.value
    resp_info["status"] = resp.status
    resp_info["body"] = resp.text()[:200]
    page.wait_for_timeout(1000)
    actual["text"] = f"startDate={today}; POST /api/bookings/ -> HTTP {resp_info['status']} {resp_info['body']}; dialogs {page.dialogs}"
    assert resp.status == 201
