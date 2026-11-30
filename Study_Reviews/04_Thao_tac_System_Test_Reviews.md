# Thao tác 49 ca System Test của Reviews và Promotions

Mã trong trang này khớp [4_system_test.xlsx](../Final/4_system_test.xlsx), sheet **Reviews_Promos**. Có **25 ca Reviews** và **24 ca Promotions**. Bấm Test ID trong Excel để mở Evidence, hoặc xem [bảng tra kèm ảnh của Reviews](02_Tra_case_Reviews.html).

## Chuẩn bị trước khi bấm test

1. Chạy backend và web khách hàng theo [hướng dẫn Windows](../TRIEN_KHAI_WINDOWS.md). Mở `http://localhost:3000`.
2. Dùng dữ liệu thử. Đăng nhập bằng tài khoản **customer** với mật khẩu **123456**, mở một khách sạn trong dữ liệu mẫu Hà Nội và vào **Đánh giá**. Dùng một khách sạn khác cho ca 19. Các ca khách vãng lai dùng cửa sổ ẩn danh hoặc đăng xuất.
3. Bắt đầu mỗi ca với đúng điều kiện trong bảng. Bộ tự động khôi phục DB sau mỗi ca. Khi thao tác tay, review từ ca trước có thể còn trong DB. Với ca 21, 26, 27 và 46, ưu tiên fixture sạch để đối chiếu số dòng và điểm trung bình. Cột “Kết quả cần quan sát” ghi rõ phần nào cần CheckDB.

**Bước gửi chung** — Trong mục Đánh giá, chọn điểm sao, nhập bình luận, rồi nhấn **Gửi đánh giá**. Với ca để trống, bỏ đúng trường được yêu cầu. Khi test độ dài, tạo chuỗi trong PowerShell bằng `Set-Clipboard -Value ('A' * 499)`, đổi số thành 500 hoặc 501 rồi dán vào ô.

## Reviews · Gửi đánh giá và kiểm tra đầu vào

| ID | Thao tác | Kết quả cần quan sát |
|---|---|---|
| **SYS-RVP-06** | Chọn **4 sao**, để trống bình luận, bấm gửi. | Có cảnh báo điền đủ thông tin. CheckDB không có review mới. |
| **SYS-RVP-07** | Chưa đăng nhập, mở Đánh giá. Nếu thấy form, thử gửi 5 sao với “Tốt”. | Lần chạy không thấy form. CheckDB không có review mới. |
| **SYS-RVP-08** | Chọn **1 sao**, gửi “Đánh giá 1 sao”. | Có đúng điểm và nội dung mới trong danh sách và DB. |
| **SYS-RVP-09** | Chọn **2 sao**, gửi “Đánh giá 2 sao”. | Danh sách và DB lưu đúng 2 sao cùng nội dung. |
| **SYS-RVP-10** | Chọn **3 sao**, gửi “Đánh giá 3 sao”. | Danh sách và DB lưu đúng 3 sao cùng nội dung. |
| **SYS-RVP-11** | Chọn **4 sao**, gửi “Đánh giá 4 sao”. | Danh sách và DB lưu đúng 4 sao cùng nội dung. |
| **SYS-RVP-12** | Chọn **5 sao**, gửi “Đánh giá 5 sao”. | Danh sách và DB lưu đúng 5 sao cùng nội dung. Đây là ca PASS dễ demo. |
| **SYS-RVP-13** | Chọn **5 sao**, gửi một ký tự `A`. | Danh sách và DB hiển thị hoặc lưu đúng `A`. |
| **SYS-RVP-14** | Chọn **5 sao**, dán **501** chữ A. Xem bộ đếm rồi gửi. | Form chỉ nhận **500**, bộ đếm hiện **500/500** và DB lưu 500 ký tự. |
| **SYS-RVP-15** | Chọn **5 sao**, gửi “Phòng đẹp, view biển 🌊”. | Tiếng Việt và emoji giữ nguyên trên web và DB. |
| **SYS-RVP-16** | Trên dữ liệu thử, chọn **5 sao** và dán mẫu văn bản chứa thẻ script đã ghi trong Input Data của ca. Nhấn gửi. | Mẫu hiện dưới dạng chữ và không xuất hiện hộp thoại trong lần chạy. |
| **SYS-RVP-17** | Chọn **5 sao**, nhập đúng **5 dấu cách**, bấm gửi. | Form từ chối. CheckDB không có review mới. |
| **SYS-RVP-21** | Chọn **5 sao**, gửi “Phòng sạch, nhân viên thân thiện”. Nhìn danh sách và thông báo ngay sau khi bấm. | Review đã hiện và DB đã lưu. Log ghi không thấy thông báo thành công, nên **FAIL** theo Expected của ca. |
| **SYS-RVP-42** | Chọn **5 sao**, dán **499** chữ A và gửi. | Danh sách hiển thị và DB lưu đúng 499 ký tự. |
| **SYS-RVP-43** | Chọn **5 sao**, dán **500** chữ A và gửi. | Danh sách hiển thị và DB lưu đúng 500 ký tự. |
| **SYS-RVP-44** | Nhập `Missing rating probe`, để trống điểm sao rồi gửi. | Cảnh báo hiện. Số bản ghi trước và sau bằng nhau. |

