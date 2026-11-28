"""API test cases 11..50 of every module (200 cases), built from compact tables.

Every case still follows: BEFORE snapshot -> request(s) -> CHECKDB (SQL) -> ROLLBACK.
"""
from cases import CREATE_BOOKING, H, booking_body, guest, st

EXT = []


def add(cid, module, title, technique, steps, sql, sqltest, expected):
    EXT.append(dict(id=cid, module=module, title=title, technique=technique, steps=steps,
                    checkdb=dict(sql=sql, tests=sqltest), expected=expected))


def req(name, method, url, auth=None, body=None, tests="", setvars=None):
    step = dict(name=name, method=method, url=url, auth=auth, body=body, tests=tests)
    if setvars:
        step["setvars"] = setvars
    return step


def eq(label, expr, value):
    return f"pm.test('{label}', () => pm.expect({expr}).to.eql({value}));"


def one_of(codes):
    return f"pm.test('HTTP {codes}', () => pm.expect(pm.response.code).to.be.oneOf({codes}));"


def count_is(n, label="row count"):
    return f"pm.test('{label} = {n}', () => pm.expect(Number(rows[0].n)).to.eql({n}));"


def var(name):
    return f"Number(pm.collectionVariables.get('{name}'))"


SAVE_TOTAL = "pm.collectionVariables.set('api_total', res.meta ? res.meta.totalItems : (res.data || []).length);"
TOTAL_EQ_DB = "pm.test('API total equals DB count', () => pm.expect(Number(rows[0].n)).to.eql(" + var("api_total") + "));"

# ====================================================================== HOTELS 11-50
M = "Hotels"
for i, size in enumerate([1, 10, 30, 100]):
    add(f"API-HTL-{11 + i}", M, f"Hotel list with pageSize={size}", "BVA (page size)",
        [req("GET list", "GET", f"{H}/hotels/hotels/?pageSize={size}&current=1",
             tests=st(200) + eq("items on page", "res.data.length", min(size, 30)) + SAVE_TOTAL)],
        "SELECT COUNT(*) AS n FROM hotels_hotel", TOTAL_EQ_DB,
        f"HTTP 200; {min(size, 30)} items; meta.totalItems = 30 (DB)")
add("API-HTL-15", M, "Hotel list page beyond the last page", "BVA (page > last)",
    [req("GET page 99", "GET", f"{H}/hotels/hotels/?pageSize=10&current=99", tests=one_of([200, 404]))],
    "SELECT COUNT(*) AS n FROM hotels_hotel", count_is(30), "HTTP 404 'Invalid page' or empty page - never 500")
for i, (kw, n) in enumerate([("Grand", 10), ("grand", 10), ("XYZ", 0), ("Hà Nội", 3)]):
    add(f"API-HTL-{16 + i}", M, f"Hotel list filtered by name '{kw}'", "EP (name filter)",
        [req("GET list ?name", "GET", f"{H}/hotels/hotels/?name={kw}&pageSize=100", tests=st(200) + SAVE_TOTAL)],
        f"SELECT COUNT(*) AS n FROM hotels_hotel WHERE name LIKE '%{kw}%'", TOTAL_EQ_DB,
        f"HTTP 200; {n} hotels (case-insensitive match, equals DB)")
for i, col in enumerate(["city_id", "owner_id"]):
    param = "cityId" if col == "city_id" else "ownerId"
    add(f"API-HTL-{20 + i}", M, f"Hotel list filtered by {param}", "EP (FK filter)",
        [req(f"GET list ?{param}", "GET", f"{H}/hotels/hotels/?{param}={{{{{'city_id' if col == 'city_id' else 'owner_id'}}}}}&pageSize=100",
             tests=st(200) + SAVE_TOTAL)],
        f"SELECT COUNT(*) AS n FROM hotels_hotel WHERE {col}={{{{{'city_id' if col == 'city_id' else 'owner_id'}}}}}",
        TOTAL_EQ_DB, "HTTP 200; count equals DB")
for i, (direction, js) in enumerate([("asc", "a < b ? -1 : a > b ? 1 : 0"), ("desc", "a < b ? 1 : a > b ? -1 : 0")]):
    add(f"API-HTL-{22 + i}", M, f"Hotel list sorted by name {direction}", "EP (sort)",
        [req("GET list ?sort", "GET", f"{H}/hotels/hotels/?sort=name-{direction}&pageSize=100",
             tests=st(200) + "const names = res.data.map(h => h.name); pm.test('ordered', () => "
                   f"pm.expect(names).to.eql([...names].sort((a, b) => {js})));")],
        "SELECT COUNT(*) AS n FROM hotels_hotel", count_is(30), f"HTTP 200; names in {direction}ending order")
add("API-HTL-24", M, "Hotel detail returns all its images", "Positive + CheckDB",
    [req("GET detail", "GET", f"{H}/hotels/hotels/{{{{hotel_id}}}}/", tests=st(200) + "pm.collectionVariables.set('api_total', res.data.images.length);")],
    "SELECT COUNT(*) AS n FROM hotels_hotelimage WHERE hotel_id={{hotel_id}}", TOTAL_EQ_DB, "HTTP 200; images count equals DB (4)")
for i, bad in enumerate(["0", "abc"]):
    add(f"API-HTL-{25 + i}", M, f"Hotel detail with id '{bad}'", "Negative (invalid id)",
        [req("GET detail", "GET", f"{H}/hotels/hotels/{bad}/", tests=st(404))],
        "SELECT COUNT(*) AS n FROM hotels_hotel", count_is(30), "HTTP 404; DB unchanged")
CREATE = {"city": "{{city_id}}", "owner": "{{owner_id}}", "name": "API Hotel", "avg_star": 4}
for i, (title, override, code, tech) in enumerate([
        ("name with 255 characters", {"name": "A" * 255}, 200, "BVA (max)"),
        ("name with 256 characters", {"name": "A" * 256}, 400, "BVA (max + 1)"),
        ("non-existing city", {"city": 999999}, 400, "Negative (invalid FK)"),
        ("star rating 6", {"avg_star": 6}, 400, "BVA (star > 5)"),
        ("star rating -1", {"avg_star": -1}, 400, "BVA (star < 0)"),
        ("latitude 200", {"lat": 200}, 400, "BVA (lat range)")]):
    body = {**CREATE, **override}
    add(f"API-HTL-{27 + i}", M, f"Create hotel with {title}", tech,
        [req("POST create", "POST", f"{H}/hotels/hotels/create/", "owner", body, st(code))],
        "SELECT COUNT(*) AS n FROM hotels_hotel", count_is(31 if code == 200 else 30),
        f"HTTP {code}; hotels_hotel {'31' if code == 200 else '30 (unchanged)'} rows")
add("API-HTL-33", M, "Create hotel with a malformed token", "Negative (security)",
    [req("POST create", "POST", f"{H}/hotels/hotels/create/", "bad", CREATE, st(401))],
    "SELECT COUNT(*) AS n FROM hotels_hotel", count_is(30), "HTTP 401; no row")
add("API-HTL-34", M, "Customer (not owner/admin) creates a hotel", "Negative (authorisation by role)",
    [req("POST create as customer", "POST", f"{H}/hotels/hotels/create/", "customer", CREATE, st(403))],
    "SELECT COUNT(*) AS n FROM hotels_hotel", count_is(30), "HTTP 403; no row")
add("API-HTL-35", M, "Anonymous rename of a hotel", "Negative (security)",
    [req("PATCH not-image", "PATCH", f"{H}/hotels/hotels/{{{{hotel_id}}}}/update/not-image/", None, {"name": "Hack"}, st(401))],
    "SELECT COUNT(*) AS n FROM hotels_hotel WHERE name='Hack'", count_is(0), "HTTP 401; name unchanged")
