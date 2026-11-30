# Tra cứu ca Reviews

Dùng Ctrl+F để tìm ID. System Test giữ ID SYS-RVP trong hồ sơ nhóm. Trong bảng đó, chỉ các ca liên quan đến đánh giá được trích ra đây.

Mở [hướng dẫn thao tác 49 ca System của Reviews và Promotions](04_Thao_tac_System_Test_Reviews.html) và [vấn đáp 18 ca FAIL trong phạm vi trình bày](03_Giai_thich_tat_ca_ca_FAIL.html). Bảng dưới đây giữ các ca Reviews để tra mã và ảnh nhanh.

## System Test · 25 ca

**24 PASS, 1 FAIL** trong hồ sơ đã chạy.

| ID | Kết quả | Ý nghĩa |
|---|---|---|
| [SYS-RVP-06](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-06.png) | PASS | Để bình luận rỗng. Web cảnh báo và không lưu review. |
| [SYS-RVP-07](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-07.png) | PASS | Khách chưa đăng nhập không gửi được review. |
| [SYS-RVP-08](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-08.png) | PASS | Chọn 1 sao và gửi bình luận. Danh sách và DB có đúng điểm, đúng nội dung. |
| [SYS-RVP-09](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-09.png) | PASS | Chọn 2 sao và gửi bình luận. Danh sách và DB có đúng điểm, đúng nội dung. |
| [SYS-RVP-10](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-10.png) | PASS | Chọn 3 sao và gửi bình luận. Danh sách và DB có đúng điểm, đúng nội dung. |
| [SYS-RVP-11](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-11.png) | PASS | Chọn 4 sao và gửi bình luận. Danh sách và DB có đúng điểm, đúng nội dung. |
| [SYS-RVP-12](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-12.png) | PASS | Chọn 5 sao và gửi bình luận. Danh sách và DB có đúng điểm, đúng nội dung. |
| [SYS-RVP-13](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-13.png) | PASS | Gửi bình luận một ký tự. Web hiển thị và lưu đúng nội dung. |
| [SYS-RVP-14](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-14.png) | PASS | Nhập 501 ký tự. Ô nhận 500, hiện 500/500 và DB lưu 500. |
| [SYS-RVP-15](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-15.png) | PASS | Gửi bình luận có dấu tiếng Việt và emoji. Ký tự được giữ nguyên. |
| [SYS-RVP-16](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-16.png) | PASS | Mẫu văn bản có thẻ script xuất hiện dưới dạng chữ và không bật hộp thoại trong ca này. |
| [SYS-RVP-17](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-17.png) | PASS | Nhập toàn dấu cách. Web từ chối, DB không có review mới. |
| [SYS-RVP-18](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-18.png) | PASS | Khách chưa đăng nhập vẫn đọc được review. |
| [SYS-RVP-19](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-19.png) | PASS | Review của khách sạn A không xuất hiện ở khách sạn B. |
| [SYS-RVP-21](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-21.png) | FAIL | Gửi 5 sao với bình luận hợp lệ. Review được lưu và hiển thị nhưng thiếu thông báo thành công. |
| [SYS-RVP-25](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-25.png) | PASS | Review mới hiển thị đúng tên người gửi theo dữ liệu đã lưu. |
| [SYS-RVP-26](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-26.png) | PASS | Số review của khách sạn trùng số bản ghi trong DB. |
| [SYS-RVP-27](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-27.png) | PASS | Với duy nhất một review 5 sao, số lượng bằng 1 và điểm trung bình bằng 5. |
| [SYS-RVP-37](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-37.png) | PASS | Tác giả sửa bình luận của mình. Nội dung mới được lưu và hiển thị. |
| [SYS-RVP-40](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-40.png) | PASS | Khi xem review của người khác, giao diện ẩn nút sửa/xóa. Ca này quan sát các nút trên web. |
| [SYS-RVP-42](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-42.png) | PASS | Gửi 499 ký tự. Hiển thị và lưu đủ 499. |
| [SYS-RVP-43](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-43.png) | PASS | Gửi 500 ký tự. Hiển thị và lưu đủ 500. |
| [SYS-RVP-44](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-44.png) | PASS | Chỉ nhập bình luận, chưa chọn sao. Web cảnh báo và không lưu. |
| [SYS-RVP-45](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-45.png) | PASS | Bấm Hủy ở bước xác nhận xóa. Review và thống kê vẫn giữ nguyên. |
| [SYS-RVP-46](../ReSQA-main/agoda-be/reports/system/screenshots/SYS-RVP-46.png) | PASS | Xác nhận xóa review cuối. Review biến mất, số lượng và trung bình về 0. |

