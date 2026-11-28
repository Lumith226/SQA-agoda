"""Unit tests - HOTELS, data-driven part (UT-HTL-11 .. UT-HTL-50).

Each pytest.param row is one test case (ID in the row). CheckDB is asserted in the
test body; rollback is verified for every row by conftest.py.
"""
import math
import os
from unittest import mock

import pytest
from django.conf import settings
from rest_framework.test import APIClient

from hotels.models import Hotel, HotelImage, UserHotelInteraction
from rooms.models import Room

from .casebook import tc

pytestmark = pytest.mark.django_db


def expected_score(star, clicks, pos, neg, neu):
    """Independent re-implementation of the documented ranking formula."""
    return 0.6 * star + 0.3 * math.log(1 + clicks) + 0.1 * ((pos - neg) / (pos + neg + neu + 1))


# --------------------------------------------------------------------------- ranking formula
@pytest.mark.parametrize("star,clicks,pos,neg,neu", [
    # Test Case ID: UT-HTL-11
    tc("UT-HTL-11", "Weighted score for a new hotel (all zero)", "star 0, clicks 0, reviews 0/0/0", "score = 0", "BVA (all minimum)", 0, 0, 0, 0, 0),
    # Test Case ID: UT-HTL-12
    tc("UT-HTL-12", "Weighted score with maximum star only", "star 5, clicks 0, reviews 0", "score = 3.0", "BVA (star max)", 5, 0, 0, 0, 0),
    # Test Case ID: UT-HTL-13
    tc("UT-HTL-13", "Weighted score with clicks only", "star 0, clicks 99", "score = 0.3*ln(100)", "EP (click component)", 0, 99, 0, 0, 0),
    # Test Case ID: UT-HTL-14
    tc("UT-HTL-14", "Weighted score with only negative reviews", "star 3, reviews 0/4/0", "sentiment part negative: 1.8 - 0.1*4/5", "EP (negative sentiment)", 3, 0, 0, 4, 0),
    # Test Case ID: UT-HTL-15
    tc("UT-HTL-15", "Weighted score with mixed reviews", "star 4.5, clicks 20, reviews 6/2/2", "matches formula", "EP (mixed)", 4.5, 20, 6, 2, 2),
    # Test Case ID: UT-HTL-16
    tc("UT-HTL-16", "Weighted score with a very large click count", "star 4, clicks 1,000,000", "matches formula (no overflow)", "BVA (large value)", 4, 1_000_000, 10, 0, 0),
])
def test_weighted_score_table(hotel, star, clicks, pos, neg, neu):
    hotel.avg_star, hotel.total_click = star, clicks
    hotel.total_positive, hotel.total_negative, hotel.total_neutral = pos, neg, neu
    hotel.save()
    assert Hotel.objects.get(pk=hotel.pk).total_weighted_score == pytest.approx(expected_score(star, clicks, pos, neg, neu))


@pytest.mark.parametrize("pos,neg,neu,expected", [
    # Test Case ID: UT-HTL-17
    tc("UT-HTL-17", "Sentiment score, positive only", "reviews 3/0/0", "0.75", "EP (positive)", 3, 0, 0, 0.75),
    # Test Case ID: UT-HTL-18
    tc("UT-HTL-18", "Sentiment score, negative only", "reviews 0/3/0", "-0.75", "EP (negative)", 0, 3, 0, -0.75),
    # Test Case ID: UT-HTL-19
    tc("UT-HTL-19", "Sentiment score, neutral only", "reviews 0/0/4", "0", "EP (neutral)", 0, 0, 4, 0.0),
    # Test Case ID: UT-HTL-20
    tc("UT-HTL-20", "Sentiment score, balanced", "reviews 2/2/1", "0", "EP (balanced)", 2, 2, 1, 0.0),
])
def test_sentiment_score_table(hotel, pos, neg, neu, expected):
    hotel.total_positive, hotel.total_negative, hotel.total_neutral = pos, neg, neu
    assert hotel.sentiment_score == pytest.approx(expected)


