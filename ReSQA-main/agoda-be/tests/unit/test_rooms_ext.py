"""Unit tests - ROOMS, data-driven part (UT-ROM-11 .. UT-ROM-50)."""
from datetime import timedelta

import pytest
from django.utils import timezone

from bookings.constants.booking_status import BookingStatus
from promotions.models import RoomPromotion
from rooms.models import Room, RoomAmenity, RoomBookingDetail, RoomImage
from rooms.serializers import RoomBookingDetailCreateSerializer

from .casebook import tc
from .conftest import stay_dates

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("adults,children,expected", [
    # Test Case ID: UT-ROM-11
    tc("UT-ROM-11", "Capacity = adults + children", "adults 2, children 1", "capacity 3", "EP", 2, 1, 3),
    # Test Case ID: UT-ROM-12
    tc("UT-ROM-12", "Capacity with no children", "adults 1, children 0", "capacity 1", "BVA (children 0)", 1, 0, 1),
    # Test Case ID: UT-ROM-13
    tc("UT-ROM-13", "Capacity of a family room", "adults 4, children 2", "capacity 6", "EP", 4, 2, 6),
])
def test_capacity_table(make_room, adults, children, expected):
    assert make_room(adults=adults, children=children).capacity == expected


@pytest.mark.parametrize("available,end_offset,expected", [
    # Test Case ID: UT-ROM-14
    tc("UT-ROM-14", "Room with stock and future end date", "available 3, end +30 days", "available = True", "Decision table R1", 3, 30, True),
    # Test Case ID: UT-ROM-15
    tc("UT-ROM-15", "Room with no stock and future end date", "available 0, end +30 days", "available = False", "Decision table R2", 0, 30, False),
    # Test Case ID: UT-ROM-16
    tc("UT-ROM-16", "Room with stock but expired", "available 3, end -1 day", "available = False", "Decision table R3", 3, -1, False),
    # Test Case ID: UT-ROM-17
    tc("UT-ROM-17", "Room with stock and no end date", "available 3, end None", "available = True", "Decision table R4", 3, None, True),
])
def test_availability_decision_table(make_room, available, end_offset, expected):
    room = make_room(total=5, available=available)
    room.end_date = None if end_offset is None else timezone.now().date() + timedelta(days=end_offset)
    room.save()
    assert Room.objects.get(pk=room.pk).available is expected  # CheckDB


@pytest.mark.parametrize("start,num,expected", [
    # Test Case ID: UT-ROM-18
    tc("UT-ROM-18", "Decrease stock by 1", "stock 5, decrease 1", "stock 4", "EP", 5, 1, 4),
    # Test Case ID: UT-ROM-19
    tc("UT-ROM-19", "Decrease stock to exactly 0", "stock 5, decrease 5", "stock 0, unavailable", "BVA (to zero)", 5, 5, 0),
    # Test Case ID: UT-ROM-20
    tc("UT-ROM-20", "Decrease by 0 keeps stock", "stock 1, decrease 0", "stock 1", "BVA (zero)", 1, 0, 1),
])
def test_decrease_stock_table(make_room, start, num, expected):
    room = make_room(total=start)
    room.decrease_available_rooms(num)
    assert Room.objects.get(pk=room.pk).available_rooms == expected  # CheckDB


