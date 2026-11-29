"""Unit tests - module PROMOTIONS (promotions/models.py, serializers.py, views.py)."""
from datetime import timedelta

import pytest
from django.utils import timezone

from promotions.models import Promotion, PromotionType, RoomPromotion
from rooms.models import RoomBookingDetail

from .conftest import stay_dates

pytestmark = pytest.mark.django_db

URL = "/api/promotions/create-details/"


def promo_payload(rooms, **overrides):
    now = timezone.now()
    payload = {"type": "hotel", "title": "Giảm giá mùa đông", "discount_percent": 20,
               "discount_amount": 0, "start_date": (now - timedelta(days=1)).isoformat(),
               "end_date": (now + timedelta(days=30)).isoformat(), "rooms": rooms}
    payload.update(overrides)
    return payload

# Code under test: promotions/views.py::PromotionCreateView.create
def test_ut_prm_01_create_hotel_promotion_with_rooms(admin_api, make_room):
    # Test Case ID: UT-PRM-01
    # Objective: POST create-details (type=hotel) creates 1 Promotion + 1 RoomPromotion per room
    room_a, room_b = make_room("Deluxe"), make_room("Suite")

    response = admin_api.post(URL, promo_payload([{"id": room_a.id}, {"id": room_b.id}]), format="json")

    assert response.status_code == 201
    promotion = Promotion.objects.get(title="Giảm giá mùa đông")  # CheckDB
    assert promotion.promotion_type == PromotionType.HOTEL
    assert set(RoomPromotion.objects.filter(promotion=promotion)
               .values_list("room_id", flat=True)) == {room_a.id, room_b.id}

# Code under test: promotions/views.py::PromotionCreateView.create
def test_ut_prm_02_percent_only_promotion_accepted(admin_api, make_room):
    # Test Case ID: UT-PRM-02
    # Objective: discount_amount is optional - a percent-only promotion is created (HTTP 201, not 500)
    from rest_framework.test import APIClient

    payload = promo_payload([{"id": make_room().id}])
    payload.pop("discount_amount")

    admin_api.raise_request_exception = False
    response = admin_api.post(URL, payload, format="json")

    assert response.status_code == 201
    assert Promotion.objects.filter(title="Giảm giá mùa đông").count() == 1  # CheckDB

# Code under test: promotions/views.py::PromotionCreateView.create
def test_ut_prm_03_hotel_promotion_without_rooms_rejected(admin_api):
    # Test Case ID: UT-PRM-03
    # Objective: type=hotel with empty rooms list -> HTTP 400, no Promotion row
    response = admin_api.post(URL, promo_payload([]), format="json")

    assert response.status_code == 400
    assert "rooms is required" in str(response.data)
    assert Promotion.objects.count() == 0  # CheckDB

# Code under test: promotions/views.py::PromotionCreateView.create
def test_ut_prm_04_end_date_before_start_date_rejected(admin_api, make_room):
    # Test Case ID: UT-PRM-04
    # Objective: end_date earlier than start_date is invalid -> HTTP 400, no row
    now = timezone.now()
    payload = promo_payload([{"id": make_room().id}], start_date=now.isoformat(),
                            end_date=(now - timedelta(days=5)).isoformat())

    response = admin_api.post(URL, payload, format="json")

    assert response.status_code == 400
    assert Promotion.objects.count() == 0  # CheckDB

# Code under test: promotions/views.py::PromotionCreateView.create
def test_ut_prm_05_discount_percent_above_100_rejected(admin_api, make_room):
    # Test Case ID: UT-PRM-05
    # Objective: BVA - discount_percent = 101 is outside [0, 100] -> HTTP 400, no row
    response = admin_api.post(URL, promo_payload([{"id": make_room().id}], discount_percent=101),
                        format="json")

    assert response.status_code == 400
    assert Promotion.objects.count() == 0  # CheckDB

# Code under test: promotions/views.py::PromotionCreateView.create
def test_ut_prm_06_unknown_promotion_type_rejected(admin_api):
    # Test Case ID: UT-PRM-06
    # Objective: type outside {hotel, flight, activity, car} -> HTTP 400
    response = admin_api.post(URL, promo_payload([], type="boat"), format="json")

    assert response.status_code == 400
    assert "type" in response.data
    assert Promotion.objects.count() == 0  # CheckDB

# Code under test: promotions/views.py::PromotionCreateView.create
def test_ut_prm_07_unknown_room_leaves_no_orphan_promotion(admin_api):
    # Test Case ID: UT-PRM-07
    # Objective: every room id is invalid -> HTTP 400 AND the Promotion header is not kept
    response = admin_api.post(URL, promo_payload([{"id": 999999}]), format="json")

    assert response.status_code == 400
    assert Promotion.objects.count() == 0  # CheckDB: must be atomic

# Code under test: rooms/models.py::Room.get_active_promotion
def test_ut_prm_08_best_active_promotion_selected(make_room, make_promotion):
    # Test Case ID: UT-PRM-08
    # Objective: among active promotions the highest percent wins (10% vs 25% -> 25%)
    room = make_room()
    RoomPromotion.objects.create(promotion=make_promotion(percent=10, title="10%"), room=room,
                                 discount_percent=10)
    RoomPromotion.objects.create(promotion=make_promotion(percent=25, title="25%"), room=room,
                                 discount_percent=25)

    best = room.get_active_promotion()

    assert best["title"] == "25%" and best["discount_percent"] == 25

# Code under test: rooms/models.py::Room.get_active_promotion
def test_ut_prm_09_inactive_promotion_ignored(make_room, make_promotion):
    # Test Case ID: UT-PRM-09
    # Objective: a promotion with is_active = False is never applied
    room = make_room()
    RoomPromotion.objects.create(promotion=make_promotion(percent=30, is_active=False), room=room,
                                 discount_percent=30)

    assert room.get_active_promotion() is None

# Code under test: rooms/models.py::RoomBookingDetail.save
def test_ut_prm_10_percent_discount_capped_by_amount(make_room, make_booking, make_promotion):
    # Test Case ID: UT-PRM-10
    # Objective: 50% of 2,000,000 = 1,000,000 but capped at 300,000 -> final 1,700,000
    room = make_room(price=1_000_000)
    RoomPromotion.objects.create(promotion=make_promotion(percent=50, amount=300_000), room=room,
                                 discount_percent=50, discount_amount=300_000)
    booking = make_booking(final_price=0)
    check_in, check_out = stay_dates(nights=2)

    RoomBookingDetail.objects.create(booking=booking, room=room, check_in=check_in,
                                     check_out=check_out, num_guests=1)

    booking.refresh_from_db()  # CheckDB
    assert booking.discount_amount == 300_000
    assert booking.final_price == 1_700_000