add("API-HTL-36", M, "Rename with an invalid city is atomic", "Negative (invalid FK)",
    [req("PATCH not-image", "PATCH", f"{H}/hotels/hotels/{{{{hotel_id}}}}/update/not-image/", "owner", {"name": "X", "city": 999999}, st(400))],
    "SELECT COUNT(*) AS n FROM hotels_hotel WHERE name='X'", count_is(0), "HTTP 400; nothing changed")
add("API-HTL-37", M, "Update hotel with a new image list", "Positive + CheckDB",
    [req("PATCH update", "PATCH", f"{H}/hotels/hotels/{{{{hotel_id}}}}/update/", "owner", {"images": ["/media/hotel_images/1-1.jpg"]}, st(200))],
    "SELECT COUNT(*) AS n FROM hotels_hotelimage WHERE hotel_id={{hotel_id}}", count_is(1), "HTTP 200; exactly 1 image row")
add("API-HTL-38", M, "Anonymous delete of a hotel", "Negative (security)",
    [req("DELETE", "DELETE", f"{H}/hotels/hotels/{{{{hotel_id}}}}/delete/", tests=st(401))],
    "SELECT COUNT(*) AS n FROM hotels_hotel WHERE id={{hotel_id}}", count_is(1), "HTTP 401; hotel kept")
add("API-HTL-39", M, "Delete a non-existing hotel", "Negative (invalid id)",
    [req("DELETE 999999", "DELETE", f"{H}/hotels/hotels/999999/delete/", "owner", tests=st(404))],
    "SELECT COUNT(*) AS n FROM hotels_hotel", count_is(30), "HTTP 404; DB unchanged")
add("API-HTL-40", M, "Customer deletes an owner's hotel", "Negative (authorisation by role)",
    [req("DELETE as customer", "DELETE", f"{H}/hotels/hotels/{{{{hotel_id}}}}/delete/", "customer", tests=st(403))],
    "SELECT COUNT(*) AS n FROM hotels_hotel WHERE id={{hotel_id}}", count_is(1), "HTTP 403; hotel kept")
add("API-HTL-41", M, "Anonymous delete of a hotel image", "Negative (security)",
    [req("DELETE image", "DELETE", f"{H}/hotels/hotel-images/{{{{image_id}}}}/delete/", tests=st(401))],
    "SELECT COUNT(*) AS n FROM hotels_hotelimage WHERE id={{image_id}}", count_is(1), "HTTP 401; image kept")
add("API-HTL-42", M, "Hotels of a city", "EP (FK filter)",
    [req("GET by-city", "GET", f"{H}/hotels/by-city/{{{{city_id}}}}/", tests=st(200) + SAVE_TOTAL)],
    "SELECT COUNT(*) AS n FROM hotels_hotel WHERE city_id={{city_id}}", TOTAL_EQ_DB, "HTTP 200; count equals DB (3)")
add("API-HTL-43", M, "Hotels of an unknown city", "EP (no match)",
    [req("GET by-city 999999", "GET", f"{H}/hotels/by-city/999999/", tests=st(200) + eq("empty", "res.data.length", 0))],
    "SELECT COUNT(*) AS n FROM hotels_hotel WHERE city_id=999999", count_is(0), "HTTP 200; empty list")
for i, q in enumerate(["hotel_name=Riverside", ""]):
    add(f"API-HTL-{44 + i}", M, f"Hotel search {'by name' if q else 'without parameters'}", "Positive (search)",
        [req("GET search", "GET", f"{H}/hotels/search/?{q}", tests=st(200))],
        "SELECT COUNT(*) AS n FROM hotels_hotel WHERE name LIKE '%Riverside%'", count_is(10),
        "HTTP 200 with the matching hotels")
add("API-HTL-46", M, "Read interaction that does not exist yet", "EP (no row)",
    [req("GET interaction", "GET", f"{H}/hotels/user-hotel-interaction/{{{{hotel_id}}}}/", "customer", tests=one_of([200, 404]))],
    "SELECT COUNT(*) AS n FROM hotels_userhotelinteraction", count_is(0), "HTTP 404 (or empty object); no row created")
for i, (title, auth, body, code) in enumerate([
        ("Anonymous interaction upsert", None, {"hotel_id": "{{hotel_id}}", "click_count": 1}, [401]),
        ("Upsert without hotel_id", "customer", {"click_count": 1}, [400]),
        ("Upsert with negative clicks", "customer", {"hotel_id": "{{hotel_id}}", "click_count": -5}, [400]),
        ("Upsert with text clicks", "customer", {"hotel_id": "{{hotel_id}}", "click_count": "abc"}, [400])]):
    add(f"API-HTL-{47 + i}", M, title, "Negative" if i < 2 else "EP/BVA (counter)",
        [req("POST upsert", "POST", f"{H}/hotels/user-hotel-interaction/upsert/", auth, body, one_of(code))],
        "SELECT COUNT(*) AS n FROM hotels_userhotelinteraction", count_is(0), f"HTTP {code[0]}; no interaction row")

# ====================================================================== ROOMS 11-50
M = "Rooms"
for i, (param, sql) in enumerate([("adults=2", "adults_capacity>=2"), ("adults=4", "adults_capacity>=4"),
                                  ("adults=7", "adults_capacity>=7"), ("children=1", "children_capacity>=1"),
                                  ("stay_type=overnight", "stay_type='overnight'"),
                                  ("owner_id={{owner_id}}", "hotel_id IN (SELECT id FROM hotels_hotel WHERE owner_id={{owner_id}})"),
                                  ("hotel_name=Riverside", "hotel_id IN (SELECT id FROM hotels_hotel WHERE name LIKE '%Riverside%')")]):
    add(f"API-ROM-{11 + i}", M, f"Room list filter {param.split('=')[0]}", "EP / BVA (filter)",
        [req("GET rooms", "GET", f"{H}/rooms/rooms/?{param}&pageSize=200", tests=st(200) + SAVE_TOTAL)],
        f"SELECT COUNT(*) AS n FROM rooms_room WHERE available_rooms>0 AND {sql}", TOTAL_EQ_DB,
        "HTTP 200; number of rooms equals DB")
add("API-ROM-18", M, "Room list with pageSize=5", "BVA (paging)",
    [req("GET rooms", "GET", f"{H}/rooms/rooms/?pageSize=5", tests=st(200) + eq("5 items", "res.data.length", 5) + SAVE_TOTAL)],
    "SELECT COUNT(*) AS n FROM rooms_room WHERE available_rooms>0", TOTAL_EQ_DB, "HTTP 200; 5 items; total 90")
SOLD_OUT = req("Precondition - set stock 0", "PATCH", f"{H}/rooms/rooms/{{{{room_id}}}}/update/", "owner",
               {"available_rooms": 0, "images": []}, st(200))
add("API-ROM-19", M, "Sold-out room hidden from the public list", "State (sold out)",
    [SOLD_OUT, req("GET rooms of hotel", "GET", f"{H}/rooms/rooms/?hotel_id={{{{hotel_id}}}}", tests=st(200) +
                   "pm.test('sold-out room absent', () => pm.expect(res.data.map(r => r.id)).to.not.include(" + var("room_id") + "));")],
    "SELECT available FROM rooms_room WHERE id={{room_id}}", "pm.test('room unavailable', () => pm.expect(rows[0].available).to.eql(0));",
    "HTTP 200; room not listed; rooms_room.available = 0")
