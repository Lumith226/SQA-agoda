"""Unit tests - BOOKINGS, data-driven part (UT-BKG-11 .. UT-BKG-50)."""
from datetime import timedelta
from unittest import mock

import pytest
from django.utils import timezone

from bookings.constants.booking_status import BookingStatus
from bookings.models import Booking, GuestInfo, RefundPolicy
from bookings.views import BookingViewSet
from payments.constants.payment_method import PaymentMethod
from payments.constants.payment_status import PaymentStatus
from payments.models import Payment
from rooms.models import RoomBookingDetail

from .casebook import tc
from .conftest import stay_dates

pytestmark = pytest.mark.django_db
GUEST = {"full_name": "Nguyễn Văn A", "email": "a@ut.local", "phone": "0901234567"}


def detail(room, start=10, nights=2, guests=2, count=1):
    check_in, check_out = stay_dates(start, nights)
    return {"room": room.id, "check_in": check_in.isoformat(), "check_out": check_out.isoformat(),
            "num_guests": guests, "room_count": count}


@pytest.mark.parametrize("n", [
    # Test Case ID: UT-BKG-11
    tc("UT-BKG-11", "Booking codes stay unique over many bookings", "20 bookings", "20 distinct codes", "Uniqueness", 20),
])
def test_many_codes_unique(make_booking, n):
    for _ in range(n):
        make_booking()
    assert len(set(Booking.objects.values_list("booking_code", flat=True))) == n  # CheckDB


@pytest.mark.parametrize("field,expected", [
    # Test Case ID: UT-BKG-12
    tc("UT-BKG-12", "New booking status default", "Booking created without status", "status = PENDING (1)", "Default value", "status", BookingStatus.PENDING),
    # Test Case ID: UT-BKG-13
    tc("UT-BKG-13", "New booking payment status default", "Booking created without payment_status", "payment_status = PENDING (1)", "Default value", "payment_status", PaymentStatus.PENDING),
])
def test_defaults(make_booking, field, expected):
    assert getattr(Booking.objects.get(pk=make_booking().pk), field) == expected  # CheckDB


@pytest.mark.parametrize("count", [
    # Test Case ID: UT-BKG-14
    tc("UT-BKG-14", "Book two room types in one booking", "room_details = list of 2 rooms", "HTTP 201; 2 detail rows; service_ref_ids has 2 ids; total = sum", "Use case (multi-room)", 2),
])
def test_create_multi_room(api, make_room, count):
    rooms = [make_room(f"R{i}", price=1_000_000 * (i + 1)) for i in range(count)]
    payload = {"service_type": 1, "guest_info": GUEST, "room_details": [detail(r) for r in rooms]}
    response = api.post("/api/bookings/", payload, format="json")
    assert response.status_code == 201
    booking = Booking.objects.get(pk=response.data["booking_id"])  # CheckDB
    assert len(booking.service_ref_ids) == count
    assert RoomBookingDetail.objects.filter(booking=booking).count() == count


@pytest.mark.parametrize("payload_change,status", [
    # Test Case ID: UT-BKG-15
    tc("UT-BKG-15", "Guest e-mail with invalid format", "guest_info.email = 'abc'", "HTTP 400; no booking", "EP (invalid e-mail)", {"guest_info": {**GUEST, "email": "abc"}}, 400),
    # Test Case ID: UT-BKG-16
    tc("UT-BKG-16", "Guest phone longer than 20 characters", "phone = 21 digits", "HTTP 400; no booking", "BVA (max length + 1)", {"guest_info": {**GUEST, "phone": "1" * 21}}, 400),
    # Test Case ID: UT-BKG-17
    tc("UT-BKG-17", "Unknown service type", "service_type = 9", "HTTP 400; no booking", "EP (invalid choice)", {"service_type": 9}, 400),
    # Test Case ID: UT-BKG-18
    tc("UT-BKG-18", "Hotel booking without room_details", "service_type 1, no room_details", "HTTP 400; no booking", "Negative (mandatory)", {"room_details": None}, 400),
    # Test Case ID: UT-BKG-19
    tc("UT-BKG-19", "Guests above room capacity", "num_guests 9, capacity 3", "HTTP 400; no detail row", "BVA (capacity)", {"guests": 9}, 400),
    # Test Case ID: UT-BKG-20
    tc("UT-BKG-20", "Check-in in the past", "check-in 2 days ago", "HTTP 400; no detail row", "EP (past date)", {"start": -2}, 400),
    # Test Case ID: UT-BKG-21
    tc("UT-BKG-21", "Check-out equal to check-in", "0 nights", "HTTP 400; no detail row", "BVA (0 nights)", {"nights": 0}, 400),
])
def test_create_validation(api, make_room, payload_change, status):
    room = make_room()
    d_kwargs = {k: payload_change.pop(k) for k in ("guests", "start", "nights") if k in payload_change}
    payload = {"service_type": 1, "guest_info": GUEST, "room_details": detail(room, **d_kwargs), **payload_change}
    payload = {k: v for k, v in payload.items() if v is not None}
    response = api.post("/api/bookings/", payload, format="json")
    assert response.status_code == status
    assert RoomBookingDetail.objects.count() == 0  # CheckDB


