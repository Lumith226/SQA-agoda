"""Unit tests - PROMOTIONS, data-driven part (UT-PRM-11 .. UT-PRM-50)."""
from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from promotions.models import (ActivityPromotion, CarPromotion, FlightPromotion, Promotion, PromotionType,
                               RoomPromotion)
from rooms.models import RoomBookingDetail

from .casebook import tc
from .conftest import stay_dates

pytestmark = pytest.mark.django_db
URL = "/api/promotions/create-details/"
NOW = timezone.now()


def payload(**override):
    body = {"type": "hotel", "title": "KM UT", "discount_percent": 20, "discount_amount": 0,
            "start_date": (NOW - timedelta(days=1)).isoformat(), "end_date": (NOW + timedelta(days=30)).isoformat()}
    body.update(override)
    return {k: v for k, v in body.items() if v is not None}


@pytest.fixture
def services(city, customer):
    """One flight, one activity date and one car to attach promotions to."""
    from activities.models import Activity, ActivityDate, ActivityPackage
    from airlines.models import Airline
    from cars.models import Car
    from flights.models import Flight
    flight = Flight.objects.create(airline=Airline.objects.create(name="VN UT", code="VU"), base_price=1_000_000)
    act = Activity.objects.create(name="Tour", city=city, total_time=3)
    date = ActivityDate.objects.create(activity_package=ActivityPackage.objects.create(activity=act, name="P"),
                                       price_adult=100_000, date_launch=NOW + timedelta(days=3))
    car = Car.objects.create(user=customer, name="Sedan", capacity=4)
    return {"flight": flight, "activity": date, "car": car}

# Code under test: promotions/views.py::PromotionCreateView.create
@pytest.mark.parametrize("ptype,key,model", [
    # Test Case ID: UT-PRM-11
    tc("UT-PRM-11", "Create a flight promotion", "type flight, flights [flight]", "HTTP 201; 1 FlightPromotion row", "Positive + CheckDB", "flight", "flights", FlightPromotion),
    # Test Case ID: UT-PRM-12
    tc("UT-PRM-12", "Create an activity promotion", "type activity, actDates [date]", "HTTP 201; 1 ActivityPromotion row", "Positive + CheckDB", "activity", "actDates", ActivityPromotion),
    # Test Case ID: UT-PRM-13
    tc("UT-PRM-13", "Create a car promotion", "type car, cars [car]", "HTTP 201; 1 CarPromotion row", "Positive + CheckDB", "car", "cars", CarPromotion),
])
def test_create_each_type(admin_api, services, ptype, key, model):
    response = admin_api.post(URL, payload(type=ptype, **{key: [{"id": services[ptype].id}]}), format="json")
    assert response.status_code == 201
    assert model.objects.count() == 1  # CheckDB
    assert Promotion.objects.get().promotion_type == getattr(PromotionType, ptype.upper())

# Code under test: promotions/views.py::PromotionCreateView.create
@pytest.mark.parametrize("override,message", [
    # Test Case ID: UT-PRM-14
    tc("UT-PRM-14", "Flight promotion without flights", "type flight, flights []", "HTTP 400 'flights is required'", "Negative (mandatory list)", {"type": "flight", "flights": []}, "flights is required"),
    # Test Case ID: UT-PRM-15
    tc("UT-PRM-15", "Activity promotion without dates", "type activity, actDates []", "HTTP 400 'actDates is required'", "Negative (mandatory list)", {"type": "activity", "actDates": []}, "actDates is required"),
    # Test Case ID: UT-PRM-16
    tc("UT-PRM-16", "Car promotion without cars", "type car, cars []", "HTTP 400 'cars is required'", "Negative (mandatory list)", {"type": "car", "cars": []}, "cars is required"),
    # Test Case ID: UT-PRM-17
    tc("UT-PRM-17", "Promotion without title", "title missing", "HTTP 400 on 'title'", "Negative (mandatory)", {"title": None, "rooms": [{"id": 1}]}, "title"),
    # Test Case ID: UT-PRM-18
    tc("UT-PRM-18", "Promotion without start date", "start_date missing", "HTTP 400 on 'start_date'", "Negative (mandatory)", {"start_date": None, "rooms": [{"id": 1}]}, "start_date"),
    # Test Case ID: UT-PRM-19
    tc("UT-PRM-19", "Promotion with an invalid date", "start_date '31/02/2026'", "HTTP 400 on 'start_date'", "EP (invalid format)", {"start_date": "31/02/2026", "rooms": [{"id": 1}]}, "start_date"),
])
def test_create_mandatory(admin_api, override, message):
    response = admin_api.post(URL, payload(**override), format="json")
    assert response.status_code == 400 and message in str(response.data)
    assert Promotion.objects.count() == 0  # CheckDB

