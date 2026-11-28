"""Unit tests - PAYMENTS, data-driven part (UT-PAY-11 .. UT-PAY-50). Stripe is always mocked."""
from unittest import mock

import pytest
from django.core import mail
from rest_framework.test import APIClient

from bookings.constants.booking_status import BookingStatus
from bookings.models import GuestInfo
from notifications.models import Notification
from payments.constants.payment_method import PaymentMethod
from payments.constants.payment_status import PaymentStatus
from payments.models import Payment
from payments.views import PaymentViewSet
from rooms.models import RoomBookingDetail

from .casebook import tc
from .conftest import stay_dates

pytestmark = pytest.mark.django_db


@pytest.fixture
def hotel_booking(make_booking, make_room):
    booking = make_booking(final_price=0)
    check_in, check_out = stay_dates(nights=2)
    RoomBookingDetail.objects.create(booking=booking, room=make_room(price=1_000_000),
                                     check_in=check_in, check_out=check_out, num_guests=2)
    GuestInfo.objects.create(booking=booking, full_name="Nguyễn Văn A", email="a@ut.local", phone="0901234567")
    booking.refresh_from_db()
    return booking


def pay(booking, method=PaymentMethod.CASH, status=PaymentStatus.PENDING, **extra):
    return Payment.objects.create(booking=booking, method=method, amount=2_000_000, status=status, **extra)


# ---------------------------------------------------------------- POST /api/payments/ (viewset)
@pytest.mark.parametrize("body,status,check", [
    # Test Case ID: UT-PAY-11
    tc("UT-PAY-11", "Create payment with an explicit amount", "amount 500,000", "HTTP 201; amount 500,000", "EP (override)", {"amount": 500_000}, 201, ("amount", 500_000)),
    # Test Case ID: UT-PAY-12
    tc("UT-PAY-12", "Create a cash payment", "method 2", "HTTP 201; method CASH", "EP (method)", {"method": 2}, 201, ("method", 2)),
    # Test Case ID: UT-PAY-13
    tc("UT-PAY-13", "Create payment with unknown method", "method 9", "HTTP 400; no row", "EP (invalid choice)", {"method": 9}, 400, None),
    # Test Case ID: UT-PAY-14
    tc("UT-PAY-14", "Create payment with text amount", "amount 'abc'", "HTTP 400; no row", "EP (type)", {"amount": "abc"}, 400, None),
])
def test_viewset_create(hotel_booking, body, status, check):
    client = APIClient(raise_request_exception=False)
    response = client.post("/api/payments/", {"booking_id": hotel_booking.id, **body}, format="json")
    assert response.status_code == status
    rows = Payment.objects.filter(booking=hotel_booking)  # CheckDB
    if check:
        assert getattr(rows.get(), check[0]) == check[1]
    else:
        assert not rows.exists()


@pytest.mark.parametrize("which,expected", [
    # Test Case ID: UT-PAY-15
    tc("UT-PAY-15", "List payments of one booking", "GET /api/payments/?booking_id=<A>", "only booking A's payment", "EP (filter)", "filter", 1),
    # Test Case ID: UT-PAY-16
    tc("UT-PAY-16", "Retrieve a payment", "GET /api/payments/<id>/", "HTTP 200; amount 2,000,000", "Positive", "detail", 200),
    # Test Case ID: UT-PAY-17
    tc("UT-PAY-17", "Retrieve a non-existing payment", "GET /api/payments/999999/", "HTTP 404", "Negative (invalid id)", "missing", 404),
])
def test_viewset_read(api, hotel_booking, make_booking, which, expected):
    p = pay(hotel_booking)
    pay(make_booking())
    if which == "filter":
        assert len(api.get(f"/api/payments/?booking_id={hotel_booking.id}").json()["results"] if "results" in api.get(f"/api/payments/?booking_id={hotel_booking.id}").json()
                   else api.get(f"/api/payments/?booking_id={hotel_booking.id}").json()) == expected
    elif which == "detail":
        response = api.get(f"/api/payments/{p.id}/")
        assert response.status_code == 200 and response.json()["amount"] == 2_000_000
    else:
        assert api.get("/api/payments/999999/").status_code == expected


