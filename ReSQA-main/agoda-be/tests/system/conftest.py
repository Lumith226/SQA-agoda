"""System (black-box GUI) test framework - Playwright + pytest.

Precondition: agoda-be :8000, agoda-fe :3000, agoda-admin :5173 running on the seeded DB.
For every test case:
  * a fresh browser context (no cookies / localStorage) at 1366x900,
  * BEFORE: snapshot of the live SQLite DB; AFTER: restore + verify every table,
  * a full-page screenshot reports/system/screenshots/<ID>.png as evidence,
  * the actual result is recorded into reports/system/results.json.
"""
import hashlib
import os
import json
import re
import sqlite3
import unicodedata
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

FE = os.environ.get("SQA_FE_URL", "http://localhost:3000")
ADMIN = os.environ.get("SQA_ADMIN_URL", "http://localhost:5173")
API = os.environ.get("SQA_API_URL", "http://localhost:8000/api")
ROOT = Path(__file__).resolve().parents[2]
DB = Path(os.environ.get("SQA_DB_PATH", str(ROOT / "db.sqlite3")))
REPORT = ROOT / "reports" / "system"
SHOTS = REPORT / "screenshots"
REGISTRY, RESULTS = {}, {}


# ------------------------------------------------------------------ metadata
def case(case_id, title, technique, steps, data, expected):
    """Attach Excel metadata to a test function and register it."""
    def wrap(func):
        REGISTRY[case_id] = dict(id=case_id, title=title, technique=technique, steps=steps,
                                 data=data, expected=expected, func=func.__name__)
        func.case_id = case_id
        return func
    return wrap


def row(case_id, title, technique, steps, data, expected, *values):
    """One row of a data-driven GUI test = one test case (same metadata as @case)."""
    REGISTRY[case_id] = dict(id=case_id, title=title, technique=technique, steps=steps, data=data,
                             expected=expected, func="")
    return pytest.param(*values, id=case_id)


def cid_of(request_or_item):
    node = getattr(request_or_item, "node", request_or_item)
    callspec = getattr(node, "callspec", None)
    if callspec is not None and callspec.id in REGISTRY:
        return callspec.id
    return getattr(node.function, "case_id", node.name)


# ------------------------------------------------------------------ database
def db_query(sql, params=()):
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=30)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in conn.execute(sql, params)]
    finally:
        conn.close()


def db_execute(sql, params=()):
    with sqlite3.connect(DB, timeout=30) as conn:
        conn.execute(sql, params)


def _copy(src, dst):
    s, d = sqlite3.connect(src, timeout=30), sqlite3.connect(dst, timeout=30)
    try:
        s.backup(d)
    finally:
        s.close()
        d.close()


def _hashes(path):
    with sqlite3.connect(path) as conn:
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        return {t: hashlib.sha1(repr(conn.execute(f'SELECT * FROM "{t}" ORDER BY rowid').fetchall())
                                .encode()).hexdigest() for t in tables}


@pytest.fixture(autouse=True)
def db_rollback(request):
    """BEFORE snapshot -> test -> restore -> verify all tables equal the snapshot."""
    REPORT.mkdir(parents=True, exist_ok=True)
    snapshot = REPORT / "snapshot.sqlite3"
    _copy(DB, snapshot)
    yield
    _copy(snapshot, DB)
    saved, restored = _hashes(snapshot), _hashes(DB)
    changed = sorted(t for t in set(saved) | set(restored) if saved.get(t) != restored.get(t))
    RESULTS.setdefault(cid_of(request), {})["rollback_ok"] = not changed
    assert not changed, f"Rollback failed: {changed}"


# ------------------------------------------------------------------ API helpers (preconditions only)
def api(method, path, body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(API + path, json.dumps(body).encode() if body is not None else None,
                                 headers, method=method)
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read() or b"{}")


def api_token(username, password="123456"):
    return api("POST", "/accounts/login/", {"username": username, "password": password})["data"]["access"]


def slugify(name, obj_id):
    text = unicodedata.normalize("NFD", name.lower().replace("đ", "d"))
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-") + f"-{obj_id}"


@pytest.fixture(scope="session")
def data():
    """Ids/values of the seeded data used by the cases (read from the DB, never hard-coded)."""
    hotel = db_query("SELECT h.id, h.name, h.min_price, c.id AS city_id, c.name AS city FROM hotels_hotel h "
                     "JOIN cities_city c ON c.id=h.city_id WHERE c.name='Hà Nội' ORDER BY h.id LIMIT 1")[0]
    rooms = db_query("SELECT id, room_type, price_per_night, adults_capacity, children_capacity FROM rooms_room "
                     "WHERE hotel_id=? ORDER BY price_per_night", (hotel["id"],))
    promo = db_query("SELECT id, title FROM promotions_promotion WHERE promotion_type=1 ORDER BY id LIMIT 1")[0]
    return dict(hotel=hotel, rooms=rooms, cheapest=rooms[0], promo=promo,
                hotel_url=f"{FE}/hotel/{slugify(hotel['name'], hotel['id'])}",
                dates="startDate=2026-12-10&endDate=2026-12-12&adult=2&child=0&room=1&stay_type=overnight")


