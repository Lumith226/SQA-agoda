"""Generate Agoda_API_Tests.postman_collection.json from cases.py.

Every case becomes a Postman folder:
  [ID] BEFORE   - POST helper /snapshot (state before the test)
  [ID] Sxx ...  - the API request(s) with response assertions
  [ID] CHECKDB  - read-only SQL on the real DB + assertions
  [ID] ROLLBACK - POST helper /rollback, asserts every table equals the snapshot
"""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from cases import CASES as BASE
from cases_ext import EXT
from cases_reviews import REVIEWS

IN_SCOPE = {"Hotels", "Rooms", "Bookings", "Promotions", "Reviews"}
CASES = sorted((c for c in BASE + EXT + REVIEWS if c['module'] in IN_SCOPE), key=lambda c: (c['module'], c['id']))

PARSE = "const res = (() => { try { return pm.response.json(); } catch (e) { return {}; } })();\n"


def script(lines):
    return {"listen": "test", "script": {"type": "text/javascript", "exec": lines.split("\n")}}


def headers(auth):
    result = [{"key": "Content-Type", "value": "application/json"}]
    if auth == "bad":
        result.append({"key": "Authorization", "value": "Bearer not.a.valid.token"})
    elif auth:
        result.append({"key": "Authorization", "value": "Bearer {{token_%s}}" % auth})
    return result


def request_item(name, method, url, auth=None, body=None, tests="", case_id=""):
    req = {"method": method, "header": headers(auth), "url": url}
    if body is not None:
        req["body"] = {"mode": "raw", "raw": json.dumps(body, ensure_ascii=False, indent=2)}
    return {"name": name, "request": req,
            "event": [script(f"// Test Case ID: {case_id}\n" + PARSE + tests)]}


def checkdb_item(case):
    db = case["checkdb"]
    url = {"raw": "{{helper}}/query?sql=" + db["sql"], "host": ["{{helper}}"], "path": ["query"],
           "query": [{"key": "sql", "value": db["sql"]}]}
    tests = ("pm.test('CheckDB query executed', () => pm.response.to.have.status(200));\n"
             "const rows = res.rows || [];\n" + db["tests"])
    return {"name": f"[{case['id']}] CHECKDB", "request": {"method": "GET", "header": [], "url": url},
            "event": [script(f"// Test Case ID: {case['id']} - verify database state\n" + PARSE + tests)]}


def case_folder(case):
    cid = case["id"]
    items = [request_item(f"[{cid}] BEFORE - snapshot DB", "POST", "{{helper}}/snapshot", case_id=cid,
                          tests="pm.test('snapshot taken', () => pm.expect(res.snapshot).to.be.true);")]
    for n, step in enumerate(case["steps"], 1):
        tests = step.get("tests", "") + ("\n" + step["setvars"] if step.get("setvars") else "")
        items.append(request_item(f"[{cid}] S{n:02d} {step['name']}", step["method"], step["url"],
                                  step.get("auth"), step.get("body"), tests, cid))
    items.append(checkdb_item(case))
    items.append(request_item(f"[{cid}] ROLLBACK - restore DB", "POST", "{{helper}}/rollback", case_id=cid,
                              tests="pm.test('ROLLBACK: every table equals the BEFORE snapshot', () => "
                                    "pm.expect(res.restored, JSON.stringify(res.changed_tables)).to.be.true);"))
    return {"name": f"{cid} - {case['title']}", "item": items}