# Code under test: promotions/views.py::PromotionCreateView.create
@pytest.mark.parametrize("override,status", [
    # Test Case ID: UT-PRM-20
    tc("UT-PRM-20", "Negative discount percent", "discount_percent -10", "HTTP 400; no row", "EP (invalid negative percent)", {"discount_percent": -10}, 400),
    # Test Case ID: UT-PRM-21
    tc("UT-PRM-21", "Negative discount amount", "discount_amount -1", "HTTP 400; no row", "BVA (< 0)", {"discount_amount": -1}, 400),
    # Test Case ID: UT-PRM-22
    tc("UT-PRM-22", "Discount percent exactly 100", "discount_percent 100", "HTTP 201", "BVA (= max)", {"discount_percent": 100}, 201),
    # Test Case ID: UT-PRM-23
    tc("UT-PRM-23", "Discount percent exactly 0", "discount_percent 0", "HTTP 201", "BVA (= min)", {"discount_percent": 0}, 201),
    # Test Case ID: UT-PRM-24
    tc("UT-PRM-24", "Start date equal to end date", "start = end", "HTTP 400 (empty period)", "BVA (zero length)", {"start_date": NOW.isoformat(), "end_date": NOW.isoformat()}, 400),
])
def test_create_values(admin_api, make_room, override, status):
    response = admin_api.post(URL, payload(rooms=[{"id": make_room().id}], **override), format="json")
    assert response.status_code == status
    assert Promotion.objects.count() == (1 if status == 201 else 0)  # CheckDB

# Code under test: promotions/views.py::PromotionCreateView.create
@pytest.mark.parametrize("room_percent", [
    # Test Case ID: UT-PRM-25
    tc("UT-PRM-25", "Room-level discount overrides the header", "header 20 %, room 35 %", "RoomPromotion.discount_percent = 35", "Decision (override)", 35),
])
def test_room_level_override(admin_api, make_room, room_percent):
    room = make_room()
    admin_api.post(URL, payload(rooms=[{"id": room.id, "discount_percent": room_percent}]), format="json")
    assert RoomPromotion.objects.get(room=room).discount_percent == room_percent  # CheckDB

# Code under test: promotions/views.py::PromotionCreateView.create
@pytest.mark.parametrize("ids", [
    # Test Case ID: UT-PRM-26
    tc("UT-PRM-26", "One valid and one invalid room", "rooms [valid, 999999]", "HTTP 201; 1 RoomPromotion; error listed for 999999", "EP (partial success)", ["valid", 999999]),
])
def test_partial_rooms(admin_api, make_room, ids):
    room = make_room()
    response = admin_api.post(URL, payload(rooms=[{"id": room.id if i == "valid" else i} for i in ids]), format="json")
    assert response.status_code == 201 and "999999" in str(response.data["data"]["errors"])
    assert RoomPromotion.objects.count() == 1  # CheckDB