@pytest.mark.parametrize("nights,count,stay_type,expected", [
    # Test Case ID: UT-ROM-21
    tc("UT-ROM-21", "Price for 1 night", "1,000,000 x 1 night x 1 room", "1,000,000", "BVA (min nights)", 1, 1, "overnight", 1_000_000),
    # Test Case ID: UT-ROM-22
    tc("UT-ROM-22", "Price for 3 nights", "1,000,000 x 3 x 1", "3,000,000", "EP", 3, 1, "overnight", 3_000_000),
    # Test Case ID: UT-ROM-23
    tc("UT-ROM-23", "Price for 7 nights", "1,000,000 x 7 x 1", "7,000,000", "EP", 7, 1, "overnight", 7_000_000),
    # Test Case ID: UT-ROM-24
    tc("UT-ROM-24", "Price for 3 nights x 2 rooms", "1,000,000 x 3 x 2", "6,000,000", "EP (multi-room)", 3, 2, "overnight", 6_000_000),
    # Test Case ID: UT-ROM-25
    tc("UT-ROM-25", "Day-use price ignores nights", "day-use 400,000 x 2 rooms", "800,000", "Decision (stay type)", 1, 2, "dayuse", 800_000),
])
def test_price_table(make_room, make_booking, nights, count, stay_type, expected):
    room = make_room(price=1_000_000, total=5, stay_type=stay_type, price_per_day=400_000)
    booking = make_booking(final_price=0)
    check_in, check_out = stay_dates(nights=nights)
    RoomBookingDetail.objects.create(booking=booking, room=room, check_in=check_in, check_out=check_out,
                                     num_guests=1, room_count=count)
    booking.refresh_from_db()  # CheckDB
    assert booking.total_price == expected and booking.final_price == expected


@pytest.mark.parametrize("percent,amount,start_off,expected_final", [
    # Test Case ID: UT-ROM-26
    tc("UT-ROM-26", "Fixed-amount promotion", "amount 100,000 on 1,000,000", "final 900,000", "EP (amount only)", 0, 100_000, -1, 900_000),
    # Test Case ID: UT-ROM-27
    tc("UT-ROM-27", "Fixed amount larger than the price", "amount 5,000,000 on 1,000,000", "final 0 (never negative)", "BVA (cap at price)", 0, 5_000_000, -1, 0),
    # Test Case ID: UT-ROM-28
    tc("UT-ROM-28", "100 % promotion", "percent 100", "final 0", "BVA (percent max)", 100, 0, -1, 0),
    # Test Case ID: UT-ROM-29
    tc("UT-ROM-29", "Promotion that starts tomorrow", "percent 30, start +1 day", "final 1,000,000 (not yet active)", "State (not started)", 30, 0, 1, 1_000_000),
])
def test_promotion_price_table(make_room, make_booking, make_promotion, percent, amount, start_off, expected_final):
    room = make_room(price=1_000_000)
    RoomPromotion.objects.create(promotion=make_promotion(percent=percent, amount=amount, start_offset_days=start_off),
                                 room=room, discount_percent=percent, discount_amount=amount)
    booking = make_booking(final_price=0)
    check_in, check_out = stay_dates(nights=1)
    RoomBookingDetail.objects.create(booking=booking, room=room, check_in=check_in, check_out=check_out, num_guests=1)
    booking.refresh_from_db()  # CheckDB
    assert booking.final_price == expected_final


def detail_data(room, **override):
    check_in, check_out = stay_dates()
    data = {"room": room.id, "check_in": check_in, "check_out": check_out, "num_guests": 2, "room_count": 1}
    data.update(override)
    return data


