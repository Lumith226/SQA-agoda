"""System tests - Authentication, data-driven part (SYS-AUTH-13 .. SYS-AUTH-06)."""
import pytest

from .conftest import ADMIN, FE, db_query, login_fe, row, visible_errors

LOGIN_STEPS = "1. Open /login\n2. Enter the username and password\n3. Click 'Đăng nhập'"


def try_login(page, username, password, submit="click"):
    page.goto(f"{FE}/login")
    page.fill("#username", username)
    page.fill("#password", password)
    if submit == "enter":
        page.press("#password", "Enter")
    else:
        page.click("button:has-text('Đăng nhập')")
    page.wait_for_timeout(2500)
    return page.evaluate("localStorage.getItem('access_token_agoda')")


@pytest.mark.parametrize("username,password,should_login,expected_msg", [
    row("SYS-AUTH-13", "Login with only the username", "Appendix F - mandatory", LOGIN_STEPS, "username customer; password empty",
        "'Vui lòng nhập mật khẩu!'; no token", "customer", "", False, "Vui lòng nhập mật khẩu!"),
    row("SYS-AUTH-14", "Login with only the password", "Appendix F - mandatory", LOGIN_STEPS, "username empty; password 123456",
        "'Vui lòng nhập username!'; no token", "", "123456", False, "Vui lòng nhập username!"),
    row("SYS-AUTH-15", "Password of 5 characters", "BVA (min length - 1)", LOGIN_STEPS, "password 12345",
        "'Mật khẩu phải có ít nhất 6 ký tự!'; no token", "customer", "12345", False, "ít nhất 6 ký tự"),
    row("SYS-AUTH-16", "Password of exactly 6 characters (correct)", "BVA (min length)", LOGIN_STEPS, "customer / 123456",
        "Logged in", "customer", "123456", True, None),
    row("SYS-AUTH-17", "SQL injection in the username", "Appendix F - security input", LOGIN_STEPS, "username \"' OR 1=1 --\"",
        "Login refused with a message; no token", "' OR 1=1 --", "whatever1", False, ""),
    row("SYS-AUTH-18", "Username of 300 characters", "BVA (very long input)", LOGIN_STEPS, "username 'a' x 300",
        "Login refused with a message; no crash", "a" * 300, "123456", False, ""),
    row("SYS-AUTH-19", "Username in a different letter case", "EP (case sensitivity)", LOGIN_STEPS, "username 'CUSTOMER'",
        "Login refused (usernames are case-sensitive)", "CUSTOMER", "123456", False, ""),
    row("SYS-AUTH-20", "Unicode username that does not exist", "EP (unicode)", LOGIN_STEPS, "username 'khách hàng'",
        "Login refused with a message", "khách hàng", "123456", False, ""),
    row("SYS-AUTH-38", "Admin account logs in on the client site", "EP (other role)", LOGIN_STEPS, "admin / 123456",
        "Logged in", "admin", "123456", True, None),
    row("SYS-AUTH-21", "Owner account logs in on the client site", "EP (other role)", LOGIN_STEPS, "owner / 123456",
        "Logged in", "owner", "123456", True, None),
])
def test_login_table(page, actual, username, password, should_login, expected_msg):
    token = try_login(page, username, password)
    messages = visible_errors(page)
    actual["text"] = f"token stored: {bool(token)}; messages: {messages}; URL {page.url}"
    assert bool(token) is should_login
    if not should_login:
        assert messages and (expected_msg is None or expected_msg == "" or any(expected_msg in m for m in messages))


@pytest.mark.parametrize("dummy", [
    row("SYS-AUTH-02", "Enter key submits the login form", "Appendix D - default button", "1. Open /login\n2. Type credentials\n3. Press Enter in the password box",
        "customer / 123456 + Enter", "Logged in without clicking the button", 0),
])
def test_login_enter(page, actual, dummy):
    token = try_login(page, "customer", "123456", submit="enter")
    actual["text"] = f"token stored: {bool(token)}"
    assert token


