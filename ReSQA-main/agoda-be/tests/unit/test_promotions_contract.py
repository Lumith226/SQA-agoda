"""Additional isolated checks for inheritance, expiry, exact time boundaries and missing resources."""
from datetime import timedelta
from unittest.mock import patch
import pytest
from django.utils import timezone
from promotions.models import Promotion,RoomPromotion
from promotions.serializers import RoomPromotionSerializer
from .casebook import tc

pytestmark=pytest.mark.django_db

# Code under test: promotions/serializers.py::RoomPromotionSerializer.get_effective_discount_percent | promotions/serializers.py::RoomPromotionSerializer.get_effective_discount_amount
@pytest.mark.parametrize("header_percent,header_amount,room_percent,room_amount,field,expected",[
    # Test Case ID: UT-PRM-51 — 0 is the documented room-level inheritance sentinel.
    tc("UT-PRM-51","Room percent inherits the header when zero","header 10%; room percent 0","effective_discount_percent=10","Decision rule (inheritance)",10,0,0,0,"effective_discount_percent",10),
    # Test Case ID: UT-PRM-52 — a nonzero room percentage overrides the header.
    tc("UT-PRM-52","Room percent overrides header","header 10%; room 25%","effective_discount_percent=25","Decision rule (override)",10,0,25,0,"effective_discount_percent",25),
    # Test Case ID: UT-PRM-53 — room amount inherits the header when zero.
    tc("UT-PRM-53","Room amount inherits header","header amount 100000; room amount 0","effective_discount_amount=100000","Decision rule (inheritance)",0,100000,0,0,"effective_discount_amount",100000),
    # Test Case ID: UT-PRM-54 — a nonzero room amount overrides the header.
    tc("UT-PRM-54","Room amount overrides header","header amount 100000; room amount 50000","effective_discount_amount=50000","Decision rule (override)",0,100000,0,50000,"effective_discount_amount",50000),
])
def test_room_promotion_effective_values(make_promotion,make_room,header_percent,header_amount,room_percent,room_amount,field,expected):
    promotion=make_promotion(percent=header_percent,amount=header_amount)
    link=RoomPromotion.objects.create(promotion=promotion,room=make_room(),discount_percent=room_percent,discount_amount=room_amount)
    result=RoomPromotionSerializer(link).data
    assert float(result[field])==expected
    saved=RoomPromotion.objects.get(pk=link.pk)  # CheckDB: serialization must not change input values.
    assert saved.discount_percent==room_percent and saved.discount_amount==room_amount

# Code under test: rooms/models.py::Room.get_active_promotion
def test_ut_prm_55_expired_promotion_ignored(make_room,make_promotion):
    # Test Case ID: UT-PRM-55
    # Objective: expired campaigns cannot be selected by Room.get_active_promotion.
    room=make_room()
    promotion=make_promotion(start_offset_days=-3,end_offset_days=-1)
    RoomPromotion.objects.create(promotion=promotion,room=room,discount_percent=10)
    assert room.get_active_promotion() is None
    assert RoomPromotion.objects.filter(room=room).count()==1  # CheckDB: filtering does not delete historical links.

# Code under test: rooms/models.py::Room.get_active_promotion
def test_ut_prm_56_promotion_at_exact_end(make_room,make_promotion):
    # Test Case ID: UT-PRM-56
    # Objective: the specified inclusive end boundary remains eligible at exactly end_date.
    room=make_room();instant=timezone.now()
    promotion=make_promotion()
    promotion.start_date=instant-timedelta(days=1);promotion.end_date=instant;promotion.save()
    RoomPromotion.objects.create(promotion=promotion,room=room,discount_percent=10)
    with patch("rooms.models.timezone.now",return_value=instant):
        result=room.get_active_promotion()
    assert result and result["discount_percent"]==10
    promotion.refresh_from_db()
    assert promotion.end_date==instant  # CheckDB

# Code under test: promotions/views.py::PromotionUpdateView.update | promotions/views.py::PromotionDeleteView.destroy
@pytest.mark.parametrize("method,suffix",[
    # Test Case ID: UT-PRM-57 — missing update target.
    tc("UT-PRM-57","Admin update of absent promotion","PATCH id=999999 with Admin JWT","HTTP 404; no promotion inserted","EP (missing resource)","patch","update"),
    # Test Case ID: UT-PRM-58 — missing delete target.
    tc("UT-PRM-58","Admin deletion of absent promotion","DELETE id=999999 with Admin JWT","HTTP 404; no rows changed","EP (missing resource)","delete","delete"),
])
def test_missing_admin_promotion(admin_api,method,suffix):
    response=getattr(admin_api,method)(f"/api/promotions/promotions/999999/{suffix}/",{"title":"Missing"},format="json")
    assert response.status_code==404
    assert Promotion.objects.count()==0  # CheckDB

# Code under test: promotions/views.py::PromotionCreateView.create
def test_ut_prm_59_anonymous_creation_is_rejected(api,make_room):
    # Test Case ID: UT-PRM-59
    # Objective: creating a campaign is a management action; guests must not insert campaign/link rows.
    from .test_promotions import promo_payload
    room=make_room()
    response=api.post("/api/promotions/create-details/",promo_payload([{"id":room.id}]),format="json")
    assert response.status_code==401
    assert Promotion.objects.count()==0 and RoomPromotion.objects.count()==0  # CheckDB