@pytest.mark.parametrize("client_price", [
    # Test Case ID: UT-BKG-22
    tc("UT-BKG-22", "Client cannot set the price itself", "final_price = 1 in request, room 1,000,000 x 2 nights", "stored final_price = 2,000,000 (server computes)", "Security (tampering)", 1),
])
def test_client_price_ignored(api, make_room, client_price):
    room = make_room(price=1_000_000)
    payload = {"service_type": 1, "final_price": client_price, "total_price": client_price, "room_details": detail(room)}
    response = api.post("/api/bookings/", payload, format="json")
    assert Booking.objects.get(pk=response.data["booking_id"]).final_price == 2_000_000  # CheckDB


@pytest.fixture
def three_bookings(make_booking, customer, owner):
    a = make_booking(user=customer, service_type=1)
    b = make_booking(user=customer, service_type=2)
    c = make_booking(user=owner, service_type=1)
    return a, b, c


@pytest.mark.parametrize("query,expected_idx", [
    # Test Case ID: UT-BKG-23
    tc("UT-BKG-23", "Filter bookings by e-mail", "?email=customer@ut.local", "the customer's 2 bookings", "EP (filter)", "email=customer@ut.local", [0, 1]),
    # Test Case ID: UT-BKG-24
    tc("UT-BKG-24", "Filter bookings by service type", "?service_type=2", "only the car booking", "EP (filter)", "service_type=2", [1]),
    # Test Case ID: UT-BKG-25
    tc("UT-BKG-25", "Combined e-mail + service type", "?email=owner@ut.local&service_type=1", "only the owner's hotel booking", "Decision (AND)", "email=owner@ut.local&service_type=1", [2]),
])
def test_list_filters(api, three_bookings, query, expected_idx):
    ids = sorted(b["id"] for b in api.get(f"/api/bookings/?{query}").json()["data"])
    assert ids == sorted(three_bookings[i].id for i in expected_idx)


@pytest.mark.parametrize("body,check", [
    # Test Case ID: UT-BKG-26
    tc("UT-BKG-26", "PATCH adds guest information", "guest_info {Nguyễn Văn A}", "GuestInfo row created", "Positive + CheckDB", {"guest_info": GUEST}, "guest"),
    # Test Case ID: UT-BKG-27
    tc("UT-BKG-27", "PATCH cannot change the status", "status = 4 (COMPLETED)", "status stays PENDING (read-only)", "Security (read-only field)", {"status": 4}, "status"),
])
def test_patch_booking(api, make_booking, body, check):
    booking = make_booking()
    api.patch(f"/api/bookings/{booking.id}/", body, format="json")
    booking.refresh_from_db()  # CheckDB
    if check == "guest":
        assert GuestInfo.objects.get(booking=booking).full_name == "Nguyễn Văn A"
    else:
        assert booking.status == BookingStatus.PENDING