@pytest.mark.parametrize("link_text,expected_path", [
    row("SYS-AUTH-03", "'Quên mật khẩu' link", "Appendix D - links", "1. Open /login\n2. Click the forgot-password link",
        "Link on /login", "Opens /forgot-password", "Quên mật khẩu", "/forgot-password"),
    row("SYS-AUTH-04", "'Đăng ký' link on the login page", "Appendix D - links", "1. Open /login\n2. Click 'Đăng ký'",
        "Link on /login", "Opens /register", "Đăng ký", "/register"),
])
def test_login_links(page, actual, link_text, expected_path):
    page.goto(f"{FE}/login")
    page.locator(f"a:has-text('{link_text}')").first.click()
    page.wait_for_timeout(1500)
    actual["text"] = f"URL {page.url}"
    assert page.url.startswith(FE + expected_path)


@pytest.mark.parametrize("field", [
    row("SYS-AUTH-05", "Remember-me checkbox on the login form", "Appendix D - controls", "1. Open /login\n2. Look for the 'remember' checkbox",
        "/login", "A 'remember me' checkbox is present and unticked by default", "remember"),
])
def test_remember_checkbox(page, actual, field):
    page.goto(f"{FE}/login")
    page.wait_for_selector("#username")
    box = page.locator(f"#{field}")
    actual["text"] = f"present: {box.count() == 1}; checked: {box.is_checked() if box.count() else None}"
    assert box.count() == 1 and not box.is_checked()


VALID = {"first_name": "Trần", "last_name": "Thị B", "email": "tranb@test.local", "username": "tranthib",
         "phone_number": "0912345678", "password": "Abc@12345", "confirmPassword": "Abc@12345"}


def register(page, values, gender=True, agree=True):
    page.goto(f"{FE}/register")
    for field, value in values.items():
        if value is not None:
            page.fill(f"#{field}", value)
    if gender:
        page.click("#gender", force=True)
        page.click(".ant-select-item-option >> nth=0")
    if agree:
        page.check("#agreement")
    page.click("button:has-text('Đăng ký tài khoản') >> nth=-1")
    page.wait_for_timeout(2500)


REG_STEPS = "1. Open /register\n2. Fill every field with valid data except the one under test\n3. Click 'Đăng ký tài khoản'"


@pytest.mark.parametrize("field,message", [
    row("SYS-AUTH-22", "Register without 'Họ'", "Appendix F - mandatory", REG_STEPS, "Họ empty", "'Vui lòng nhập họ!'; no account", "first_name", "Vui lòng nhập họ!"),
    row("SYS-AUTH-23", "Register without 'Tên'", "Appendix F - mandatory", REG_STEPS, "Tên empty", "'Vui lòng nhập tên!'; no account", "last_name", "Vui lòng nhập tên!"),
    row("SYS-AUTH-24", "Register without e-mail", "Appendix F - mandatory", REG_STEPS, "Email empty", "'Vui lòng nhập email!'; no account", "email", "Vui lòng nhập email!"),
    row("SYS-AUTH-25", "Register without username", "Appendix F - mandatory", REG_STEPS, "Username empty", "'Vui lòng nhập username!'; no account", "username", "Vui lòng nhập username!"),
    row("SYS-AUTH-26", "Register without phone", "Appendix F - mandatory", REG_STEPS, "Phone empty", "'Vui lòng nhập số điện thoại!'; no account", "phone_number", "Vui lòng nhập số điện thoại!"),
    row("SYS-AUTH-27", "Register without password", "Appendix F - mandatory", REG_STEPS, "Password empty", "'Vui lòng nhập mật khẩu!'; no account", "password", "Vui lòng nhập mật khẩu!"),
    row("SYS-AUTH-28", "Register without confirm password", "Appendix F - mandatory", REG_STEPS, "Confirm empty", "'Vui lòng xác nhận mật khẩu!'; no account", "confirmPassword", "Vui lòng xác nhận mật khẩu!"),
])
def test_register_mandatory(page, actual, field, message):
    register(page, {**VALID, field: None})
    users = db_query("SELECT COUNT(*) AS n FROM accounts_customuser WHERE username='tranthib'")[0]["n"]
    actual["text"] = f"messages {visible_errors(page)}; account rows {users}"
    assert message in visible_errors(page) and users == 0