add("API-ROM-20", M, "Sold-out room still listed for admin", "State (sold out)",
    [SOLD_OUT, req("GET rooms-admin", "GET", f"{H}/rooms/rooms-admin/?hotel_id={{{{hotel_id}}}}", tests=st(200) +
                   "pm.test('sold-out room listed', () => pm.expect(res.data.map(r => r.id)).to.include(" + var("room_id") + "));")],
    "SELECT COUNT(*) AS n FROM rooms_room WHERE hotel_id={{hotel_id}}", count_is(3), "HTTP 200; room listed")
add("API-ROM-21", M, "Room detail", "Positive",
    [req("GET room", "GET", f"{H}/rooms/rooms/{{{{room_id}}}}/", tests=st(200) + "pm.collectionVariables.set('api_name', res.data.room_type);")],
    "SELECT room_type FROM rooms_room WHERE id={{room_id}}",
    "pm.test('room_type equals DB', () => pm.expect(rows[0].room_type).to.eql(pm.collectionVariables.get('api_name')));",
    "HTTP 200; room_type equals DB")
for i, bad in enumerate(["999999", "abc"]):
    add(f"API-ROM-{22 + i}", M, f"Room detail with id '{bad}'", "Negative (invalid id)",
        [req("GET room", "GET", f"{H}/rooms/rooms/{bad}/", tests=st(404))],
        "SELECT COUNT(*) AS n FROM rooms_room", count_is(90), "HTTP 404")
add("API-ROM-24", M, "Room search by hotel name", "Positive (search)",
    [req("GET search", "GET", f"{H}/rooms/rooms/search/?hotel_name=Grand", tests=st(200))],
    "SELECT COUNT(*) AS n FROM hotels_hotel WHERE name LIKE '%Grand%'", count_is(10), "HTTP 200; hotel and its rooms")
add("API-ROM-25", M, "Room search with no matching hotel", "EP (no match)",
    [req("GET search", "GET", f"{H}/rooms/rooms/search/?hotel_name=XYZ", tests=one_of([200, 404]))],
    "SELECT COUNT(*) AS n FROM hotels_hotel WHERE name LIKE '%XYZ%'", count_is(0), "HTTP 404 or empty result; never 500")
ROOM = {"hotel": "{{hotel_id}}", "room_type": "API Room", "price_per_night": 900000, "total_rooms": 3,
        "available_rooms": 3, "adults_capacity": 2}
for i, (title, override, code, tech) in enumerate([
        ("price 0", {"price_per_night": 0}, 200, "BVA (= 0)"),
        ("price 1", {"price_per_night": 1}, 200, "BVA (min positive)"),
        ("total_rooms 0", {"total_rooms": 0, "available_rooms": 0}, 400, "BVA (no room)"),
        ("0 adults", {"adults_capacity": 0}, 400, "BVA (adults 0)"),
        ("text adults", {"adults_capacity": "two"}, 400, "EP (type)"),
        ("room_type of 101 characters", {"room_type": "R" * 101}, 400, "BVA (max + 1)"),
        ("room_type of 100 characters", {"room_type": "R" * 100}, 200, "BVA (max)"),
        ("no hotel", {"hotel": None}, 400, "Negative (mandatory)"),
        ("non-existing hotel", {"hotel": 999999}, 400, "Negative (invalid FK)"),
        ("area 1000 m2 (max 999.99)", {"area_m2": 1000}, 400, "BVA (decimal max + 1)"),
        ("end date before start date", {"start_date": "2027-01-10", "end_date": "2027-01-01"}, 400, "Decision (date order)")]):
    body = {k: v for k, v in {**ROOM, **override}.items() if v is not None}
    add(f"API-ROM-{26 + i}", M, f"Create room with {title}", tech,
        [req("POST create", "POST", f"{H}/rooms/rooms/create/", "owner", body, st(code))],
        "SELECT COUNT(*) AS n FROM rooms_room", count_is(91 if code == 200 else 90),
        f"HTTP {code}; rooms_room {'91' if code == 200 else '90 (unchanged)'}")
add("API-ROM-37", M, "Anonymous room creation", "Negative (security)",
    [req("POST create", "POST", f"{H}/rooms/rooms/create/", None, ROOM, st(401))],
    "SELECT COUNT(*) AS n FROM rooms_room", count_is(90), "HTTP 401; no row")
for i, (title, auth, body, code, sql, test) in enumerate([
        ("Set stock to 0 makes the room unavailable", "owner", {"available_rooms": 0, "images": []}, 200,
         "SELECT available FROM rooms_room WHERE id={{room_id}}", "pm.test('available = 0', () => pm.expect(rows[0].available).to.eql(0));"),
        ("Update with negative price", "owner", {"price_per_night": -5}, 400,
         "SELECT COUNT(*) AS n FROM rooms_room WHERE price_per_night<0", count_is(0)),
        ("Anonymous room update", None, {"price_per_night": 1}, 401,
         "SELECT COUNT(*) AS n FROM rooms_room WHERE price_per_night=1", count_is(0)),
        ("Update with available > total", "owner", {"available_rooms": 50}, 400,
         "SELECT COUNT(*) AS n FROM rooms_room WHERE available_rooms>total_rooms", count_is(0))]):
    add(f"API-ROM-{38 + i}", M, title, "State / BVA" if code != 401 else "Negative (security)",
        [req("PATCH room", "PATCH", f"{H}/rooms/rooms/{{{{room_id}}}}/update/", auth, body, st(code))], sql, test,
        f"HTTP {code}")
add("API-ROM-42", M, "Update a non-existing room", "Negative (invalid id)",
    [req("PATCH 999999", "PATCH", f"{H}/rooms/rooms/999999/update/", "owner", {"price_per_night": 1}, st(404))],
    "SELECT COUNT(*) AS n FROM rooms_room", count_is(90), "HTTP 404")
add("API-ROM-43", M, "Delete a non-existing room", "Negative (invalid id)",
    [req("DELETE 999999", "DELETE", f"{H}/rooms/rooms/999999/delete/", "owner", tests=st(404))],
    "SELECT COUNT(*) AS n FROM rooms_room", count_is(90), "HTTP 404")
add("API-ROM-44", M, "Amenity list of a room", "Positive",
    [req("GET amenities", "GET", f"{H}/rooms/amenities/?room_id={{{{room_id}}}}", tests=st(200))],
    "SELECT COUNT(*) AS n FROM rooms_roomamenity WHERE room_id={{room_id}}", count_is(3), "HTTP 200 (3 amenities in DB)")
add("API-ROM-45", M, "Owner adds an amenity", "Positive + CheckDB",
    [req("POST amenity", "POST", f"{H}/rooms/amenities/create/", "owner", {"room": "{{room_id}}", "name": "Bồn tắm"}, one_of([200, 201]))],
    "SELECT COUNT(*) AS n FROM rooms_roomamenity WHERE room_id={{room_id}} AND name='Bồn tắm'", count_is(1), "HTTP 200/201; 1 new amenity row")
add("API-ROM-46", M, "Anonymous user adds an amenity", "Negative (security)",
    [req("POST amenity", "POST", f"{H}/rooms/amenities/create/", None, {"room": "{{room_id}}", "name": "Hack"}, st(401))],
    "SELECT COUNT(*) AS n FROM rooms_roomamenity WHERE name='Hack'", count_is(0), "HTTP 401; no row")
add("API-ROM-47", M, "Amenity without name", "Negative (mandatory)",
    [req("POST amenity", "POST", f"{H}/rooms/amenities/create/", "owner", {"room": "{{room_id}}"}, st(400))],
    "SELECT COUNT(*) AS n FROM rooms_roomamenity WHERE room_id={{room_id}}", count_is(3), "HTTP 400; no row")