# ---------------------------------------------------------------- admin CRUD views (need login)
@pytest.mark.parametrize("override,status", [
    # Test Case ID: UT-PAY-18
    tc("UT-PAY-18", "Admin creates a payment record", "booking, method 2, amount 2,000,000, status '1'", "HTTP 200; row stored", "Positive + CheckDB", {}, 200),
    # Test Case ID: UT-PAY-19
    tc("UT-PAY-19", "Payment record without booking", "booking missing", "HTTP 400; no row", "Negative (mandatory)", {"booking": None}, 400),
    # Test Case ID: UT-PAY-20
    tc("UT-PAY-20", "Payment record with unknown method", "method 9", "HTTP 400; no row", "EP (invalid choice)", {"method": 9}, 400),
    # Test Case ID: UT-PAY-21
    tc("UT-PAY-21", "Payment record with amount 0", "amount 0", "HTTP 400; no row", "BVA (zero amount)", {"amount": 0}, 400),
    # Test Case ID: UT-PAY-22
    tc("UT-PAY-22", "Payment record with unknown status", "status 'xyz'", "HTTP 400; no row", "EP (invalid choice)", {"status": "xyz"}, 400),
])
def test_admin_create(auth_api, hotel_booking, override, status):
    body = {"booking": hotel_booking.id, "method": 2, "amount": 2_000_000, "status": "1", **override}
    body = {k: v for k, v in body.items() if v is not None}
    response = auth_api.post("/api/payments/payments/create/", body, format="json")
    assert response.status_code == status
    assert Payment.objects.count() == (1 if status == 200 else 0)  # CheckDB


@pytest.mark.parametrize("client_kind,method,url_suffix,body,status,amount_after,exists_after", [
    # Test Case ID: UT-PAY-23
    tc("UT-PAY-23", "Anonymous user creates a payment record", "POST payments/create/ without token", "HTTP 401", "Negative (security)", "anon", "post", "create/", {"method": 2, "amount": 1}, 401, None, None),
    # Test Case ID: UT-PAY-24
    tc("UT-PAY-24", "Admin updates the amount", "PATCH amount 1,800,000", "HTTP 200; amount 1,800,000", "Positive + CheckDB", "auth", "patch", "{id}/update/", {"amount": 1_800_000}, 200, 1_800_000, True),
    # Test Case ID: UT-PAY-25
    tc("UT-PAY-25", "Anonymous user updates a payment", "PATCH without token", "HTTP 401; amount unchanged", "Negative (security)", "anon", "patch", "{id}/update/", {"amount": 1}, 401, 2_000_000, True),
    # Test Case ID: UT-PAY-26
    tc("UT-PAY-26", "Update with unknown status", "PATCH status 'xyz'", "HTTP 400; unchanged", "EP (invalid choice)", "auth", "patch", "{id}/update/", {"status": "xyz"}, 400, 2_000_000, True),
    # Test Case ID: UT-PAY-27
    tc("UT-PAY-27", "Admin deletes a payment", "DELETE with token", "HTTP 200; row removed", "Positive + CheckDB", "auth", "delete", "{id}/delete/", None, 200, None, False),
    # Test Case ID: UT-PAY-28
    tc("UT-PAY-28", "Anonymous user deletes a payment", "DELETE without token", "HTTP 401; row kept", "Negative (security)", "anon", "delete", "{id}/delete/", None, 401, None, True),
    # Test Case ID: UT-PAY-29
    tc("UT-PAY-29", "Delete a non-existing payment", "DELETE 999999", "HTTP 404", "Negative (invalid id)", "auth", "delete", "999999/delete/", None, 404, None, True),
    # Test Case ID: UT-PAY-30
    tc("UT-PAY-30", "Read payment detail (generic view)", "GET payments/<id>/", "HTTP 200", "Positive", "anon", "get", "{id}/", None, 200, None, True),
    # Test Case ID: UT-PAY-31
    tc("UT-PAY-31", "Anonymous delete through the detail route", "DELETE payments/<id>/ without token", "HTTP 401; row kept", "Negative (security)", "anon", "delete", "{id}/", None, 401, None, True),
    # Test Case ID: UT-PAY-32
    tc("UT-PAY-32", "Anonymous update through the detail route", "PATCH payments/<id>/ amount 1 without token", "HTTP 401; amount unchanged", "Negative (security)", "anon", "patch", "{id}/", {"amount": 1}, 401, 2_000_000, True),
])
def test_admin_crud_table(auth_api, api, hotel_booking, client_kind, method, url_suffix, body, status,
                          amount_after, exists_after):
    p = pay(hotel_booking)
    if url_suffix == "create/":
        body = {"booking": hotel_booking.id, "status": "1", **body}
    client = auth_api if client_kind == "auth" else api
    response = getattr(client, method)(f"/api/payments/payments/{url_suffix.format(id=p.id)}", body, format="json")
    assert response.status_code == status
    if exists_after is not None:  # CheckDB
        assert Payment.objects.filter(pk=p.pk).exists() is exists_after
    if amount_after is not None:
        assert Payment.objects.get(pk=p.pk).amount == amount_after