@pytest.mark.parametrize("gender,agree,message", [
    row("SYS-AUTH-29", "Register without gender", "Appendix F - mandatory", REG_STEPS, "Gender not chosen", "'Vui lòng chọn giới tính!'; no account", False, True, "Vui lòng chọn giới tính!"),
    row("SYS-AUTH-30", "Register without accepting the terms", "Appendix F - mandatory", REG_STEPS, "Agreement unticked", "'Vui lòng đồng ý với điều khoản!'; no account", True, False, "Vui lòng đồng ý với điều khoản!"),
])
def test_register_choices(page, actual, gender, agree, message):
    register(page, VALID, gender=gender, agree=agree)
    users = db_query("SELECT COUNT(*) AS n FROM accounts_customuser WHERE username='tranthib'")[0]["n"]
    actual["text"] = f"messages {visible_errors(page)}; account rows {users}"
    assert message in visible_errors(page) and users == 0


@pytest.mark.parametrize("override,valid", [
    row("SYS-AUTH-31", "E-mail without top-level domain", "EP (invalid e-mail)", REG_STEPS, "email 'a@b'", "Format error; no account", {"email": "a@b"}, False),
    row("SYS-AUTH-32", "Shortest valid e-mail", "BVA (valid e-mail)", REG_STEPS, "email 'a@b.vn'", "Account created", {"email": "a@b.vn"}, True),
    row("SYS-AUTH-33", "Phone number with letters", "EP (invalid phone)", REG_STEPS, "phone 'abcdefghij'", "Phone error; no account", {"phone_number": "abcdefghij"}, False),
    row("SYS-AUTH-34", "Phone number of 3 digits", "BVA (too short)", REG_STEPS, "phone '123'", "Phone error; no account", {"phone_number": "123"}, False),
    row("SYS-AUTH-35", "Weak password '123456'", "EP (weak password)", REG_STEPS, "password/confirm '123456'", "Password-strength error; no account", {"password": "123456", "confirmPassword": "123456"}, False),
    row("SYS-AUTH-36", "Username containing a space", "EP (invalid username)", REG_STEPS, "username 'tran thi b'", "Username error; no account", {"username": "tran thi b"}, False),
    row("SYS-AUTH-37", "E-mail already used by another account", "EP (duplicate)", REG_STEPS, "email customer@agoda.local", "'E-mail đã tồn tại'; no account", {"email": "customer@agoda.local"}, False),
])
def test_register_formats(page, actual, override, valid):
    values = {**VALID, **override}
    register(page, values)
    users = db_query("SELECT COUNT(*) AS n FROM accounts_customuser WHERE username=?", (values["username"],))[0]["n"]
    actual["text"] = f"URL {page.url}; messages {visible_errors(page)}; account rows {users}"
    assert users == (1 if valid else 0)


@pytest.mark.parametrize("dummy", [
    row("SYS-AUTH-45", "Successful registration goes to the login page", "Use Case (main flow)", REG_STEPS.replace(" except the one under test", ""),
        "Valid data", "Message 'Đăng ký thành công!' and redirect to /login", 0),
])
def test_register_redirect(page, actual, dummy):
    register(page, VALID)
    actual["text"] = f"URL {page.url}; messages {visible_errors(page)}"
    assert page.url.startswith(f"{FE}/login") and "Đăng ký thành công!" in visible_errors(page)


@pytest.mark.parametrize("dummy", [
    row("SYS-AUTH-46", "Session survives a page reload", "State (logged-in)", "1. Login\n2. Reload the page (F5)",
        "customer / 123456", "Still logged in; name shown in header", 0),
])
def test_session_reload(page, actual, dummy):
    login_fe(page)
    page.reload()
    page.wait_for_timeout(2500)
    shown = page.locator("text=Nguyễn Văn A").count() > 0
    actual["text"] = f"name shown after reload: {shown}"
    assert shown


