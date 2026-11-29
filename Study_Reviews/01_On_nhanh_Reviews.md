# Ôn nhanh module Reviews

**Reviews là chức năng đánh giá khách sạn.** Khách đăng nhập, chọn sao, viết bình luận và bấm gửi. Từ một luồng đó bạn có thể giải thích giao diện, API, DB và mã Python. Phần ôn và demo dưới đây chỉ dùng các ca Reviews.

Nếu giảng viên tập trung hỏi các ca FAIL, đọc [vấn đáp đủ 13 ca FAIL](03_Giai_thich_tat_ca_ca_FAIL.html) trước. Khi cần bấm thử trên web, mở [hướng dẫn thao tác đủ 25 ca System](04_Thao_tac_System_Test_Reviews.html).

**Câu mở đầu để nói với giảng viên**

> Em chọn module Reviews. Em kiểm tra việc gửi, xem, sửa và xóa đánh giá khách sạn. Em dùng pytest để kiểm tra hàm và thành phần Django, Postman/Newman để kiểm tra API, và trình duyệt để kiểm tra thao tác của người dùng.

## Tập bốn ví dụ theo thứ tự này

| Ca | Cách nói trong khoảng 20 giây |
|---|---|
| **UT-REV-01 · PASS** | Em tạo một review trỏ đến khách sạn A. Em gọi `Review.get_service_instance()` rồi so ID trả về với ID của A. Hai ID giống nhau. |
| **SYS-RVP-12 · PASS** | Em đăng nhập, mở phần đánh giá khách sạn, chọn 5 sao, nhập “Đánh giá 5 sao” rồi gửi. Danh sách hiện đánh giá và DB lưu đúng điểm, đúng nội dung. |
| **SYS-RVP-21 · FAIL** | Em gửi 5 sao với “Phòng sạch, nhân viên thân thiện”. Review đã hiển thị và được lưu, nhưng thiếu thông báo thành công theo Expected của ca này. |
| **API-REV-05 · FAIL** | Em dùng dữ liệu thử có 6 sao. Ca mong HTTP 400 và DB không lưu. Kết quả ghi nhận HTTP 200 và có dòng đánh giá. Sáu là giá trị ngay trên cận hợp lệ 5 sao. |

Muốn thêm một API PASS thì chọn **API-REV-02**. Gửi đánh giá hợp lệ 5 sao, nhận HTTP 200, đối chiếu đúng tác giả, khách sạn và bình luận. Với dữ liệu ban đầu của ca, DB có một đánh giá và điểm trung bình bằng 5.

**Khi demo web**, mở đúng trang khách sạn, vào phần đánh giá và dùng tài khoản thử. Nếu đã có dữ liệu từ lần demo trước, dùng dữ liệu mới hoặc reset fixture để số lượng không trùng. Với ca 21, quan sát ngay sau khi bấm gửi. Một ảnh chụp chỉ ghi lại một thời điểm, nên đối chiếu thêm Actual trong workbook hoặc log chạy khi giải thích thông báo bị thiếu.

## Khi giảng viên hỏi “Unit test này test hàm nào?”

