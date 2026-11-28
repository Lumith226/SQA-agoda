"""Shared fixtures for the Agoda unit-test suite.

Two quality rules from the assignment are enforced here for EVERY test:

* CheckDB  - each test asserts the rows it reads/writes (inside the test body).
* Rollback - after each test finishes, `pytest_runtest_teardown` takes a full
  snapshot of every table (row count + hash of all column values) and compares
  it with the snapshot taken before the first test. Any difference means the
  test leaked data, and the test is reported as ERROR. Results are written to
  reports/unit/rollback_audit.json as evidence.
"""
import hashlib
import json
from datetime import timedelta
from pathlib import Path

import pytest
from django.apps import apps
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

REPORT_DIR = Path(__file__).resolve().parents[2] / "reports" / "unit"
_state = {"blocker": None, "baseline": None, "audit": []}


# --------------------------------------------------------------------------- #
# Database snapshot used for the rollback audit
# --------------------------------------------------------------------------- #
def take_db_snapshot():
    """Compare every live table, including implicit M2M and SQLite sequences."""
    from django.db import connection
    snapshot = {}
    with connection.cursor() as cursor:
        if connection.vendor == "sqlite":
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
            tables = [row[0] for row in cursor.fetchall()]
        else:
            tables = connection.introspection.table_names(cursor)
        for table in tables:
            cursor.execute("SELECT * FROM " + connection.ops.quote_name(table))
            rows = sorted(cursor.fetchall(), key=repr)
            digest = hashlib.sha1(repr(rows).encode("utf-8")).hexdigest()
            snapshot[table] = (len(rows), digest)
    return snapshot


@pytest.fixture(scope="session", autouse=True)
def _baseline_snapshot(django_db_setup, django_db_blocker):
    """Snapshot the empty test database once, before any test runs."""
    _state["blocker"] = django_db_blocker
    with django_db_blocker.unblock():
        _state["baseline"] = take_db_snapshot()
    yield


