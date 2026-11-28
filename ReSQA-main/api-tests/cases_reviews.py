"""Review API contracts. Each case has a real SQL check and framework rollback."""
from cases import H, st

REVIEWS=[]

def step(name,method,url,auth=None,body=None,tests="",setvars=None):
    out={"name":name,"method":method,"url":url,"auth":auth,"tests":tests}
    if body is not None:out["body"]=body
    if setvars:out["setvars"]=setvars
    return out

def add(cid,title,technique,steps,sql,tests,expected):
    REVIEWS.append(dict(id=cid,module="Reviews",title=title,technique=technique,steps=steps,
                        checkdb={"sql":sql,"tests":tests},expected=expected))

def body(comment,rating=5):
    return {"service_type":1,"service_ref_id":"{{hotel_id}}","rating":rating,"comment":comment}

def created(comment="API review original"):
    return step("Customer creates own review","POST",H+"/reviews/reviews/create/","customer",body(comment),st(200),
                "pm.collectionVariables.set('review_id', res.data.id);")

COUNT="pm.test('no review inserted',()=>pm.expect(Number(rows[0].n)).to.eql(0));"
EXACT="pm.test('exact review row',()=>{pm.expect(rows).to.have.length(1);pm.expect(Number(rows[0].rating)).to.eql(5);pm.expect(Number(rows[0].user_id)).to.eql(Number(pm.collectionVariables.get('customer_id')));});"

# Test Case ID: API-REV-01
add("API-REV-01","Guests can read the hotel's reviews","EP (anonymous reader)",
    [step("List hotel reviews","GET",H+"/reviews/reviews/?service_type=1&service_ref_id={{hotel_id}}",tests=st(200))],
    "SELECT COUNT(*) AS n FROM reviews_review WHERE service_type=1 AND service_ref_id={{hotel_id}}",
    "pm.test('list total equals DB',()=>pm.expect(Number(pm.collectionVariables.get('review_list_total'))).to.eql(Number(rows[0].n)));",
    "HTTP 200; meta.totalItems equals the filtered database count; no writes")
REVIEWS[-1]['steps'][0]['setvars']="pm.collectionVariables.set('review_list_total',res.meta.totalItems);"

# Test Case ID: API-REV-02
add("API-REV-02","Customer creates one review and updates statistics","Use Case + CheckDB",
    [created()],
    "SELECT r.user_id,r.rating,r.comment,h.review_count,h.avg_star FROM reviews_review r JOIN hotels_hotel h ON h.id=r.service_ref_id WHERE r.id={{review_id}}",
    EXACT+"\npm.test('statistics updated',()=>{pm.expect(Number(rows[0].review_count)).to.eql(1);pm.expect(Number(rows[0].avg_star)).to.eql(5);pm.expect(rows[0].comment).to.eql('API review original');});",
    "HTTP 200; one customer review, rating=5, exact comment; hotel review_count=1 and avg_star=5")

# Test Case ID: API-REV-03
add("API-REV-03","Anonymous review creation is rejected","EP (unauthenticated writer)",
    [step("Guest submits review","POST",H+"/reviews/reviews/create/",body=body("API guest probe"),tests=st(401))],
    "SELECT COUNT(*) AS n FROM reviews_review WHERE comment='API guest probe'",COUNT,
    "HTTP 401; no guest review is inserted")

for number,rating in [(4,0),(5,6)]:
    # Test Case IDs: API-REV-04, API-REV-05 — outside the 1–5 rating contract.
    comment=f"API invalid rating {rating}"
    add(f"API-REV-{number:02d}",f"Reject rating {rating}","BVA (outside 1..5)",
        [step("Customer submits invalid rating","POST",H+"/reviews/reviews/create/","customer",body(comment,rating),st(400))],
        f"SELECT COUNT(*) AS n FROM reviews_review WHERE comment='{comment}'",COUNT,
        "HTTP 400; invalid star rating is not stored")

for number,comment in [(6,""),(7,"     ")]:
    # Test Case IDs: API-REV-06, API-REV-07 — empty and whitespace-only partitions.
    add(f"API-REV-{number:02d}","Reject "+("empty" if not comment else "whitespace-only")+" review comment","EP (nonblank comment contract)",
        [step("Customer submits blank comment","POST",H+"/reviews/reviews/create/","customer",body(comment),st(400))],
        "SELECT COUNT(*) AS n FROM reviews_review WHERE service_type=1 AND service_ref_id={{hotel_id}} AND trim(coalesce(comment,''))=''",COUNT,
        "HTTP 400; no blank review row")