add("API-ROM-48", M, "Anonymous user deletes an amenity", "Negative (security)",
    [req("DELETE amenity", "DELETE", f"{H}/rooms/amenities/{{{{amenity_id}}}}/delete/", tests=st(401))],
    "SELECT COUNT(*) AS n FROM rooms_roomamenity WHERE id={{amenity_id}}", count_is(1), "HTTP 401; amenity kept")
add("API-ROM-49", M, "Anonymous user deletes a room image", "Negative (security)",
    [req("DELETE room image", "DELETE", f"{H}/rooms/room-images/{{{{room_image_id}}}}/delete/", tests=st(401))],
    "SELECT COUNT(*) AS n FROM rooms_roomimage WHERE id={{room_image_id}}", count_is(1), "HTTP 401; image kept")
add("API-ROM-50", M, "Room booking detail with unknown id", "Negative (invalid id)",
    [req("GET rooms-booking 999999", "GET", f"{H}/rooms/rooms-booking/999999/", tests=st(404))],
    "SELECT COUNT(*) AS n FROM rooms_roombookingdetail", count_is(0), "HTTP 404")

# ====================================================================== BOOKINGS 11-50
M = "Bookings"


def bk(start="{{checkin}}", end="{{checkout}}", guests=2, count=1, room="room_id", **extra):
    body = booking_body(room_var=room, count=count, start=start, end=end, guests=guests)
    body.update(extra)
    return body


for i, (title, body, code, tech, n) in enumerate([
        ("1 night", bk(end="{{checkin_plus1}}"), 201, "BVA (min nights)", 1),
        ("30 nights", bk(end="{{checkin_plus30}}"), 201, "BVA (long stay)", 1),
        ("all 10 rooms", bk(count=10), 201, "BVA (= stock)", 1),
        ("guests = capacity (2)", bk(guests=2), 201, "BVA (= capacity)", 1),
        ("0 guests", bk(guests=0), 400, "BVA (zero)", 0),
        ("0 rooms", bk(count=0), 400, "BVA (zero)", 0),
        ("check-in in the past", bk(start="{{past}}", end="{{checkout}}"), 400, "EP (past)", 0),
        ("invalid date text", bk(start="31/02/2026"), 400, "EP (format)", 0),
        ("non-existing room", bk(room="missing"), 400, "Negative (invalid FK)", 0),
        ("unknown service type 9", bk(service_type=9), 400, "EP (invalid choice)", 0),
        ("invalid guest e-mail", {**bk(), "guest_info": {**guest(), "email": "abc"}}, 400, "EP (e-mail)", 0),
        ("guest phone of 21 digits", {**bk(), "guest_info": {**guest(), "phone": "1" * 21}}, 400, "BVA (max + 1)", 0),
        ("no guest_info (member booking)", {k: v for k, v in bk().items() if k != "guest_info"}, 201, "EP (optional)", 1),
        ("no room_details", {"service_type": 1, "guest_info": guest()}, 400, "Negative (mandatory)", 0)]):
    add(f"API-BKG-{11 + i}", M, f"Book with {title}", tech,
        [req("POST booking", "POST", f"{H}/bookings/", "customer", body, st(code))],
        "SELECT COUNT(*) AS n FROM bookings_booking", count_is(n),
        f"HTTP {code}; bookings_booking has {n} row(s)")
add("API-BKG-25", M, "Anonymous guest booking", "EP (guest checkout)",
    [req("POST booking", "POST", f"{H}/bookings/", None, bk(), st(201))],
    "SELECT COUNT(*) AS n FROM bookings_booking WHERE user_id IS NULL", count_is(1), "HTTP 201; booking without user")
add("API-BKG-26", M, "Client tries to set the price", "Security (tampering)",
    [req("POST booking final_price=1", "POST", f"{H}/bookings/", "customer", bk(final_price=1, total_price=1), st(201),
         setvars="pm.collectionVariables.set('booking_id', res.booking_id);")],
    "SELECT final_price FROM bookings_booking WHERE id={{booking_id}}",
    "pm.test('server price kept', () => pm.expect(rows[0].final_price).to.be.above(1));", "HTTP 201; final_price computed by server")
add("API-BKG-27", M, "Book two rooms in one request", "Use case (multi-room)",
    [req("POST booking list", "POST", f"{H}/bookings/", "customer",
         {"service_type": 1, "guest_info": guest(), "room_details": [bk()["room_details"], bk(room="room_id2")["room_details"]]}, st(201))],
    "SELECT COUNT(*) AS n FROM rooms_roombookingdetail", count_is(2), "HTTP 201; 2 detail rows")
add("API-BKG-28", M, "Same room booked for two different periods", "Decision (non-overlap)",
    [req("POST booking 10 rooms (period 1)", "POST", f"{H}/bookings/", "customer", bk(count=10), st(201)),
     req("POST booking 1 room (period 2)", "POST", f"{H}/bookings/", "customer",
         bk(start="{{checkin_plus30}}", end="{{checkin_plus32}}"), st(201))],
    "SELECT COUNT(*) AS n FROM rooms_roombookingdetail", count_is(2), "Both HTTP 201 (periods do not overlap)")
for i, (q, sql) in enumerate([("pageSize=1", "1=1"), ("service_type=2", "service_type=2"), ("email=nobody@x.vn", "0=1")]):
    add(f"API-BKG-{29 + i}", M, f"Booking list ?{q}", "EP (filter)",
        [CREATE_BOOKING, req("GET bookings", "GET", f"{H}/bookings/?{q}", tests=st(200) + SAVE_TOTAL)],
        f"SELECT COUNT(*) AS n FROM bookings_booking WHERE {sql}", TOTAL_EQ_DB, "HTTP 200; total equals DB")
add("API-BKG-32", M, "Booking detail with unknown id", "Negative (invalid id)",
    [req("GET booking 999999", "GET", f"{H}/bookings/999999/", tests=st(404))],
    "SELECT COUNT(*) AS n FROM bookings_booking", count_is(0), "HTTP 404")
for i, (title, body, sql, test, code) in enumerate([
        ("PATCH guest information", {"guest_info": guest("new@x.vn")}, "SELECT email AS e FROM bookings_guestinfo WHERE booking_id={{booking_id}}",
         "pm.test('e-mail stored', () => pm.expect(rows[0].e).to.eql('new@x.vn'));", 200),
        ("PATCH status (read-only)", {"status": 4}, "SELECT status AS n FROM bookings_booking WHERE id={{booking_id}}", count_is(1, "status"), 200),
        ("PATCH final_price by client", {"final_price": 1}, "SELECT COUNT(*) AS n FROM bookings_booking WHERE final_price=1", count_is(0), 400)]):
    add(f"API-BKG-{33 + i}", M, title, "Positive" if i == 0 else "Security (read-only fields)",
        [CREATE_BOOKING, req("PATCH booking", "PATCH", f"{H}/bookings/{{{{booking_id}}}}/", "customer", body, st(code))],
        sql, test, f"HTTP {code}")
add("API-BKG-36", M, "Anonymous delete of a booking", "Negative (security)",
    [CREATE_BOOKING, req("DELETE booking", "DELETE", f"{H}/bookings/{{{{booking_id}}}}/", tests=st(401))],
    "SELECT COUNT(*) AS n FROM bookings_booking", count_is(1), "HTTP 401; booking kept")
add("API-BKG-37", M, "Anonymous user cancels someone's booking", "Negative (security)",
    [CREATE_BOOKING, req("POST cancel", "POST", f"{H}/bookings/{{{{booking_id}}}}/cancel/", tests=st(401))],
    "SELECT status AS n FROM bookings_booking WHERE id={{booking_id}}", count_is(1, "status"), "HTTP 401; still PENDING")