# ---------------------------------------------------------------- confirm_cash
@pytest.mark.parametrize("scenario", [
    # Test Case ID: UT-PAY-33
    tc("UT-PAY-33", "Confirm cash for a member booking without guest info", "booking.user set, no GuestInfo", "HTTP 200; booking CONFIRMED", "EP (no guest info)", "no_guest"),
    # Test Case ID: UT-PAY-34
    tc("UT-PAY-34", "Confirm cash for a guest booking (no account)", "booking.user = None, GuestInfo e-mail", "HTTP 200; notification sent to the guest e-mail", "EP (guest)", "guest"),
    # Test Case ID: UT-PAY-35
    tc("UT-PAY-35", "Confirmation e-mail greets the guest by name", "guest booking 'Nguyễn Văn A'", "e-mail body contains 'Nguyễn Văn A'", "Content check", "greeting"),
    # Test Case ID: UT-PAY-36
    tc("UT-PAY-36", "Confirm cash twice", "confirm_cash called 2 times", "second call HTTP 400; customer notified only once", "State transition (idempotency)", "twice"),
])
def test_confirm_cash_table(hotel_booking, scenario):
    client = APIClient(raise_request_exception=False)
    if scenario == "no_guest":
        hotel_booking.guest_info.delete()
    if scenario in ("guest", "greeting"):
        hotel_booking.user = None
        hotel_booking.save()
    p = pay(hotel_booking)
    first = client.post(f"/api/payments/{p.id}/confirm_cash/")
    if scenario == "twice":
        second = client.post(f"/api/payments/{p.id}/confirm_cash/")
        assert second.status_code == 400 and Notification.objects.filter(email="customer@ut.local").count() == 1  # CheckDB
    elif scenario == "greeting":
        assert first.status_code == 200 and "Nguyễn Văn A" in mail.outbox[0].alternatives[0][0]
    else:
        assert first.status_code == 200
        hotel_booking.refresh_from_db()  # CheckDB
        assert hotel_booking.status == BookingStatus.CONFIRMED
        if scenario == "guest":
            assert Notification.objects.filter(email="a@ut.local").count() == 1


@pytest.mark.parametrize("payment_id", [
    # Test Case ID: UT-PAY-37
    tc("UT-PAY-37", "Confirm cash for a non-existing payment", "id 999999", "HTTP 404", "Negative (invalid id)", 999999),
])
def test_confirm_cash_unknown(api, payment_id):
    assert api.post(f"/api/payments/{payment_id}/confirm_cash/").status_code == 404


# ---------------------------------------------------------------- pay (Stripe checkout)
URLS = {"success_url": "http://localhost:3000/ok", "cancel_url": "http://localhost:3000/cancel"}


@pytest.mark.parametrize("status,http", [
    # Test Case ID: UT-PAY-38
    tc("UT-PAY-38", "Pay a payment already SUCCESS", "status SUCCESS", "HTTP 400 'already processed'; Stripe not called", "State (processed)", PaymentStatus.SUCCESS, 400),
    # Test Case ID: UT-PAY-39
    tc("UT-PAY-39", "Pay a payment already UNPAID (cash confirmed)", "status UNPAID", "HTTP 400; Stripe not called", "State (processed)", PaymentStatus.UNPAID, 400),
    # Test Case ID: UT-PAY-40
    tc("UT-PAY-40", "Pay a payment already PAID", "status PAID", "HTTP 400; Stripe not called", "State (processed)", PaymentStatus.PAID, 400),
    # Test Case ID: UT-PAY-41
    tc("UT-PAY-41", "Retry after a FAILED payment", "status FAILED", "HTTP 200; new session", "State (retry allowed)", PaymentStatus.FAILED, 200),
])
def test_pay_state_table(api, hotel_booking, status, http):
    p = pay(hotel_booking, method=PaymentMethod.ONLINE, status=status)
    with mock.patch("payments.views.stripe.checkout.Session.create",
                    return_value=mock.Mock(id="cs_1", url="https://stripe.test/cs_1")) as create:
        response = api.post(f"/api/payments/{p.id}/pay/", URLS, format="json")
    assert response.status_code == http
    assert create.called is (http == 200)


@pytest.mark.parametrize("amount,expected_unit", [
    # Test Case ID: UT-PAY-42
    tc("UT-PAY-42", "Stripe amount for a non-integer VND amount", "amount 1,500,000.7", "unit_amount 1,500,000 (integer VND)", "BVA (rounding)", 1_500_000.7, 1_500_000),
])
def test_pay_amount_integer(api, hotel_booking, amount, expected_unit):
    p = Payment.objects.create(booking=hotel_booking, method=PaymentMethod.ONLINE, amount=amount)
    with mock.patch("payments.views.stripe.checkout.Session.create", return_value=mock.Mock(id="cs", url="u")) as create:
        api.post(f"/api/payments/{p.id}/pay/", URLS, format="json")
    assert create.call_args.kwargs["line_items"][0]["price_data"]["unit_amount"] == expected_unit


