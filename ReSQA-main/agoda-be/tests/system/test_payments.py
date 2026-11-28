"""System tests - Function 3: Payment (Stripe online / pay at hotel) and payment administration."""
import re

from .conftest import ADMIN, FE, api, case, db_query, login_admin, login_fe, visible_errors


def open_payment_page(page, booking):
    """Login, fill contact details on /book and continue to /book/payment."""
    login_fe(page)
    page.goto(booking["url"])
    page.wait_for_selector("text=Tiếp tục đến thanh toán")
    page.fill("input[type=tel]", "0901234567")
    page.click("button:has-text('Tiếp tục đến thanh toán')")
    page.wait_for_url("**/book/payment**", timeout=10000)
    page.wait_for_selector("input[type=radio]")
    page.wait_for_timeout(1000)


def pay_at_hotel(page):
    page.locator("input[type=radio]").nth(1).check()
    page.click("button:has-text('XÁC NHẬN ĐẶT PHÒNG')")
    page.wait_for_timeout(3500)


@case("SYS-PAY-01", "Payment methods offered and default selection", "Appendix D - GUI (default values)",
      "Precondition: PENDING booking with contact details\n1. Open /book/payment\n2. Inspect the payment options and the main button",
      "Booking 1.440.000 ₫",
      "Two options (online Stripe, pay at hotel); online selected by default; button 'THANH TOÁN NGAY'")
def test_payment_options(page, booking, actual):
    open_payment_page(page, booking)
    radios = page.locator("input[type=radio]")
    states = [radios.nth(i).is_checked() for i in range(radios.count())]
    button = page.locator("button:has-text('THANH TOÁN NGAY')").count()
    actual["text"] = f"Radio states {states}; 'THANH TOÁN NGAY' buttons {button}"
    assert states == [True, False] and button == 1


@case("SYS-PAY-02", "Language consistency of the payment page", "Appendix D - GUI (Table D.2 text)",
      "Precondition: PENDING booking\n1. Open /book/payment\n2. Read every label of the payment options",
      "Screen /book/payment",
      "All labels are Vietnamese (no 'Online Payment', 'Pay directly at the service provider')")
def test_payment_language(page, booking, actual):
    open_payment_page(page, booking)
    body = page.inner_text("body")
    english = [t for t in ("Online Payment", "Pay directly at the service provider", "Pay at Hotel") if t in body]
    actual["text"] = f"English texts found: {english}"
    assert not english


@case("SYS-PAY-28", "Main button label follows the selected payment method", "State Transition (method switch)",
      "Precondition: PENDING booking\n1. Open /book/payment\n2. Select 'pay at the service provider'\n3. Select online again",
      "Method: online -> cash -> online",
      "Label: 'THANH TOÁN NGAY' -> 'XÁC NHẬN ĐẶT PHÒNG' -> 'THANH TOÁN NGAY'")
def test_payment_button_label(page, booking, actual):
    open_payment_page(page, booking)
    radios = page.locator("input[type=radio]")
    labels = []
    for idx in (1, 0):
        radios.nth(idx).check()
        page.wait_for_timeout(400)
        labels.append([b for b in ("THANH TOÁN NGAY", "XÁC NHẬN ĐẶT PHÒNG")
                       if page.locator(f"button:has-text('{b}')").count()])
    actual["text"] = f"Labels after cash / online: {labels}"
    assert labels == [["XÁC NHẬN ĐẶT PHÒNG"], ["THANH TOÁN NGAY"]]


@case("SYS-PAY-29", "Pay at hotel confirms the booking", "Use Case (main flow) + CheckDB",
      "Precondition: PENDING booking\n1. Open /book/payment\n2. Select 'pay at the service provider'\n3. Click 'XÁC NHẬN ĐẶT PHÒNG'",
      "Method = cash",
      "bookings_booking: status CONFIRMED (2), payment_status UNPAID (5); payments_payment: 1 CASH row, amount 1.440.000")
def test_pay_at_hotel_confirms(page, booking, actual):
    open_payment_page(page, booking)
    pay_at_hotel(page)
    b = db_query("SELECT status, payment_status FROM bookings_booking WHERE id=?", (booking["id"],))[0]
    p = db_query("SELECT method, amount, status FROM payments_payment WHERE booking_id=?", (booking["id"],))
    actual["text"] = f"URL {page.url}; booking {b}; payments {p}; dialogs {page.dialogs}"
    assert b == {"status": 2, "payment_status": 5} and len(p) == 1 and p[0]["method"] == 2 and p[0]["amount"] == 1_440_000