@pytest.mark.parametrize("path", [
    row("SYS-AUTH-48", "Open the profile page without logging in", "Security (protected page)", "1. Open /profile while logged out",
        "/profile", "Redirect to /login (or a login prompt)", "/profile"),
    row("SYS-AUTH-49", "Open trip history without logging in", "Security (protected page)", "1. Open /profile/hotel while logged out",
        "/profile/hotel", "Redirect to /login (or a login prompt)", "/profile/hotel"),
])
def test_protected_pages(page, actual, path):
    page.goto(FE + path)
    page.wait_for_timeout(2500)
    body = page.inner_text("body")
    actual["text"] = f"URL {page.url}; login prompt: {'Đăng nhập' in body}"
    assert "/login" in page.url or "vui lòng đăng nhập" in body.lower()


@pytest.mark.parametrize("dummy", [
    row("SYS-AUTH-47", "Back button after logout", "State (logged-out)", "1. Login\n2. Logout ('Thoát')\n3. Press the browser Back button",
        "customer / 123456", "User stays logged out (no name in header, no token)", 0),
])
def test_back_after_logout(page, actual, dummy):
    login_fe(page)
    page.wait_for_timeout(1000)
    page.locator("div.cursor-pointer:has(p:has-text('Nguyễn Văn A'))").first.click(force=True)
    page.click("text=Thoát")
    page.wait_for_timeout(1500)
    page.go_back()
    page.wait_for_timeout(1500)
    if not page.url.startswith(FE):
        page.goto(FE)
    token = page.evaluate("localStorage.getItem('access_token_agoda')")
    actual["text"] = f"token after back: {bool(token)}"
    assert not token


ADMIN_STEPS = "1. Open agoda-admin /login\n2. Enter the credentials\n3. Submit"


def admin_login(page, username, password):
    page.goto(f"{ADMIN}/login")
    page.fill("input[placeholder='Nhập tài khoản']", username)
    page.fill("input[placeholder='Nhập mật khẩu']", password)
    page.click("form button[type=submit], button:has-text('Sign in')")
    page.wait_for_timeout(2500)


@pytest.mark.parametrize("username,password,should_enter", [
    row("SYS-AUTH-39", "Admin portal with a wrong password", "EP (invalid)", ADMIN_STEPS, "admin / wrong123", "Error message; stays on /login", "admin", "wrong123", False),
    row("SYS-AUTH-40", "Admin portal with empty fields", "Appendix F - mandatory", ADMIN_STEPS, "empty / empty", "Validation messages; stays on /login", "", "", False),
    row("SYS-AUTH-50", "Customer account on the admin portal", "Security (role)", ADMIN_STEPS, "customer / 123456", "Access refused (customers are not administrators)", "customer", "123456", False),
    row("SYS-AUTH-41", "Owner account on the admin portal", "EP (allowed role)", ADMIN_STEPS, "owner / 123456", "Owner reaches the dashboard", "owner", "123456", True),
])
def test_admin_login_table(page, actual, username, password, should_enter):
    admin_login(page, username, password)
    entered = "/login" not in page.url
    actual["text"] = f"URL {page.url}; messages {visible_errors(page)}"
    assert entered is should_enter


@pytest.mark.parametrize("dummy", [
    row("SYS-AUTH-06", "Browser title of the client login page", "Appendix D - GUI (title)", "1. Open /login\n2. Read the browser tab title",
        "/login", "Title names the page (e.g. 'Đăng nhập'), not only the product name", 0),
])
def test_login_title(page, actual, dummy):
    page.goto(f"{FE}/login")
    page.wait_for_timeout(1000)
    actual["text"] = f"title '{page.title()}'"
    assert "Đăng nhập" in page.title()
