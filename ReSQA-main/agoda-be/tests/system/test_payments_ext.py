"""System tests - Payment, data-driven part (SYS-PAY-15 .. SYS-PAY-10)."""
import time

import pytest

from .conftest import ADMIN, FE, api, db_query, login_admin, login_fe, row, visible_errors
from .test_bookings_ext import make_booking, money

PRE = "Precondition: PENDING booking of 'customer' (API), contact details entered on /book\n"


def to_payment(page, bk, user="customer", login=True):
    if login:
        login_fe(page, user)
    page.goto(bk["url"])
    page.wait_for_selector("text=Tiếp tục đến thanh toán")
    page.fill("input[type=tel]", "0901234567")
    page.click("button:has-text('Tiếp tục đến thanh toán')")
    page.wait_for_url("**/book/payment**", timeout=10000)
    page.wait_for_selector("input[type=radio]")
    page.wait_for_timeout(800)
    return page.inner_text("body")


def pay_cash(page):
    page.locator("input[type=radio]").nth(1).check()
    page.click("button:has-text('XÁC NHẬN ĐẶT PHÒNG')")
    page.wait_for_timeout(3500)


def booking_row(bk):
    return db_query("SELECT status, payment_status, final_price FROM bookings_booking WHERE id=?", (bk["id"],))[0]


def payments_of(bk):
    return db_query("SELECT method, amount, status FROM payments_payment WHERE booking_id=?", (bk["id"],))


@pytest.mark.parametrize("room_idx", [
    row(f"SYS-PAY-{15 + i:02d}", f"Pay at hotel for room #{i + 1}", "EP (room class) + CheckDB", PRE + "1. Select 'pay at the service provider'\n2. Click 'XÁC NHẬN ĐẶT PHÒNG'",
        f"room #{i + 1}, 2 nights", "Booking CONFIRMED + UNPAID; 1 CASH payment whose amount = final_price", i) for i in range(3)])
def test_cash_per_room(page, data, actual, room_idx):
    bk = make_booking(data, room_idx)
    to_payment(page, bk)
    pay_cash(page)
    b, p = booking_row(bk), payments_of(bk)
    actual["text"] = f"booking {b}; payments {p}"
    assert (b["status"], b["payment_status"]) == (2, 5) and len(p) == 1 and p[0]["amount"] == b["final_price"]


@pytest.mark.parametrize("room_idx", [
    row(f"SYS-PAY-{18 + i:02d}", f"Confirmation page total for room #{i + 1}", "EP (room class)", PRE + "1. Pay at hotel\n2. Read the confirmation page",
        f"room #{i + 1}", "Confirmation shows the booking code and the total = final_price", i) for i in range(3)])
def test_confirmation_total(page, data, actual, room_idx):
    bk = make_booking(data, room_idx)
    to_payment(page, bk)
    pay_cash(page)
    body = page.inner_text("body")
    total = money(booking_row(bk)["final_price"])
    actual["text"] = f"code shown {bk['code'] in body}; total {total} shown {total in body}"
    assert bk["code"] in body and total in body


@pytest.mark.parametrize("nights,count", [
    row("SYS-PAY-21", "Pay at hotel for a 1-night stay", "BVA (min nights)", PRE + "1. Pay at hotel", "1 night", "Payment amount = 1 night price", 1, 1),
    row("SYS-PAY-22", "Pay at hotel for 2 rooms", "EP (multi-room)", PRE + "1. Pay at hotel", "2 rooms x 2 nights", "Payment amount = final_price", 2, 2),
])
def test_cash_amounts(page, data, actual, nights, count):
    bk = make_booking(data, 1, nights=nights, count=count)
    to_payment(page, bk)
    pay_cash(page)
    p, b = payments_of(bk), booking_row(bk)
    actual["text"] = f"payments {p}; final {b['final_price']}"
    assert len(p) == 1 and p[0]["amount"] == b["final_price"]


@pytest.mark.parametrize("dummy", [
    row("SYS-PAY-23", "Double click on 'XÁC NHẬN ĐẶT PHÒNG'", "Appendix F - double submit", PRE + "1. Select pay at hotel\n2. Double-click the button", "dblclick",
        "Exactly 1 payment row; 1 customer notification", 0),
])
def test_cash_double_click(page, data, actual, dummy):
    bk = make_booking(data)
    to_payment(page, bk)
    page.locator("input[type=radio]").nth(1).check()
    page.dblclick("button:has-text('XÁC NHẬN ĐẶT PHÒNG')")
    page.wait_for_timeout(4000)
    n = len(payments_of(bk))
    notes = db_query("SELECT COUNT(*) AS n FROM notifications_notification WHERE email='customer@agoda.local'")[0]["n"]
    actual["text"] = f"payments {n}; customer notifications {notes}"
    assert n == 1 and notes == 1