POLICY = {"service_type": 1, "name": "API policy", "policy_type": 2, "refund_percentage": 30}
add("API-BKG-38", M, "List refund policies", "Positive",
    [req("GET refund-policies", "GET", f"{H}/bookings/refund-policies/", tests=st(200) + SAVE_TOTAL)],
    "SELECT COUNT(*) AS n FROM bookings_refundpolicy", TOTAL_EQ_DB, "HTTP 200; total equals DB")
add("API-BKG-39", M, "Admin creates a 30 % refund policy", "Positive + CheckDB",
    [req("POST policy", "POST", f"{H}/bookings/refund-policies/", "admin", POLICY, st(201))],
    "SELECT COUNT(*) AS n FROM bookings_refundpolicy WHERE name='API policy'", count_is(1), "HTTP 201; row stored")
for i, (title, body, auth, code) in enumerate([
        ("Refund policy with 150 %", {**POLICY, "refund_percentage": 150}, "admin", 400),
        ("Refund policy with negative amount", {**POLICY, "refund_percentage": None, "refund_amount": -1}, "admin", 400),
        ("Anonymous refund policy creation", POLICY, None, 401)]):
    add(f"API-BKG-{40 + i}", M, title, "BVA" if code == 400 else "Negative (security)",
        [req("POST policy", "POST", f"{H}/bookings/refund-policies/", auth, {k: v for k, v in body.items() if v is not None}, st(code))],
        "SELECT COUNT(*) AS n FROM bookings_refundpolicy", count_is(0), f"HTTP {code}; no row")
CREATE_POLICY = lambda body: req("Precondition - create policy", "POST", f"{H}/bookings/refund-policies/", "admin", body, st(201),
                                 setvars="pm.collectionVariables.set('policy_id', res.data.id);")
add("API-BKG-43", M, "Filter refund policies by service type", "EP (filter)",
    [CREATE_POLICY(POLICY), req("GET ?service_type=2", "GET", f"{H}/bookings/refund-policies/?service_type=2", tests=st(200) + SAVE_TOTAL)],
    "SELECT COUNT(*) AS n FROM bookings_refundpolicy WHERE service_type=2", TOTAL_EQ_DB, "HTTP 200; only CAR policies (0)")
add("API-BKG-44", M, "Anonymous refund policy deletion", "Negative (security)",
    [CREATE_POLICY(POLICY), req("DELETE policy", "DELETE", f"{H}/bookings/refund-policies/{{{{policy_id}}}}/", tests=st(401))],
    "SELECT COUNT(*) AS n FROM bookings_refundpolicy", count_is(1), "HTTP 401; policy kept")
add("API-BKG-45", M, "Admin edits a refund policy", "Positive + CheckDB",
    [CREATE_POLICY(POLICY), req("PATCH policy", "PATCH", f"{H}/bookings/refund-policies/{{{{policy_id}}}}/", "admin", {"refund_percentage": 40}, st(200))],
    "SELECT refund_percentage AS n FROM bookings_refundpolicy WHERE id={{policy_id}}", count_is(40, "refund_percentage"), "HTTP 200; 40 stored")
add("API-BKG-46", M, "Cancel with a 30 % policy", "Decision (partial refund)",
    [CREATE_POLICY(POLICY), CREATE_BOOKING, req("POST cancel", "POST", f"{H}/bookings/{{{{booking_id}}}}/cancel/", "customer", tests=st(200))],
    "SELECT refund_amount, final_price FROM bookings_booking WHERE id={{booking_id}}",
    "pm.test('refund = 30 %', () => pm.expect(rows[0].refund_amount).to.be.closeTo(rows[0].final_price * 0.3, 0.01));",
    "HTTP 200; refund_amount = 30 % of final_price")
add("API-BKG-47", M, "Cancel with a NO_REFUND policy", "Decision (no refund)",
    [CREATE_POLICY({"service_type": 1, "name": "No refund", "policy_type": 3}), CREATE_BOOKING,
     req("POST cancel", "POST", f"{H}/bookings/{{{{booking_id}}}}/cancel/", "customer", tests=st(200))],
    "SELECT status AS n FROM bookings_booking WHERE id={{booking_id}}", count_is(3, "status"), "HTTP 200; CANCELLED with refund 0")
add("API-BKG-48", M, "Cancel an unpaid booking", "Decision (nothing paid)",
    [CREATE_BOOKING, req("POST cancel", "POST", f"{H}/bookings/{{{{booking_id}}}}/cancel/", "customer", tests=st(200))],
    "SELECT payment_status AS n FROM bookings_booking WHERE id={{booking_id}}", count_is(4, "payment_status (CANCELLED)"),
    "HTTP 200; payment_status CANCELLED (nothing to refund)")
add("API-BKG-49", M, "Cancel a confirmed pay-at-hotel booking", "State transition",
    [CREATE_BOOKING, req("PATCH guest", "PATCH", f"{H}/bookings/{{{{booking_id}}}}/", "customer", {"guest_info": guest()}, st(200)),
     req("POST payment", "POST", f"{H}/payments/", None, {"booking_id": "{{booking_id}}", "method": 2}, st(201),
         setvars="pm.collectionVariables.set('payment_id', res.id);"),
     req("POST confirm_cash", "POST", f"{H}/payments/{{{{payment_id}}}}/confirm_cash/", tests=st(200)),
     req("POST cancel", "POST", f"{H}/bookings/{{{{booking_id}}}}/cancel/", "customer", tests=st(200))],
    "SELECT status AS n FROM bookings_booking WHERE id={{booking_id}}", count_is(3, "status"), "HTTP 200; CANCELLED")
add("API-BKG-50", M, "Booking codes are unique", "Uniqueness",
    [CREATE_BOOKING, CREATE_BOOKING, CREATE_BOOKING],
    "SELECT COUNT(DISTINCT booking_code) AS n FROM bookings_booking", count_is(3), "3 bookings, 3 distinct codes")

# ====================================================================== PAYMENTS 11-50
M = "Payments"
NEW_PAY = lambda method=2: req("Precondition - create payment", "POST", f"{H}/payments/", None,
                               {"booking_id": "{{booking_id}}", "method": method}, st(201),
                               setvars="pm.collectionVariables.set('payment_id', res.id);")
for i, (title, body, code, n, tech) in enumerate([
        ("explicit amount 500,000", {"amount": 500000}, 201, 1, "EP"),
        ("unknown method 9", {"method": 9}, 400, 0, "EP (invalid choice)"),
        ("text amount", {"amount": "abc"}, 400, 0, "EP (type)"),
        ("text booking_id", {"booking_id": "abc"}, 400, 0, "EP (type)")]):
    add(f"API-PAY-{11 + i}", M, f"Create payment with {title}", tech,
        [CREATE_BOOKING, req("POST payment", "POST", f"{H}/payments/", None, {"booking_id": "{{booking_id}}", **body}, one_of([code, 404] if "booking_id" in body else [code]))],
        "SELECT COUNT(*) AS n FROM payments_payment", count_is(n), f"HTTP {code}; {n} payment row(s)")
add("API-PAY-15", M, "List payments of one booking", "EP (filter)",
    [CREATE_BOOKING, NEW_PAY(), req("GET ?booking_id", "GET", f"{H}/payments/?booking_id={{{{booking_id}}}}", tests=st(200) +
                                    "pm.collectionVariables.set('api_total', (res.results || res).length);")],
    "SELECT COUNT(*) AS n FROM payments_payment WHERE booking_id={{booking_id}}", TOTAL_EQ_DB, "HTTP 200; 1 payment")
