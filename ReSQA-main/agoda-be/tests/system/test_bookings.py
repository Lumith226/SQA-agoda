"""System tests - Function 2: Hotel booking (room selection, contact details, booking summary)."""
from .conftest import FE, api, api_token, case, db_query, login_fe, visible_errors


def click_book_now(page, data):
    """Open the hotel page for 10/12 -> 12/12/2026, 2 adults, and click the first 'Đặt ngay'."""
    page.goto(f"{data['hotel_url']}?{data['dates']}")
    page.wait_for_selector("button:has-text('Đặt ngay')")
    page.wait_for_timeout(1000)
    with page.context.expect_page(timeout=8000) as new_tab:
        page.click("button:has-text('Đặt ngay') >> nth=0")
    return new_tab.value


@case("SYS-BKG-39", "Book the cheapest room from the hotel page (2 adults)", "Use Case (main flow)",
      "1. Login as customer\n2. Open the hotel page for 10/12 -> 12/12/2026, 2 adults, 1 room\n3. Click 'Đặt ngay' on 'Phòng Tiêu chuẩn' (capacity 2)",
      "2 adults, 0 children, 1 room; room capacity 2",
      "The booking page /book opens in a new tab with the booking summary")
def test_book_now_opens_booking_page(page, data, actual):
    login_fe(page)
    try:
        tab = click_book_now(page, data)
        tab.wait_for_load_state()
        actual["text"] = f"New tab opened: {tab.url}"
        assert "/book?" in tab.url
    except Exception:
        page.wait_for_timeout(1500)
        actual["text"] = f"No booking page opened; dialogs: {page.dialogs}"
        raise AssertionError(f"Booking page not opened, dialogs: {page.dialogs}")


@case("SYS-BKG-08", "A failed 'Đặt ngay' leaves no booking behind", "Appendix F - error handling + CheckDB",
      "1. Login as customer\n2. Click 'Đặt ngay' as in SYS-BKG-39\n3. Count bookings_booking rows of the customer",
      "Same input as SYS-BKG-39",
      "If the booking cannot be created, no bookings_booking row without room detail (price 0) is left in the DB")
def test_failed_book_now_leaves_no_orphan(page, data, actual):
    before_id = db_query("SELECT COALESCE(MAX(id), 0) AS m FROM bookings_booking")[0]["m"]
    login_fe(page)
    try:
        click_book_now(page, data)
    except Exception:
        page.wait_for_timeout(1500)
    rows = db_query("SELECT b.id, b.final_price, d.id AS detail FROM bookings_booking b "
                    "LEFT JOIN rooms_roombookingdetail d ON d.booking_id=b.id WHERE b.id>?", (before_id,))
    orphans = [r for r in rows if r["detail"] is None]
    actual["text"] = f"Dialogs {page.dialogs}; booking rows {rows}; rows without room detail: {len(orphans)}"
    assert not orphans


@case("SYS-BKG-40", "Room list shows only rooms that fit 4 adults", "Decision Table (guests x capacity)",
      "1. Open the hotel page with adult=4\n2. Count the rooms offered with 'Đặt ngay'",
      "4 adults, 1 room; rooms: Tiêu chuẩn (2), Deluxe (2+1), Gia đình (4+2)",
      "Only 'Phòng Gia đình' is offered")
def test_room_list_respects_guests(page, data, actual):
    page.goto(f"{data['hotel_url']}?{data['dates'].replace('adult=2', 'adult=4')}")
    page.wait_for_selector("button:has-text('Đặt ngay')")
    page.wait_for_timeout(1500)
    shown = [t.replace("Loại phòng: ", "") for t in page.locator("text=/^Loại phòng:/").all_inner_texts()]
    actual["text"] = f"Rooms offered: {shown}"
    assert shown == ["Phòng Gia đình"]


@case("SYS-BKG-41", "Booking summary shows correct room, guests and prices", "Use Case + CheckDB",
      "Precondition: PENDING booking (Phòng Tiêu chuẩn, 2 nights, 10 % promotion) created for the customer\n"
      "1. Login as customer\n2. Open /book?booking_id=..\n3. Read 'Tóm tắt đơn đặt' and 'Chi Tiết Giá'",
      "Room 800.000/night x 2 nights; promotion 10 %",
      "Phòng Tiêu chuẩn; 2 khách; Phòng 1.600.000 ₫; Giảm giá 160.000 ₫; Tổng 1.440.000 ₫ (= DB final_price)")
def test_booking_summary(page, booking, actual):
    login_fe(page)
    page.goto(booking["url"])
    page.wait_for_selector("text=Tổng quý khách trả")
    body = page.inner_text("body")
    final = db_query("SELECT final_price FROM bookings_booking WHERE id=?", (booking["id"],))[0]["final_price"]
    checks = {k: k in body for k in ("Phòng Tiêu chuẩn", "2 khách", "1.600.000 ₫", "160.000 ₫", "1.440.000 ₫")}
    actual["text"] = f"Found: {checks}; DB final_price {final:,.0f}"
    assert all(checks.values()) and final == 1_440_000


@case("SYS-BKG-01", "Check-in / check-out shown with the booked dates only", "Appendix D - GUI (date format)",
      "Precondition: booking 10/12 -> 12/12/2026\n1. Open /book?booking_id=..\n2. Read the stay line in the summary",
      "check_in 2026-12-10, check_out 2026-12-12",
      "Dates shown as 10/12/2026 -> 12/12/2026 (no shifted time such as '07:00:00')")