## Reviews · Xem, sửa, xóa và kiểm tra thống kê

| ID | Thao tác | Kết quả cần quan sát |
|---|---|---|
| **SYS-RVP-18** | Tạo một review bằng customer. Mở cùng khách sạn ở cửa sổ ẩn danh, vào Đánh giá. | Khách chưa đăng nhập vẫn đọc được review vừa tạo. |
| **SYS-RVP-19** | Tạo review có nội dung dễ nhận ở khách sạn A. Mở Đánh giá của khách sạn B. | Nội dung của A không xuất hiện ở B. |
| **SYS-RVP-25** | Bằng customer, gửi **5 sao** với “Review statistics probe”. Xem tên tác giả bên cạnh review. | Tên trùng dữ liệu tên của tài khoản đã lưu. Tên hiện đúng theo cách ghép trường của fixture. |
| **SYS-RVP-26** | Từ fixture không có review thật, gửi **5 sao**. Đối chiếu số lượng sau khi gửi. | CheckDB so `review_count` với số bản ghi thật. Cả hai là **1** ở lần chạy. |
| **SYS-RVP-27** | Từ fixture không có review thật, chỉ gửi **một review 5 sao**. Mở lại trang nếu cần và đối chiếu điểm. | CheckDB ghi số lượng **1**, trung bình **5**. Ca tính trung bình từ các review đã lưu. |
| **SYS-RVP-37** | Gửi review **4 sao** với “Bản gốc”. Chọn nút sửa cạnh review của mình, đổi thành “Đã sửa”, lưu. | Bình luận mới hiện, CheckDB cho thấy cùng ID và vẫn 4 sao. |
| **SYS-RVP-40** | Tạo một review bằng customer. Đăng xuất, đăng nhập tài khoản **owner**, rồi mở cùng khách sạn. | Trên review của customer không thấy nút sửa/xóa. |
| **SYS-RVP-45** | Gửi review của mình, bấm biểu tượng xóa rồi chọn **Hủy**. | Review vẫn còn, số lượng và điểm giữ nguyên. |
| **SYS-RVP-46** | Trong fixture chỉ có review của mình, bấm xóa và xác nhận **Xóa**. | Review biến mất. CheckDB ghi số lượng và điểm trung bình về **0**. |

## Promotions · Thao tác web khách hàng và admin

Trên web khách hàng, mở chiến dịch từ khu vực khuyến mãi trang chủ hoặc dùng URL `/promotions/<id>` đúng chiến dịch trong dữ liệu mẫu. Trang admin dùng `http://localhost:5173/room-promotion`, tài khoản **admin**. Với ca đổi trạng thái, ngày hoặc liên kết phòng, dùng bản DB thử, ghi lại trạng thái ban đầu và khôi phục sau khi xong. Nếu thao tác admin không hỗ trợ chuẩn bị đúng dữ liệu, chạy script tự động để script thiết lập và khôi phục fixture. Ca dùng ngày lưu trú cố định cần ngày còn hợp lệ khi demo.