# --------------------------------------------------------------------------- min_price ("Giá từ")
@pytest.mark.parametrize("prices,available,expected", [
    # Test Case ID: UT-HTL-21
    tc("UT-HTL-21", "min_price ignores an unavailable cheaper room", "rooms 500k (0 left), 1M, 2M", "min_price = 1,000,000", "Decision table", [500_000, 1_000_000, 2_000_000], [0, 5, 5], 1_000_000),
    # Test Case ID: UT-HTL-22
    tc("UT-HTL-22", "min_price with a single room", "rooms 1.2M", "min_price = 1,200,000", "BVA (one room)", [1_200_000], [5], 1_200_000),
    # Test Case ID: UT-HTL-23
    tc("UT-HTL-23", "min_price with equal prices", "rooms 900k, 900k", "min_price = 900,000", "EP (equal values)", [900_000, 900_000], [5, 5], 900_000),
    # Test Case ID: UT-HTL-24
    tc("UT-HTL-24", "min_price with a two-price spread", "rooms 1M, 3M", "min_price = 1,000,000", "EP", [1_000_000, 3_000_000], [5, 5], 1_000_000),
    # Test Case ID: UT-HTL-25
    tc("UT-HTL-25", "min_price when every room is sold out", "rooms 1M (0 left), 2M (0 left)", "min_price = 0", "BVA (no available room)", [1_000_000, 2_000_000], [0, 0], 0),
])
def test_min_price_table(hotel, make_room, prices, available, expected):
    for price, left in zip(prices, available):
        make_room(price=price, total=5, available=left)
    hotel.refresh_from_db()  # CheckDB
    assert hotel.min_price == expected


# --------------------------------------------------------------------------- create validation
def create_payload(city_obj, owner_obj, **override):
    payload = {"city": city_obj.id, "owner": owner_obj.id, "name": "Khách sạn UT", "avg_star": 4}
    payload.update(override)
    return payload


@pytest.mark.parametrize("override,status", [
    # Test Case ID: UT-HTL-26
    tc("UT-HTL-26", "Hotel name exactly 255 characters", "name = 'A' x 255", "HTTP 200, row stored", "BVA (max length)", {"name": "A" * 255}, 200),
    # Test Case ID: UT-HTL-27
    tc("UT-HTL-27", "Hotel name 256 characters", "name = 'A' x 256", "HTTP 400, no row", "BVA (max + 1)", {"name": "A" * 256}, 400),
    # Test Case ID: UT-HTL-28
    tc("UT-HTL-28", "Hotel with non-existing city", "city = 999999", "HTTP 400, no row", "Negative (invalid FK)", {"city": 999999}, 400),
    # Test Case ID: UT-HTL-29
    tc("UT-HTL-29", "Hotel star rating above 5", "avg_star = 6", "HTTP 400, no row", "BVA (star > 5)", {"avg_star": 6}, 400),
    # Test Case ID: UT-HTL-30
    tc("UT-HTL-30", "Hotel star rating below 0", "avg_star = -1", "HTTP 400, no row", "BVA (star < 0)", {"avg_star": -1}, 400),
    # Test Case ID: UT-HTL-31
    tc("UT-HTL-31", "Hotel latitude outside [-90, 90]", "lat = 200", "HTTP 400, no row", "BVA (latitude range)", {"lat": 200}, 400),
])
def test_create_hotel_validation(auth_api, city, owner, override, status):
    before = Hotel.objects.count()
    response = auth_api.post("/api/hotels/hotels/create/", create_payload(city, owner, **override), format="json")
    assert response.status_code == status
    assert Hotel.objects.count() == before + (1 if status == 200 else 0)  # CheckDB


@pytest.mark.parametrize("header", [
    # Test Case ID: UT-HTL-32
    tc("UT-HTL-32", "Create hotel with a malformed JWT", "Authorization: Bearer not.a.token", "HTTP 401, no row", "Negative (security)", "Bearer not.a.token"),
])
def test_create_hotel_bad_token(city, owner, header):
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=header)
    response = client.post("/api/hotels/hotels/create/", create_payload(city, owner), format="json")
    assert response.status_code == 401
    assert Hotel.objects.count() == 0  # CheckDB


# --------------------------------------------------------------------------- list / detail
@pytest.fixture
def two_cities(city, owner):
    from cities.models import City
    other = City.objects.create(name="Hà Nội", country=city.country)
    a = Hotel.objects.create(city=city, owner=owner, name="Lotus Đà Nẵng")
    b = Hotel.objects.create(city=other, owner=owner, name="Harbor Hà Nội")
    return {"a": a, "b": b, "city_a": city, "city_b": other}


