# Chạy Agoda SQA trên máy Windows mới

Đây là môi trường chạy thử trên máy cá nhân để demo và chạy lại bộ test. Git tải mã nguồn, ảnh seed, hồ sơ `Final` và tài liệu ôn trong cùng một lần clone.

## 1. Tải đúng nhánh

Cài Git, Python **3.12** và Node.js có kèm npm. Có thể dùng Chrome có sẵn hoặc cài Chromium qua Playwright ở bước 2. Mở PowerShell tại thư mục muốn lưu project.

```powershell
git clone --single-branch --branch windows-handoff-20261130 https://github.com/Lumith226/SQA-agoda.git
cd SQA-agoda
py -3.12 --version
node --version
npm.cmd --version
```

Nếu GitHub yêu cầu đăng nhập, dùng tài khoản có quyền đọc repo. Mở thư mục `ReSQA-main` bằng VS Code khi trình bày code. Các thư mục làm việc hiện hành là `ReSQA-main`, `Final` và `Study_Reviews`. Repo cũng chứa các bản lịch sử ở thư mục gốc.

## 2. Mở ba cửa sổ PowerShell để chạy web

Mỗi cửa sổ bắt đầu ở thư mục gốc `SQA-agoda`. Chạy backend trước.

**Cửa sổ 1 — Django và SQLite**

```powershell
cd ReSQA-main/agoda-be
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m playwright install chromium
$env:DJANGO_SETTINGS_MODULE = 'agoda_be.local_settings'
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --noreload
```

SQLite được tạo tại `ReSQA-main/agoda-be/db.sqlite3`. Lệnh `seed` thêm dữ liệu mẫu khi DB còn trống. Môi trường này dùng email bộ nhớ và tắt mô hình AI, nên không cần MySQL, Redis, CUDA hoặc khóa Stripe. Kiểm tra nhanh bằng `Invoke-RestMethod 'http://127.0.0.1:8000/api/promotions/'` trong một cửa sổ khác.

**Cửa sổ 2 — Web khách hàng**

```powershell
cd ReSQA-main/agoda-fe
npm.cmd ci
$env:REACT_APP_BE_URL = 'http://localhost:8000'
$env:PORT = '3000'
node start-local.cjs
```

**Cửa sổ 3 — Web admin**

```powershell
cd ReSQA-main/agoda-admin
npm.cmd ci
$env:VITE_BE_URL = 'http://localhost:8000'
npm.cmd run start -- --host 127.0.0.1 --port 5173 --strictPort
```

Mở `http://localhost:3000` cho khách hàng và `http://localhost:5173` cho admin. Trang quản lý khuyến mãi phòng là `http://localhost:5173/room-promotion`. Dữ liệu mẫu có các tài khoản `customer`, `owner` và `admin` với mật khẩu `123456`. Giữ ba cửa sổ chạy khi demo hoặc chạy System Test.

## 3. Chạy lại kiểm thử

Chạy mỗi khối lệnh từ thư mục gốc `SQA-agoda`, trong cửa sổ PowerShell riêng. Bộ test có các lỗi sản phẩm đã ghi nhận, nên pytest hoặc Newman có thể kết thúc với mã 1. Hãy xem tổng PASS/FAIL/ERROR và lỗi cụ thể trong log. Các suite ghi lại báo cáo trong thư mục `reports`, nên dùng bản clone hoặc bản sao dành cho chạy test nếu muốn giữ file kết quả đã nộp.

**Pytest của toàn nhóm**

```powershell
cd ReSQA-main/agoda-be
.\.venv\Scripts\python.exe -m pytest tests/unit
```

**Chỉ chạy Reviews**

```powershell
cd ReSQA-main/agoda-be
.\.venv\Scripts\python.exe -m pytest tests/unit/test_reviews.py
```

Mở `ReSQA-main/agoda-be/reports/unit/htmlcov/index.html` để xem độ phủ. Khi chạy riêng Reviews, lấy tổng dòng của ba tệp `reviews/models.py`, `reviews/serializers.py` và `reviews/views.py` nếu được hỏi độ phủ riêng module. Dòng TOTAL trong báo cáo mặc định vẫn dùng 15 tệp của 5 module.

**Postman/Newman**

```powershell
cd ReSQA-main/api-tests
npm.cmd ci
..\agoda-be\.venv\Scripts\python.exe run_api_tests.py
```

Backend cần đang chạy và dùng đúng SQLite mặc định. Xem `ReSQA-main/api-tests/reports/execution.log` và `case_results.json`. Nếu dùng Postman để đọc request và assertions, import `Agoda_API_Tests.postman_collection.json`. Dùng runner để thực hiện tự động setup, CheckDB và rollback.

**System Test của sheet Reviews_Promos**

```powershell
cd ReSQA-main/agoda-be
.\.venv\Scripts\python.exe -m pytest -o addopts= tests/system/test_reviews_promos.py tests/system/test_reviews_promos_ext.py tests/system/test_reviews_promos_boundaries.py --junitxml=reports/system/junit_reviews_promos.xml
```

Nếu muốn dùng Chrome thay cho Chromium đã cài, đặt biến `SQA_BROWSER_EXECUTABLE` thành đường dẫn thực tế của `chrome.exe` trước khi chạy. Ca khuyến mãi dùng ngày lưu trú **10–12/12/2026**. Khi chạy sau mốc này, kiểm tra ngày trong fixture System Test và thời hạn chiến dịch trước khi so sánh kết quả. Chạy System và API lần lượt vì hai bộ cùng dùng snapshot của DB. Nếu DB đã thay đổi do thao tác tay, dùng bản clone hoặc SQLite thử mới trước khi đối chiếu số liệu.

## 4. Mở hồ sơ và tiếp tục chat

- Mở `Final/4_system_test.xlsx`, `4_unit_test.xlsx`, `4_API_test.xlsx` và `4_review.xlsx` để xem hồ sơ kiểm thử. Phần J6 đã có hai sheet `J6_Reviews` và `J6_Promos`.
- Mở `Study_Reviews/01_On_nhanh_Reviews.html` và `Study_Reviews/02_Tra_case_Reviews.html` để ôn module Reviews. Đường dẫn trong các file HTML giả định bạn giữ nguyên cấu trúc thư mục của bản clone.
- Khi mở chat mới, chọn thư mục `SQA-agoda` làm workspace và gửi dòng nhắc trong [SESSION_HANDOFF.md](SESSION_HANDOFF.md).
