"""Unit tests - module HOTELS (hotels/models.py, hotels/views.py).

Each test: Test Case ID comment, Arrange / Act / Assert, CheckDB assertions.
Rollback is verified automatically for every test by conftest.py.
"""
import math
from unittest import mock

import pytest

from hotels.models import Hotel, HotelImage, UserHotelInteraction
from rooms.models import Room

pytestmark = pytest.mark.django_db


def test_ut_htl_01_weighted_score_formula_persisted(hotel):
    # Test Case ID: UT-HTL-01
    # Objective: Hotel.save() stores total_weighted_score = 0.6*star + 0.3*ln(1+click) + 0.1*sentiment
    hotel.avg_star = 4.0
    hotel.total_click = 9
    hotel.total_positive, hotel.total_negative, hotel.total_neutral = 3, 1, 0
    hotel.save()

    expected = 0.6 * 4.0 + 0.3 * math.log(10) + 0.1 * ((3 - 1) / (4 + 1))
    stored = Hotel.objects.get(pk=hotel.pk).total_weighted_score  # CheckDB
    assert stored == pytest.approx(expected, rel=1e-9)


def test_ut_htl_02_sentiment_score_without_reviews_is_zero(hotel):
    # Test Case ID: UT-HTL-02
    # Objective: boundary - a hotel with no review counters has sentiment 0 (no division by zero)
    assert hotel.sentiment_score == 0
    assert hotel.click_score == 0


def test_ut_htl_03_min_price_is_cheapest_available_room(hotel, make_room):
    # Test Case ID: UT-HTL-03
    # Objective: "Giá từ" (min_price) must equal the cheapest available room price
    make_room("Standard", price=1_000_000)
    make_room("Deluxe", price=2_000_000)
    make_room("Suite", price=3_000_000)

    hotel.refresh_from_db()  # CheckDB: Room.save() recalculates the hotel row
    assert hotel.min_price == 1_000_000


def test_ut_htl_04_min_price_reset_to_zero_when_last_room_deleted(hotel, make_room):
    # Test Case ID: UT-HTL-04
    # Objective: deleting the last room resets min_price to 0 (boundary: empty room set)
    room = make_room(price=1_500_000)
    room.delete()

    hotel.refresh_from_db()  # CheckDB
    assert hotel.min_price == 0
    assert not Room.objects.filter(hotel=hotel).exists()


def test_ut_htl_05_create_hotel_with_images_persists_rows(auth_api, city, owner):
    # Test Case ID: UT-HTL-05
    # Objective: POST /api/hotels/hotels/create/ creates the hotel and its image rows
    payload = {"city": city.id, "owner": owner.id, "name": "Mường Thanh UT",
               "images": ["/media/hotel_images/1-1.jpg", "/media/hotel_images/1-2.jpg"]}

    response = auth_api.post("/api/hotels/hotels/create/", payload, format="json")

    assert response.status_code == 200
    created = Hotel.objects.get(name="Mường Thanh UT")  # CheckDB
    assert created.city_id == city.id and created.owner_id == owner.id
    assert list(created.images.values_list("image", flat=True)) == payload["images"]


def test_ut_htl_06_create_hotel_without_name_rejected(auth_api, city):
    # Test Case ID: UT-HTL-06
    # Objective: mandatory field "name" missing -> HTTP 400, no row inserted
    before = Hotel.objects.count()

    response = auth_api.post("/api/hotels/hotels/create/", {"city": city.id}, format="json")

    assert response.status_code == 400
    assert "name" in response.data["data"]
    assert Hotel.objects.count() == before  # CheckDB: nothing written


def test_ut_htl_07_create_hotel_requires_authentication(api, city):
    # Test Case ID: UT-HTL-07
    # Objective: anonymous user cannot create a hotel (HTTP 401, no row inserted)
    response = api.post("/api/hotels/hotels/create/", {"city": city.id, "name": "X"}, format="json")

    assert response.status_code == 401
    assert not Hotel.objects.filter(name="X").exists()  # CheckDB


def test_ut_htl_08_search_hotel_by_name(api, hotel):
    # Test Case ID: UT-HTL-08
    # Objective: GET /api/hotels/search/?hotel_name=Biển returns the matching hotel
    response = api.get("/api/hotels/search/", {"hotel_name": "Biển"})

    assert response.status_code == 200
    names = [h["name"] for h in response.json()["data"]]
    assert names == ["Khách sạn Biển Xanh"]


def test_ut_htl_09_interaction_upsert_updates_hotel_totals(customer, hotel):
    # Test Case ID: UT-HTL-09
    # Objective: upsert stores the user's counters and aggregates them on the hotel
    from rest_framework.test import APIClient
    from rest_framework_simplejwt.tokens import RefreshToken

    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(customer).access_token}")
    payload = {"hotel_id": hotel.id, "click_count": 4, "positive_count": 2,
               "negative_count": 1, "neutral_count": 0}

    response = client.post("/api/hotels/user-hotel-interaction/upsert/", payload, format="json")

    assert response.status_code == 200
    interaction = UserHotelInteraction.objects.get(user=customer, hotel=hotel)  # CheckDB
    assert (interaction.click_count, interaction.positive_count) == (4, 2)
    hotel.refresh_from_db()
    assert (hotel.total_click, hotel.total_positive, hotel.total_negative) == (4, 2, 1)


def test_ut_htl_10_upsert_rejects_nonexistent_hotel(customer):
    # Test Case ID: UT-HTL-10
    # Objective: invalid hotel_id must be rejected with HTTP 400/404, not crash with HTTP 500
    from rest_framework.test import APIClient
    from rest_framework_simplejwt.tokens import RefreshToken

    client = APIClient(raise_request_exception=False)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(customer).access_token}")

    try:
        response = client.post("/api/hotels/user-hotel-interaction/upsert/",
                               {"hotel_id": 999999, "click_count": 1}, format="json")
        orphan_written = UserHotelInteraction.objects.filter(hotel_id=999999).exists()  # CheckDB
    finally:
        # Remove a row with a dangling FK (if the defect wrote one) so rollback stays clean
        UserHotelInteraction.objects.filter(hotel_id=999999).delete()

    assert response.status_code in (400, 404)
    assert not orphan_written