@pytest.mark.parametrize("query,expected_names", [
    # Test Case ID: UT-HTL-33
    tc("UT-HTL-33", "List filter by name", "?name=Lotus", "['Lotus Đà Nẵng']", "EP (match)", "name=Lotus", ["Lotus Đà Nẵng"]),
    # Test Case ID: UT-HTL-34
    tc("UT-HTL-34", "List filter by name with no match", "?name=XYZ", "[]", "EP (no match)", "name=XYZ", []),
    # Test Case ID: UT-HTL-35
    tc("UT-HTL-35", "List page 2 with 1 item per page", "?pageSize=1&current=2", "exactly 1 item, different from page 1", "BVA (paging)", "pageSize=1&current=2", None),
])
def test_hotel_list_filters(api, two_cities, query, expected_names):
    response = api.get(f"/api/hotels/hotels/?{query}")
    assert response.status_code == 200
    names = [h["name"] for h in response.json()["data"]]
    if expected_names is None:
        first = [h["name"] for h in api.get("/api/hotels/hotels/?pageSize=1&current=1").json()["data"]]
        assert len(names) == 1 and names != first
    else:
        assert names == expected_names


@pytest.mark.parametrize("which", [
    # Test Case ID: UT-HTL-36
    tc("UT-HTL-36", "List filter by city id", "?cityId=<Đà Nẵng>", "only hotels of that city", "EP (FK filter)", "a"),
    # Test Case ID: UT-HTL-37
    tc("UT-HTL-37", "List filter by the other city id", "?cityId=<Hà Nội>", "only hotels of that city", "EP (FK filter)", "b"),
])
def test_hotel_list_city_filter(api, two_cities, which):
    city = two_cities[f"city_{which}"]
    names = [h["name"] for h in api.get(f"/api/hotels/hotels/?cityId={city.id}").json()["data"]]
    assert names == [two_cities[which].name]


# --------------------------------------------------------------------------- update / delete
@pytest.mark.parametrize("client_kind,body,status,expected_name", [
    # Test Case ID: UT-HTL-38
    tc("UT-HTL-38", "Owner renames a hotel", "PATCH name='Mới' with JWT", "HTTP 200, name stored", "Positive + CheckDB", "auth", {"name": "Mới"}, 200, "Mới"),
    # Test Case ID: UT-HTL-39
    tc("UT-HTL-39", "Rename with an invalid city is rejected atomically", "PATCH city=999999, name='X'", "HTTP 400, name unchanged", "Negative (invalid FK)", "auth", {"city": 999999, "name": "X"}, 400, "Khách sạn Biển Xanh"),
    # Test Case ID: UT-HTL-40
    tc("UT-HTL-40", "Anonymous user cannot rename a hotel", "PATCH without token", "HTTP 401, name unchanged", "Negative (security)", "anon", {"name": "Hack"}, 401, "Khách sạn Biển Xanh"),
])
def test_hotel_update_not_image(auth_api, api, hotel, client_kind, body, status, expected_name):
    client = auth_api if client_kind == "auth" else api
    response = client.patch(f"/api/hotels/hotels/{hotel.id}/update/not-image/", body, format="json")
    assert response.status_code == status
    assert Hotel.objects.get(pk=hotel.pk).name == expected_name  # CheckDB


@pytest.mark.parametrize("images", [
    # Test Case ID: UT-HTL-41
    tc("UT-HTL-41", "Update with images replaces the old image list", "PUT images=['/media/new.jpg']", "exactly 1 image '/media/new.jpg'", "Positive + CheckDB", ["/media/new.jpg"]),
])
def test_hotel_update_replaces_images(auth_api, hotel, images):
    HotelImage.objects.create(hotel=hotel, image="/media/old.jpg")
    response = auth_api.patch(f"/api/hotels/hotels/{hotel.id}/update/", {"name": hotel.name, "images": images}, format="json")
    assert response.status_code == 200
    assert list(hotel.images.values_list("image", flat=True)) == images  # CheckDB


@pytest.mark.parametrize("client_kind,hotel_id,status,remaining", [
    # Test Case ID: UT-HTL-42
    tc("UT-HTL-42", "Owner deletes a hotel and its rooms", "DELETE own hotel with JWT", "HTTP 204; hotel and rooms removed", "Positive + cascade CheckDB", "auth", None, 204, 0),
    # Test Case ID: UT-HTL-43
    tc("UT-HTL-43", "Anonymous delete is refused", "DELETE without token", "HTTP 401; hotel kept", "Negative (security)", "anon", None, 401, 1),
    # Test Case ID: UT-HTL-44
    tc("UT-HTL-44", "Delete a non-existing hotel", "DELETE id 999999", "HTTP 404; hotel kept", "Negative (invalid id)", "auth", 999999, 404, 1),
])
def test_hotel_delete(auth_api, api, hotel, make_room, client_kind, hotel_id, status, remaining):
    make_room()
    client = auth_api if client_kind == "auth" else api
    response = client.delete(f"/api/hotels/hotels/{hotel_id or hotel.id}/delete/")
    assert response.status_code == status
    assert Hotel.objects.count() == remaining  # CheckDB
    assert Room.objects.count() == remaining