@pytest.mark.parametrize("dummy", [
    row("SYS-PAY-33", "Customer is notified after paying at hotel", "Use Case + CheckDB", PRE + "1. Pay at hotel\n2. Check notifications_notification", "customer@agoda.local",
        "1 notification 'Thanh toán thành công' for the customer", 0),
])
def test_cash_notification(page, data, actual, dummy):
    bk = make_booking(data)
    to_payment(page, bk)
    pay_cash(page)
    rows = db_query("SELECT title FROM notifications_notification WHERE email='customer@agoda.local'")
    actual["text"] = f"notifications {rows}"
    assert len(rows) == 1


@pytest.mark.parametrize("dummy", [
    row("SYS-PAY-34", "Paying again after the booking is confirmed", "State transition (invalid)", PRE + "1. Pay at hotel\n2. Open /book/payment of the same booking again\n3. Click 'XÁC NHẬN ĐẶT PHÒNG'",
        "same booking twice", "Second attempt refused; still 1 payment row", 0),
])
def test_pay_twice(page, data, actual, dummy):
    bk = make_booking(data)
    to_payment(page, bk)
    pay_cash(page)
    page.goto(bk["url"].replace("/book?", "/book/payment?"))
    page.wait_for_timeout(2500)
    if page.locator("input[type=radio]").count():
        pay_cash(page)
    n = len(payments_of(bk))
    actual["text"] = f"payment rows {n}"
    assert n == 1


@pytest.mark.parametrize("dummy", [
    row("SYS-PAY-35", "Paying for a booking cancelled in another tab", "State transition (invalid)", PRE + "1. Open /book/payment\n2. Cancel the booking via the API\n3. Click 'XÁC NHẬN ĐẶT PHÒNG'",
        "booking CANCELLED meanwhile", "Payment refused with a message; booking stays CANCELLED", 0),
])
def test_pay_cancelled(page, data, actual, dummy):
    bk = make_booking(data)
    to_payment(page, bk)
    api("POST", f"/bookings/{bk['id']}/cancel/")
    pay_cash(page)
    b = booking_row(bk)
    actual["text"] = f"booking {b}; payments {payments_of(bk)}"
    assert b["status"] == 3 and not payments_of(bk)


@pytest.mark.parametrize("check", [
    row("SYS-PAY-03", "Online option shows the Stripe explanation", "Appendix D - content", PRE + "1. Open /book/payment (online selected)", "online", "Text about paying securely with Stripe is shown", "stripe"),
    row("SYS-PAY-04", "Cash option shows where the confirmation is sent", "Appendix D - content", PRE + "1. Select pay at hotel", "cash", "Text with the customer's e-mail is shown", "cash_email"),
    row("SYS-PAY-36", "Payment page shows the same total as the booking page", "Use Case + CheckDB", PRE + "1. Open /book/payment", "final_price", "'Tổng quý khách trả' = final_price", "total"),
    row("SYS-PAY-05", "Clicking the option label selects it", "Appendix D - controls", PRE + "1. Click the text of the second option", "label click", "Second radio becomes selected", "label"),
    row("SYS-PAY-06", "Payment page language", "Appendix D - GUI (text)", PRE + "1. Read the whole payment page", "/book/payment", "No English text", "language"),
    row("SYS-PAY-07", "Payment page currency format", "Appendix D - GUI (formats)", PRE + "1. Read every amount", "/book/payment", "All amounts in 'x.xxx.xxx ₫' format", "currency"),
])
def test_payment_page_checks(page, data, actual, check):
    bk = make_booking(data)
    body = to_payment(page, bk)
    if check == "stripe":
        ok, info = "Stripe" in body, "Stripe text"
    elif check == "cash_email":
        page.locator("input[type=radio]").nth(1).check()
        page.wait_for_timeout(500)
        ok, info = "customer@agoda.local" in page.inner_text("body"), "e-mail text"
    elif check == "total":
        ok, info = money(booking_row(bk)["final_price"]) in body, money(booking_row(bk)["final_price"])
    elif check == "label":
        page.get_by_text("Pay directly at the service provider").first.click()
        page.wait_for_timeout(400)
        ok, info = page.locator("input[type=radio]").nth(1).is_checked(), "second radio"
    elif check == "language":
        bad = [t for t in ("Online Payment", "Pay directly", "Stripe Checkout") if t in body]
        ok, info = not bad, bad
    else:
        import re
        amounts = re.findall(r"[\d.,]+\s?₫", body)
        ok, info = all(re.fullmatch(r"\d{1,3}(\.\d{3})*\s?₫", a) for a in amounts), amounts
    actual["text"] = f"{check}: {info} -> {ok}"
    assert ok


