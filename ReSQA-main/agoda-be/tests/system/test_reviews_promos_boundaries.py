"""Focused, easy-to-demonstrate boundaries, delete flows and promotion decision rows."""
from datetime import timedelta
import re
import pytest
from django.utils import timezone
from .conftest import case, row, db_execute, db_query
from .test_reviews_promos import write_review
from .test_reviews_promos_ext import open_reviews


@pytest.mark.parametrize("length", [
    # Test Case ID: SYS-RVP-42 — one character below the visible UI maximum.
    row("SYS-RVP-42", "A 499-character comment is saved intact", "BVA (max-1)",
        "1. Login customer\n2. Enter 5 stars and 499 A characters\n3. Submit\n4. Compare UI and DB", "499 A characters; 5 stars", "One review stores exactly 499 A characters and is displayed", 499),
    # Test Case ID: SYS-RVP-43 — exactly the visible UI maximum.
    row("SYS-RVP-43", "A 500-character comment is saved intact", "BVA (max)",
        "1. Login customer\n2. Enter 5 stars and 500 A characters\n3. Submit\n4. Compare UI and DB", "500 A characters; 5 stars", "One review stores exactly 500 A characters and is displayed", 500),
])
def test_comment_upper_bound(page, data, actual, length):
    open_reviews(page, data)
    content = "A" * length
    box = page.locator("textarea[placeholder='Chia sẻ trải nghiệm của bạn về khách sạn...']")
    assert box.get_attribute("maxlength") == "500"
    write_review(page, 5, content)
    rows = db_query("SELECT rating, comment FROM reviews_review WHERE service_type=1 AND service_ref_id=?", (data["hotel"]["id"],))
    actual["text"] = f"input={length}; stored lengths={[len(r['comment']) for r in rows]}; exact={bool(rows) and rows[0]['comment']==content}"
    assert len(rows) == 1 and rows[0]["comment"] == content and rows[0]["rating"] == 5
    assert page.get_by_text(content, exact=True).is_visible()


@case("SYS-RVP-44", "A comment without a selected star rating is rejected", "EP (missing mandatory rating)",
      "1. Login customer\n2. Enter a non-empty comment without selecting any star\n3. Submit\n4. Check validation and DB",
      "rating=0 (no star selected); comment='Missing rating probe'", "Required-field feedback is displayed; no review is inserted")
def test_missing_rating(page, data, actual):
    # Test Case ID: SYS-RVP-44
    from .conftest import visible_errors
    open_reviews(page, data)
    count_before = db_query("SELECT COUNT(*) AS n FROM reviews_review")[0]["n"]
    write_review(page, 0, "Missing rating probe")
    messages = visible_errors(page)
    count_after = db_query("SELECT COUNT(*) AS n FROM reviews_review")[0]["n"]
    actual["text"] = f"messages={messages}; row count before={count_before}, after={count_after}"
    assert count_after == count_before and any("Vui lòng" in m for m in messages)


@pytest.mark.parametrize("confirm", [
    # Test Case ID: SYS-RVP-45 — cancel a destructive action.
    row("SYS-RVP-45", "Cancel review deletion", "Use Case (cancel alternative)",
        "1. Create own review\n2. Click its delete icon\n3. Choose Hủy\n4. Confirm the review and DB row remain", "Own 4-star review; Hủy", "The same review remains displayed and stored; statistics do not change", False),
    # Test Case ID: SYS-RVP-46 — delete the last review and recalculate statistics.
    row("SYS-RVP-46", "Confirm deletion of the last own review", "Use Case + state change + CheckDB",
        "1. Create own review\n2. Click its delete icon\n3. Choose Xóa\n4. Check the row and hotel statistics", "Own last review; Xóa", "Review is removed; review_count=0 and avg_star=0; no stale review remains", True),
])
def test_review_delete_confirmation(page, data, actual, confirm):
    open_reviews(page, data)
    comment = "Delete confirmation probe"
    write_review(page, 4, comment)
    before = db_query("SELECT id,comment FROM reviews_review WHERE service_type=1 AND service_ref_id=?", (data["hotel"]["id"],))
    assert len(before) == 1
    page.locator("button:has(span[aria-label=delete])").first.click()
    popover = page.locator(".ant-popover:visible")
    popover.get_by_role("button", name="Xóa" if confirm else "Hủy", exact=True).click()
    page.wait_for_timeout(1200)
    after = db_query("SELECT id,comment FROM reviews_review WHERE service_type=1 AND service_ref_id=?", (data["hotel"]["id"],))
    hotel = db_query("SELECT review_count,avg_star FROM hotels_hotel WHERE id=?", (data["hotel"]["id"],))[0]
    actual["text"] = f"confirm={confirm}; before={before}; after={after}; hotel={hotel}"
    if confirm:
        assert not after and hotel["review_count"] == 0 and hotel["avg_star"] == 0
        assert page.get_by_text(comment, exact=True).count() == 0
    else:
        assert after == before and hotel["review_count"] == 1 and hotel["avg_star"] == 4
        assert page.get_by_text(comment, exact=True).is_visible()


@pytest.mark.parametrize("condition", [
    # Test Case ID: SYS-RVP-47 — active flag alone makes the promotion ineligible.
    row("SYS-RVP-47", "Inactive promotion is not applied to the room price", "EP / decision rule (inactive)",
        "1. Keep valid dates, switch campaign off\n2. Open hotel\n3. Inspect the Standard room price", "is_active=0; valid dates", "Base room price 800,000 VND remains; 720,000 VND and the active campaign label are absent", "inactive"),
    # Test Case ID: SYS-RVP-48 — start date alone makes the promotion ineligible.
    row("SYS-RVP-48", "A promotion that starts tomorrow is not applied", "EP / decision rule (not started)",
        "1. Keep campaign on, move start to tomorrow\n2. Open hotel\n3. Inspect room price", "is_active=1; start=tomorrow; end=30 days later", "Base room price 800,000 VND remains; no discount is applied before the start", "future"),
    # Test Case ID: SYS-RVP-49 — the campaign does not cover an unlinked room.
    row("SYS-RVP-49", "A room without a campaign link is not discounted", "EP / decision rule (unlinked room)",
        "1. Keep campaign on and in date\n2. Remove the Standard room link in the isolated fixture\n3. Open hotel and inspect room price", "Valid campaign; no RoomPromotion link for room #1", "Room keeps its base price; no campaign discount is applied to the unlinked room", "unlinked"),
])
def test_ineligible_room_promotion(page, data, actual, condition):
    # These are explicit fixture changes; the framework restores the BEFORE DB afterwards.
    campaign_id = data["promo"]["id"]
    now = timezone.now()
    start, end = now - timedelta(days=1), now + timedelta(days=30)
    active = 0 if condition == "inactive" else 1
    if condition == "future":
        start = now + timedelta(days=1)
    db_execute("UPDATE promotions_promotion SET is_active=?,start_date=?,end_date=? WHERE id=?", (active, start.isoformat(), end.isoformat(), campaign_id))
    if condition == "unlinked":
        db_execute("DELETE FROM promotions_roompromotion WHERE room_id=?", (data["cheapest"]["id"],))
    page.goto(f"{data['hotel_url']}?{data['dates']}")
    page.wait_for_selector("button:has-text('Đặt ngay')")
    text = page.inner_text("body")
    actual["text"] = f"condition={condition}; base 800,000={'đ 800.000' in text}; discount 720,000={'đ 720.000' in text}"
    assert re.search(r"800[.,]000", text) and "đ 720.000" not in text
