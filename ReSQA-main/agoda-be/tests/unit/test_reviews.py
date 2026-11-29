"""Review model/serializer/component checks, with real DB assertions and fixture rollback."""
import pytest
from rest_framework.test import APIClient
from reviews.models import Review
from reviews.serializers import ReviewSerializer
from .casebook import tc

pytestmark = pytest.mark.django_db
CREATE = "/api/reviews/reviews/create/"


def review_payload(hotel, rating=5, comment="Clean room"):
    """Inputs follow the published 1–5 star UI and required nonblank-comment rule."""
    return {"service_type":1,"service_ref_id":hotel.id,"rating":rating,"comment":comment}


@pytest.fixture
def own_review(customer,hotel):
    return Review.objects.create(user=customer,service_type=1,service_ref_id=hotel.id,rating=4,comment="Original review",sentiment="neutral")

# Code under test: reviews/models.py::Review.get_service_instance
def test_ut_rev_01_model_resolves_hotel(customer,hotel):
    # Test Case ID: UT-REV-01
    # Objective: the generic service reference resolves to the exact hotel, without writing extra rows.
    review=Review.objects.create(user=customer,service_type=1,service_ref_id=hotel.id,rating=5,comment="Model probe")
    assert review.get_service_instance().pk == hotel.pk
    assert Review.objects.get(pk=review.pk).comment == "Model probe"  # CheckDB
    assert Review.objects.count() == 1

# Code under test: reviews/serializers.py::ReviewSerializer.to_representation
def test_ut_rev_02_serializer_representation(own_review,hotel):
    # Test Case ID: UT-REV-02
    # Objective: a hotel review exposes hotel_detail and omits unrelated activity/handbook details.
    data=ReviewSerializer(own_review).data
    assert data["hotel_detail"]["id"] == hotel.id and data["rating"] == 4
    assert "activity_detail" not in data and "handbook_detail" not in data
    assert Review.objects.get(pk=own_review.pk).service_ref_id == hotel.id  # CheckDB

# Code under test: reviews/views.py::ReviewCreateView.create
def test_ut_rev_03_customer_creates_review(customer_api,customer,hotel):
    # Test Case ID: UT-REV-03
    # Objective: one valid review is stored under its authenticated author and updates hotel statistics.
    response=customer_api.post(CREATE,review_payload(hotel),format="json")
    assert response.status_code == 200
    review=Review.objects.get()
    hotel.refresh_from_db()
    assert (review.user_id,review.service_ref_id,review.rating,review.comment)==(customer.id,hotel.id,5,"Clean room")
    assert hotel.review_count==1 and hotel.avg_star==5  # CheckDB

# Code under test: reviews/views.py::ReviewCreateView.create
def test_ut_rev_04_guest_cannot_create(api,hotel):
    # Test Case ID: UT-REV-04
    # Objective: unauthenticated creation returns 401 and does not write a review.
    response=api.post(CREATE,review_payload(hotel),format="json")
    assert response.status_code==401
    assert Review.objects.count()==0  # CheckDB

# Code under test: reviews/views.py::ReviewCreateView.create
@pytest.mark.parametrize("rating",[
    # Test Case ID: UT-REV-05 — just below minimum 1.
    tc("UT-REV-05","Reject rating zero","rating=0; valid comment","HTTP 400; no review row","BVA (min-1)",0),
    # Test Case ID: UT-REV-06 — just above maximum 5.
    tc("UT-REV-06","Reject rating six","rating=6; valid comment","HTTP 400; no review row","BVA (max+1)",6),
])
def test_review_invalid_rating(customer_api,hotel,rating):
    response=customer_api.post(CREATE,review_payload(hotel,rating=rating),format="json")
    assert response.status_code==400
    assert Review.objects.count()==0  # CheckDB: rejection must not leave a stored review.