@pytest.mark.parametrize("dummy", [
    row("SYS-PAY-24", "Online payment with the gateway down stores nothing", "Appendix F - error handling + CheckDB", PRE + "1. Keep online\n2. Click 'THANH TOÁN NGAY' (no Stripe key)",
        "gateway unavailable", "No payment has a transaction id; booking PENDING", 0),
])
def test_online_down_db(page, data, actual, dummy):
    bk = make_booking(data)
    to_payment(page, bk)
    page.click("button:has-text('THANH TOÁN NGAY')")
    page.wait_for_timeout(3500)
    tx = db_query("SELECT COUNT(*) AS n FROM payments_payment WHERE booking_id=? AND transaction_id IS NOT NULL", (bk["id"],))[0]["n"]
    actual["text"] = f"payments with transaction id {tx}; booking {booking_row(bk)}"
    assert tx == 0 and booking_row(bk)["status"] == 1


@pytest.mark.parametrize("dummy", [
    row("SYS-PAY-25", "Online payment failure leaves no stray payment", "Appendix F - error handling + CheckDB", PRE + "1. Click 'THANH TOÁN NGAY' (gateway down)", "gateway unavailable",
        "No PENDING payment row is left behind (or exactly one reusable row)", 0),
])
def test_online_down_rows(page, data, actual, dummy):
    bk = make_booking(data)
    to_payment(page, bk)
    page.click("button:has-text('THANH TOÁN NGAY')")
    page.wait_for_timeout(3000)
    page.click("button:has-text('THANH TOÁN NGAY')")
    page.wait_for_timeout(3000)
    n = len(payments_of(bk))
    actual["text"] = f"payment rows after 2 failed attempts: {n}"
    assert n <= 1


@pytest.mark.parametrize("dummy", [
    row("SYS-PAY-45", "Payment page without logging in", "Security (protected page)", PRE + "1. Do not log in\n2. Open /book/payment of the booking", "anonymous",
        "Redirect to login; payment form not usable", 0),
])
def test_payment_without_login(page, data, actual, dummy):
    bk = make_booking(data)
    page.goto(bk["url"].replace("/book?", "/book/payment?"))
    page.wait_for_timeout(3000)
    usable = page.locator("input[type=radio]").count() > 0
    actual["text"] = f"URL {page.url}; payment form usable: {usable}"
    assert not usable


@pytest.mark.parametrize("url", [
    row("SYS-PAY-26", "Confirmation page reporting a failure", "EP (failure path)", "1. Open /book/confirmation?isSuccess=false&booking_id=<id>", "isSuccess=false",
        "A failure message ('thanh toán thất bại'), not a success page", "isSuccess=false"),
    row("SYS-PAY-27", "Confirmation page without parameters", "Appendix F - invalid navigation", "1. Open /book/confirmation", "no parameters",
        "Friendly message; no fake success", ""),
])
def test_confirmation_variants(page, data, actual, url):
    bk = make_booking(data)
    login_fe(page)
    page.goto(f"{FE}/book/confirmation?{url}&booking_id={bk['id']}&type=1" if url else f"{FE}/book/confirmation")
    page.wait_for_timeout(3000)
    body = page.inner_text("body").lower()
    actual["text"] = f"excerpt {body[300:500]!r}"
    assert "thành công" not in body or "thất bại" in body


@pytest.mark.parametrize("dummy", [
    row("SYS-PAY-08", "Payment page on a phone screen", "Appendix D - GUI (resize)", PRE + "1. Open /book/payment at 390 px", "390 x 844", "No horizontal scrolling", 0),
])
def test_payment_mobile(page, data, actual, dummy):
    bk = make_booking(data)
    page.set_viewport_size({"width": 390, "height": 844})
    to_payment(page, bk)
    w = page.evaluate("document.documentElement.scrollWidth")
    actual["text"] = f"scrollWidth {w}"
    assert w <= 391


