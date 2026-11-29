# Vấn đáp 13 ca FAIL của Reviews

Học theo bốn nhóm bên dưới. Khi cô gọi một mã, chỉ đúng dòng của ca đó và nói **tiêu chí → Expected → Actual → kết luận**. Các mã khớp với workbook trong `Final`.

## 1. System Test · 1 ca FAIL

| ID | Vì sao em kỳ vọng như vậy? | Bằng chứng và lý do FAIL |
|---|---|---|
| **SYS-RVP-21** | Expected của ca yêu cầu ba điều sau một lần gửi hợp lệ. DB lưu review, danh sách hiển thị review mới và giao diện báo gửi thành công. Thông báo là tiêu chí phản hồi UI của nhóm trong ca này. | Đánh giá 5 sao với bình luận “Phòng sạch, nhân viên thân thiện” đã vào DB và xuất hiện một lần trong danh sách. Log lúc kiểm tra ghi `messages []`, nên thiếu một trong ba điều kiện. FAIL ở phản hồi UI. |

Câu để nói **“Em kiểm tra cả việc lưu và thông báo. Dữ liệu đã lưu, nhưng tại thời điểm test kiểm tra thì giao diện không có thông báo thành công. Vì Expected yêu cầu đủ cả ba điều kiện, ca FAIL.”**