@pytest.mark.parametrize("override,valid", [
    # Test Case ID: UT-ROM-30
    tc("UT-ROM-30", "Check-in in the past", "check_in = now - 1 day", "invalid: 'Check-in cannot be in the past'", "EP (past date)", {"check_in": "past"}, False),
    # Test Case ID: UT-ROM-31
    tc("UT-ROM-31", "Guests exactly equal to capacity", "num_guests 3, capacity 2+1", "valid", "BVA (= capacity)", {"num_guests": 3}, True),
    # Test Case ID: UT-ROM-32
    tc("UT-ROM-32", "Guests capacity + 1", "num_guests 4, capacity 3", "invalid", "BVA (capacity + 1)", {"num_guests": 4}, False),
    # Test Case ID: UT-ROM-33
    tc("UT-ROM-33", "room_count equal to stock", "room_count 5, stock 5", "valid", "BVA (= stock)", {"room_count": 5}, True),
    # Test Case ID: UT-ROM-34
    tc("UT-ROM-34", "room_count stock + 1", "room_count 6, stock 5", "invalid 'Only 5 rooms available'", "BVA (stock + 1)", {"room_count": 6}, False),
    # Test Case ID: UT-ROM-35
    tc("UT-ROM-35", "room_count = 0", "room_count 0", "invalid (at least 1 room)", "BVA (zero)", {"room_count": 0}, False),
    # Test Case ID: UT-ROM-36
    tc("UT-ROM-36", "Negative guests", "num_guests -1", "invalid", "BVA (negative)", {"num_guests": -1}, False),
])
def test_booking_detail_validation(make_room, override, valid):
    room = make_room(total=5)
    if override.get("check_in") == "past":
        override = {"check_in": timezone.now() - timedelta(days=1)}
    assert RoomBookingDetailCreateSerializer(data=detail_data(room, **override)).is_valid() is valid


@pytest.mark.parametrize("existing_status,valid", [
    # Test Case ID: UT-ROM-37
    tc("UT-ROM-37", "Overlapping active booking fills the only room", "total 1; PENDING booking same dates", "invalid 'Room not available'", "Decision (overlap)", BookingStatus.PENDING, False),
    # Test Case ID: UT-ROM-38
    tc("UT-ROM-38", "Overlapping CANCELLED booking is ignored", "total 1; CANCELLED booking same dates", "valid (room free again)", "Decision (cancelled ignored)", BookingStatus.CANCELLED, True),
])
def test_overlap_rule(make_room, make_booking, existing_status, valid):
    room = make_room(total=1)
    check_in, check_out = stay_dates()
    RoomBookingDetail.objects.create(booking=make_booking(status=existing_status), room=room,
                                     check_in=check_in, check_out=check_out, num_guests=1)
    room.refresh_from_db()
    assert RoomBookingDetailCreateSerializer(data=detail_data(room, num_guests=1)).is_valid() is valid


def room_payload(hotel_obj, **override):
    payload = {"hotel": hotel_obj.id, "room_type": "UT Room", "price_per_night": 900_000, "total_rooms": 3,
               "available_rooms": 3, "adults_capacity": 2}
    payload.update(override)
    return payload


@pytest.mark.parametrize("override,status", [
    # Test Case ID: UT-ROM-39
    tc("UT-ROM-39", "Create room without room_type", "room_type missing", "HTTP 400, no row", "Negative (mandatory)", {"room_type": None}, 400),
    # Test Case ID: UT-ROM-40
    tc("UT-ROM-40", "Create room for a non-existing hotel", "hotel 999999", "HTTP 400, no row", "Negative (invalid FK)", {"hotel": 999999}, 400),
    # Test Case ID: UT-ROM-41
    tc("UT-ROM-41", "Create room with text price", "price_per_night 'abc'", "HTTP 400, no row", "EP (type)", {"price_per_night": "abc"}, 400),
    # Test Case ID: UT-ROM-42
    tc("UT-ROM-42", "Create room for 0 adults", "adults_capacity 0", "HTTP 400, no row", "BVA (adults 0)", {"adults_capacity": 0}, 400),
    # Test Case ID: UT-ROM-43
    tc("UT-ROM-43", "Create room with available > total", "total 2, available 5", "HTTP 400, no row", "Decision (stock rule)", {"total_rooms": 2, "available_rooms": 5}, 400),
])
def test_create_room_validation(auth_api, hotel, override, status):
    payload = {k: v for k, v in room_payload(hotel, **override).items() if v is not None}
    response = auth_api.post("/api/rooms/rooms/create/", payload, format="json")
    assert response.status_code == status
    assert Room.objects.count() == 0  # CheckDB


