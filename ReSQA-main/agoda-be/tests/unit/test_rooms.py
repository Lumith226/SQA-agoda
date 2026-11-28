"""Unit tests - module ROOMS (rooms/models.py, rooms/serializers.py, rooms/views.py)."""
from datetime import timedelta

import pytest
from django.utils import timezone

from bookings.models import Booking
from rooms.models import Room, RoomBookingDetail
from rooms.serializers import RoomBookingDetailCreateSerializer
from promotions.models import RoomPromotion

from .conftest import stay_dates

pytestmark = pytest.mark.django_db


def test_ut_rom_01_zero_inventory_marks_room_unavailable(make_room):
    # Test Case ID: UT-ROM-01
    # Objective: boundary available_rooms = 0 -> Room.save() sets available = False
    room = make_room(total=3, available=0)

    assert Room.objects.get(pk=room.pk).available is False  # CheckDB


def test_ut_rom_02_expired_room_marks_room_unavailable(make_room):
    # Test Case ID: UT-ROM-02
    # Objective: a room whose end_date is in the past becomes unavailable
    room = make_room()
    room.end_date = timezone.now().date() - timedelta(days=1)
    room.save()

    assert Room.objects.get(pk=room.pk).available is False  # CheckDB


def test_ut_rom_03_decrease_inventory_never_negative(make_room):
    # Test Case ID: UT-ROM-03
    # Objective: decrease_available_rooms(5) on 2 rooms stops at 0 (lower boundary)
    room = make_room(total=2)

    room.decrease_available_rooms(5)

    stored = Room.objects.get(pk=room.pk)  # CheckDB
    assert stored.available_rooms == 0
    assert stored.available is False


def test_ut_rom_04_booking_price_is_nights_x_price_x_rooms(make_room, make_booking):
    # Test Case ID: UT-ROM-04
    # Objective: 2 nights x 1,000,000 x 2 rooms = 4,000,000; booking totals and inventory updated
    room = make_room(price=1_000_000, total=5)
    booking = make_booking(final_price=0)
    check_in, check_out = stay_dates(nights=2)

    RoomBookingDetail.objects.create(booking=booking, room=room, check_in=check_in,
                                     check_out=check_out, num_guests=2, room_count=2)

    booking.refresh_from_db()
    room.refresh_from_db()  # CheckDB on both tables
    assert (booking.total_price, booking.final_price) == (4_000_000, 4_000_000)
    assert room.available_rooms == 3


def test_ut_rom_05_active_percent_promotion_applied(make_room, make_booking, make_promotion):
    # Test Case ID: UT-ROM-05
    # Objective: an active 10% room promotion reduces 2,000,000 to 1,800,000
    room = make_room(price=1_000_000)
    RoomPromotion.objects.create(promotion=make_promotion(percent=10), room=room, discount_percent=10)
    booking = make_booking(final_price=0)
    check_in, check_out = stay_dates(nights=2)

    RoomBookingDetail.objects.create(booking=booking, room=room, check_in=check_in,
                                     check_out=check_out, num_guests=2)

    booking.refresh_from_db()  # CheckDB
    assert booking.discount_amount == pytest.approx(200_000)
    assert booking.final_price == pytest.approx(1_800_000)


def test_ut_rom_06_expired_promotion_not_applied(make_room, make_booking, make_promotion):
    # Test Case ID: UT-ROM-06
    # Objective: a promotion that ended yesterday gives no discount (state: expired)
    room = make_room(price=1_000_000)
    expired = make_promotion(percent=50, start_offset_days=-10, end_offset_days=-1)
    RoomPromotion.objects.create(promotion=expired, room=room, discount_percent=50)
    booking = make_booking(final_price=0)
    check_in, check_out = stay_dates(nights=1)

    RoomBookingDetail.objects.create(booking=booking, room=room, check_in=check_in,
                                     check_out=check_out, num_guests=1)

    booking.refresh_from_db()  # CheckDB
    assert booking.discount_amount == 0
    assert booking.final_price == 1_000_000


def test_ut_rom_07_checkout_before_checkin_rejected(make_room):
    # Test Case ID: UT-ROM-07
    # Objective: check_out <= check_in is an invalid partition and must be rejected
    room = make_room()
    check_in, _ = stay_dates()
    data = {"room": room.id, "check_in": check_in, "check_out": check_in - timedelta(days=1),
            "num_guests": 1, "room_count": 1}

    serializer = RoomBookingDetailCreateSerializer(data=data)

    assert serializer.is_valid() is False
    assert "Check-out must be after check-in" in str(serializer.errors)


def test_ut_rom_08_zero_guests_rejected(make_room):
    # Test Case ID: UT-ROM-08
    # Objective: BVA lower bound - num_guests = 0 is invalid (at least 1 guest per booking)
    room = make_room()
    check_in, check_out = stay_dates()
    data = {"room": room.id, "check_in": check_in, "check_out": check_out,
            "num_guests": 0, "room_count": 1}

    serializer = RoomBookingDetailCreateSerializer(data=data)

    assert serializer.is_valid() is False


def test_ut_rom_09_negative_price_room_rejected(auth_api, hotel):
    # Test Case ID: UT-ROM-09
    # Objective: POST /api/rooms/rooms/create/ with price_per_night = -500000 -> HTTP 400, no row
    payload = {"hotel": hotel.id, "room_type": "Âm giá", "price_per_night": -500000,
               "total_rooms": 1, "available_rooms": 1}

    response = auth_api.post("/api/rooms/rooms/create/", payload, format="json")

    assert response.status_code == 400
    assert not Room.objects.filter(room_type="Âm giá").exists()  # CheckDB


def test_ut_rom_10_anonymous_cannot_delete_room(api, make_room):
    # Test Case ID: UT-ROM-10
    # Objective: security - DELETE /api/rooms/rooms/<id>/delete/ without a token -> HTTP 401
    room = make_room()

    response = api.delete(f"/api/rooms/rooms/{room.id}/delete/")

    assert response.status_code == 401
    assert Room.objects.filter(pk=room.pk).exists()  # CheckDB: room still there