@pytest.mark.parametrize("policy,expected", [
    # Test Case ID: UT-BKG-28
    tc("UT-BKG-28", "Refund with FULL_REFUND policy", "FULL_REFUND; final 2,000,000", "2,000,000", "Decision table R1", dict(policy_type=1), 2_000_000),
    # Test Case ID: UT-BKG-29
    tc("UT-BKG-29", "Refund with 50 % policy", "PARTIAL 50 %", "1,000,000", "Decision table R2", dict(policy_type=2, refund_percentage=50), 1_000_000),
    # Test Case ID: UT-BKG-30
    tc("UT-BKG-30", "Refund with fixed amount", "PARTIAL amount 300,000", "300,000", "Decision table R3", dict(policy_type=2, refund_amount=300_000), 300_000),
    # Test Case ID: UT-BKG-31
    tc("UT-BKG-31", "Fixed refund above the price is capped", "PARTIAL amount 5,000,000", "2,000,000", "BVA (cap)", dict(policy_type=2, refund_amount=5_000_000), 2_000_000),
    # Test Case ID: UT-BKG-32
    tc("UT-BKG-32", "Partial policy without amount/percent", "PARTIAL (no values)", "1,000,000 (default 50 %)", "Decision table R4", dict(policy_type=2), 1_000_000),
    # Test Case ID: UT-BKG-33
    tc("UT-BKG-33", "Refund with NO_REFUND policy", "NO_REFUND", "0", "Decision table R5", dict(policy_type=3), 0),
    # Test Case ID: UT-BKG-34
    tc("UT-BKG-34", "Inactive policy is ignored", "NO_REFUND but is_active False", "2,000,000", "State (inactive)", dict(policy_type=3, is_active=False), 2_000_000),
    # Test Case ID: UT-BKG-35
    tc("UT-BKG-35", "Policy of another service is ignored", "NO_REFUND for CAR, booking is HOTEL", "2,000,000", "EP (other service)", dict(policy_type=3, service_type=2), 2_000_000),
])
def test_refund_table(make_booking, policy, expected):
    RefundPolicy.objects.create(name="P", **{"service_type": 1, **policy})
    assert BookingViewSet().calculate_refund_amount(make_booking(final_price=2_000_000)) == expected


@pytest.mark.parametrize("status,payment_status,http", [
    # Test Case ID: UT-BKG-36
    tc("UT-BKG-36", "Cancel a PENDING booking", "status PENDING", "HTTP 200", "State transition (valid)", BookingStatus.PENDING, PaymentStatus.PENDING, 200),
    # Test Case ID: UT-BKG-37
    tc("UT-BKG-37", "Cancel a CONFIRMED booking", "status CONFIRMED", "HTTP 200", "State transition (valid)", BookingStatus.CONFIRMED, PaymentStatus.UNPAID, 200),
    # Test Case ID: UT-BKG-38
    tc("UT-BKG-38", "Cancel a COMPLETED booking", "status COMPLETED", "HTTP 400; unchanged", "State transition (invalid)", BookingStatus.COMPLETED, PaymentStatus.PAID, 400),
    # Test Case ID: UT-BKG-39
    tc("UT-BKG-39", "Cancel a REBOOKED booking that is paid", "status REBOOKED, PAID", "HTTP 400; unchanged", "State transition (invalid)", BookingStatus.REBOOKED, PaymentStatus.PAID, 400),
    # Test Case ID: UT-BKG-40
    tc("UT-BKG-40", "Cancel a REBOOKED booking that is unpaid", "status REBOOKED, UNPAID", "HTTP 200", "State transition (valid by exception)", BookingStatus.REBOOKED, PaymentStatus.UNPAID, 200),
])
def test_cancel_state_table(api, make_booking, status, payment_status, http):
    booking = make_booking(status=status, payment_status=payment_status)
    response = api.post(f"/api/bookings/{booking.id}/cancel/")
    assert response.status_code == http
    booking.refresh_from_db()  # CheckDB
    assert booking.status == (BookingStatus.CANCELLED if http == 200 else status)


@pytest.mark.parametrize("booking_id", [
    # Test Case ID: UT-BKG-41
    tc("UT-BKG-41", "Cancel a non-existing booking", "id 999999", "HTTP 404", "Negative (invalid id)", 999999),
])
def test_cancel_unknown(api, booking_id):
    assert api.post(f"/api/bookings/{booking_id}/cancel/").status_code == 404


@pytest.mark.parametrize("payment_status", [
    # Test Case ID: UT-BKG-42
    tc("UT-BKG-42", "Cancel an unpaid booking", "PENDING, nothing paid", "payment_status CANCELLED, refund_amount 0 (nothing to refund)", "Decision (paid?)", PaymentStatus.PENDING),
])
def test_cancel_unpaid_no_refund(api, make_booking, payment_status):
    booking = make_booking(final_price=1_000_000, payment_status=payment_status)
    api.post(f"/api/bookings/{booking.id}/cancel/")
    booking.refresh_from_db()  # CheckDB
    assert booking.payment_status == PaymentStatus.CANCELLED and booking.refund_amount == 0


@pytest.mark.parametrize("final_price,expected_amount", [
    # Test Case ID: UT-BKG-43
    tc("UT-BKG-43", "Stripe refund amount for a VND payment", "paid online 1,440,000 VND; cancel", "stripe.Refund.create(amount=1440000) - VND has no minor unit", "Integration (mock)", 1_440_000, 1_440_000),
])
def test_stripe_refund_amount(api, make_booking, final_price, expected_amount):
    booking = make_booking(final_price=final_price, status=BookingStatus.CONFIRMED, payment_status=PaymentStatus.PAID)
    Payment.objects.create(booking=booking, method=PaymentMethod.ONLINE, amount=final_price,
                           status=PaymentStatus.PAID, transaction_id="pi_test")
    with mock.patch("bookings.views.stripe.Refund.create") as refund:
        api.post(f"/api/bookings/{booking.id}/cancel/")
    assert refund.call_args.kwargs["amount"] == expected_amount


