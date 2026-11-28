"""Unit tests - module PAYMENTS (payments/models.py, payments/serializers.py, payments/views.py).

The Stripe SDK is replaced by unittest.mock so no real payment is ever made.
"""
from unittest import mock

import pytest
from django.core import mail

from bookings.constants.booking_status import BookingStatus
from bookings.models import GuestInfo
from notifications.models import Notification
from payments.constants.payment_method import PaymentMethod
from payments.constants.payment_status import PaymentStatus
from payments.models import Payment
from payments.serializers import PaymentCreateSerializer
from rooms.models import RoomBookingDetail

from .conftest import stay_dates

pytestmark = pytest.mark.django_db


@pytest.fixture
def hotel_booking(make_booking, make_room):
    """A pending hotel booking (1 room, 2 nights) with guest information."""
    booking = make_booking(final_price=0)
    check_in, check_out = stay_dates(nights=2)
    RoomBookingDetail.objects.create(booking=booking, room=make_room(price=1_000_000),
                                     check_in=check_in, check_out=check_out, num_guests=2)
    GuestInfo.objects.create(booking=booking, full_name="Nguyễn Văn A",
                             email="a@ut.local", phone="0901234567")
    booking.refresh_from_db()
    return booking


def test_ut_pay_01_create_payment_defaults(api, hotel_booking):
    # Test Case ID: UT-PAY-01
    # Objective: POST /api/payments/ with only booking_id -> PENDING, ONLINE, amount = booking total
    response = api.post("/api/payments/", {"booking_id": hotel_booking.id}, format="json")

    assert response.status_code == 201
    payment = Payment.objects.get(booking=hotel_booking)  # CheckDB
    assert payment.amount == 2_000_000
    assert int(payment.status) == PaymentStatus.PENDING
    assert payment.method == PaymentMethod.ONLINE


def test_ut_pay_02_create_payment_without_booking_id(api):
    # Test Case ID: UT-PAY-02
    # Objective: mandatory booking_id missing -> HTTP 400, no payment row
    response = api.post("/api/payments/", {}, format="json")

    assert response.status_code == 400
    assert Payment.objects.count() == 0  # CheckDB


def test_ut_pay_03_create_payment_unknown_booking(api):
    # Test Case ID: UT-PAY-03
    # Objective: booking_id that does not exist -> HTTP 404, no payment row
    response = api.post("/api/payments/", {"booking_id": 999999}, format="json")

    assert response.status_code == 404
    assert Payment.objects.count() == 0  # CheckDB


def test_ut_pay_04_second_payment_for_same_booking_rejected(api, hotel_booking):
    # Test Case ID: UT-PAY-04
    # Objective: a booking already having a payment must not get a second one (HTTP 400)
    api.post("/api/payments/", {"booking_id": hotel_booking.id}, format="json")

    response = api.post("/api/payments/", {"booking_id": hotel_booking.id}, format="json")

    assert response.status_code == 400
    assert Payment.objects.filter(booking=hotel_booking).count() == 1  # CheckDB


def test_ut_pay_05_negative_amount_rejected(hotel_booking):
    # Test Case ID: UT-PAY-05
    # Objective: PaymentCreateSerializer must refuse amount = -1 (invalid partition)
    serializer = PaymentCreateSerializer(data={"booking": hotel_booking.id, "method": 2,
                                               "amount": -1, "status": "1"})

    assert serializer.is_valid() is False


def test_ut_pay_06_confirm_cash_confirms_booking_and_notifies(api, hotel_booking):
    # Test Case ID: UT-PAY-06
    # Objective: confirm_cash -> payment UNPAID, booking CONFIRMED/UNPAID, notification + e-mail sent
    payment = Payment.objects.create(booking=hotel_booking, method=PaymentMethod.CASH,
                                     amount=2_000_000, status=PaymentStatus.PENDING)

    response = api.post(f"/api/payments/{payment.id}/confirm_cash/")

    assert response.status_code == 200
    payment.refresh_from_db()
    hotel_booking.refresh_from_db()  # CheckDB
    assert int(payment.status) == PaymentStatus.UNPAID
    assert hotel_booking.status == BookingStatus.CONFIRMED
    assert hotel_booking.payment_status == PaymentStatus.UNPAID
    assert Notification.objects.filter(email="customer@ut.local").count() == 1
    assert len(mail.outbox) == 1


def test_ut_pay_07_confirm_cash_rejects_online_payment(api, hotel_booking):
    # Test Case ID: UT-PAY-07
    # Objective: confirm_cash on an ONLINE payment -> HTTP 400 and nothing changes
    payment = Payment.objects.create(booking=hotel_booking, method=PaymentMethod.ONLINE,
                                     amount=2_000_000)

    response = api.post(f"/api/payments/{payment.id}/confirm_cash/")

    assert response.status_code == 400
    hotel_booking.refresh_from_db()  # CheckDB
    assert hotel_booking.status == BookingStatus.PENDING


def test_ut_pay_08_confirm_cash_rejects_cancelled_booking(api, hotel_booking):
    # Test Case ID: UT-PAY-08
    # Objective: state transition - a CANCELLED booking cannot be re-confirmed by confirm_cash
    hotel_booking.status = BookingStatus.CANCELLED
    hotel_booking.save()
    payment = Payment.objects.create(booking=hotel_booking, method=PaymentMethod.CASH,
                                     amount=2_000_000)

    response = api.post(f"/api/payments/{payment.id}/confirm_cash/")

    assert response.status_code == 400
    hotel_booking.refresh_from_db()  # CheckDB
    assert hotel_booking.status == BookingStatus.CANCELLED


def test_ut_pay_09_stripe_pay_requires_return_urls(api, hotel_booking):
    # Test Case ID: UT-PAY-09
    # Objective: pay without success_url/cancel_url -> HTTP 400, Stripe is never called
    payment = Payment.objects.create(booking=hotel_booking, method=PaymentMethod.ONLINE,
                                     amount=2_000_000)

    with mock.patch("payments.views.stripe.checkout.Session.create") as stripe_create:
        response = api.post(f"/api/payments/{payment.id}/pay/", {}, format="json")

    assert response.status_code == 400
    stripe_create.assert_not_called()
    assert Payment.objects.get(pk=payment.pk).transaction_id is None  # CheckDB


def test_ut_pay_10_stripe_pay_saves_session_id(api, hotel_booking):
    # Test Case ID: UT-PAY-10
    # Objective: pay creates a VND Stripe session for the exact amount and stores its id
    payment = Payment.objects.create(booking=hotel_booking, method=PaymentMethod.ONLINE,
                                     amount=2_000_000)
    fake_session = mock.Mock(id="cs_test_123", url="https://checkout.stripe.test/cs_test_123")
    urls = {"success_url": "http://localhost:3000/ok", "cancel_url": "http://localhost:3000/cancel"}

    with mock.patch("payments.views.stripe.checkout.Session.create",
                    return_value=fake_session) as stripe_create:
        response = api.post(f"/api/payments/{payment.id}/pay/", urls, format="json")

    assert response.status_code == 200
    assert response.data["checkout_url"] == fake_session.url
    line_item = stripe_create.call_args.kwargs["line_items"][0]["price_data"]
    assert (line_item["currency"], line_item["unit_amount"]) == ("vnd", 2_000_000)
    assert Payment.objects.get(pk=payment.pk).transaction_id == "cs_test_123"  # CheckDB