| ID | Thao tác | Kết quả cần quan sát |
|---|---|---|
| **SYS-RVP-01** | Mở trang khuyến mãi phòng. Đọc cả giá gạch ngang và giá ưu đãi. | Giá nguyên VND là Expected. Giá gạch ngang có phần lẻ trong lần chạy, **FAIL**. |
| **SYS-RVP-02** | Trang chủ → “Chương trình khuyến mại chỗ ở” → bấm ảnh chiến dịch đầu tiên. | Trình duyệt mở trang `/promotions/<id>`. |
| **SYS-RVP-03** | Mở DevTools, bật chế độ thiết bị, đặt **390 × 844** rồi mở trang chiến dịch. Thử cuộn ngang. | Expected không tràn ngang. Lần chạy nội dung rộng 794 px, **FAIL**. |
| **SYS-RVP-04** | Admin → Khuyến mãi phòng → **Thêm mới**. | Hộp thoại mở và có trường tiêu đề, mức giảm, thời gian, trạng thái và phòng. |
| **SYS-RVP-05** | Nhập nội dung vào ô tìm kiếm ở Khuyến mãi phòng rồi bấm **Làm lại**. | Ô tìm kiếm trở về trống. |
| **SYS-RVP-20** | Admin mở **Thêm mới** và bấm lưu khi form trống. | Hiện lỗi trường bắt buộc. CheckDB không có chiến dịch mới. |
| **SYS-RVP-22** | Giữ chiến dịch “Giảm 10% đặt phòng” đang hiệu lực và liên kết phòng. Mở khách sạn, xem phòng Tiêu chuẩn. | Có giá gốc 800.000, giá giảm 720.000 và tên chiến dịch. |
| **SYS-RVP-23** | Đặt ngày kết thúc của chiến dịch 10% thành hôm qua trong fixture. Mở trang khách sạn và xem phòng Tiêu chuẩn. | Giá gốc còn, giá 720.000 và tên ưu đãi biến mất. |
| **SYS-RVP-24** | Mở trang chiến dịch 10%. Đọc số khách sạn rồi đối chiếu DB. | So với số **khách sạn khác nhau** có phòng liên kết. Lần chạy hiển thị **23**, DB cũng **23**. |
| **SYS-RVP-28** | Mở chiến dịch loại khách sạn. | Trang tải và hiện “Giảm 10% đặt phòng” đúng dữ liệu. |
| **SYS-RVP-29** | Mở chiến dịch loại chuyến bay. | Hiện “Ưu đãi vé máy bay” đúng dữ liệu. |
| **SYS-RVP-30** | Mở chiến dịch loại hoạt động. | Hiện “Ưu đãi hoạt động mùa đông” đúng dữ liệu. |
| **SYS-RVP-31** | Mở chiến dịch loại xe. | Hiện “Giảm giá thuê xe” đúng dữ liệu. |
| **SYS-RVP-32** | Mở chiến dịch 10%. Lấy giá gốc nhân **0,9** rồi so với giá giảm của từng thẻ. | Lần chạy kiểm tra đủ 23 thẻ và không thấy sai phép tính. |
| **SYS-RVP-33** | Tắt chiến dịch trong fixture nhưng giữ URL. Mở trực tiếp trang chiến dịch. | Expected ẩn nhãn giảm phần trăm đang hoạt động. Lần chạy vẫn thấy nhãn, **FAIL**. |
| **SYS-RVP-34** | Đặt ngày kết thúc thành hôm qua trong fixture. Mở trực tiếp trang chiến dịch. | Expected ẩn nhãn giảm phần trăm. Lần chạy vẫn thấy nhãn, **FAIL**. |
| **SYS-RVP-35** | Mở trang khách sạn có phòng được giảm giá, tìm dòng “Từ … đến …”. | Hai ngày trùng ngày bắt đầu và kết thúc trong DB. |
| **SYS-RVP-36** | Giữ ưu đãi 10% đang hiệu lực. Tìm khách sạn ở Hà Nội rồi tìm thẻ Grand Palace Hotel Hà Nội. | Expected thẻ có nhãn 10%. Lần chạy không thấy, **FAIL**. |
| **SYS-RVP-38** | Đăng nhập admin và mở danh sách Khuyến mãi phòng. | Danh sách có chiến dịch “Giảm 10% đặt phòng”. |
| **SYS-RVP-39** | Đọc tổng số bản ghi trong danh sách Khuyến mãi phòng và đối chiếu DB. | Chỉ đếm loại khuyến mãi phòng. Fixture báo **1** cả hai nơi. |
| **SYS-RVP-41** | Mở trang chiến dịch với phiên trình duyệt mới, đo từ lúc điều hướng đến lúc giá đầu tiên xuất hiện. | Ngưỡng **dưới 5.000 ms**. Lần chạy tự động đo **1.670 ms**. |
| **SYS-RVP-47** | Tắt chiến dịch, giữ ngày hợp lệ. Mở khách sạn và xem đúng phòng Tiêu chuẩn. | Phòng giữ giá gốc, giá giảm 720.000 biến mất. Kiểm tra ghi chú bằng chứng bên dưới. |
| **SYS-RVP-48** | Giữ chiến dịch bật, đổi ngày bắt đầu thành ngày mai và ngày kết thúc sau 30 ngày. Mở phòng Tiêu chuẩn. | Chưa đến ngày nên không áp dụng giá 720.000. Kiểm tra ghi chú bằng chứng bên dưới. |
| **SYS-RVP-49** | Giữ chiến dịch trong hạn. Trên DB thử, bỏ liên kết của phòng Tiêu chuẩn rồi mở lại phòng. | Phòng không liên kết giữ giá gốc và không nhận giá 720.000. Kiểm tra ghi chú bằng chứng bên dưới. |

**Lưu ý khi giải thích ca 47–49.** Workbook ghi PASS theo assertion hiện tại. Script tìm chuỗi có dạng `800.000` hoặc `800,000` trên toàn trang và kiểm tra thiếu giá giảm `đ 720.000`. Trường log `base 800,000=False` lại dùng chuỗi hẹp hơn `đ 800.000`. Khi demo tay, chỉ đúng thẻ phòng và xác nhận giá gốc, thay vì dùng dòng PASS này để khẳng định đã kiểm tra riêng vị trí giá hoặc mọi nhãn ưu đãi. [Xem assertion đã chạy](../ReSQA-main/agoda-be/tests/system/test_reviews_promos_boundaries.py#L86)

**Nếu chỉ có vài phút**, demo Reviews với ca **12** và **21**, rồi Promotions với ca **22** và **01**. Cả hai phần đều có một ví dụ PASS và một ví dụ FAIL, dùng ít bước chuẩn bị. [Mở phần vấn đáp FAIL](03_Giai_thich_tat_ca_ca_FAIL.html).