Trong mã giao diện, nhánh thành công tải lại danh sách và xóa nội dung form. Có thể mở [đoạn xử lý Gửi đánh giá](../ReSQA-main/agoda-fe/src/components/Hotel/ReviewTabView.jsx#L75), [ảnh Evidence](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-21.png) và [assertion System](../ReSQA-main/agoda-be/tests/system/test_reviews_promos.py#L23). Ưu tiên dùng Actual và mã kiểm tra để giải thích việc thiếu thông báo. Ảnh ghi lại màn hình ở một thời điểm.

## 2. Dữ liệu không hợp lệ · 8 ca FAIL

**Căn cứ của Expected.** Nhóm ghi miền sao từ 1 đến 5 trong BR-REV-02 và yêu cầu bình luận có nội dung trong BR-REV-03. Với các ca dưới đây, tiêu chí kiểm thử backend yêu cầu **HTTP 400 và không tạo bản ghi**. Giá trị 0 và 6 lần lượt nằm ngay ngoài cận 1 và 5. Chuỗi rỗng và chuỗi toàn dấu cách đều thuộc nhóm bình luận không có nội dung. [Mở Business Rules](../Final/4_BusinessRules.md)

| Ca | Dữ liệu thử | Actual và lý do FAIL |
|---|---|---|
| **UT-REV-05** | 0 sao, bình luận hợp lệ | APIClient nhận **200**. DB có review **0 sao**. |
| **UT-REV-06** | 6 sao, bình luận hợp lệ | APIClient nhận **200**. DB có review **6 sao**. |
| **UT-REV-07** | 5 sao, bình luận là chuỗi rỗng | APIClient nhận **200**. DB lưu một review có bình luận rỗng. |
| **UT-REV-08** | 5 sao, bình luận là 5 dấu cách | APIClient nhận **200**. DB lưu một review có bình luận rỗng sau khi bỏ khoảng trắng. |
| **API-REV-04** | 0 sao, bình luận hợp lệ | Newman nhận **200**. CheckDB đếm **1** bản ghi khớp dữ liệu thử, Expected là **0**. |
| **API-REV-05** | 6 sao, bình luận hợp lệ | Newman nhận **200**. CheckDB đếm **1** bản ghi khớp dữ liệu thử, Expected là **0**. |
| **API-REV-06** | 5 sao, bình luận là chuỗi rỗng | Newman nhận **200**. CheckDB đếm **1** review có bình luận rỗng hoặc trắng, Expected là **0**. |
| **API-REV-07** | 5 sao, bình luận là 5 dấu cách | Newman nhận **200**. CheckDB đếm **1** review có bình luận rỗng hoặc trắng, Expected là **0**. |

Câu để nói cho ca 6 sao **“Theo miền 1–5 sao, 6 là giá trị ngay ngoài cận trên. Em mong backend trả 400 và không lưu. Log trả 200, CheckDB đếm 1 bản ghi mới, nên ca FAIL.”**

Nếu được hỏi sao bỏ trống trên web lại PASS, chỉ **SYS-RVP-06**. Form web hiện cảnh báo và dừng thao tác. Ca API kiểm tra backend trực tiếp trên dữ liệu thử. Mỗi ca đánh giá một lớp.

## 3. Quyền sửa và xóa · 4 ca FAIL

**Căn cứ của Expected.** BR-REV-05 quy định người dùng được sửa hoặc xóa đánh giá của mình và không được thay đổi đánh giá của người khác. Tài khoản thử đã đăng nhập nhưng không phải tác giả. Bộ test chấp nhận **403** hoặc **404**, đồng thời kiểm tra dữ liệu được giữ nguyên. [Mở Business Rules](../Final/4_BusinessRules.md)

| Ca | Expected DB | Actual và lý do FAIL |
|---|---|---|
| **UT-REV-10** | Review giữ bình luận gốc. | APIClient nhận **200** và DB ghi bình luận đã bị đổi. |
| **UT-REV-12** | Review gốc còn tồn tại. | APIClient nhận **200** và DB không còn bản ghi review trong ca. |
| **API-REV-09** | Review giữ bình luận gốc. | Newman nhận **200** và CheckDB đọc được bình luận đã bị đổi. |
| **API-REV-11** | CheckDB đếm được **1** bản ghi gốc. | Newman nhận **200** và CheckDB đếm **0** bản ghi gốc. |

Câu để nói **“Tài khoản thử không phải tác giả. Mong server từ chối và giữ review. Kết quả lại trả 200 và DB cho thấy review đã thay đổi. Vì vậy ca FAIL về quyền trên bản ghi.”**

**SYS-RVP-40 PASS** vì quan sát thấy giao diện ẩn nút sửa/xóa. Các ca backend ở trên kiểm tra quyền đối với bản ghi. Một ca PASS ở giao diện và một ca FAIL ở backend có thể cùng đúng.

## 4. Mở gì khi cô yêu cầu bằng chứng?

- **Pytest** — Mở [tệp test](../ReSQA-main/agoda-be/tests/unit/test_reviews.py#L58) để chỉ dữ liệu và `assert`. Xem [log pytest](../ReSQA-main/agoda-be/reports/unit/execution.log) và [quan sát DB trước rollback](../ReSQA-main/agoda-be/reports/unit/db_after.json). Trong sáu ca FAIL này, phép so mã HTTP sai trước, nên bản ghi DB dùng log quan sát riêng để đối chiếu.
- **API** — Mở [kịch bản API Reviews](../ReSQA-main/api-tests/cases_reviews.py#L48), sau đó tìm cùng ID trong [kết quả Newman](../ReSQA-main/api-tests/reports/case_results.json). Chỉ status của bước đang xét và giá trị CheckDB. PASS/FAIL được xét trước khi dọn DB.
- **System** — Mở sheet `Reviews_Promos` trong [System Test Final](../Final/4_system_test.xlsx), tìm ID và đọc cột Expected cùng Actual. Bấm ID để xem Evidence. [Mở hướng dẫn thao tác](04_Thao_tac_System_Test_Reviews.html).

## Nếu cô hỏi thêm 4 mục Fail trong Code Review J6

Các mục này là nhận xét **khi đọc mã**. Kết quả chạy test là phần bằng chứng riêng. [Mở 4_review.xlsx, sheet J6_Reviews](../Final/4_review.xlsx)

| Mục gốc | Cách giải thích ngắn |
|---|---|
| **2** | Đoạn cập nhật thống kê và xử lý cảm xúc mặc định thiếu mô tả ngắn về đầu vào, bộ đếm và xử lý lỗi. Tiêu chí đánh giá chất lượng chú thích. |
| **10** | Hàm phân trang dùng kích thước trang làm số chia mà tại điểm chia giả định giá trị dương. Đây là rủi ro khi đọc mã. Hồ sơ này chưa chứng minh người dùng thực tế gây được lỗi chia cho 0. |
| **16** | Khi chuyển từng review sang dữ liệu trả về, mã có thể truy vấn khách sạn lặp lại cho từng review. Đây là rủi ro truy vấn lặp khi đọc mã. Hồ sơ chưa đo số query thực tế. |
| **20** | Đường chạy AI khi bật chưa có chính sách xử lý rõ nếu tải mô hình hoặc suy luận thất bại. Lần chạy dùng AI tắt, nên nói đây là nhận xét từ mã. |
