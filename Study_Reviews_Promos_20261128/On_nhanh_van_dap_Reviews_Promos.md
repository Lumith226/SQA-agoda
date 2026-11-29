# Ôn vấn đáp Reviews & Promotions

## 1. Học ba ví dụ trước

Đi theo thứ tự **một hàm Python → một tính năng qua API → một thao tác trên web**. Khi trình bày mỗi case, nói bốn ý trong khoảng 30 giây. Em muốn kiểm tra gì? Em chuẩn bị dữ liệu nào? Em mong đợi gì? Em quan sát được gì?

| Case dễ trình bày | Em kiểm tra gì? | Mở đâu khi giảng viên hỏi? |
|---|---|---|
| **UT-PRM-09 · PASS** | Tạo khuyến mãi 30% cho một phòng rồi đặt `is_active=False`. Gọi `room.get_active_promotion()`. Kết quả `None` nghĩa là phòng không chọn được ưu đãi đang có hiệu lực. | [Hàm test](../ReSQA-main/agoda-be/tests/unit/test_promotions.py#L121) · [Room.get_active_promotion](../ReSQA-main/agoda-be/rooms/models.py#L68) |
| **API-REV-02 · PASS** | Dùng tài khoản khách hàng gửi đánh giá 5 sao với bình luận. Kiểm tra HTTP 200 và DB có đúng tác giả, khách sạn, điểm và bình luận. Với dữ liệu thử, số review là 1 và điểm trung bình là 5. | Tìm ID trong [test API Reviews](../ReSQA-main/api-tests/cases_reviews.py#L34). |
| **SYS-RVP-21 · FAIL** | Đăng nhập, chọn 5 sao rồi gửi bình luận hợp lệ. Review xuất hiện trong danh sách và đã được lưu. Tiêu chí còn yêu cầu thông báo thành công, nhưng lần chạy không thấy thông báo. | Mở sheet **Reviews_Promos**, bấm mã **SYS-RVP-21** để xem ảnh. |

Nếu cần thêm một ca API FAIL, chọn **API-REV-05**. Ca này dùng **6 sao**, ngay ngoài cận trên 5 sao. Theo tiêu chí test, API phải trả 400 và DB không lưu điểm đó. Lần chạy nhận 200 và dữ liệu thử được ghi. Đây là ví dụ **giá trị biên**. Ca pytest cùng ý tưởng với đầu vào **6 sao** là **UT-REV-06**. **UT-REV-05** dùng **0 sao**.

## 2. Unit test kiểm tra dòng code hay hàm?

**Câu trả lời để nói** — “Em kiểm tra hành vi của một đơn vị mã, chẳng hạn một hàm hoặc một serializer. Em đưa dữ liệu vào, chạy hàm rồi dùng `assert` so sánh kết quả với mong đợi. Khi cần chỉ code, em mở case theo ID và chỉ vào hàm cùng đoạn xử lý liên quan. Một case có thể chạy nhiều dòng.”

Ví dụ với **UT-PRM-09**, mở `test_ut_prm_09_inactive_promotion_ignored`. Chỉ vào dòng `assert room.get_active_promotion() is None`. Sau đó mở `Room.get_active_promotion` và chỉ điều kiện `if rp.promotion.is_active` trong danh sách `active_promos`. Dữ liệu chuẩn bị có `is_active=False`, nên danh sách rỗng và hàm trả `None`.

Nếu giảng viên muốn một ví dụ về model Reviews, chọn **UT-REV-01**. Test tạo một review tham chiếu ID khách sạn, gọi `Review.get_service_instance()` rồi so ID đối tượng trả về với ID khách sạn đã tạo. Mở [hàm test](../ReSQA-main/agoda-be/tests/unit/test_reviews.py#L22) và [hàm ứng dụng](../ReSQA-main/agoda-be/reviews/models.py#L42).

Trong bộ bài này, có ca gọi trực tiếp model/serializer và có ca gọi **Django REST Framework APIClient**. Ví dụ **UT-REV-03** gọi APIClient, đi qua định tuyến, view, serializer và DB thử. Nếu giảng viên hỏi cấp độ của ca đó, gọi chính xác là **kiểm thử thành phần qua APIClient**. Cột “Cách gọi” trong bảng tra ghi rõ từng trường hợp. [Tra mã của cả 73 ca pytest](Tra_ham_73_ca_pytest.md).

**Cách tìm trong VS Code** — nhấn `Ctrl+Shift+F`, tìm `UT-PRM-09` trong thư mục `ReSQA-main/agoda-be`. Trong tệp test có ID và ghi chú `Code under test`. Trong mã ứng dụng có ghi chú `SQA test case IDs (target)` ngay cạnh hàm cần đọc. Với ca dùng APIClient, hàm đích cho biết nơi route chuyển đến. Ca kiểm tra quyền có thể bị chặn trước khi chạy thân hàm đó.

## 3. API test khác unit test ở đâu?

| | Unit test trực tiếp | Ca pytest qua APIClient | API test của bài này |
|---|---|---|---|
| Cách gọi | Gọi hàm Python hoặc đọc kết quả serializer | Gửi request giả lập trong tiến trình Django | Postman/Newman gửi HTTP đến backend đang chạy |
| Điều được kiểm tra | Kết quả trả về hoặc hiệu ứng của đơn vị mã | Hành vi phối hợp giữa route, view, serializer và DB | Hợp đồng HTTP gồm phương thức, endpoint, xác thực, status và JSON. Các case phù hợp đối chiếu thêm DB. |
| Ví dụ | UT-PRM-09 | UT-REV-03 | API-REV-02 |

**Câu trả lời để nói** — “Hai loại có thể kiểm tra cùng một quy tắc nghiệp vụ. Với unit test, em có thể gọi trực tiếp hàm chọn khuyến mãi. Với API test, em sử dụng giao diện HTTP mà chương trình bên ngoài gọi. Trong bài còn có ca APIClient chạy bằng pytest để kiểm tra nhiều thành phần Django cùng nhau.”

Nếu được hỏi **CheckDB** và **rollback**, trả lời rằng CheckDB đọc DB để xem đúng bản ghi và giá trị sau thao tác. Rollback đưa dữ liệu thử về trạng thái ban đầu và được kiểm tra sau ca. Ca có thể kiểm tra đúng rollback mà vẫn FAIL do kết quả nghiệp vụ sai.

## 4. Tại sao độ phủ trong hồ sơ là 63,36%?

**Câu trả lời để nói** — “Em chạy 228 ca pytest với pytest-cov. Cấu hình báo cáo đo 15 tệp `models.py`, `serializers.py`, `views.py` trong năm module. Công cụ ghi nhận 1.904 dòng thực thi trên tổng 3.005 dòng có thể thực thi, nên độ phủ là 63,36%. Còn 1.101 dòng chưa được chạy. Em mở báo cáo HTML để xem cụ thể dòng nào.”

Đây là **statement coverage**, tính theo các dòng thực thi mà Coverage.py nhận diện. Ví dụ, nếu một điều kiện `if` đã được đánh giá nhưng chỉ đi vào một nhánh, phần thân nhánh còn lại vẫn có thể chưa được chạy. Hồ sơ dùng số đo statement. Postman/Newman và các ca chạy trên web có báo cáo riêng và không được tính vào số này.

| Phạm vi | Đã chạy / Tổng | Độ phủ |
|---|---:|---:|
| Bookings | 377 / 513 | 73,49% |
| Hotels | 369 / 508 | 72,64% |
| Rooms | 407 / 567 | 71,78% |
| Promotions | 523 / 1.039 | 50,34% |
| Reviews | 228 / 378 | 60,32% |
| **Toàn bộ phạm vi đo** | **1.904 / 3.005** | **63,36%** |

Tính kết quả chung từ tổng số dòng để mỗi dòng có trọng số như nhau. Nếu giảng viên hỏi riêng phần em, **Reviews và Promotions cộng lại là 751 / 1.417 = 53,00%**. Đây là hai module trích từ **cùng lần chạy 228 ca**, không phải phép đo chỉ chạy 73 ca.

**Chỉ ra hai ví dụ về phần chưa phủ**

- `promotions/views.py` có **293 / 703 dòng đã chạy, tức 41,68%**. Chẳng hạn phần xử lý thêm hàng loạt ưu đãi hoạt động, `ActivityPromotionAdminBulkCreateView.post`, còn các dòng xử lý chưa được gọi trong lần đo. Mở báo cáo file và xem cột **Missing** quanh vùng **1490–1529**.
- `reviews/views.py` có **166 / 289 dòng đã chạy, tức 57,44%**. Chẳng hạn phần khởi tạo mô hình AI tại dòng **23–25** không chạy khi cấu hình thử nghiệm dùng `USE_AI=False`. Lần chạy sử dụng giá trị mặc định cho phân tích cảm xúc.

**Tỷ lệ PASS là số khác**. Trong hồ sơ, **174 / 228 ca PASS, tức 76,32%**. Một ca FAIL vẫn có thể đã chạy qua nhiều dòng mã trước khi gặp `assert` sai.

Hồ sơ gốc ngày **28/11/2026** có các tệp [báo cáo HTML](../ReSQA-main/agoda-be/reports/unit/htmlcov/index.html), [báo cáo theo tệp và dòng](../ReSQA-main/agoda-be/reports/unit/coverage_terminal.txt) và [cấu hình phạm vi](../ReSQA-main/agoda-be/.coveragerc).

**Chạy lại ngày 29/11/2026** sau khi thêm chú thích cho kết quả đầy đủ như hồ sơ, **174 PASS, 54 FAIL và 63,36%**. Tôi cũng đo riêng sáu ca **UT-REV-01, 02, 03, 05** và **UT-PRM-09, 51** trên cùng 15 tệp. Kết quả là **5 PASS, 1 FAIL và 1.133 / 3.005 dòng, tức 37,70%**. Một phần số dòng đó đến từ việc Django nạp module, khai báo lớp và cấu hình trước khi chạy test. Khi nói từng ca phủ dòng nào, hãy xem số đo theo ca hoặc chỉ vào lệnh gọi và đoạn xử lý đã đối chiếu. Báo cáo tổng đếm mỗi dòng được thực thi một lần, dù có nhiều ca đi qua dòng đó. [Log chạy đầy đủ](../evidence/pytest_recheck/full.log) · [Log sáu ca](../evidence/pytest_recheck/demo.log).

Hồ sơ giữ kết quả đầy đủ. Khi vấn đáp, dùng ba ví dụ ở đầu tài liệu và ví dụ API FAIL nếu được hỏi thêm. Cách này giữ bằng chứng cho các ca còn lại, đồng thời cho phép em học kỹ vài ca đại diện. Nếu trình diễn bộ sáu ca, hãy gọi 37,70% là độ phủ của **lần chạy demo**.

## 5. Chuẩn bị lên trình bày

1. Tập **UT-PRM-09** trước. Tự mở test, mở hàm ứng dụng, chỉ điều kiện `is_active` và câu `assert`.
2. Tập **API-REV-02** và **API-REV-05**. Nói lần lượt đầu vào, HTTP mong đợi, HTTP quan sát và DB. Đọc kỹ đầu vào 6 sao của ca FAIL.
3. Tập **SYS-RVP-21**. Nói riêng kết quả lưu review và kết quả hiển thị thông báo.
4. Mở **Coverage HTML**. Chỉ tổng 3.005 dòng, 1.101 dòng chưa chạy, rồi chọn `promotions/views.py` để minh họa.

Nếu được hỏi **SQA Plan** và **McCall**, dùng chính các ca đã tập. SQA Plan quy định phạm vi, cách chạy, cách ghi lỗi và tiêu chí kết thúc. McCall giúp gọi tên khía cạnh chất lượng đang xét, ví dụ **Correctness** cho cách chọn khuyến mãi và **Usability** cho thông báo sau khi gửi đánh giá.

Đọc thêm khi cần [bản tra cứu 186 case](OnTap_Reviews_Promos_VI.html).