@pytest.mark.parametrize("error", [
    # Test Case ID: UT-BKG-44
    tc("UT-BKG-44", "Stripe refund error does not block cancellation", "Stripe raises an error", "HTTP 200; booking CANCELLED", "Error handling (mock)", RuntimeError("stripe down")),
])
def test_stripe_refund_error(api, make_booking, error):
    booking = make_booking(final_price=500_000, status=BookingStatus.CONFIRMED, payment_status=PaymentStatus.PAID)
    Payment.objects.create(booking=booking, method=PaymentMethod.ONLINE, amount=500_000,
                           status=PaymentStatus.PAID, transaction_id="pi_test")
    with mock.patch("bookings.views.stripe.Refund.create", side_effect=error):
        response = api.post(f"/api/bookings/{booking.id}/cancel/")
    assert response.status_code == 200
    booking.refresh_from_db()  # CheckDB
    assert booking.status == BookingStatus.CANCELLED


def activity_booking(make_booking, city, adults, children):
    from activities.models import Activity, ActivityDate, ActivityDateBookingDetail, ActivityPackage
    act = Activity.objects.create(name="Tour UT", city=city, total_time=4)
    date = ActivityDate.objects.create(activity_package=ActivityPackage.objects.create(activity=act, name="Std"),
                                       price_adult=100_000, price_child=50_000, max_participants=10,
                                       participants_available=10, date_launch=timezone.now() + timedelta(days=5))
    booking = make_booking(service_type=4)
    ActivityDateBookingDetail.objects.create(booking=booking, activity_date=date, price_adult=100_000, price_child=50_000,
                                             adult_quantity_booking=adults, child_quantity_booking=children,
                                             date_launch=date.date_launch)
    return booking, date


@pytest.mark.parametrize("adults,children", [
    # Test Case ID: UT-BKG-45
    tc("UT-BKG-45", "Cancel an activity booking with children", "2 adults + 1 child", "participants_available back to 10", "State transition side effect", 2, 1),
    # Test Case ID: UT-BKG-46
    tc("UT-BKG-46", "Cancel an activity booking without children", "2 adults + 0 children", "participants_available back to 10", "BVA (children 0)", 2, 0),
])
def test_cancel_activity_restores_slots(api, make_booking, city, adults, children):
    booking, date = activity_booking(make_booking, city, adults, children)
    api.post(f"/api/bookings/{booking.id}/cancel/")
    date.refresh_from_db()  # CheckDB
    assert date.participants_available == 10


@pytest.mark.parametrize("body,status", [
    # Test Case ID: UT-BKG-47
    tc("UT-BKG-47", "Create a refund policy", "service HOTEL, PARTIAL 30 %", "HTTP 201; row stored", "Positive + CheckDB", {"service_type": 1, "name": "30%", "policy_type": 2, "refund_percentage": 30}, 201),
    # Test Case ID: UT-BKG-48
    tc("UT-BKG-48", "Refund percentage above 100", "refund_percentage 150", "HTTP 400; no row", "BVA (> 100)", {"service_type": 1, "name": "x", "policy_type": 2, "refund_percentage": 150}, 400),
    # Test Case ID: UT-BKG-49
    tc("UT-BKG-49", "Negative refund amount", "refund_amount -1", "HTTP 400; no row", "BVA (< 0)", {"service_type": 1, "name": "x", "policy_type": 2, "refund_amount": -1}, 400),
])
def test_refund_policy_api(auth_api, body, status):
    response = auth_api.post("/api/bookings/refund-policies/", body, format="json")
    assert response.status_code == status
    assert RefundPolicy.objects.count() == (1 if status == 201 else 0)  # CheckDB


@pytest.mark.parametrize("kind", [
    # Test Case ID: UT-BKG-50
    tc("UT-BKG-50", "Refund policies cannot be created anonymously", "POST refund-policies without token", "HTTP 401; no row", "Negative (security)", "anon"),
])
def test_refund_policy_requires_login(api, kind):
    response = api.post("/api/bookings/refund-policies/", {"service_type": 1, "name": "x", "policy_type": 3}, format="json")
    assert response.status_code == 401
    assert RefundPolicy.objects.count() == 0  # CheckDB