# Code under test: reviews/views.py::ReviewCreateView.create
@pytest.mark.parametrize("comment",[
    # Test Case ID: UT-REV-07 — required comment missing.
    tc("UT-REV-07","Reject empty review comment","5 stars; empty comment","HTTP 400; no review row","EP (empty input)",""),
    # Test Case ID: UT-REV-08 — trim must not turn an accepted comment into empty data.
    tc("UT-REV-08","Reject whitespace-only review comment","5 stars; five spaces","HTTP 400; no review row","EP (whitespace)","     "),
])
def test_review_blank_comment(customer_api,hotel,comment):
    response=customer_api.post(CREATE,review_payload(hotel,comment=comment),format="json")
    assert response.status_code==400
    assert Review.objects.count()==0  # CheckDB

# Code under test: reviews/views.py::ReviewUpdateView.update
def test_ut_rev_09_author_edits_same_row(customer_api,own_review,hotel):
    # Test Case ID: UT-REV-09
    # Objective: editing changes the same row and recalculates statistics, without duplicate insertion.
    response=customer_api.patch(f"/api/reviews/reviews/{own_review.pk}/update/",{"comment":"Edited","rating":5},format="json")
    assert response.status_code==200
    own_review.refresh_from_db();hotel.refresh_from_db()
    assert own_review.comment=="Edited" and own_review.rating==5 and Review.objects.count()==1
    assert hotel.review_count==1 and hotel.avg_star==5  # CheckDB

# Code under test: reviews/views.py::ReviewUpdateView.update
def test_ut_rev_10_other_user_cannot_edit(auth_api,own_review):
    # Test Case ID: UT-REV-10
    # Objective: a different authenticated owner cannot alter the customer's review.
    response=auth_api.patch(f"/api/reviews/reviews/{own_review.pk}/update/",{"comment":"Unauthorized edit"},format="json")
    assert response.status_code in (403,404)
    own_review.refresh_from_db()
    assert own_review.comment=="Original review" and Review.objects.count()==1  # CheckDB

# Code under test: reviews/views.py::ReviewDeleteView.destroy
def test_ut_rev_11_author_deletes_last_review(customer_api,own_review,hotel):
    # Test Case ID: UT-REV-11
    # Objective: delete the author's last review and reset its hotel's aggregate values.
    response=customer_api.delete(f"/api/reviews/reviews/{own_review.pk}/delete/")
    assert response.status_code==200
    hotel.refresh_from_db()
    assert Review.objects.count()==0 and hotel.review_count==0 and hotel.avg_star==0  # CheckDB

# Code under test: reviews/views.py::ReviewDeleteView.destroy
def test_ut_rev_12_other_user_cannot_delete(auth_api,own_review):
    # Test Case ID: UT-REV-12
    # Objective: another authenticated user must not delete the author's review.
    response=auth_api.delete(f"/api/reviews/reviews/{own_review.pk}/delete/")
    assert response.status_code in (403,404)
    assert Review.objects.filter(pk=own_review.pk).exists()  # CheckDB

# Code under test: reviews/views.py::ReviewCreateView.create
@pytest.mark.parametrize("comment",[
    # Test Case ID: UT-REV-13 — preserve Unicode text in storage.
    tc("UT-REV-13","Preserve Vietnamese and emoji","Phòng đẹp 🌊; 5 stars","HTTP 200; stored text matches exactly","EP (Unicode)","Phòng đẹp 🌊"),
    # Test Case ID: UT-REV-14 — API storage is tested here; script execution is a separate FE test.
    tc("UT-REV-14","Store script markup as literal review content","<script>alert('x')</script>","HTTP 200; DB retains literal text","EP (special text)","<script>alert('x')</script>"),
])
def test_review_text_storage(customer_api,hotel,comment):
    response=customer_api.post(CREATE,review_payload(hotel,comment=comment),format="json")
    assert response.status_code==200
    assert Review.objects.get().comment==comment  # CheckDB; does not alone establish XSS protection.