# Code under test: promotions/views.py::PromotionCreateView.create
@pytest.mark.parametrize("ptype,key", [
    # Test Case ID: UT-PRM-27
    tc("UT-PRM-27", "Flight promotion with a non-existing flight", "flights [999999]", "HTTP 400; no Promotion row left", "Negative + atomicity", "flight", "flights"),
])
def test_invalid_flight_no_orphan(admin_api, ptype, key):
    response = admin_api.post(URL, payload(type=ptype, **{key: [{"id": 999999}]}), format="json")
    assert response.status_code == 400
    assert Promotion.objects.count() == 0  # CheckDB


# ----------------------------------------------------------------- active promotion selection
@pytest.mark.parametrize("percent,amount,start,end,rp_percent,expected", [
    # Test Case ID: UT-PRM-28
    tc("UT-PRM-28", "Promotion that starts tomorrow is not active", "start +1 day", "None", "State (not started)", 30, 0, 1, 30, 30, None),
    # Test Case ID: UT-PRM-29
    tc("UT-PRM-29", "Amount-only promotion is returned", "percent 0, amount 200,000", "amount 200,000", "EP (amount only)", 0, 200_000, -1, 30, 0, 200_000),
    # Test Case ID: UT-PRM-30
    tc("UT-PRM-30", "Room-level percent overrides header percent", "header 10 %, room 40 %", "discount_percent 40", "Decision (override)", 10, 0, -1, 30, 40, 40),
])
def test_active_promotion_table(make_room, make_promotion, percent, amount, start, end, rp_percent, expected):  # Code under test: rooms/models.py::Room.get_active_promotion
    room = make_room()
    RoomPromotion.objects.create(promotion=make_promotion(percent=percent, amount=amount, start_offset_days=start,
                                                          end_offset_days=end), room=room,
                                 discount_percent=rp_percent, discount_amount=amount)
    best = room.get_active_promotion()
    if expected is None:
        assert best is None
    elif amount:
        assert best["discount_amount"] == expected
    else:
        assert best["discount_percent"] == expected

# Code under test: rooms/models.py::Room.get_active_promotion
@pytest.mark.parametrize("dummy", [
    # Test Case ID: UT-PRM-31
    tc("UT-PRM-31", "Room without any promotion", "no RoomPromotion", "None", "EP (empty)", 0),
])
def test_no_promotion(make_room, dummy):
    assert make_room().get_active_promotion() is None

# Code under test: activities/models.py::ActivityDate.get_active_promotion
@pytest.mark.parametrize("percents,expected", [
    # Test Case ID: UT-PRM-32
    tc("UT-PRM-32", "Best active promotion of an activity date", "activity date with 10 % and 30 %", "30 %", "Decision (max)", [10, 30], 30),
])
def test_activity_date_best_promotion(make_promotion, services, percents, expected):
    for p in percents:
        ActivityPromotion.objects.create(promotion=make_promotion(percent=p, promotion_type=PromotionType.ACTIVITY),
                                         activity_date=services["activity"], discount_percent=p)
    assert services["activity"].get_active_promotion()["discount_percent"] == expected


# ----------------------------------------------------------------- list / detail
@pytest.fixture
def promo_set(make_promotion):
    a = make_promotion(title="A hotel", percent=10)
    b = make_promotion(title="B flight", percent=10, promotion_type=PromotionType.FLIGHT)
    c = make_promotion(title="C expired", percent=10, start_offset_days=-20, end_offset_days=-10)
    return a, b, c

