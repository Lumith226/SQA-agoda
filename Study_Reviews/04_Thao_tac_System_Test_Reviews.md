# Thao tác 25 ca System Test của Reviews

Mã trong trang này khớp [4_system_test.xlsx](../Final/4_system_test.xlsx), sheet **Reviews_Promos**. Tìm ID trong [bảng tra](02_Tra_case_Reviews.html) để mở ảnh Evidence. Các ca bên dưới thuộc **Reviews**, nên ID có thể không liền nhau.

## Chuẩn bị trước khi bấm test

1. Chạy backend và web khách hàng theo [hướng dẫn Windows](../TRIEN_KHAI_WINDOWS.md). Mở `http://localhost:3000`.
2. Dùng dữ liệu thử. Đăng nhập bằng tài khoản **customer** với mật khẩu **123456**, mở một khách sạn trong dữ liệu mẫu Hà Nội và vào **Đánh giá**. Dùng một khách sạn khác cho ca 19. Các ca khách vãng lai dùng cửa sổ ẩn danh hoặc đăng xuất.
3. Bắt đầu mỗi ca với đúng điều kiện trong bảng. Bộ tự động khôi phục DB sau mỗi ca. Khi thao tác tay, review từ ca trước có thể còn trong DB. Với ca 21, 26, 27 và 46, ưu tiên fixture sạch để đối chiếu số dòng và điểm trung bình. Cột “Kết quả cần quan sát” ghi rõ phần nào cần CheckDB.

**Bước gửi chung** — Trong mục Đánh giá, chọn điểm sao, nhập bình luận, rồi nhấn **Gửi đánh giá**. Với ca để trống, bỏ đúng trường được yêu cầu. Khi test độ dài, tạo chuỗi trong PowerShell bằng `Set-Clipboard -Value ('A' * 499)`, đổi số thành 500 hoặc 501 rồi dán vào ô.

## Gửi đánh giá và kiểm tra đầu vào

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

## Xem, sửa, xóa và kiểm tra thống kê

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

**Nếu demo chỉ có vài phút**, làm 12 để minh họa tạo, 18 để minh họa đọc, 37 để minh họa sửa và 46 để minh họa xóa. Dọn dữ liệu giữa các ca khi điều kiện ban đầu khác nhau. Sau đó mở ca 21 và so Expected với Actual để giải thích một lỗi UI. [Mở phần vấn đáp FAIL](03_Giai_thich_tat_ca_ca_FAIL.html).