add("API-PAY-16", M, "Retrieve a payment", "Positive",
    [CREATE_BOOKING, NEW_PAY(), req("GET payment", "GET", f"{H}/payments/{{{{payment_id}}}}/", tests=st(200) +
                                    "pm.collectionVariables.set('api_total', res.amount);")],
    "SELECT amount AS n FROM payments_payment WHERE id={{payment_id}}", TOTAL_EQ_DB, "HTTP 200; amount equals DB")
add("API-PAY-17", M, "Retrieve a non-existing payment", "Negative (invalid id)",
    [req("GET 999999", "GET", f"{H}/payments/999999/", tests=st(404))],
    "SELECT COUNT(*) AS n FROM payments_payment", count_is(0), "HTTP 404")
ADMIN_BODY = {"booking": "{{booking_id}}", "method": 2, "amount": 1000000, "status": "1"}
for i, (title, override, auth, code) in enumerate([
        ("valid record", {}, "admin", 200), ("no booking", {"booking": None}, "admin", 400),
        ("method 9", {"method": 9}, "admin", 400), ("amount 0", {"amount": 0}, "admin", 400),
        ("status 'xyz'", {"status": "xyz"}, "admin", 400), ("malformed token", {}, "bad", 401)]):
    body = {k: v for k, v in {**ADMIN_BODY, **override}.items() if v is not None}
    add(f"API-PAY-{18 + i}", M, f"Admin payment record: {title}", "Positive" if code == 200 else "Negative / BVA",
        [CREATE_BOOKING, req("POST payments/create", "POST", f"{H}/payments/payments/create/", auth, body, st(code))],
        "SELECT COUNT(*) AS n FROM payments_payment", count_is(1 if code == 200 else 0), f"HTTP {code}")
for i, (title, method, suffix, auth, body, code, sql, test) in enumerate([
        ("Admin updates the amount", "PATCH", "{{payment_id}}/update/", "admin", {"amount": 1800000}, 200,
         "SELECT amount AS n FROM payments_payment WHERE id={{payment_id}}", count_is(1800000, "amount")),
        ("Anonymous update", "PATCH", "{{payment_id}}/update/", None, {"amount": 1}, 401,
         "SELECT COUNT(*) AS n FROM payments_payment WHERE amount=1", count_is(0)),
        ("Update with unknown status", "PATCH", "{{payment_id}}/update/", "admin", {"status": "xyz"}, 400,
         "SELECT COUNT(*) AS n FROM payments_payment WHERE status='xyz'", count_is(0)),
        ("Admin deletes a payment", "DELETE", "{{payment_id}}/delete/", "admin", None, 200,
         "SELECT COUNT(*) AS n FROM payments_payment", count_is(0)),
        ("Anonymous delete", "DELETE", "{{payment_id}}/delete/", None, None, 401,
         "SELECT COUNT(*) AS n FROM payments_payment", count_is(1)),
        ("Delete a non-existing payment", "DELETE", "999999/delete/", "admin", None, 404,
         "SELECT COUNT(*) AS n FROM payments_payment", count_is(1)),
        ("Read payment detail", "GET", "{{payment_id}}/", None, None, 200,
         "SELECT COUNT(*) AS n FROM payments_payment", count_is(1)),
        ("Anonymous delete via detail route", "DELETE", "{{payment_id}}/", None, None, 401,
         "SELECT COUNT(*) AS n FROM payments_payment", count_is(1)),
        ("Anonymous update via detail route", "PATCH", "{{payment_id}}/", None, {"amount": 1}, 401,
         "SELECT COUNT(*) AS n FROM payments_payment WHERE amount=1", count_is(0))]):
    add(f"API-PAY-{24 + i}", M, title, "Negative (security)" if code == 401 else "CRUD",
        [CREATE_BOOKING, NEW_PAY(), req(f"{method} payment", method, f"{H}/payments/payments/{suffix}", auth, body, st(code))],
        sql, test, f"HTTP {code}")
add("API-PAY-33", M, "Confirm cash for a member booking without guest info", "EP (no guest info)",
    [CREATE_BOOKING, NEW_PAY(), req("POST confirm_cash", "POST", f"{H}/payments/{{{{payment_id}}}}/confirm_cash/", tests=st(200))],
    "SELECT status AS n FROM bookings_booking WHERE id={{booking_id}}", count_is(2, "status CONFIRMED"), "HTTP 200; booking CONFIRMED")
WITH_GUEST = req("Precondition - add guest info", "PATCH", f"{H}/bookings/{{{{booking_id}}}}/", "customer", {"guest_info": guest()}, st(200))
add("API-PAY-34", M, "Confirm cash twice", "Idempotency",
    [CREATE_BOOKING, WITH_GUEST, NEW_PAY(), req("confirm #1", "POST", f"{H}/payments/{{{{payment_id}}}}/confirm_cash/", tests=st(200)),
     req("confirm #2", "POST", f"{H}/payments/{{{{payment_id}}}}/confirm_cash/", tests=st(400))],
    "SELECT COUNT(*) AS n FROM notifications_notification", count_is(1), "Second call HTTP 400; 1 notification")
add("API-PAY-35", M, "Confirm cash for a non-existing payment", "Negative (invalid id)",
    [req("POST confirm_cash 999999", "POST", f"{H}/payments/999999/confirm_cash/", tests=st(404))],
    "SELECT COUNT(*) AS n FROM notifications_notification", count_is(0), "HTTP 404")
add("API-PAY-36", M, "Confirm cash for an anonymous guest booking", "EP (guest)",
    [req("POST guest booking", "POST", f"{H}/bookings/", None, bk(), st(201), setvars="pm.collectionVariables.set('booking_id', res.booking_id);"),
     NEW_PAY(), req("POST confirm_cash", "POST", f"{H}/payments/{{{{payment_id}}}}/confirm_cash/", tests=st(200))],
    "SELECT COUNT(*) AS n FROM notifications_notification WHERE email='customer@agoda.local'", count_is(1), "HTTP 200; notification to guest e-mail")
add("API-PAY-37", M, "Pay a payment already marked SUCCESS", "State (processed)",
    [CREATE_BOOKING, NEW_PAY(1), req("set SUCCESS", "PATCH", f"{H}/payments/payments/{{{{payment_id}}}}/update/", "admin", {"status": "2"}, st(200)),
     req("POST pay", "POST", f"{H}/payments/{{{{payment_id}}}}/pay/", None, {"success_url": "http://x/ok", "cancel_url": "http://x/no"}, st(400))],
    "SELECT COUNT(*) AS n FROM payments_payment WHERE transaction_id IS NOT NULL", count_is(0), "HTTP 400 'already processed'")
add("API-PAY-38", M, "Pay after cash was confirmed", "State (processed)",
    [CREATE_BOOKING, WITH_GUEST, NEW_PAY(2), req("confirm_cash", "POST", f"{H}/payments/{{{{payment_id}}}}/confirm_cash/", tests=st(200)),
     req("POST pay", "POST", f"{H}/payments/{{{{payment_id}}}}/pay/", None, {"success_url": "http://x/ok", "cancel_url": "http://x/no"}, st(400))],
    "SELECT COUNT(*) AS n FROM payments_payment WHERE transaction_id IS NOT NULL", count_is(0), "HTTP 400")
add("API-PAY-39", M, "Pay when the payment gateway is unavailable", "Error handling",
    [CREATE_BOOKING, NEW_PAY(1), req("POST pay", "POST", f"{H}/payments/{{{{payment_id}}}}/pay/", None,
                                     {"success_url": "http://x/ok", "cancel_url": "http://x/no"}, st(400) +
                                     "pm.test('error detail', () => pm.expect(res.detail).to.be.a('string'));")],
    "SELECT COUNT(*) AS n FROM payments_payment WHERE transaction_id IS NOT NULL", count_is(0), "HTTP 400 with detail; no session id stored")