@pytest.mark.parametrize("dummy", [
    row("SYS-PAY-46", "Payment page load time", "Non-functional (Efficiency)", PRE + "1. Measure from 'Tiếp tục' click to payment options", "/book/payment", "< 5000 ms", 0),
])
def test_payment_load_time(page, data, actual, dummy):
    bk = make_booking(data)
    login_fe(page)
    page.goto(bk["url"])
    page.wait_for_selector("text=Tiếp tục đến thanh toán")
    page.fill("input[type=tel]", "0901234567")
    start = time.time()
    page.click("button:has-text('Tiếp tục đến thanh toán')")
    page.wait_for_selector("input[type=radio]")
    ms = int((time.time() - start) * 1000)
    actual["text"] = f"{ms} ms"
    assert ms < 5000


def admin_room_payments(page):
    login_admin(page)
    page.goto(f"{ADMIN}/room-payment")
    page.wait_for_timeout(3500)
    return page.inner_text("body")


@pytest.mark.parametrize("check", [
    row("SYS-PAY-42", "Admin list shows the amount of the new order", "Use Case (admin) + CheckDB", PRE + "1. Pay at hotel\n2. Admin opens 'Đơn thanh toán đặt phòng'", "paid booking",
        "Row with the booking code and amount = final_price", "amount"),
    row("SYS-PAY-43", "Admin list shows the guest name", "Use Case (admin)", PRE + "1. Pay at hotel\n2. Admin opens the list", "paid booking", "Guest 'Nguyễn Văn A' visible", "guest"),
    row("SYS-PAY-12", "Admin list language", "Appendix D - GUI (text)", "1. Admin opens 'Đơn thanh toán đặt phòng'", "admin page", "No English column titles or buttons", "language"),
    row("SYS-PAY-44", "Admin search by booking code", "Use Case (admin search)", PRE + "1. Pay at hotel\n2. Admin types the code in the search box\n3. Click 'Tìm kiếm'", "booking code",
        "Only that order is listed", "search"),
])
def test_admin_payment_checks(page, data, actual, check):
    bk = make_booking(data)
    to_payment(page, bk)
    pay_cash(page)
    body = admin_room_payments(page)
    if check == "amount":
        amount = f"{int(booking_row(bk)['final_price']):,}"
        ok = bk["code"] in body and (amount in body or amount.replace(",", ".") in body)
        info = amount
    elif check == "guest":
        ok, info = "Nguyễn Văn A" in body or "Văn A Nguyễn" in body, "guest"
    elif check == "language":
        bad = [t for t in ("Search", "Reset", "Create", "Actions", "Charts") if t in body]
        ok, info = not bad, bad
    else:
        box = page.locator("input").first
        box.fill(bk["code"])
        page.click("button:has-text('Tìm kiếm')")
        page.wait_for_timeout(2500)
        ok, info = bk["code"] in page.inner_text("body"), bk["code"]
    actual["text"] = f"{check}: {info} -> {ok}"
    assert ok


@pytest.mark.parametrize("user,should_see", [
    row("SYS-PAY-37", "Hotel owner sees orders of his hotels", "Use Case (role)", PRE + "1. Pay at hotel\n2. Login to admin as 'owner'\n3. Open 'Đơn thanh toán đặt phòng'",
        "owner / 123456", "The order of his hotel is listed", "owner", True),
])
def test_owner_sees_orders(page, data, actual, user, should_see):
    bk = make_booking(data)
    to_payment(page, bk)
    pay_cash(page)
    page.goto(f"{ADMIN}/login")
    page.fill("input[placeholder='Nhập tài khoản']", user)
    page.fill("input[placeholder='Nhập mật khẩu']", "123456")
    page.click("form button[type=submit], button:has-text('Sign in')")
    page.wait_for_timeout(2500)
    page.goto(f"{ADMIN}/room-payment")
    page.wait_for_timeout(3500)
    seen = bk["code"] in page.inner_text("body")
    actual["text"] = f"order visible to {user}: {seen}"
    assert seen is should_see


@pytest.mark.parametrize("path", [
    row(f"SYS-PAY-{47 + i:02d}", f"Admin page '{name}' opens", "Smoke (admin navigation)", f"1. Login to admin\n2. Open {path}", path,
        "Page loads with its title and no error message", path)
    for i, (name, path) in enumerate([("Tổng quan", "/"), ("Đơn thanh toán hoạt động", "/activity-payment"),
                                       ("Đơn thanh toán taxi", "/car-payment"), ("Đơn thanh toán chuyến bay", "/flight-payment"),
                                       ("Thời khóa biểu khách sạn", "/room-timetable")])])
def test_admin_pages_open(page, actual, path):
    login_admin(page)
    page.goto(ADMIN + path)
    page.wait_for_timeout(3500)
    body = page.inner_text("body")
    errors = [t for t in ("Something went wrong", "Error", "404") if t in body]
    actual["text"] = f"errors {errors}; length {len(body)}"
    assert not errors and len(body) > 200