## Pytest · 14 ca

**8 PASS, 6 FAIL** trong hồ sơ đã chạy.

| ID | Kết quả | Ý nghĩa | Hàm test | Hàm ứng dụng | Cách gọi |
|---|---|---|---|---|---|
| UT-REV-01 | PASS | Gọi model để tìm đúng khách sạn mà review tham chiếu. | [test_ut_rev_01_model_resolves_hotel](../ReSQA-main/agoda-be/tests/unit/test_reviews.py#L22) · tests/unit/test_reviews.py:22 | [Review.get_service_instance](../ReSQA-main/agoda-be/reviews/models.py#L42) · reviews/models.py:42 | Model |
| UT-REV-02 | PASS | Đổi review sang dạng dữ liệu trả về. Có đúng khách sạn, không kèm chi tiết dịch vụ khác. | [test_ut_rev_02_serializer_representation](../ReSQA-main/agoda-be/tests/unit/test_reviews.py#L31) · tests/unit/test_reviews.py:31 | [ReviewSerializer.to_representation](../ReSQA-main/agoda-be/reviews/serializers.py#L85) · reviews/serializers.py:85 | Serializer |
| UT-REV-03 | PASS | Tạo review hợp lệ. Lưu đúng tác giả, điểm, bình luận; số lượng là 1 và trung bình là 5. | [test_ut_rev_03_customer_creates_review](../ReSQA-main/agoda-be/tests/unit/test_reviews.py#L40) · tests/unit/test_reviews.py:40 | [ReviewCreateView.create](../ReSQA-main/agoda-be/reviews/views.py#L152) · reviews/views.py:152 | APIClient |
| UT-REV-04 | PASS | Gửi khi chưa đăng nhập. HTTP 401, DB không có review mới. | [test_ut_rev_04_guest_cannot_create](../ReSQA-main/agoda-be/tests/unit/test_reviews.py#L51) · tests/unit/test_reviews.py:51 | [ReviewCreateView.create](../ReSQA-main/agoda-be/reviews/views.py#L152) · reviews/views.py:152 | APIClient |
| UT-REV-05 | FAIL | Gửi 0 sao. Mong 400 và không lưu. Thực tế 200 và có bản ghi. | [test_review_invalid_rating](../ReSQA-main/agoda-be/tests/unit/test_reviews.py#L65) · tests/unit/test_reviews.py:65 | [ReviewCreateView.create](../ReSQA-main/agoda-be/reviews/views.py#L152) · reviews/views.py:152 | APIClient |
| UT-REV-06 | FAIL | Gửi 6 sao. Mong 400 và không lưu. Thực tế 200 và có bản ghi. | [test_review_invalid_rating](../ReSQA-main/agoda-be/tests/unit/test_reviews.py#L65) · tests/unit/test_reviews.py:65 | [ReviewCreateView.create](../ReSQA-main/agoda-be/reviews/views.py#L152) · reviews/views.py:152 | APIClient |
| UT-REV-07 | FAIL | Bình luận rỗng. Mong 400 và không lưu. Thực tế 200 và có bản ghi. | [test_review_blank_comment](../ReSQA-main/agoda-be/tests/unit/test_reviews.py#L77) · tests/unit/test_reviews.py:77 | [ReviewCreateView.create](../ReSQA-main/agoda-be/reviews/views.py#L152) · reviews/views.py:152 | APIClient |
| UT-REV-08 | FAIL | Bình luận toàn dấu cách. Mong 400 và không lưu. Thực tế 200 và có bản ghi. | [test_review_blank_comment](../ReSQA-main/agoda-be/tests/unit/test_reviews.py#L77) · tests/unit/test_reviews.py:77 | [ReviewCreateView.create](../ReSQA-main/agoda-be/reviews/views.py#L152) · reviews/views.py:152 | APIClient |
| UT-REV-09 | PASS | Tác giả sửa review. Đúng bản ghi cũ được cập nhật, thống kê tính lại. | [test_ut_rev_09_author_edits_same_row](../ReSQA-main/agoda-be/tests/unit/test_reviews.py#L83) · tests/unit/test_reviews.py:83 | [ReviewUpdateView.update](../ReSQA-main/agoda-be/reviews/views.py#L436) · reviews/views.py:436 | APIClient |
| UT-REV-10 | FAIL | Kiểm tra quyền sửa. Hồ sơ ghi nhận tài khoản khác sửa được review. | [test_ut_rev_10_other_user_cannot_edit](../ReSQA-main/agoda-be/tests/unit/test_reviews.py#L93) · tests/unit/test_reviews.py:93 | [ReviewUpdateView.update](../ReSQA-main/agoda-be/reviews/views.py#L436) · reviews/views.py:436 | APIClient |
| UT-REV-11 | PASS | Tác giả xóa review cuối. Bản ghi mất, thống kê về 0. | [test_ut_rev_11_author_deletes_last_review](../ReSQA-main/agoda-be/tests/unit/test_reviews.py#L102) · tests/unit/test_reviews.py:102 | [ReviewDeleteView.destroy](../ReSQA-main/agoda-be/reviews/views.py#L511) · reviews/views.py:511 | APIClient |
| UT-REV-12 | FAIL | Kiểm tra quyền xóa. Hồ sơ ghi nhận tài khoản khác xóa được review. | [test_ut_rev_12_other_user_cannot_delete](../ReSQA-main/agoda-be/tests/unit/test_reviews.py#L111) · tests/unit/test_reviews.py:111 | [ReviewDeleteView.destroy](../ReSQA-main/agoda-be/reviews/views.py#L511) · reviews/views.py:511 | APIClient |
| UT-REV-13 | PASS | Lưu đúng tiếng Việt có dấu và emoji. | [test_review_text_storage](../ReSQA-main/agoda-be/tests/unit/test_reviews.py#L125) · tests/unit/test_reviews.py:125 | [ReviewCreateView.create](../ReSQA-main/agoda-be/reviews/views.py#L152) · reviews/views.py:152 | APIClient |
| UT-REV-14 | PASS | Lưu chính xác nội dung văn bản có thẻ script. | [test_review_text_storage](../ReSQA-main/agoda-be/tests/unit/test_reviews.py#L125) · tests/unit/test_reviews.py:125 | [ReviewCreateView.create](../ReSQA-main/agoda-be/reviews/views.py#L152) · reviews/views.py:152 | APIClient |

## API Test · 14 ca

**8 PASS, 6 FAIL** trong hồ sơ đã chạy.

| ID | Kết quả | Ý nghĩa |
|---|---|---|
| API-REV-01 | PASS | Khách chưa đăng nhập đọc danh sách review. HTTP 200 và tổng số đúng DB. |
| API-REV-02 | PASS | Tạo review hợp lệ. Lưu đúng tác giả, điểm, bình luận; số lượng là 1 và trung bình là 5. |
| API-REV-03 | PASS | Gửi khi chưa đăng nhập. HTTP 401, DB không có review mới. |
| API-REV-04 | FAIL | Gửi 0 sao. Mong 400 và không lưu. Thực tế 200 và có bản ghi. |
| API-REV-05 | FAIL | Gửi 6 sao. Mong 400 và không lưu. Thực tế 200 và có bản ghi. |
| API-REV-06 | FAIL | Bình luận rỗng. Mong 400 và không lưu. Thực tế 200 và có bản ghi. |
| API-REV-07 | FAIL | Bình luận toàn dấu cách. Mong 400 và không lưu. Thực tế 200 và có bản ghi. |
| API-REV-08 | PASS | Tác giả sửa review. Đúng bản ghi cũ được cập nhật, thống kê tính lại. |
| API-REV-09 | FAIL | Kiểm tra quyền sửa. Hồ sơ ghi nhận tài khoản khác sửa được review. |
| API-REV-10 | PASS | Tác giả xóa review cuối. Bản ghi mất, thống kê về 0. |
| API-REV-11 | FAIL | Kiểm tra quyền xóa. Hồ sơ ghi nhận tài khoản khác xóa được review. |
| API-REV-12 | PASS | Lưu đúng tiếng Việt có dấu và emoji. |
| API-REV-13 | PASS | Lưu chính xác nội dung văn bản có thẻ script. |
| API-REV-14 | PASS | Tra chi tiết review không tồn tại. HTTP 404 và không có bản ghi mới. |

Ở System Test, bấm mã ca để mở ảnh của lần chạy. Trong Excel, mở sheet Reviews_Promos và tìm cùng ID.

Mở [script API Reviews](../ReSQA-main/api-tests/cases_reviews.py) để đối chiếu ID, bước gửi yêu cầu và kiểm tra DB.
