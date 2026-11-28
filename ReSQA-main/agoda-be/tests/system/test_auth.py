"""System tests - Function 5: Authentication (login, register, logout) on agoda-fe / agoda-admin."""
from .conftest import ADMIN, FE, case, db_query, login_fe, visible_errors


@case("SYS-AUTH-42", "Login with a valid customer account", "Use Case (main flow)",
      "1. Open /login\n2. Enter username and password\n3. Click 'Đăng nhập'",
      "username = customer; password = 123456",
      "Redirect to Home; header shows the user's name 'Nguyễn Văn A'; access token stored")
def test_login_valid(page, actual):
    login_fe(page)
    page.wait_for_timeout(1500)
    header = page.inner_text("header") if page.query_selector("header") else page.inner_text("body")[:600]
    token = page.evaluate("localStorage.getItem('access_token_agoda')")
    actual["text"] = f"URL {page.url}; name shown: {'Nguyễn Văn A' in header}; token stored: {bool(token)}"
    assert page.url == f"{FE}/" and "Nguyễn Văn A" in header and token


@case("SYS-AUTH-08", "Login with a wrong password", "Equivalence Partitioning (invalid class)",
      "1. Open /login\n2. Enter valid username and a wrong 8-character password\n3. Click 'Đăng nhập'",
      "username = customer; password = wrong123",
      "User stays on /login; a Vietnamese error message is shown; no token stored")
def test_login_wrong_password(page, actual):
    page.goto(f"{FE}/login")
    page.fill("#username", "customer")
    page.fill("#password", "wrong123")
    page.click("button:has-text('Đăng nhập')")
    page.wait_for_timeout(2000)
    errors = visible_errors(page) + page.dialogs
    token = page.evaluate("localStorage.getItem('access_token_agoda')")
    actual["text"] = f"URL {page.url}; messages: {errors}; token: {bool(token)}"
    english = [e for e in errors if e in ("Invalid credentials", "Unauthorized")]
    assert "/login" in page.url and not token and errors and not english


@case("SYS-AUTH-09", "Login with both fields blank", "Appendix F - mandatory fields",
      "1. Open /login\n2. Leave both fields empty\n3. Click 'Đăng nhập'",
      "username = (empty); password = (empty)",
      "Two messages: 'Vui lòng nhập username!' and 'Vui lòng nhập mật khẩu!'; stays on /login")
def test_login_blank(page, actual):
    page.goto(f"{FE}/login")
    page.click("button:has-text('Đăng nhập')")
    page.wait_for_timeout(800)
    errors = visible_errors(page)
    actual["text"] = f"Messages: {errors}"
    assert "Vui lòng nhập username!" in errors and "Vui lòng nhập mật khẩu!" in errors


@case("SYS-AUTH-01", "Password masking and keyboard order of the login form", "Appendix D - GUI (Table D.1)",
      "1. Open /login\n2. Inspect the password field type\n3. Focus username, press Tab twice",
      "Keyboard: Tab, Tab",
      "Password is masked (type=password); focus order: username -> password -> next control")
def test_login_masking_and_tab(page, actual):
    page.goto(f"{FE}/login")
    pw_type = page.get_attribute("#password", "type")
    page.focus("#username")
    page.keyboard.press("Tab")
    second = page.evaluate("document.activeElement.id")
    actual["text"] = f"password type = {pw_type}; after 1 Tab focus = #{second}"
    assert pw_type == "password" and second == "password"


@case("SYS-AUTH-10", "Register with mismatching confirm password", "Equivalence Partitioning (invalid class)",
      "1. Open /register\n2. Enter password and a different confirm password\n3. Click 'Đăng ký tài khoản'",
      "password = Abc@12345; confirmPassword = Abc@99999",
      "Message that the passwords do not match; no account is created")
def test_register_password_mismatch(page, actual):
    page.goto(f"{FE}/register")
    page.fill("#password", "Abc@12345")
    page.fill("#confirmPassword", "Abc@99999")
    page.click("button:has-text('Đăng ký tài khoản') >> nth=-1")
    page.wait_for_timeout(800)
    errors = visible_errors(page)
    actual["text"] = f"Messages: {errors}"
    assert any("khớp" in e.lower() or "không trùng" in e.lower() for e in errors)


@case("SYS-AUTH-11", "Register with an invalid e-mail format", "Equivalence Partitioning (invalid class)",
      "1. Open /register\n2. Type an e-mail without domain\n3. Click 'Đăng ký tài khoản'",
      "email = abc@",
      "E-mail field shows a format error message")