add("API-PAY-40", M, "Pay a non-existing payment", "Negative (invalid id)",
    [req("POST pay 999999", "POST", f"{H}/payments/999999/pay/", None, {"success_url": "http://x", "cancel_url": "http://y"}, st(404))],
    "SELECT COUNT(*) AS n FROM payments_payment", count_is(0), "HTTP 404")
add("API-PAY-41", M, "Capture a non-existing payment", "Negative (invalid id)",
    [req("POST capture 999999", "POST", f"{H}/payments/999999/capture/", tests=st(404))],
    "SELECT COUNT(*) AS n FROM payments_payment", count_is(0), "HTTP 404")
add("API-PAY-42", M, "Capture a payment that never started checkout", "Error handling",
    [CREATE_BOOKING, NEW_PAY(1), req("POST capture", "POST", f"{H}/payments/{{{{payment_id}}}}/capture/", tests=st(400))],
    "SELECT status AS n FROM bookings_booking WHERE id={{booking_id}}", count_is(1, "status"), "HTTP 400; booking unchanged")
for i, (q, sql) in enumerate([("method=2", "method=2"), ("min_final_price=1000000", "1=1"), ("pageSize=1", "1=1")]):
    add(f"API-PAY-{43 + i}", M, f"Admin payment list ?{q}", "EP (filter)",
        [CREATE_BOOKING, NEW_PAY(2), req("GET payments", "GET", f"{H}/payments/payments/?{q}", "admin", tests=st(200) + SAVE_TOTAL)],
        f"SELECT COUNT(*) AS n FROM payments_payment WHERE {sql}", TOTAL_EQ_DB, "HTTP 200; total equals DB")
add("API-PAY-46", M, "Admin payment list by booking code", "EP (filter)",
    [CREATE_BOOKING, NEW_PAY(2), req("GET booking", "GET", f"{H}/bookings/{{{{booking_id}}}}/", tests=st(200) +
                                     "pm.collectionVariables.set('api_code', res.booking_code);"),
     req("GET ?booking__booking_code", "GET", f"{H}/payments/payments/?booking__booking_code={{{{api_code}}}}", "admin", tests=st(200) + SAVE_TOTAL)],
    "SELECT COUNT(*) AS n FROM payments_payment", TOTAL_EQ_DB, "HTTP 200; 1 payment")
add("API-PAY-47", M, "Payment overview list", "Positive",
    [req("GET overview", "GET", f"{H}/payments/payments/overview/", "admin", tests=st(200))],
    "SELECT COUNT(*) AS n FROM payments_payment", count_is(0), "HTTP 200")
add("API-PAY-48", M, "Create payment for a cancelled booking", "State transition (invalid)",
    [CREATE_BOOKING, req("cancel", "POST", f"{H}/bookings/{{{{booking_id}}}}/cancel/", "customer", tests=st(200)),
     req("POST payment", "POST", f"{H}/payments/", None, {"booking_id": "{{booking_id}}"}, st(400))],
    "SELECT COUNT(*) AS n FROM payments_payment", count_is(0), "HTTP 400; no payment for a cancelled booking")
add("API-PAY-49", M, "Anonymous user creates a payment", "Negative (security)",
    [CREATE_BOOKING, req("POST payment anonymous", "POST", f"{H}/payments/", None, {"booking_id": "{{booking_id}}"}, st(401))],
    "SELECT COUNT(*) AS n FROM payments_payment", count_is(0), "HTTP 401; no row")
add("API-PAY-50", M, "Payment amount for a booking without promotion", "EP (no discount)",
    [CREATE_BOOKING, NEW_PAY(2)],
    "SELECT p.amount AS n, b.final_price AS f FROM payments_payment p JOIN bookings_booking b ON b.id=p.booking_id",
    "pm.test('amount = final_price', () => pm.expect(rows[0].n).to.eql(rows[0].f));", "HTTP 201; amount = final_price")

# ====================================================================== PROMOTIONS 11-50
M = "Promotions"
for i, (q, sql) in enumerate([("pageSize=1", "1=1"), ("promotion_type=1", "promotion_type=1"),
                              ("promotion_type=2", "promotion_type=2"), ("min_date={{today}}", "end_date>='{{today}}'")]):
    add(f"API-PRM-{11 + i}", M, f"Promotion list ?{q.split('=')[0]}", "EP (filter)",
        [req("GET promotions", "GET", f"{H}/promotions/?{q}", tests=st(200) + SAVE_TOTAL)],
        f"SELECT COUNT(*) AS n FROM promotions_promotion WHERE {sql}", TOTAL_EQ_DB, "HTTP 200; total equals DB")
add("API-PRM-15", M, "Promotion list sorted by title", "EP (sort)",
    [req("GET ?sort=title-asc", "GET", f"{H}/promotions/?sort=title-asc", tests=st(200) +
         "const t = res.data.map(p => p.title); pm.test('ordered', () => pm.expect(t).to.eql([...t].sort((a, b) => a < b ? -1 : 1)));")],
    "SELECT COUNT(*) AS n FROM promotions_promotion", count_is(4), "HTTP 200; ascending titles")
add("API-PRM-16", M, "Promotion list sorted by an unknown field", "Negative (invalid sort)",
    [req("GET ?sort=hacker-desc", "GET", f"{H}/promotions/?sort=hacker-desc", tests=one_of([200, 400]))],
    "SELECT COUNT(*) AS n FROM promotions_promotion", count_is(4), "HTTP 200 (ignored) or 400; never 500")
for i, bad in enumerate(["999999", "abc"]):
    add(f"API-PRM-{17 + i}", M, f"Promotion detail with id '{bad}'", "Negative (invalid id)",
        [req("GET detail", "GET", f"{H}/promotions/{bad}/", tests=st(404))],
        "SELECT COUNT(*) AS n FROM promotions_promotion", count_is(4), "HTTP 404")
PROMO = {"title": "API Promo", "discount_percent": 20, "discount_amount": 0, "start_date": "{{promo_start}}", "end_date": "{{promo_end}}"}
for i, (ptype, key, var_name, table) in enumerate([("flight", "flights", "flight_id", "flightpromotion"),
                                                   ("car", "cars", "car_id", "carpromotion"),
                                                   ("activity", "actDates", "actdate_id", "activitypromotion")]):
    add(f"API-PRM-{19 + i}", M, f"Admin creates a {ptype} promotion", "Positive + CheckDB",
        [req("POST create-details", "POST", f"{H}/promotions/create-details/", "admin",
             {**PROMO, "type": ptype, key: [{"id": f"{{{{{var_name}}}}}"}]}, st(201))],
        f"SELECT COUNT(*) AS n FROM promotions_{table} t JOIN promotions_promotion p ON p.id=t.promotion_id WHERE p.title='API Promo'",
        count_is(1), f"HTTP 201; 1 promotions_{table} row")