# Test Case ID: API-REV-08
add("API-REV-08","Author edits the same review","Use Case (edit) + CheckDB",
    [created(),step("Author updates comment","PATCH",H+"/reviews/reviews/{{review_id}}/update/","customer",{"comment":"API review edited"},st(200))],
    "SELECT id,user_id,comment FROM reviews_review WHERE service_type=1 AND service_ref_id={{hotel_id}}",
    "pm.test('same ID, same author, no duplicate',()=>{pm.expect(rows).to.have.length(1);pm.expect(Number(rows[0].id)).to.eql(Number(pm.collectionVariables.get('review_id')));pm.expect(Number(rows[0].user_id)).to.eql(Number(pm.collectionVariables.get('customer_id')));pm.expect(rows[0].comment).to.eql('API review edited');});",
    "HTTP 200; original review ID and author retained; comment changed; no duplicate")

# Test Case ID: API-REV-09
add("API-REV-09","Another user cannot edit a customer's review","EP (ownership)",
    [created(),step("Other owner attempts edit","PATCH",H+"/reviews/reviews/{{review_id}}/update/","owner",{"comment":"API unauthorized edit"},
        "pm.test('ownership denied',()=>pm.expect(pm.response.code).to.be.oneOf([403,404]));")],
    "SELECT comment FROM reviews_review WHERE id={{review_id}}",
    "pm.test('review unchanged',()=>{pm.expect(rows).to.have.length(1);pm.expect(rows[0].comment).to.eql('API review original');});",
    "HTTP 403 or 404; customer's review is unchanged")

# Test Case ID: API-REV-10
add("API-REV-10","Author deletes the last review","Use Case (delete) + CheckDB",
    [created(),step("Author deletes review","DELETE",H+"/reviews/reviews/{{review_id}}/delete/","customer",tests=st(200))],
    "SELECT (SELECT COUNT(*) FROM reviews_review WHERE id={{review_id}}) AS n,review_count,avg_star FROM hotels_hotel WHERE id={{hotel_id}}",
    "pm.test('review deleted and aggregate reset',()=>{pm.expect(Number(rows[0].n)).to.eql(0);pm.expect(Number(rows[0].review_count)).to.eql(0);pm.expect(Number(rows[0].avg_star)).to.eql(0);});",
    "HTTP 200; review removed; hotel count and average reset to zero")

# Test Case ID: API-REV-11
add("API-REV-11","Another user cannot delete a customer's review","EP (ownership)",
    [created(),step("Other owner attempts deletion","DELETE",H+"/reviews/reviews/{{review_id}}/delete/","owner",tests=
        "pm.test('ownership denied',()=>pm.expect(pm.response.code).to.be.oneOf([403,404]));")],
    "SELECT COUNT(*) AS n FROM reviews_review WHERE id={{review_id}}",
    "pm.test('review retained',()=>pm.expect(Number(rows[0].n)).to.eql(1));",
    "HTTP 403 or 404; review row remains")

for number,comment in [(12,"Phòng đẹp 🌊"),(13,"<script>alert('x')</script>")]:
    # Test Case IDs: API-REV-12, API-REV-13 — literal storage; FE non-execution is tested separately.
    add(f"API-REV-{number:02d}","Preserve "+("Unicode review text" if number==12 else "literal markup"),"EP (text representation)",
        [created(comment)],"SELECT comment FROM reviews_review WHERE id={{review_id}}",
        "pm.test('exact stored comment',()=>{pm.expect(rows).to.have.length(1);pm.expect(rows[0].comment).to.eql("+__import__('json').dumps(comment,ensure_ascii=False)+");});",
        "HTTP 200; one review stores the exact supplied text (does not alone prove XSS prevention)")

# Test Case ID: API-REV-14
add("API-REV-14","Missing review detail returns 404","EP (missing ID)",
    [step("Get nonexistent review","GET",H+"/reviews/reviews/999999/",tests=st(404))],
    "SELECT COUNT(*) AS n FROM reviews_review WHERE id=999999",COUNT,
    "HTTP 404; no new review is created")