@case("SYS-PAY-30", "Confirmation page after paying at hotel", "Use Case (main flow)",
      "Precondition: PENDING booking\n1. Pay at hotel as in SYS-PAY-29\n2. Read the confirmation page",
      "Method = cash",
      "Step 3 'Đã xác nhận đặt chỗ' page shows the booking code")
def test_confirmation_page(page, booking, actual):
    open_payment_page(page, booking)
    pay_at_hotel(page)
    body = page.inner_text("body")
    actual["text"] = f"URL {page.url}; booking code shown: {booking['code'] in body}"
    assert "confirmation" in page.url and booking["code"] in body


@case("SYS-PAY-13", "Online payment when the payment gateway is unavailable", "Appendix F - error handling",
      "Precondition: PENDING booking; Stripe key not configured (gateway unavailable)\n1. Open /book/payment\n2. Keep 'Online Payment'\n3. Click 'THANH TOÁN NGAY'",
      "Method = online; Stripe unavailable",
      "A Vietnamese error message; user stays on the payment page; booking stays PENDING")
def test_online_payment_gateway_down(page, booking, actual):
    open_payment_page(page, booking)
    page.click("button:has-text('THANH TOÁN NGAY')")
    page.wait_for_timeout(3500)
    status = db_query("SELECT status FROM bookings_booking WHERE id=?", (booking["id"],))[0]["status"]
    messages = page.dialogs + visible_errors(page)
    actual["text"] = f"URL {page.url}; messages {messages}; booking status {status}"
    assert "/book/payment" in page.url and messages and status == 1


@case("SYS-PAY-31", "Amount on the payment page equals the stored final price", "Use Case + CheckDB",
      "Precondition: PENDING booking\n1. Open /book/payment\n2. Read 'Tổng quý khách trả'",
      "Booking final_price in DB",
      "Displayed total = bookings_booking.final_price (1.440.000 ₫)")
def test_payment_total_matches_db(page, booking, actual):
    open_payment_page(page, booking)
    text = page.locator("text=/₫$/").last.inner_text()
    shown = int(re.sub(r"\D", "", text))
    final = db_query("SELECT final_price FROM bookings_booking WHERE id=?", (booking["id"],))[0]["final_price"]
    actual["text"] = f"Shown {text!r}; DB {final:,.0f}"
    assert shown == final


@case("SYS-PAY-32", "Refund information matches the cancellation rule", "Use Case + cross-check with API",
      "Precondition: PENDING booking\n1. Open /book/payment and read the refund note\n2. Cancel the booking via the API\n3. Compare refund_amount",
      "Refund note on screen; POST /api/bookings/<id>/cancel/",
      "The note and the real cancellation outcome agree (if 'không được hoàn tiền', refund_amount must be 0)")
def test_refund_note_consistent(page, booking, actual):
    open_payment_page(page, booking)
    body = page.inner_text("body")
    says_no_refund = "không được hoàn tiền" in body
    result = api("POST", f"/bookings/{booking['id']}/cancel/")
    actual["text"] = f"Screen says no refund: {says_no_refund}; cancel refund_amount = {result.get('refund_amount')}"
    assert not (says_no_refund and result.get("refund_amount", 0) > 0)


@case("SYS-PAY-41", "Admin sees the new pay-at-hotel order", "Use Case (admin) + CheckDB",
      "Precondition: booking paid at hotel by the customer\n1. Login to agoda-admin as admin\n2. Open 'Đơn thanh toán đặt phòng'",
      "Paid booking code",
      "The order with the booking code is listed")
def test_admin_room_payment_list(page, booking, actual):
    open_payment_page(page, booking)
    pay_at_hotel(page)
    login_admin(page)
    page.goto(f"{ADMIN}/room-payment")
    page.wait_for_timeout(3500)
    body = page.inner_text("body")
    actual["text"] = f"Code {booking['code']} listed: {booking['code'] in body}"
    assert booking["code"] in body


@case("SYS-PAY-14", "Open the payment page of a booking that does not exist", "Appendix F - invalid navigation",
      "1. Login as customer\n2. Open /book/payment?booking_id=999999&type=1&ref=999999\n3. Click the main button",
      "booking_id = 999999",
      "An error message ('không tìm thấy đơn đặt'); no payment row is created")
def test_payment_unknown_booking(page, actual):
    login_fe(page)
    page.goto(f"{FE}/book/payment?booking_id=999999&type=1&ref=999999")
    page.wait_for_timeout(3000)
    body = page.inner_text("body")
    payments = db_query("SELECT COUNT(*) AS n FROM payments_payment")[0]["n"]
    actual["text"] = f"Page excerpt {body[200:400]!r}; payments rows {payments}"
    assert "Không tìm thấy" in body and payments == 0