@pytest.mark.parametrize("amenities", [
    # Test Case ID: UT-ROM-44
    tc("UT-ROM-44", "Create room with amenities and default dates", "amenities_data [WiFi, Minibar]; no dates", "HTTP 200; 2 amenity rows; start = today; end = today + 365", "Positive + CheckDB", [{"name": "WiFi"}, {"name": "Minibar"}]),
])
def test_create_room_with_amenities(auth_api, hotel, amenities):
    response = auth_api.post("/api/rooms/rooms/create/", room_payload(hotel, amenities_data=amenities), format="json")
    assert response.status_code == 200
    room = Room.objects.get(room_type="UT Room")  # CheckDB
    assert sorted(RoomAmenity.objects.filter(room=room).values_list("name", flat=True)) == ["Minibar", "WiFi"]
    today = timezone.now().date()
    assert room.start_date == today and room.end_date == today + timedelta(days=365)


@pytest.mark.parametrize("body,expected_images", [
    # Test Case ID: UT-ROM-45
    tc("UT-ROM-45", "Update room with new images", "PATCH images ['/media/n.jpg']", "images = ['/media/n.jpg']", "Positive + CheckDB", {"images": ["/media/n.jpg"]}, ["/media/n.jpg"]),
    # Test Case ID: UT-ROM-46
    tc("UT-ROM-46", "Update only the room type keeps images", "PATCH room_type only", "image '/media/old.jpg' kept", "EP (partial update)", {"room_type": "Suite"}, ["/media/old.jpg"]),
])
def test_room_update_images(auth_api, make_room, body, expected_images):
    room = make_room()
    RoomImage.objects.create(room=room, image="/media/old.jpg")
    response = auth_api.patch(f"/api/rooms/rooms/{room.id}/update/", body, format="json")
    assert response.status_code == 200
    assert list(RoomImage.objects.filter(room=room).values_list("image", flat=True)) == expected_images  # CheckDB


@pytest.mark.parametrize("new_price", [
    # Test Case ID: UT-ROM-47
    tc("UT-ROM-47", "Price update refreshes hotel 'Giá từ'", "rooms 1M and 2M; PATCH 2M room to 500k", "hotel.min_price = 500,000", "Positive + CheckDB", 500_000),
])
def test_price_update_refreshes_hotel(auth_api, hotel, make_room, new_price):
    make_room("A", price=1_000_000)
    room = make_room("B", price=2_000_000)
    auth_api.patch(f"/api/rooms/rooms/{room.id}/update/", {"price_per_night": new_price, "images": []}, format="json")
    hotel.refresh_from_db()  # CheckDB
    assert hotel.min_price == new_price


@pytest.mark.parametrize("url,expected_types", [
    # Test Case ID: UT-ROM-48
    tc("UT-ROM-48", "Public room list hides sold-out rooms", "GET rooms/?hotel_id=<id>", "['Open'] only", "EP (availability)", "/api/rooms/rooms/?hotel_id={h}", ["Open"]),
    # Test Case ID: UT-ROM-49
    tc("UT-ROM-49", "Admin room list shows sold-out rooms", "GET rooms-admin/?hotel_id=<id>", "['Open', 'Sold out']", "EP (admin view)", "/api/rooms/rooms-admin/?hotel_id={h}", ["Open", "Sold out"]),
])
def test_room_lists(api, hotel, make_room, url, expected_types):
    make_room("Open")
    make_room("Sold out", available=0)
    data = api.get(url.format(h=hotel.id)).json()["data"]
    assert sorted(r["room_type"] for r in data) == expected_types


@pytest.mark.parametrize("room_id", [
    # Test Case ID: UT-ROM-50
    tc("UT-ROM-50", "Room detail with a non-existing id", "GET rooms/999999/", "HTTP 404 Not Found", "Negative (invalid id)", 999999),
])
def test_room_detail_not_found(api, room_id):
    assert api.get(f"/api/rooms/rooms/{room_id}/").status_code == 404