def setup_folder():
    def login(user):
        return request_item(f"Login {user}", "POST", "{{base}}/api/accounts/login/",
                            body={"username": user, "password": "123456"},
                            tests=f"pm.test('login {user}', () => pm.response.to.have.status(200));\n"
                                  f"pm.collectionVariables.set('token_{user}', res.data.access);")

    def lookup(name, sql, assigns):
        return {"name": name, "request": {"method": "GET", "header": [], "url": {
            "raw": "{{helper}}/query?sql=" + sql, "host": ["{{helper}}"], "path": ["query"],
            "query": [{"key": "sql", "value": sql}]}},
            "event": [script(PARSE + "const r = res.rows[0];\n" + "\n".join(
                f"pm.collectionVariables.set('{var}', r.{col});" for var, col in assigns.items()))]}

    dates = ("const day = 86400000, now = Date.now();\n"
             "pm.collectionVariables.set('checkin', new Date(now + 10*day).toISOString());\n"
             "pm.collectionVariables.set('checkout', new Date(now + 12*day).toISOString());\n"
             "pm.collectionVariables.set('promo_start', new Date(now - day).toISOString());\n"
             "pm.collectionVariables.set('promo_end', new Date(now + 30*day).toISOString());\n"
             "pm.collectionVariables.set('checkin_plus1', new Date(now + 11*day).toISOString());\n"
             "pm.collectionVariables.set('checkin_plus30', new Date(now + 40*day).toISOString());\n"
             "pm.collectionVariables.set('checkin_plus32', new Date(now + 42*day).toISOString());\n"
             "pm.collectionVariables.set('past', new Date(now - 2*day).toISOString());\n"
             "pm.collectionVariables.set('today', new Date(now).toISOString().slice(0, 10));\n"
             "pm.collectionVariables.set('missing', 999999);")
    items = [login("owner"), login("customer"), login("admin"),
             lookup("Lookup hotel / city / owner", "SELECT h.id AS hotel_id, h.city_id, h.owner_id FROM hotels_hotel h "
                    "WHERE NOT EXISTS (SELECT 1 FROM promotions_roompromotion rp JOIN rooms_room r ON r.id=rp.room_id WHERE r.hotel_id=h.id) "
                    "ORDER BY h.id LIMIT 1",
                    {"hotel_id": "hotel_id", "city_id": "city_id", "owner_id": "owner_id"}),
             lookup("Lookup customer", "SELECT id FROM accounts_customuser WHERE username='customer'", {"customer_id": "id"}),
             lookup("Lookup rooms", "SELECT MIN(id) AS r1, MAX(id) AS r2 FROM rooms_room WHERE hotel_id={{hotel_id}}",
                    {"room_id": "r1", "room_id2": "r2"}),
             lookup("Lookup promotion", "SELECT MIN(id) AS id FROM promotions_promotion", {"promotion_id": "id"}),
             lookup("Lookup promoted room", "SELECT MIN(room_id) AS id FROM promotions_roompromotion", {"promo_room_id": "id"}),
             lookup("Lookup images / amenity", "SELECT (SELECT MIN(id) FROM hotels_hotelimage WHERE hotel_id={{hotel_id}}) AS img, "
                    "(SELECT MIN(id) FROM rooms_roomamenity WHERE room_id={{room_id}}) AS am, "
                    "(SELECT MIN(id) FROM rooms_roomimage WHERE room_id={{room_id}}) AS rimg",
                    {"image_id": "img", "amenity_id": "am", "room_image_id": "rimg"}),
             lookup("Lookup flight / car / activity date", "SELECT (SELECT MIN(id) FROM flights_flight) AS f, "
                    "(SELECT MIN(id) FROM cars_car) AS c, (SELECT MIN(id) FROM activities_activitydate) AS a",
                    {"flight_id": "f", "car_id": "c", "actdate_id": "a"})]
    items[-1]["event"][0]["script"]["exec"] += dates.split("\n")
    return {"name": "00 SETUP - tokens and test data ids", "item": items}


def main():
    modules = {}
    for case in CASES:
        modules.setdefault(case["module"], []).append(case_folder(case))
    collection = {
        "info": {"name": f"Agoda API Tests ({len(CASES)} cases)",
                 "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
                 "description": "Generated from cases.py. Every case: BEFORE snapshot -> API request(s) -> CHECKDB -> ROLLBACK."},
        "variable": [{"key": "base", "value": "http://localhost:8000"}, {"key": "helper", "value": "http://localhost:8765"}],
        "item": [setup_folder()] + [{"name": m, "item": folders} for m, folders in modules.items()],
    }
    out = Path(__file__).with_name("Agoda_API_Tests.postman_collection.json")
    out.write_text(json.dumps(collection, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(CASES)} cases -> {out.name}")


if __name__ == "__main__":
    main()