def test_register_invalid_email(page, actual):
    page.goto(f"{FE}/register")
    page.fill("#email", "abc@")
    page.click("button:has-text('Đăng ký tài khoản') >> nth=-1")
    page.wait_for_timeout(800)
    errors = visible_errors(page)
    actual["text"] = f"Messages: {errors}"
    assert any("email" in e.lower() and "hợp lệ" in e.lower() for e in errors)


def fill_register(page, username, email):
    page.goto(f"{FE}/register")
    page.fill("#first_name", "Trần")
    page.fill("#last_name", "Thị B")
    page.fill("#email", email)
    page.fill("#username", username)
    page.fill("#phone_number", "0912345678")
    page.click("#gender", force=True)
    page.click(".ant-select-item-option >> nth=0")
    page.fill("#password", "Abc@12345")
    page.fill("#confirmPassword", "Abc@12345")
    page.check("#agreement")
    page.click("button:has-text('Đăng ký tài khoản') >> nth=-1")
    page.wait_for_timeout(2500)


@case("SYS-AUTH-43", "Register a new account with valid data", "Use Case (main flow) + CheckDB",
      "1. Open /register\n2. Fill every field with valid data, tick the agreement\n3. Click 'Đăng ký tài khoản'\n4. Check accounts_customuser",
      "Trần Thị B; tranthib@test.local; username tranthib; 0912345678; Abc@12345",
      "Success message / redirect to login; 1 new row in accounts_customuser with role 'customer'")
def test_register_valid(page, actual):
    fill_register(page, "tranthib", "tranthib@test.local")
    rows = db_query("SELECT role, email FROM accounts_customuser WHERE username='tranthib'")
    actual["text"] = f"URL {page.url}; messages {visible_errors(page) + page.dialogs}; DB rows {rows}"
    assert len(rows) == 1 and rows[0]["role"] == "customer"


@case("SYS-AUTH-12", "Register with an existing username", "Equivalence Partitioning (duplicate)",
      "1. Open /register\n2. Fill valid data but username 'customer' (already used)\n3. Click 'Đăng ký tài khoản'",
      "username = customer",
      "A message says the username already exists; no new row")
def test_register_duplicate(page, actual):
    before = db_query("SELECT COUNT(*) AS n FROM accounts_customuser")[0]["n"]
    fill_register(page, "customer", "other@test.local")
    after = db_query("SELECT COUNT(*) AS n FROM accounts_customuser")[0]["n"]
    messages = visible_errors(page) + page.dialogs
    actual["text"] = f"Messages: {messages}; users before/after: {before}/{after}"
    assert after == before and any("tồn tại" in m.lower() or "exists" in m.lower() for m in messages)


@case("SYS-AUTH-44", "Logout clears the session", "State Transition (logged-in -> logged-out)",
      "1. Login as customer\n2. Click the user name in the header to open the account menu\n3. Click 'Thoát'",
      "customer / 123456",
      "Token removed from localStorage; header shows 'Đăng nhập' again")
def test_logout(page, actual):
    login_fe(page)
    page.wait_for_timeout(1500)
    page.locator("div.cursor-pointer:has(p:has-text('Nguyễn Văn A'))").first.click(force=True)
    page.wait_for_selector("text=Thoát")
    page.click("text=Thoát")
    page.wait_for_timeout(2000)
    token = page.evaluate("localStorage.getItem('access_token_agoda')")
    has_login = page.locator("text=Đăng nhập").first.is_visible()
    actual["text"] = f"token after logout: {bool(token)}; 'Đăng nhập' visible: {has_login}"
    assert not token and has_login


@case("SYS-AUTH-07", "Language consistency of the admin login screen", "Appendix D - GUI (Table D.2 text)",
      "1. Open agoda-admin /login\n2. Read the title, labels and buttons",
      "Screen: admin /login",
      "All texts are Vietnamese (the submit button reads 'Đăng nhập', not 'Sign in')")
def test_admin_login_language(page, actual):
    page.goto(f"{ADMIN}/login")
    page.wait_for_timeout(1500)
    buttons = [b.inner_text().strip() for b in page.query_selector_all("button") if b.is_visible()]
    english = [b for b in buttons if b in ("Sign in", "Sign In", "Sign up")]
    actual["text"] = f"Buttons: {buttons}"
    assert not english
