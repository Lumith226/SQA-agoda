"""Unit tests - module BOOKINGS (bookings/models.py, bookings/views.py)."""
import re

import pytest

from bookings.constants.booking_status import BookingStatus
from bookings.models import Booking, RefundPolicy
from bookings.views import BookingViewSet
from payments.constants.payment_method import PaymentMethod
from payments.constants.payment_status import PaymentStatus
from payments.models import Payment
from rooms.models import Room, RoomBookingDetail

from .conftest import stay_dates

pytestmark = pytest.mark.django_db


def hotel_booking_payload(room, room_count=1, start_in_days=10, nights=2):
    check_in, check_out = stay_dates(start_in_days, nights)
    return {
        "service_type": 1,
        "guest_info": {"full_name": "Nguyễn Văn A", "email": "a@ut.local", "phone": "0901234567"},
        "room_details": {"room": room.id, "check_in": check_in.isoformat(),
                         "check_out": check_out.isoformat(), "num_guests": 2,
                         "room_count": room_count},
    }


def test_ut_bkg_01_booking_code_generated_and_unique(make_booking):
    # Test Case ID: UT-BKG-01
    # Objective: Booking.save() generates code "AGD" + 6 upper-case hex chars, unique per booking
    first, second = make_booking(), make_booking()

    codes = list(Booking.objects.values_list("booking_code", flat=True))  # CheckDB
    assert all(re.fullmatch(r"AGD[0-9A-F]{6}", code) for code in codes)
    assert first.booking_code != second.booking_code


def test_ut_bkg_02_create_hotel_booking_via_api(api, make_room):
    # Test Case ID: UT-BKG-02
    # Objective: POST /api/bookings/ creates Booking + GuestInfo + RoomBookingDetail and reduces stock
    room = make_room(price=1_000_000, total=5)

    response = api.post("/api/bookings/", hotel_booking_payload(room), format="json")

    assert response.status_code == 201
    booking = Booking.objects.get(pk=response.data["booking_id"])  # CheckDB
    assert booking.final_price == 2_000_000
    assert booking.guest_info.email == "a@ut.local"
    assert booking.service_ref_ids == [booking.hotel_detail.id]
    assert Room.objects.get(pk=room.pk).available_rooms == 4


def test_ut_bkg_03_rejected_booking_leaves_no_orphan_row(api, make_room):
    # Test Case ID: UT-BKG-03
    # Objective: room_count (3) > available (2) -> HTTP 400 AND no Booking row is left behind
    room = make_room(total=2)

    response = api.post("/api/bookings/", hotel_booking_payload(room, room_count=3), format="json")

    assert response.status_code == 400
    assert Booking.objects.count() == 0  # CheckDB: request must be atomic


def test_ut_bkg_04_same_room_bookable_for_non_overlapping_dates(api, make_room):
    # Test Case ID: UT-BKG-04
    # Objective: the only room (total=1) booked for 10-12 days ahead is still bookable 30-32 days ahead
    room = make_room(total=1)
    first = api.post("/api/bookings/", hotel_booking_payload(room, start_in_days=10), format="json")

    second = api.post("/api/bookings/", hotel_booking_payload(room, start_in_days=30), format="json")

    assert first.status_code == 201
    assert second.status_code == 201, second.data
    assert RoomBookingDetail.objects.filter(room=room).count() == 2  # CheckDB


def test_ut_bkg_05_refund_without_policy_is_full_amount(make_booking):
    # Test Case ID: UT-BKG-05
    # Objective: no active RefundPolicy for the service -> refund 100% of final_price
    booking = make_booking(final_price=1_500_000)

    assert BookingViewSet().calculate_refund_amount(booking) == 1_500_000


def test_ut_bkg_06_partial_refund_percentage(make_booking):
    # Test Case ID: UT-BKG-06
    # Objective: PARTIAL_REFUND 30% of 2,000,000 = 600,000
    RefundPolicy.objects.create(service_type=1, name="30%", refund_percentage=30,
                                policy_type=RefundPolicy.PolicyType.PARTIAL_REFUND)
    booking = make_booking(final_price=2_000_000)

    assert BookingViewSet().calculate_refund_amount(booking) == 600_000


def test_ut_bkg_07_cancel_paid_booking_full_refund(api, make_booking):
    # Test Case ID: UT-BKG-07
    # Objective: cancel a CONFIRMED + PAID booking -> CANCELLED, REFUNDED, payment REFUNDED
    booking = make_booking(final_price=1_000_000, status=BookingStatus.CONFIRMED,
                           payment_status=PaymentStatus.PAID)
    payment = Payment.objects.create(booking=booking, method=PaymentMethod.CASH,
                                     amount=1_000_000, status=PaymentStatus.PAID)

    response = api.post(f"/api/bookings/{booking.id}/cancel/")

    assert response.status_code == 200
    booking.refresh_from_db()
    payment.refresh_from_db()  # CheckDB on both tables
    assert booking.status == BookingStatus.CANCELLED
    assert booking.payment_status == PaymentStatus.REFUNDED
    assert booking.refund_amount == 1_000_000
    assert int(payment.status) == PaymentStatus.REFUNDED


def test_ut_bkg_08_cancel_twice_rejected(api, make_booking):
    # Test Case ID: UT-BKG-08
    # Objective: state transition CANCELLED -> cancel is invalid (HTTP 400, row unchanged)
    booking = make_booking(status=BookingStatus.CANCELLED, refund_amount=0)

    response = api.post(f"/api/bookings/{booking.id}/cancel/")

    assert response.status_code == 400
    booking.refresh_from_db()  # CheckDB
    assert booking.status == BookingStatus.CANCELLED and booking.refund_amount == 0


def test_ut_bkg_09_cancel_with_no_refund_policy(make_booking):
    # Test Case ID: UT-BKG-09
    # Objective: with a NO_REFUND policy the booking is cancelled with refund 0 (HTTP 200, not 500)
    from rest_framework.test import APIClient

    RefundPolicy.objects.create(service_type=1, name="Không hoàn",
                                policy_type=RefundPolicy.PolicyType.NO_REFUND)
    booking = make_booking(final_price=1_000_000)

    response = APIClient(raise_request_exception=False).post(f"/api/bookings/{booking.id}/cancel/")

    assert response.status_code == 200
    booking.refresh_from_db()  # CheckDB
    assert booking.status == BookingStatus.CANCELLED
    assert booking.payment_status == PaymentStatus.CANCELLED


def test_ut_bkg_10_cancel_restores_room_inventory(api, make_room):
    # Test Case ID: UT-BKG-10
    # Objective: cancelling a 2-room hotel booking returns the 2 rooms to available_rooms
    room = make_room(total=5)
    created = api.post("/api/bookings/", hotel_booking_payload(room, room_count=2), format="json")
    assert Room.objects.get(pk=room.pk).available_rooms == 3

    api.post(f"/api/bookings/{created.data['booking_id']}/cancel/")

    assert Room.objects.get(pk=room.pk).available_rooms == 5  # CheckDB