@pytest.mark.parametrize("dummy", [
    row("SYS-PAY-38", "Customer trip history after paying at hotel", "Use Case (alternative flow)", PRE + "1. Pay at hotel\n2. Open 'Chuyến đi' (/profile/hotel)", "confirmed booking",
        "The booking is listed with its status", 0),
])
def test_history_after_payment(page, data, actual, dummy):
    bk = make_booking(data)
    to_payment(page, bk)
    pay_cash(page)
    page.goto(f"{FE}/profile/hotel")
    page.wait_for_timeout(3500)
    listed = bk["code"] in page.inner_text("body")
    actual["text"] = f"listed {listed}"
    assert listed


@pytest.mark.parametrize("dummy", [
    row("SYS-PAY-09", "Keyboard selection of the payment method", "Appendix D - GUI (keyboard)", PRE + "1. Focus the first option\n2. Press Arrow Down", "Arrow key",
        "The second option becomes selected", 0),
])
def test_keyboard_radio(page, data, actual, dummy):
    to_payment(page, make_booking(data))
    page.locator("input[type=radio]").nth(0).focus()
    page.keyboard.press("ArrowDown")
    page.wait_for_timeout(400)
    sel = page.locator("input[type=radio]").nth(1).is_checked()
    actual["text"] = f"second selected: {sel}"
    assert sel


@pytest.mark.parametrize("dummy", [
    row("SYS-PAY-39", "Booking status shown after paying at hotel", "Use Case (content)", PRE + "1. Pay at hotel\n2. Read the confirmation page", "cash",
        "Page says payment is due at the hotel ('thanh toán khi nhận phòng')", 0),
])
def test_confirmation_says_pay_at_hotel(page, data, actual, dummy):
    bk = make_booking(data)
    to_payment(page, bk)
    pay_cash(page)
    body = page.inner_text("body").lower()
    actual["text"] = f"excerpt {body[300:500]!r}"
    assert "nhận phòng" in body or "tại khách sạn" in body


@pytest.mark.parametrize("dummy", [
    row("SYS-PAY-40", "Cancel after paying at hotel refunds nothing", "Decision (nothing paid) + CheckDB", PRE + "1. Pay at hotel\n2. Cancel the booking via the API", "UNPAID booking",
        "refund_amount = 0 (nothing was paid yet)", 0),
])
def test_cancel_after_cash(page, data, actual, dummy):
    bk = make_booking(data)
    to_payment(page, bk)
    pay_cash(page)
    res = api("POST", f"/bookings/{bk['id']}/cancel/")
    actual["text"] = f"refund_amount {res.get('refund_amount')}"
    assert res.get("refund_amount") == 0


@pytest.mark.parametrize("dummy", [
    row("SYS-PAY-10", "Main payment button is clearly visible", "Appendix D - GUI (contrast)", PRE + "1. Inspect 'THANH TOÁN NGAY'", "button style",
        "Button visible, enabled, at least 40 px high", 0),
])
def test_button_visible(page, data, actual, dummy):
    to_payment(page, make_booking(data))
    btn = page.locator("button:has-text('THANH TOÁN NGAY')")
    box = btn.bounding_box()
    actual["text"] = f"visible {btn.is_visible()}; enabled {btn.is_enabled()}; box {box}"
    assert btn.is_visible() and btn.is_enabled() and box and box["height"] >= 40


@pytest.mark.parametrize("dummy", [
    row("SYS-PAY-11", "Confirmation page status is consistent (no contradictory failure message)", "Appendix D - GUI (consistency)",
        "Precondition: Customer has a pending booking with contact details filled\n1. Open the payment page and complete 'Thanh toán tại khách sạn'\n2. Read the confirmation page (left heading and right price summary card)",
        "Pay at hotel confirmation page",
        "Page consistently shows booking confirmation without contradictory 'Thanh toán thất bại' / 'Đặt đơn thất bại. Vui lòng thử lại.' messages", 0),
])
def test_confirmation_no_contradictory_failure(page, data, actual, dummy):
    bk = make_booking(data)
    to_payment(page, bk)
    pay_cash(page)
    page.wait_for_timeout(1500)
    body = page.inner_text("body")
    has_success = "Đặt chỗ thành công!" in body
    contradictions = [t for t in ("Thanh toán thất bại", "Đặt đơn thất bại") if t in body]
    actual["text"] = f"URL {page.url}; has 'Đặt chỗ thành công!': {has_success}; contradictory failure texts: {contradictions}"
    assert has_success and not contradictions