@pytest.mark.parametrize("urls", [
    # Test Case ID: UT-PAY-43
    tc("UT-PAY-43", "Return URLs are passed to Stripe", "success/cancel URLs", "Stripe receives the same URLs", "Integration (mock)", URLS),
])
def test_pay_forwards_urls(api, hotel_booking, urls):
    p = pay(hotel_booking, method=PaymentMethod.ONLINE)
    with mock.patch("payments.views.stripe.checkout.Session.create", return_value=mock.Mock(id="cs", url="u")) as create:
        api.post(f"/api/payments/{p.id}/pay/", urls, format="json")
    assert create.call_args.kwargs["success_url"] == urls["success_url"]
    assert create.call_args.kwargs["cancel_url"] == urls["cancel_url"]


@pytest.mark.parametrize("error", [
    # Test Case ID: UT-PAY-44
    tc("UT-PAY-44", "Stripe error while creating the session", "Stripe raises 'card network down'", "HTTP 400 with the error; transaction_id stays NULL", "Error handling (mock)", RuntimeError("card network down")),
])
def test_pay_stripe_error(api, hotel_booking, error):
    p = pay(hotel_booking, method=PaymentMethod.ONLINE)
    with mock.patch("payments.views.stripe.checkout.Session.create", side_effect=error):
        response = api.post(f"/api/payments/{p.id}/pay/", URLS, format="json")
    assert response.status_code == 400 and "card network down" in response.data["detail"]
    assert Payment.objects.get(pk=p.pk).transaction_id is None  # CheckDB


# ---------------------------------------------------------------- capture
@pytest.mark.parametrize("session_status,http,booking_status,notes", [
    # Test Case ID: UT-PAY-45
    tc("UT-PAY-45", "Capture a paid Stripe session", "session.payment_status = 'paid'", "HTTP 200; payment SUCCESS; booking CONFIRMED + PAID; 1 notification to the customer", "Use case + CheckDB", "paid", 200, BookingStatus.CONFIRMED, 1),
    # Test Case ID: UT-PAY-46
    tc("UT-PAY-46", "Capture an unpaid Stripe session", "session.payment_status = 'unpaid'", "HTTP 400 'Payment not completed'; booking stays PENDING", "Negative", "unpaid", 400, BookingStatus.PENDING, None),
])
def test_capture_table(api, hotel_booking, session_status, http, booking_status, notes):
    p = pay(hotel_booking, method=PaymentMethod.ONLINE, transaction_id="cs_1")
    with mock.patch("payments.views.stripe.checkout.Session.retrieve",
                    return_value=mock.Mock(payment_status=session_status)):
        response = APIClient(raise_request_exception=False).post(f"/api/payments/{p.id}/capture/")
    assert response.status_code == http
    hotel_booking.refresh_from_db()  # CheckDB
    assert hotel_booking.status == booking_status
    if notes is not None:
        assert Notification.objects.filter(email="customer@ut.local").count() == notes  # customer's own notification


@pytest.mark.parametrize("calls", [
    # Test Case ID: UT-PAY-47
    tc("UT-PAY-47", "Capture called twice for the same session", "capture x2, session paid", "customer receives only 1 notification", "Idempotency", 2),
])
def test_capture_idempotent(api, hotel_booking, calls):
    p = pay(hotel_booking, method=PaymentMethod.ONLINE, transaction_id="cs_1")
    with mock.patch("payments.views.stripe.checkout.Session.retrieve", return_value=mock.Mock(payment_status="paid")):
        for _ in range(calls):
            api.post(f"/api/payments/{p.id}/capture/")
    assert Notification.objects.filter(email="customer@ut.local").count() == 1  # CheckDB: customer notified once


# ---------------------------------------------------------------- helpers
@pytest.mark.parametrize("has_user,has_guest,expected", [
    # Test Case ID: UT-PAY-48
    tc("UT-PAY-48", "E-mail of a member booking", "user e-mail + guest e-mail", "user e-mail customer@ut.local", "Decision R1", True, True, "customer@ut.local"),
    # Test Case ID: UT-PAY-49
    tc("UT-PAY-49", "E-mail of a guest booking", "no user, guest e-mail", "guest e-mail a@ut.local", "Decision R2", False, True, "a@ut.local"),
    # Test Case ID: UT-PAY-50
    tc("UT-PAY-50", "E-mail when neither exists", "no user, no guest info", "None", "Decision R3", False, False, None),
])
def test_booking_email_table(hotel_booking, has_user, has_guest, expected):
    if not has_user:
        hotel_booking.user = None
        hotel_booking.save()
    if not has_guest:
        hotel_booking.guest_info.delete()
        hotel_booking.refresh_from_db()
    from bookings.models import Booking
    assert PaymentViewSet().get_booking_email(Booking.objects.get(pk=hotel_booking.pk)) == expected