Mở [hàm test UT-REV-01](../ReSQA-main/agoda-be/tests/unit/test_reviews.py#L22), chỉ vào câu `assert review.get_service_instance().pk == hotel.pk`, rồi mở [hàm ứng dụng Review.get_service_instance](../ReSQA-main/agoda-be/reviews/models.py#L42). Chỉ đoạn xử lý kiểu dịch vụ khách sạn và giải thích rằng review phải trỏ đến đúng khách sạn đã tạo.

Nếu được hỏi từng dòng, nói **ca test kiểm tra hành vi của hàm và có thể thực thi nhiều dòng**. Mã ca có trong chú thích ở cả tệp test và hàm ứng dụng. [Tra đủ 14 ca pytest và số dòng](02_Tra_case_Reviews.html).

## Phân biệt ba cấp bằng cùng một ví dụ

| Cấp | Em thao tác ở đâu? | Em quan sát gì? |
|---|---|---|
| Unit trực tiếp | Gọi hàm Python `get_service_instance()` trong pytest. | Hàm trả về đúng khách sạn. |
| Kiểm thử thành phần trong bộ pytest | Dùng Django `APIClient`, ví dụ UT-REV-03, để gửi yêu cầu trong tiến trình test. | Route, view, serializer và DB thử phối hợp để lưu review và cập nhật thống kê. |
| API Test | Postman/Newman gửi HTTP đến backend đang chạy, ví dụ API-REV-02. | Status, nội dung phản hồi và dữ liệu DB sau yêu cầu. |
| System Test | Mở trình duyệt, chọn sao, nhập bình luận rồi bấm gửi. | Người dùng có thấy review mới và thông báo trên giao diện hay không. |

**CheckDB** là đọc DB và đối chiếu các giá trị sau thao tác. **Rollback** là đưa dữ liệu thử về trạng thái ban đầu sau ca. Ví dụ, ca kiểm thử có thể phát hiện dữ liệu sai được lưu, báo FAIL, rồi rollback vẫn thành công.

## Cách giải thích kỹ thuật black-box

- **Giá trị biên** dùng khi có giới hạn rõ. Số sao hợp lệ từ 1 đến 5. SYS-RVP-08 và 12 dùng hai biên hợp lệ 1 và 5. API-REV-04 và 05 thử 0 và 6, sát bên ngoài mỗi biên. Với giới hạn ô bình luận, SYS-RVP-42, 43 và 14 lần lượt dùng 499, 500 và 501 ký tự.
- **Phân vùng tương đương** chia đầu vào thành nhóm có hành vi mong đợi giống nhau. Bình luận rỗng ở SYS-RVP-06 hoặc toàn dấu cách ở SYS-RVP-17 đều thuộc nhóm không có nội dung hợp lệ. SYS-RVP-06 PASS vì hệ thống từ chối đúng Expected.
- **Chuyển trạng thái** dùng khi một thao tác làm thay đổi dữ liệu. Với SYS-RVP-46, review đang tồn tại, người dùng xác nhận xóa, rồi review biến mất và thống kê về 0 trong fixture chỉ có một review.

## Độ phủ nên trình bày thế nào?

**Câu trả lời để nói** — “Em chạy riêng 14 ca pytest của Reviews. Trong ba tệp model, serializer và view của Reviews, Coverage.py ghi nhận **228 trên 378 dòng thực thi**, tức **60,32%**. Có 150 dòng chưa được chạy. Kết quả test là 8 PASS và 6 FAIL.”

| Tệp của Reviews | Đã chạy / Tổng | Độ phủ |
|---|---:|---:|
| `models.py` | 22 / 26 | 84,62% |
| `serializers.py` | 40 / 63 | 63,49% |
| `views.py` | 166 / 289 | 57,44% |
| **Tổng** | **228 / 378** | **60,32%** |

**Coverage và tỷ lệ PASS trả lời hai câu hỏi khác nhau.** Coverage đếm dòng đã thực thi. PASS đếm ca đạt Expected. Một ca FAIL vẫn có thể chạy qua nhiều dòng trước khi sai ở bước so sánh. Số **63,36%** trong hồ sơ nhóm thuộc lần chạy 228 ca trên 15 tệp của 5 module. Lần chạy riêng 14 ca vẫn xuất tổng **39,27%** nếu đọc dòng TOTAL của cả 15 tệp. Khi trả lời về Reviews, dùng **60,32%** tính từ đúng ba dòng của module trong cùng báo cáo. [Log chạy riêng Reviews](../evidence/reviews_only/execution.log) · [Báo cáo coverage HTML](../evidence/reviews_only/htmlcov/index.html).

Nếu giảng viên hỏi tại sao còn nhiều dòng chưa chạy, bạn có thể nói “Em tập trung vào đánh giá khách sạn. Trong `reviews/views.py` còn các luồng đánh giá dịch vụ khác và phần khởi tạo AI. Môi trường test tắt AI. Em dựa vào danh sách Missing để biết các dòng cụ thể.”

## Code Review J6 của Reviews

Trong file [4_review.xlsx](../Final/4_review.xlsx), mở sheet **J6_Reviews**. Đây là phần đọc mã để kiểm tra các tiêu chí trong checklist. Khi nói về một nhận xét, nêu **tiêu chí**, **đoạn mã đã đọc** và **điều có thể kết luận từ mã**.

**Ví dụ dễ nói là mục 18**. Mở [ReviewUpdateView.update](../ReSQA-main/agoda-be/reviews/views.py#L435) và chỉ vào `@transaction.atomic`. Bạn có thể nói “Em thấy hàm cập nhật review có phạm vi giao dịch rõ. Nếu một ngoại lệ làm khối giao dịch thất bại, các thay đổi trong khối được rollback.” Kết luận này áp dụng cho hàm cập nhật đã đọc.

**Nếu được hỏi về mục FAIL**, mở mục 2. Checklist ghi nhận phần xử lý thống kê và giá trị mặc định khi tắt AI thiếu mô tả ngắn về đầu vào, cập nhật bộ đếm và xử lý lỗi. Đây là nhận xét khi đọc code. Còn FAIL của API-REV-05 là kết quả từ việc chạy yêu cầu và đối chiếu HTTP cùng DB.

## Hai câu cuối thường gặp

- **SQA Plan liên quan gì?** Kế hoạch chỉ ra cần kiểm tra việc lưu review, tính điểm và phản hồi trên web. Kết quả chạy và ảnh được gắn theo ID để đối chiếu tiêu chí.
- **McCall áp dụng thế nào?** **Correctness** là lưu đúng điểm, đúng khách sạn và tính đúng trung bình. **Usability** là phản hồi rõ sau thao tác. Ca 21 cho thấy phần lưu hoạt động nhưng trải nghiệm phản hồi vẫn thiếu.

**Nếu chỉ còn 15 phút**, tập UT-REV-01 mở đúng hai tệp trong 5 phút, tập SYS-RVP-12 và 21 trong 5 phút, rồi dành 5 phút nói lại API-REV-05 và công thức coverage.