# Code under test: promotions/views.py::PromotionListCreateView.get_queryset
@pytest.mark.parametrize("query,expected", [
    # Test Case ID: UT-PRM-33
    tc("UT-PRM-33", "Filter promotions by type", "?promotion_type=2", "['B flight']", "EP (filter)", "promotion_type=2", ["B flight"]),
    # Test Case ID: UT-PRM-34
    tc("UT-PRM-34", "Hide promotions that already ended", "?min_date=<today>", "expired one excluded", "EP (date filter)", "min_date={today}", ["A hotel", "B flight"]),
    # Test Case ID: UT-PRM-35
    tc("UT-PRM-35", "Sort promotions by title descending", "?sort=title-desc", "['C expired', 'B flight', 'A hotel']", "EP (sort)", "sort=title-desc", ["C expired", "B flight", "A hotel"]),
])
def test_list_table(api, promo_set, query, expected):
    data = api.get(f"/api/promotions/?{query.format(today=NOW.date().isoformat())}").json()["data"]
    titles = [p["title"] for p in data]
    assert (titles if "sort" in query else sorted(titles)) == expected

# Code under test: promotions/views.py::PromotionListCreateView.get_queryset
@pytest.mark.parametrize("query", [
    # Test Case ID: UT-PRM-36
    tc("UT-PRM-36", "Sort by an unknown field", "?sort=hacker-desc", "HTTP 200 (unknown field ignored) or 400 - never 500", "Negative (invalid sort)", "sort=hacker-desc"),
])
def test_list_bad_sort(promo_set, query):
    response = APIClient(raise_request_exception=False).get(f"/api/promotions/?{query}")
    assert response.status_code in (200, 400)

# Code under test: promotions/views.py::PromotionDetailView.retrieve
@pytest.mark.parametrize("pid", [
    # Test Case ID: UT-PRM-37
    tc("UT-PRM-37", "Promotion detail with a non-existing id", "GET /api/promotions/999999/", "HTTP 404", "Negative (invalid id)", 999999),
])
def test_detail_not_found(api, pid):
    assert api.get(f"/api/promotions/{pid}/").status_code == 404


# ----------------------------------------------------------------- admin update / delete
@pytest.mark.parametrize("client_kind,method,suffix,body,status,title_after,exists_after", [
    # Test Case ID: UT-PRM-38
    tc("UT-PRM-38", "Admin renames a promotion", "PATCH title 'Mới' with JWT", "HTTP 200; title stored", "Positive + CheckDB", "auth", "patch", "update/", {"title": "Mới"}, 200, "Mới", True),
    # Test Case ID: UT-PRM-39
    tc("UT-PRM-39", "Anonymous user edits a promotion", "PATCH title without token", "HTTP 401; title unchanged", "Negative (security)", "anon", "patch", "update/", {"title": "Hack"}, 401, "Khuyến mãi UT", True),
    # Test Case ID: UT-PRM-40
    tc("UT-PRM-40", "Admin moves end date before start date", "PATCH end_date = start - 1 day", "HTTP 400; dates unchanged", "Decision (date order)", "auth", "patch", "update/", {"end_date": (NOW - timedelta(days=5)).isoformat()}, 400, "Khuyến mãi UT", True),
    # Test Case ID: UT-PRM-41
    tc("UT-PRM-41", "Anonymous user deletes a promotion", "DELETE without token", "HTTP 401; row kept", "Negative (security)", "anon", "delete", "delete/", None, 401, None, True),
    # Test Case ID: UT-PRM-42
    tc("UT-PRM-42", "Admin deletes a promotion and its room links", "DELETE with JWT", "HTTP 200; promotion and RoomPromotion removed", "Positive + cascade CheckDB", "auth", "delete", "delete/", None, 200, None, False),
])
def test_admin_promotion_table(admin_api, api, make_room, make_promotion, client_kind, method, suffix, body,  # Code under test: promotions/views.py::PromotionUpdateView.update | promotions/views.py::PromotionDeleteView.destroy
                               status, title_after, exists_after):
    promo = make_promotion()
    RoomPromotion.objects.create(promotion=promo, room=make_room(), discount_percent=10)
    client = admin_api if client_kind == "auth" else api
    response = getattr(client, method)(f"/api/promotions/promotions/{promo.id}/{suffix}", body, format="json")
    assert response.status_code == status
    assert Promotion.objects.filter(pk=promo.pk).exists() is exists_after  # CheckDB
    if title_after:
        assert Promotion.objects.get(pk=promo.pk).title == title_after
    if not exists_after:
        assert RoomPromotion.objects.count() == 0

