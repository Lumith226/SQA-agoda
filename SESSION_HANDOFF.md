# Tiếp tục phiên Agoda SQA

Đọc tệp này để khôi phục ngữ cảnh làm việc. Repo `Lumith226/SQA-agoda`, nhánh `windows-handoff-20261130`. Hướng dẫn cài và chạy nằm ở [TRIEN_KHAI_WINDOWS.md](TRIEN_KHAI_WINDOWS.md). Tiếp tục bằng tiếng Việt, dễ hiểu và ưu tiên chỉ đúng file, ID và dòng code.

## Phạm vi hiện tại

- Đây là bài SQA nhóm 4 về website đặt dịch vụ du lịch gồm Django, React client và Vite admin.
- Người dùng chọn **Reviews và Promotions cho phần System Test**, gồm 49 ca trên sheet chung `Reviews_Promos`. Phần vấn đáp pytest, API và J6 tập trung Reviews. Unit Test và API Test tách tab Reviews / Promotions.
- `Final/4_review.xlsx` có `J6_Reviews` (18 mục, 14 Pass, 4 Fail), `J6_Promos` (2 mục, 2 Fail) và dashboard `J6_Summary`. Cột số thứ tự giữ số gốc từ checklist chung.
- Hồ sơ tổng hợp ghi 228 pytest ca (174 PASS, 54 FAIL) và 214 API ca (146 PASS, 68 FAIL). Bộ System Reviews_Promos có 43 PASS, 6 FAIL. Các con số chạy này là bằng chứng ngày 28/11/2026, ngoài lần chạy Reviews riêng được nêu dưới.
- Riêng Reviews có 14 ca pytest và 14 ca API, mỗi bộ 8 PASS, 6 FAIL. Lần chạy riêng pytest Reviews đo 228/378 dòng trong ba tệp Reviews, tức 60,32%. Độ phủ báo cáo toàn nhóm là 1.904/3.005, tức 63,36%, trên 15 tệp. Postman/Newman chưa đo độ phủ dòng code.
- `TEST` FAIL nghĩa quan sát sai Expected, còn rollback là việc dọn dữ liệu thử. Các hồ sơ đã ghi nhận FAIL của sản phẩm và có log/bằng chứng tương ứng. Thông tin về Selenium, JMeter và các dịch vụ thật như Stripe/AI chưa có kết quả trong lần kiểm chứng tập trung.

## File cần mở

| Mục | Vị trí |
|---|---|
| Bản ôn nhanh Reviews | `Study_Reviews/01_On_nhanh_Reviews.html` |
| Bảng tra ca và ảnh Evidence | `Study_Reviews/02_Tra_case_Reviews.html` |
| Căn cứ và bằng chứng cho 18 ca FAIL trong phạm vi vấn đáp | `Study_Reviews/03_Giai_thich_tat_ca_ca_FAIL.html` |
| Thao tác trên web cho 49 ca System | `Study_Reviews/04_Thao_tac_System_Test_Reviews.html` |
| Pytest Reviews | `ReSQA-main/agoda-be/tests/unit/test_reviews.py` |
| Mã được test | `ReSQA-main/agoda-be/reviews/models.py`, `serializers.py`, `views.py` |
| API test Reviews | `ReSQA-main/api-tests/cases_reviews.py` và collection cùng thư mục |
| Bằng chứng pytest Reviews riêng | `evidence/reviews_only/` |
| Cơ sở Expected | `Final/4_BusinessRules.md` và mô tả gốc trong `ReSQA-main/Đồ án tốt nghiệp.pdf` |

Comment mã ca nằm trong tệp pytest và cạnh các hàm đích trong mã ứng dụng. Ví dụ `UT-REV-01` gọi `Review.get_service_instance()` và so ID khách sạn. `UT-REV-03` dùng APIClient trong Django và kiểm tra cả DB. `API-REV-02` gửi một yêu cầu HTTP 5 sao thành công. `SYS-RVP-21` lưu và hiển thị review nhưng thiếu thông báo thành công. `API-REV-05` dùng 6 sao, mong HTTP 400 và không lưu, thực tế lần chạy nhận HTTP 200 và có dòng trong DB.

Nếu bị hỏi các cột Expected lấy từ đâu, phân biệt mô tả yêu cầu, hợp đồng của project và tiêu chí nhóm bổ sung. Cột Actual dùng kết quả chạy. Với Expected DB State, nêu trạng thái ban đầu và bản ghi hoặc giá trị cần kiểm tra sau thao tác. Một phần các ca pytest sử dụng APIClient nên được trình bày là kiểm thử thành phần.

## Câu mở đầu ở chat mới

> Hãy đọc SESSION_HANDOFF.md và TRIEN_KHAI_WINDOWS.md trong workspace này. Tôi đang tiếp tục bài SQA Agoda nhóm 4 từ máy cũ. Phần tôi trình bày là Reviews. Hãy dùng đúng các file Final, mã test và kết quả đã ghi trong repo. Tiếp tục giúp tôi với yêu cầu sau: …