def test_booking_dates_display(page, booking, actual):
    login_fe(page)
    page.goto(booking["url"])
    page.wait_for_selector("text=Tổng quý khách trả")
    line = page.locator("text=/→/").first.inner_text()
    actual["text"] = f"Stay line: '{line}'"
    assert "07:00" not in line and "00:00:00" not in line


@case("SYS-BKG-09", "Continue without a phone number", "Appendix F - mandatory field",
      "Precondition: PENDING booking\n1. Open /book\n2. Leave 'Số điện thoại' empty\n3. Click 'Tiếp tục đến thanh toán'",
      "Phone = (empty)",
      "A message asks for the phone number; user stays on /book; guest info not saved")
def test_contact_phone_required(page, booking, actual):
    login_fe(page)
    page.goto(booking["url"])
    page.wait_for_selector("text=Tiếp tục đến thanh toán")
    page.click("button:has-text('Tiếp tục đến thanh toán')")
    page.wait_for_timeout(1500)
    saved = db_query("SELECT COUNT(*) AS n FROM bookings_guestinfo WHERE booking_id=?", (booking["id"],))[0]["n"]
    actual["text"] = f"URL {page.url}; messages {visible_errors(page) + page.dialogs}; guest rows {saved}"
    assert "/book?" in page.url and saved == 0 and (visible_errors(page) or page.dialogs)


@case("SYS-BKG-10", "Continue with an invalid e-mail", "Equivalence Partitioning (invalid class)",
      "Precondition: PENDING booking\n1. Open /book\n2. Replace the e-mail with 'abc', fill the phone\n3. Click 'Tiếp tục đến thanh toán'",
      "Email = abc; phone = 0901234567",
      "E-mail format error; user stays on /book; guest info not saved")
def test_contact_invalid_email(page, booking, actual):
    login_fe(page)
    page.goto(booking["url"])
    page.wait_for_selector("text=Tiếp tục đến thanh toán")
    page.fill("input[type=email]", "abc")
    page.fill("input[type=tel]", "0901234567")
    page.click("button:has-text('Tiếp tục đến thanh toán')")
    page.wait_for_timeout(1500)
    saved = db_query("SELECT COUNT(*) AS n FROM bookings_guestinfo WHERE booking_id=?", (booking["id"],))[0]["n"]
    actual["text"] = f"URL {page.url}; messages {visible_errors(page) + page.dialogs}; guest rows {saved}"
    assert "/book?" in page.url and saved == 0


def submit_contact(page, booking):
    page.goto(booking["url"])
    page.wait_for_selector("text=Tiếp tục đến thanh toán")
    page.fill("input[type=tel]", "0901234567")
    page.click("button:has-text('Tiếp tục đến thanh toán')")
    page.wait_for_url("**/book/payment**", timeout=10000)


@case("SYS-BKG-42", "Valid contact details are saved with the correct name order", "Use Case + CheckDB",
      "Precondition: PENDING booking\n1. Open /book (name pre-filled from the profile Nguyễn / Văn A)\n2. Enter phone 0901234567\n3. Click 'Tiếp tục đến thanh toán'",
      "Họ = Nguyễn; Tên = Văn A; phone 0901234567",
      "Payment page opens; bookings_guestinfo.full_name = 'Nguyễn Văn A'")
def test_contact_saved_name_order(page, booking, actual):
    login_fe(page)
    submit_contact(page, booking)
    row = db_query("SELECT full_name, phone FROM bookings_guestinfo WHERE booking_id=?", (booking["id"],))
    actual["text"] = f"URL {page.url}; guest row {row}"
    assert row and row[0]["full_name"] == "Nguyễn Văn A"


@case("SYS-BKG-43", "Phone number is stored with the selected country code", "Use Case + CheckDB",
      "Precondition: PENDING booking\n1. Open /book, keep 'Việt Nam (+84)'\n2. Enter phone 0901234567\n3. Continue",
      "Country code +84; phone 0901234567",
      "bookings_guestinfo.phone = '+84901234567' and country = 'Việt Nam'")
def test_contact_phone_country_code(page, booking, actual):
    login_fe(page)
    submit_contact(page, booking)
    row = db_query("SELECT phone, country FROM bookings_guestinfo WHERE booking_id=?", (booking["id"],))
    actual["text"] = f"guest row {row}"
    assert row and row[0]["phone"] == "+84901234567" and row[0]["country"] == "Việt Nam"


@case("SYS-BKG-44", "Trip history shows the customer's confirmed booking", "Use Case (alternative flow)",
      "Precondition: booking confirmed with 'pay at hotel'\n1. Login as customer\n2. Hover the user name -> 'Chuyến đi' (/profile/hotel)",
      "Confirmed booking of the customer",
      "The booking code is listed in the trip history")
def test_trip_history(page, booking, actual):
    api("PATCH", f"/bookings/{booking['id']}/", {"guest_info": {
        "full_name": "Nguyễn Văn A", "email": "customer@agoda.local", "phone": "+84901234567"}})
    payment = api("POST", "/payments/", {"booking_id": booking["id"], "method": 2})
    api("POST", f"/payments/{payment['id']}/confirm_cash/")
    login_fe(page)
    page.goto(f"{FE}/profile/hotel")
    page.wait_for_timeout(3500)
    body = page.inner_text("body")
    actual["text"] = f"Code {booking['code']} listed: {booking['code'] in body}; page excerpt {body[300:450]!r}"
    assert booking["code"] in body