# Code under test: promotions/views.py::RoomPromotionAdminCreateView.create
@pytest.mark.parametrize("client_kind,second_same_room,status", [
    # Test Case ID: UT-PRM-43
    tc("UT-PRM-43", "Admin links a room to a promotion", "POST room-promotions/create/ with JWT", "HTTP 200/201; 1 link row", "Positive + CheckDB", "auth", False, (200, 201)),
    # Test Case ID: UT-PRM-44
    tc("UT-PRM-44", "Same room linked twice to one promotion", "second POST for the same room", "HTTP 400; still 1 link row", "Negative (duplicate)", "auth", True, (400,)),
    # Test Case ID: UT-PRM-45
    tc("UT-PRM-45", "Anonymous user links a room", "POST without token", "HTTP 401; no link row", "Negative (security)", "anon", False, (401,)),
])
def test_room_promotion_admin(admin_api, api, make_room, make_promotion, client_kind, second_same_room, status):
    promo, room = make_promotion(), make_room()
    client = admin_api if client_kind == "auth" else api
    body = {"promotion": promo.id, "room": room.id, "discount_percent": 15, "discount_amount": 0}
    response = client.post("/api/promotions/room-promotions/create/", body, format="json")
    if second_same_room:
        response = client.post("/api/promotions/room-promotions/create/", body, format="json")
    assert response.status_code in status
    expected_rows = 0 if client_kind == "anon" and 401 in status else 1
    assert RoomPromotion.objects.count() == expected_rows  # CheckDB


# ----------------------------------------------------------------- promotion applied to bookings
@pytest.mark.parametrize("promos,expected_final", [
    # Test Case ID: UT-PRM-46
    tc("UT-PRM-46", "Amount-only promotion on a booking", "amount 250,000 on 2,000,000", "final 1,750,000", "EP (amount only)", [(0, 250_000, True)], 1_750_000),
    # Test Case ID: UT-PRM-47
    tc("UT-PRM-47", "Promotion with 0 % and 0 amount", "percent 0, amount 0", "final 2,000,000", "BVA (no discount)", [(0, 0, True)], 2_000_000),
    # Test Case ID: UT-PRM-48
    tc("UT-PRM-48", "Best of two promotions is applied", "10 % and 25 %", "final 1,500,000", "Decision (max)", [(10, 0, True), (25, 0, True)], 1_500_000),
    # Test Case ID: UT-PRM-49
    tc("UT-PRM-49", "Inactive promotion is not applied", "50 %, is_active False", "final 2,000,000", "State (inactive)", [(50, 0, False)], 2_000_000),
    # Test Case ID: UT-PRM-50
    tc("UT-PRM-50", "Percent combined with a larger cap", "30 % capped at 1,000,000", "final 1,400,000 (cap not reached)", "Decision rule (percent result below amount cap)", [(30, 1_000_000, True)], 1_400_000),
])
def test_booking_with_promotions(make_room, make_booking, make_promotion, promos, expected_final):  # Code under test: rooms/models.py::RoomBookingDetail.save
    room = make_room(price=1_000_000)
    for i, (percent, amount, active) in enumerate(promos):
        RoomPromotion.objects.create(promotion=make_promotion(percent=percent, amount=amount, is_active=active, title=f"P{i}"),
                                     room=room, discount_percent=percent, discount_amount=amount)
    booking = make_booking(final_price=0)
    check_in, check_out = stay_dates(nights=2)
    RoomBookingDetail.objects.create(booking=booking, room=room, check_in=check_in, check_out=check_out, num_guests=1)
    booking.refresh_from_db()  # CheckDB
    assert booking.final_price == expected_final