for i, (title, override, code, tech) in enumerate([
        ("flight promotion without flights", {"type": "flight", "flights": []}, 400, "Negative (mandatory)"),
        ("car promotion without cars", {"type": "car", "cars": []}, 400, "Negative (mandatory)"),
        ("activity promotion without dates", {"type": "activity", "actDates": []}, 400, "Negative (mandatory)"),
        ("no title", {"title": None}, 400, "Negative (mandatory)"),
        ("no start date", {"start_date": None}, 400, "Negative (mandatory)"),
        ("invalid date '31/02/2026'", {"start_date": "31/02/2026"}, 400, "EP (format)"),
        ("discount -10 %", {"discount_percent": -10}, 400, "EP (invalid negative percent)"),
        ("discount amount -1", {"discount_amount": -1}, 400, "BVA (< 0)"),
        ("discount exactly 100 %", {"discount_percent": 100}, 201, "BVA (= max)"),
        ("discount exactly 0 %", {"discount_percent": 0}, 201, "BVA (= min)"),
        ("start equal to end", {"start_date": "{{promo_start}}", "end_date": "{{promo_start}}"}, 400, "BVA (zero period)")]):
    body = {k: v for k, v in {**PROMO, "type": "hotel", "rooms": [{"id": "{{room_id}}"}], **override}.items() if v is not None}
    add(f"API-PRM-{22 + i}", M, f"Create promotion: {title}", tech,
        [req("POST create-details", "POST", f"{H}/promotions/create-details/", "admin", body, st(code))],
        "SELECT COUNT(*) AS n FROM promotions_promotion", count_is(5 if code == 201 else 4),
        f"HTTP {code}; promotions_promotion {'5' if code == 201 else '4 (unchanged)'}")
add("API-PRM-33", M, "Room-level discount overrides the header", "Decision (override)",
    [req("POST create-details", "POST", f"{H}/promotions/create-details/", "admin",
         {**PROMO, "type": "hotel", "rooms": [{"id": "{{room_id}}", "discount_percent": 35}]}, st(201))],
    "SELECT rp.discount_percent AS n FROM promotions_roompromotion rp JOIN promotions_promotion p ON p.id=rp.promotion_id WHERE p.title='API Promo'",
    count_is(35, "discount_percent"), "HTTP 201; room link stores 35 %")
add("API-PRM-34", M, "One valid and one invalid room", "EP (partial success)",
    [req("POST create-details", "POST", f"{H}/promotions/create-details/", "admin",
         {**PROMO, "type": "hotel", "rooms": [{"id": "{{room_id}}"}, {"id": 999999}]}, st(201) +
         "pm.test('error reported', () => pm.expect(JSON.stringify(res.data.errors)).to.include('999999'));")],
    "SELECT COUNT(*) AS n FROM promotions_roompromotion rp JOIN promotions_promotion p ON p.id=rp.promotion_id WHERE p.title='API Promo'",
    count_is(1), "HTTP 201; 1 link; error lists 999999")
add("API-PRM-35", M, "Flight promotion with a non-existing flight", "Negative + atomicity",
    [req("POST create-details", "POST", f"{H}/promotions/create-details/", "admin", {**PROMO, "type": "flight", "flights": [{"id": 999999}]}, st(400))],
    "SELECT COUNT(*) AS n FROM promotions_promotion", count_is(4), "HTTP 400; no orphan promotion")
add("API-PRM-36", M, "Admin promotion list", "Positive",
    [req("GET promotions-admin", "GET", f"{H}/promotions/promotions-admin/", "admin", tests=st(200))],
    "SELECT COUNT(*) AS n FROM promotions_promotion", count_is(4), "HTTP 200")
for i, (title, method, suffix, auth, body, code, sql, test) in enumerate([
        ("Admin renames a promotion", "PATCH", "update/", "admin", {"title": "Renamed"}, 200,
         "SELECT COUNT(*) AS n FROM promotions_promotion WHERE title='Renamed'", count_is(1)),
        ("Anonymous promotion edit", "PATCH", "update/", None, {"title": "Hack"}, 401,
         "SELECT COUNT(*) AS n FROM promotions_promotion WHERE title='Hack'", count_is(0)),
        ("Move end date before start date", "PATCH", "update/", "admin", {"end_date": "2020-01-01T00:00:00Z"}, 400,
         "SELECT COUNT(*) AS n FROM promotions_promotion WHERE end_date<start_date", count_is(0)),
        ("Anonymous promotion delete", "DELETE", "delete/", None, None, 401,
         "SELECT COUNT(*) AS n FROM promotions_promotion", count_is(4)),
        ("Admin deletes a promotion with its room links", "DELETE", "delete/", "admin", None, 200,
         "SELECT COUNT(*) AS n FROM promotions_roompromotion WHERE promotion_id={{promotion_id}}", count_is(0))]):
    add(f"API-PRM-{37 + i}", M, title, "Negative (security)" if code == 401 else "CRUD + CheckDB",
        [req(f"{method} promotion", method, f"{H}/promotions/promotions/{{{{promotion_id}}}}/{suffix}", auth, body, st(code))],
        sql, test, f"HTTP {code}")
RP = {"promotion": "{{promotion_id}}", "room": "{{room_id}}", "discount_percent": 15, "discount_amount": 0}
add("API-PRM-42", M, "Room promotion list", "Positive",
    [req("GET room-promotions", "GET", f"{H}/promotions/room-promotions/", "admin", tests=st(200))],
    "SELECT COUNT(*) AS n FROM promotions_roompromotion", count_is(23), "HTTP 200 (23 links in DB)")
add("API-PRM-43", M, "Admin links a room to a promotion", "Positive + CheckDB",
    [req("POST room-promotion", "POST", f"{H}/promotions/room-promotions/create/", "admin", RP, one_of([200, 201]))],
    "SELECT COUNT(*) AS n FROM promotions_roompromotion WHERE room_id={{room_id}}", count_is(1), "HTTP 200/201; 1 link")
add("API-PRM-44", M, "Same room linked twice", "Negative (duplicate)",
    [req("POST #1", "POST", f"{H}/promotions/room-promotions/create/", "admin", RP, one_of([200, 201])),
     req("POST #2", "POST", f"{H}/promotions/room-promotions/create/", "admin", RP, st(400))],
    "SELECT COUNT(*) AS n FROM promotions_roompromotion WHERE room_id={{room_id}}", count_is(1), "Second call HTTP 400; 1 link")
add("API-PRM-45", M, "Anonymous room-promotion link", "Negative (security)",
    [req("POST room-promotion", "POST", f"{H}/promotions/room-promotions/create/", None, RP, st(401))],
    "SELECT COUNT(*) AS n FROM promotions_roompromotion WHERE room_id={{room_id}}", count_is(0), "HTTP 401; no link")
LINK = req("Precondition - link room", "POST", f"{H}/promotions/room-promotions/create/", "admin", RP, one_of([200, 201]),
           setvars="pm.collectionVariables.set('rp_id', (res.data || res).id);")
add("API-PRM-46", M, "Admin changes the room discount", "Positive + CheckDB",
    [LINK, req("PATCH room-promotion", "PATCH", f"{H}/promotions/room-promotions/{{{{rp_id}}}}/update/", "admin", {"discount_percent": 25}, st(200))],
    "SELECT discount_percent AS n FROM promotions_roompromotion WHERE id={{rp_id}}", count_is(25, "discount_percent"), "HTTP 200; 25 % stored")
add("API-PRM-47", M, "Admin removes a room link", "Positive + CheckDB",
    [LINK, req("DELETE room-promotion", "DELETE", f"{H}/promotions/room-promotions/{{{{rp_id}}}}/delete/", "admin", tests=one_of([200, 204]))],
    "SELECT COUNT(*) AS n FROM promotions_roompromotion WHERE id={{rp_id}}", count_is(0), "HTTP 200/204; link removed; promotion kept")
for i, kind in enumerate(["car", "flight", "activity"]):
    add(f"API-PRM-{48 + i}", M, f"{kind.capitalize()} promotion list", "Positive",
        [req(f"GET {kind}-promotions", "GET", f"{H}/promotions/{kind}-promotions/", "admin", tests=st(200))],
        f"SELECT COUNT(*) AS n FROM promotions_{kind}promotion", count_is(0), "HTTP 200 (0 links in DB)")
