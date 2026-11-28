"""Additional Hotel-only unit tests for bookings/models.py, serializers.py, and views.py.
Strictly scoped to Hotel Booking (ServiceType.HOTEL) — excludes Car, Flight, and Activity.
"""
from datetime import date, datetime, timedelta
from unittest.mock import patch

import pytest
from django.utils import timezone

from bookings.constants.booking_status import BookingStatus
from bookings.constants.service_type import ServiceType
from bookings.models import Booking, GuestInfo, RefundPolicy
from bookings.serializers import BookingSerializer
from bookings.views import BookingViewSet, RefundPolicyViewSet
from payments.constants.payment_method import PaymentMethod
from payments.constants.payment_status import PaymentStatus
from payments.models import Payment
from rooms.models import RoomBookingDetail

pytestmark = pytest.mark.django_db


def test_ut_bkg_51_model_str_methods(make_booking):
    # Test Case ID: UT-BKG-51
    # Objective: Verify GuestInfo.__str__ and RefundPolicy.__str__ for Hotel bookings.
    booking = make_booking(service_type=ServiceType.HOTEL)
    guest = GuestInfo.objects.create(
        booking=booking, full_name="Tran Van B", email="b@test.local", phone="0901112222"
    )
    policy = RefundPolicy.objects.create(
        service_type=ServiceType.HOTEL,
        name="Chinh sach 100%",
        policy_type=RefundPolicy.PolicyType.FULL_REFUND,
    )
    assert str(guest) == "Tran Van B"
    assert "Chinh sach 100%" in str(policy)
    assert GuestInfo.objects.filter(pk=guest.pk).exists()  # CheckDB


def test_ut_bkg_52_hotel_booking_serializer_and_update(auth_api, make_booking, make_room):
    # Test Case ID: UT-BKG-52
    # Objective: Verify BookingSerializer hotel room_details, authenticated create, and PATCH update.
    now = timezone.now()
    room = make_room(total=5)
    b_hotel = make_booking(service_type=ServiceType.HOTEL)
    rd = RoomBookingDetail.objects.create(
        booking=b_hotel,
        room=room,
        check_in=now + timedelta(days=2),
        check_out=now + timedelta(days=4),
        num_guests=2,
        room_count=1,
    )
    b_hotel.service_ref_ids = [rd.id]
    b_hotel.save(update_fields=["service_ref_ids"])
    d_hotel = BookingSerializer(b_hotel).data
    assert "room_details" in d_hotel and len(d_hotel["room_details"]) == 1
    assert "car_detail" not in d_hotel

    res_create = auth_api.post("/api/bookings/", {"service_type": ServiceType.HOTEL}, format="json")
    assert res_create.status_code == 201
    bid = res_create.data["booking_id"]
    res_patch = auth_api.patch(
        f"/api/bookings/{bid}/",
        {
            "total_price": 999_000,
            "guest_info": {"full_name": "Le C", "email": "c@test.local", "phone": "0909998888"},
        },
        format="json",
    )
    assert res_patch.status_code == 200
    assert Booking.objects.get(pk=bid).total_price == 999_000  # CheckDB


def test_ut_bkg_53_hotel_refund_helpers_and_edge_branches(make_booking):
    # Test Case ID: UT-BKG-53
    # Objective: Cover ensure_datetime, calculate_refund_amount edges, and process_payment_refund unpaid for Hotel.
    vs = BookingViewSet()
    assert vs.ensure_datetime(None) is None
    assert isinstance(vs.ensure_datetime(date(2026, 12, 1)), datetime)
    assert vs.ensure_datetime("raw") == "raw"

    booking = make_booking(service_type=ServiceType.HOTEL, final_price=1_000_000)
    assert vs.process_payment_refund(booking, 500_000) is None

    RefundPolicy.objects.create(
        service_type=ServiceType.HOTEL,
        name="P1",
        policy_type=RefundPolicy.PolicyType.FULL_REFUND,
        is_active=True,
    )
    with patch.object(vs, "get_start_time_for_booking", return_value=None):
        assert vs.calculate_refund_amount(booking) == 1_000_000

    RefundPolicy.objects.all().update(policy_type=99)
    with patch.object(vs, "get_start_time_for_booking", return_value=datetime(2026, 12, 10, 12, 0)):
        assert vs.calculate_refund_amount(booking) == 1_000_000

    RefundPolicy.objects.all().update(
        policy_type=RefundPolicy.PolicyType.NO_REFUND, hours_before_start=48
    )
    with patch.object(
        vs, "get_start_time_for_booking", return_value=timezone.now() + timedelta(hours=10)
    ):
        assert vs.calculate_refund_amount(booking) == 0.0


def test_ut_bkg_54_hotel_rebook_and_guard(auth_api, make_booking, make_room):
    # Test Case ID: UT-BKG-54
    # Objective: Verify rebook_booking rejects non-CANCELLED hotel booking and clones CANCELLED hotel booking.
    now = timezone.now()
    b_pend = make_booking(service_type=ServiceType.HOTEL, status=BookingStatus.PENDING)
    assert auth_api.post(f"/api/bookings/{b_pend.id}/rebook/").status_code == 400

    room = make_room(total=5)
    b_htl = make_booking(
        service_type=ServiceType.HOTEL, status=BookingStatus.CANCELLED, final_price=1_000_000
    )
    GuestInfo.objects.create(
        booking=b_htl, full_name="Guest Rebook", email="g@test.local", phone="0900000001"
    )
    Payment.objects.create(
        booking=b_htl, amount=1_000_000, method=PaymentMethod.CASH, status=PaymentStatus.REFUNDED
    )
    RoomBookingDetail.objects.create(
        booking=b_htl,
        room=room,
        check_in=now + timedelta(days=5),
        check_out=now + timedelta(days=7),
        num_guests=2,
        room_count=1,
    )
    r_htl = auth_api.post(f"/api/bookings/{b_htl.id}/rebook/", {"num_rooms": 1}, format="json")
    assert r_htl.status_code == 201
    b_htl.refresh_from_db()
    assert b_htl.status == BookingStatus.REBOOKED  # CheckDB
    assert Booking.objects.filter(pk=r_htl.data["new_booking_id"]).exists()  # CheckDB


def test_ut_bkg_55_hotel_refund_policy_crud_and_list(auth_api, make_booking):
    # Test Case ID: UT-BKG-55
    # Objective: Cover RefundPolicyViewSet list/filter/update/destroy and unpaginated list for Hotel.
    make_booking(service_type=ServiceType.HOTEL)
    p = RefundPolicy.objects.create(
        service_type=ServiceType.HOTEL,
        name="Flexible",
        policy_type=RefundPolicy.PolicyType.FULL_REFUND,
        is_active=True,
    )
    assert auth_api.get("/api/bookings/refund-policies/?service_type=1&is_active=true").status_code == 200
    r_upd = auth_api.patch(
        f"/api/bookings/refund-policies/{p.id}/", {"name": "Flexible Updated"}, format="json"
    )
    assert r_upd.status_code == 200
    assert RefundPolicy.objects.get(pk=p.id).name == "Flexible Updated"  # CheckDB

    with patch.object(BookingViewSet, "paginate_queryset", return_value=None):
        assert auth_api.get("/api/bookings/").status_code == 200
    with patch.object(RefundPolicyViewSet, "paginate_queryset", return_value=None):
        assert auth_api.get("/api/bookings/refund-policies/").status_code == 200

    assert auth_api.delete(f"/api/bookings/refund-policies/{p.id}/").status_code == 200
    assert not RefundPolicy.objects.filter(pk=p.id).exists()  # CheckDB