@pytest.fixture
def booking(data):
    """Precondition: a PENDING 1-room booking (2 nights, 2 guests) created by 'customer' via API."""
    token = api_token("customer")
    res = api("POST", "/bookings/", {"service_type": 1, "room_details": {
        "room": data["cheapest"]["id"], "check_in": "2026-12-10T00:00:00", "check_out": "2026-12-12T00:00:00",
        "num_guests": 2, "room_count": 1}}, token)
    return dict(id=res["booking_id"], code=res["booking_code"], ref=res["data"]["id"],
                url=f"{FE}/book?booking_id={res['booking_id']}&type=1&ref={res['data']['id']}")


# ------------------------------------------------------------------ browser
@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        # Use an explicitly installed browser when configured; otherwise use Playwright Chromium.
        executable = os.environ.get("SQA_BROWSER_EXECUTABLE")
        b = p.chromium.launch(**({"executable_path": executable} if executable else {}))
        yield b
        b.close()


@pytest.fixture
def page(browser, request):
    context = browser.new_context(viewport={"width": 1366, "height": 900}, locale="vi-VN")
    pg = context.new_page()
    pg.set_default_timeout(15000)
    pg.dialogs = []

    def on_dialog(dialog):
        pg.dialogs.append(dialog.message)
        dialog.dismiss()

    pg.on("dialog", on_dialog)
    yield pg
    SHOTS.mkdir(parents=True, exist_ok=True)
    case_id = cid_of(request)
    try:
        pg.screenshot(path=str(SHOTS / f"{case_id}.png"), full_page=False)
        RESULTS.setdefault(case_id, {})["screenshot"] = f"screenshots/{case_id}.png"
    except Exception as exc:
        RESULTS.setdefault(case_id, {})["evidence_error"] = str(exc)
    context.close()


@pytest.fixture
def actual(request):
    """Tests write the observed result here: actual['text'] = '...'."""
    return RESULTS.setdefault(cid_of(request), {})


def login_fe(pg, username="customer", password="123456"):
    pg.goto(f"{FE}/login")
    pg.fill("#username", username)
    pg.fill("#password", password)
    pg.click("button:has-text('Đăng nhập')")
    pg.wait_for_url(f"{FE}/", timeout=15000)


def login_admin(pg):
    pg.goto(f"{ADMIN}/login")
    pg.fill("input[placeholder='Nhập tài khoản']", "admin")
    pg.fill("input[placeholder='Nhập mật khẩu']", "123456")
    pg.click("form button[type=submit], button:has-text('Sign in'), button:has-text('Đăng nhập') >> nth=-1")
    pg.wait_for_timeout(2500)


def visible_errors(pg):
    return [e.inner_text().strip() for e in pg.query_selector_all(
        ".ant-form-item-explain-error, .ant-message-notice, .ant-notification-notice, .Toastify__toast") if e.is_visible()]


# ------------------------------------------------------------------ result collection
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    store = RESULTS.setdefault(cid_of(item), {})
    if report.when == "call":
        store["status"] = "N/A" if report.skipped else "PASS" if report.passed else "FAIL"
        if report.skipped:
            store["reason"] = str(report.longrepr)
        if report.failed:
            msg = str(report.longrepr.reprcrash.message) if hasattr(report.longrepr, "reprcrash") else str(report.longrepr)
            store["error"] = msg.split("\n")[0][:400]
    elif report.when == "setup" and report.failed:
        store["status"] = "ERROR"
        store["error"] = str(report.longrepr)[-400:]
    elif report.when == "setup" and report.skipped:
        store["status"] = "N/A"
        store["reason"] = str(report.longrepr)
    elif report.when == "teardown" and report.failed:
        store["status"] = "ERROR"
        store["error"] = str(report.longrepr)[-400:]


def pytest_sessionfinish(session):
    REPORT.mkdir(parents=True, exist_ok=True)
    path = REPORT / "results.json"
    previous = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    out = {cid: v for cid, v in previous.items() if cid not in REGISTRY}  # cases of modules not loaded now
    for cid, meta in sorted(REGISTRY.items()):
        executed = RESULTS.get(cid, {})
        # keep the last real execution of cases that were not selected in this run
        base = previous.get(cid, {}) if "status" not in executed else {}
        out[cid] = {**base, **{k: v for k, v in meta.items() if k != "func"}, **executed}
        if "status" in executed:
            from datetime import datetime, timezone
            out[cid]["executed_at_utc"] = datetime.now(timezone.utc).isoformat()
        elif not base:
            out[cid]["status"] = "NOT RUN"
            out[cid]["reason"] = "Collected but not selected/executed in this run."
    # An explicitly revised RVP suite replaces its old registry, including retired IDs.
    if any(cid.startswith("SYS-RVP-") for cid in REGISTRY):
        out = {cid: value for cid, value in out.items() if not cid.startswith("SYS-RVP-") or cid in REGISTRY}
    path.write_text(json.dumps(dict(sorted(out.items())), indent=2, ensure_ascii=False), encoding="utf-8")