@pytest.mark.parametrize("stored_path,expected_file", [
    # Test Case ID: UT-HTL-45
    tc("UT-HTL-45", "Delete a hotel image under hotel_images", "image='/media/hotel_images/a.jpg'", "file MEDIA_ROOT/hotel_images/a.jpg removed; row deleted; hotel kept", "Positive + mock FS", "/media/hotel_images/a.jpg", "hotel_images/a.jpg"),
    # Test Case ID: UT-HTL-46
    tc("UT-HTL-46", "Delete a hotel image under images/", "image='/media/images/a.jpg'", "file MEDIA_ROOT/images/a.jpg removed; row deleted", "EP (path prefix)", "/media/images/a.jpg", "images/a.jpg"),
])
def test_hotel_image_delete(auth_api, hotel, stored_path, expected_file):
    image = HotelImage.objects.create(hotel=hotel, image=stored_path)
    with mock.patch("hotels.views.os.path.exists", return_value=True), \
         mock.patch("hotels.views.os.remove") as remove:
        response = auth_api.delete(f"/api/hotels/hotel-images/{image.id}/delete/")
    assert response.status_code == 204
    assert not HotelImage.objects.filter(pk=image.pk).exists() and Hotel.objects.filter(pk=hotel.pk).exists()  # CheckDB
    remove.assert_called_once_with(os.path.join(settings.MEDIA_ROOT, expected_file))


@pytest.mark.parametrize("which,expected", [
    # Test Case ID: UT-HTL-47
    tc("UT-HTL-47", "Hotels by city returns that city's hotels", "GET by-city/<Đà Nẵng>/", "['Lotus Đà Nẵng']", "EP (FK filter)", "a", ["Lotus Đà Nẵng"]),
    # Test Case ID: UT-HTL-48
    tc("UT-HTL-48", "Hotels by an unknown city", "GET by-city/999999/", "empty list", "EP (no match)", None, []),
])
def test_hotels_by_city(api, two_cities, which, expected):
    city_id = two_cities[f"city_{which}"].id if which else 999999
    response = api.get(f"/api/hotels/by-city/{city_id}/")
    assert response.status_code == 200
    assert [h["name"] for h in response.json()["data"]] == expected


# --------------------------------------------------------------------------- interaction upsert
def customer_client(customer):
    from rest_framework_simplejwt.tokens import RefreshToken
    client = APIClient(raise_request_exception=False)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(customer).access_token}")
    return client


@pytest.mark.parametrize("calls", [
    # Test Case ID: UT-HTL-49
    tc("UT-HTL-49", "Second upsert updates the same row (no duplicate)", "upsert click 2 then click 7", "1 row with click_count 7; hotel total_click 7", "State (create -> update)", [2, 7]),
])
def test_upsert_twice_single_row(customer, hotel, calls):
    client = customer_client(customer)
    for clicks in calls:
        client.post("/api/hotels/user-hotel-interaction/upsert/", {"hotel_id": hotel.id, "click_count": clicks}, format="json")
    rows = UserHotelInteraction.objects.filter(user=customer, hotel=hotel)
    assert rows.count() == 1 and rows.first().click_count == calls[-1]  # CheckDB
    hotel.refresh_from_db()
    assert hotel.total_click == calls[-1]


@pytest.mark.parametrize("clicks", [
    # Test Case ID: UT-HTL-50
    tc("UT-HTL-50", "Negative click count is rejected", "click_count = -5", "HTTP 400; no interaction row", "BVA (negative counter)", -5),
])
def test_upsert_negative_counter(customer, hotel, clicks):
    client = customer_client(customer)
    response = client.post("/api/hotels/user-hotel-interaction/upsert/", {"hotel_id": hotel.id, "click_count": clicks}, format="json")
    assert response.status_code == 400
    assert not UserHotelInteraction.objects.filter(hotel=hotel).exists()  # CheckDB