def pytest_sessionfinish(session):
    """Written after the LAST test's teardown audit has been recorded."""
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    from .casebook import META
    (REPORT_DIR / "cases_meta.json").write_text(json.dumps(META, indent=2, ensure_ascii=False), encoding="utf-8")
    (REPORT_DIR / "responses.json").write_text(json.dumps(_responses, indent=1, ensure_ascii=False, default=str),
                                               encoding="utf-8")
    (REPORT_DIR / "db_after.json").write_text(json.dumps(_database_observations, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    (REPORT_DIR / "rollback_audit.json").write_text(
        json.dumps(_state["audit"], indent=2, ensure_ascii=False), encoding="utf-8"
    )


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_teardown(item, nextitem):
    """After all fixtures are torn down (transaction rolled back), compare DB."""
    yield
    if _state["baseline"] is None:
        return
    with _state["blocker"].unblock():
        after = take_db_snapshot()
    changed = sorted(t for t in set(after) | set(_state["baseline"])
                     if after.get(t) != _state["baseline"].get(t))
    _state["audit"].append(
        {"test": item.nodeid, "rollback_ok": not changed, "changed_tables": changed}
    )
    assert not changed, f"Rollback failed, tables still modified: {changed}"


_responses = {}
_database_observations = {}


@pytest.fixture(autouse=True)
def _record_responses(request, monkeypatch, db):
    """Record every API response of the test (status + body) -> reports/unit/responses.json."""
    from rest_framework.test import APIClient
    original = APIClient.generic
    calls = []

    def recording(self, method, path, *args, **kwargs):
        response = original(self, method, path, *args, **kwargs)
        try:
            body = response.json() if response.content else None
        except Exception:
            body = response.content[:200].decode("utf-8", "replace")
        calls.append({"request": f"{method} {path}", "status": response.status_code, "body": body})
        return response

    monkeypatch.setattr(APIClient, "generic", recording)
    yield
    callspec = getattr(request.node, "callspec", None)
    _responses[callspec.id if callspec else request.node.name] = calls
    # Capture actual business rows before the db fixture rolls back the transaction.
    from django.apps import apps
    from django.db import connection
    observations = {}
    if connection.needs_rollback:
        # A product DB exception may leave the test transaction rollback-only.
        # Preserve the captured HTTP response; do not turn that product FAIL into an instrumentation ERROR.
        _database_observations[callspec.id if callspec else request.node.name] = {"observation":"Transaction is rollback-only after application error; HTTP response retained; post-test rollback is audited separately."}
        return
    for label in ["reviews.Review", "promotions.Promotion", "promotions.RoomPromotion", "hotels.Hotel", "bookings.Booking"]:
        model = apps.get_model(label)
        fields = [f.name for f in model._meta.fields if f.name in {
            "id","user","hotel","promotion","room","title","rating","comment","service_type","service_ref_id",
            "avg_star","review_count","discount_percent","discount_amount","final_price","is_active","start_date","end_date"}]
        observations[label] = list(model.objects.order_by("pk").values(*fields)[:12])
    _database_observations[callspec.id if callspec else request.node.name] = observations


@pytest.fixture(autouse=True)
def _isolated_services(settings):
    """No real e-mail is sent and no real Stripe key is used during tests."""
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.STRIPE_SECRET_KEY = "sk_test_dummy"


# --------------------------------------------------------------------------- #
# Data builders (each returns saved model instances)
# --------------------------------------------------------------------------- #
@pytest.fixture
def owner(django_user_model):
    return django_user_model.objects.create_user(
        username="owner_ut", password="Pass@123", email="owner@ut.local", role="owner"
    )


@pytest.fixture
def customer(django_user_model):
    return django_user_model.objects.create_user(
        username="customer_ut", password="Pass@123", email="customer@ut.local"
    )


@pytest.fixture
def city():
    from cities.models import City
    from countries.models import Country

    country = Country.objects.create(name="Việt Nam UT", calling_code="+84")
    return City.objects.create(name="Đà Nẵng", country=country)


@pytest.fixture
def hotel(city, owner):
    from hotels.models import Hotel

    return Hotel.objects.create(
        city=city, owner=owner, name="Khách sạn Biển Xanh", avg_star=4.5
    )


@pytest.fixture
def make_room(hotel):
    """Factory: make_room(price=..., total=..., available=..., ...)."""
    from rooms.models import Room

    def _make(room_type="Deluxe", price=1_000_000, total=5, available=None,
              adults=2, children=1, target_hotel=None, **extra):
        return Room.objects.create(
            hotel=target_hotel or hotel,
            room_type=room_type,
            price_per_night=price,
            total_rooms=total,
            available_rooms=total if available is None else available,
            adults_capacity=adults,
            children_capacity=children,
            end_date=timezone.now().date() + timedelta(days=365),
            **{"start_date": timezone.now().date(), **extra},
        )

    return _make


@pytest.fixture
def make_booking(customer):
    """Factory for a bare Booking row (service details are added by the test)."""
    from bookings.constants.service_type import ServiceType
    from bookings.models import Booking

    def _make(service_type=ServiceType.HOTEL, final_price=2_000_000, **extra):
        return Booking.objects.create(
            service_type=service_type, user=extra.pop("user", customer),
            total_price=final_price, final_price=final_price, **extra,
        )

    return _make


@pytest.fixture
def make_promotion():
    from promotions.models import Promotion, PromotionType

    def _make(percent=10, amount=0, start_offset_days=-1, end_offset_days=30, **extra):
        now = timezone.now()
        return Promotion.objects.create(
            title=extra.pop("title", "Khuyến mãi UT"),
            discount_percent=percent,
            discount_amount=amount,
            start_date=now + timedelta(days=start_offset_days),
            end_date=now + timedelta(days=end_offset_days),
            promotion_type=extra.pop("promotion_type", PromotionType.HOTEL),
            **extra,
        )

    return _make


def stay_dates(start_in_days=10, nights=2):
    """Timezone-aware (check_in, check_out) in the future."""
    check_in = timezone.now().replace(microsecond=0) + timedelta(days=start_in_days)
    return check_in, check_in + timedelta(days=nights)


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def auth_api(owner):
    """API client authenticated with a real JWT for the owner user."""
    client = APIClient()
    token = RefreshToken.for_user(owner).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


@pytest.fixture
def admin_api(django_user_model):
    """Real administrator JWT; use this fixture for cases whose actor is Admin."""
    administrator = django_user_model.objects.create_user(username="administrator_ut", password="Pass@123", role="admin")
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(administrator).access_token}")
    return client


@pytest.fixture
def customer_api(customer):
    """Real customer JWT; review author is the customer fixture."""
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(customer).access_token}")
    return client
