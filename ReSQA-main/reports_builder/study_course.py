"""Vietnamese study aid generated from the same records as the English workbooks."""
from pathlib import Path
from xml.sax.saxutils import escape
import html, json, re, sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from revise_final import DATA, technique_where
from defects import CASE_DEFECT, DEFECTS
from content import MCALL

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'Study_Reviews_Promos_20261128'

# Each entry names the exact input/step to which a technique applies.
SYSTEM={
1:('Định dạng tiền trên trang khuyến mãi','Mở trang khuyến mãi khách sạn, đọc cả giá gạch ngang lẫn giá giảm. Đừng chỉ nhìn giá màu đỏ.', 'Kiểm tra GUI theo checklist: áp vào cách hiển thị tiền. Đây không phải BVA. Tiêu chí nhóm chọn là VND nguyên, dấu chấm phân cách nghìn.'),
2:('Đi từ banner trang chủ đến khuyến mãi','Mở trang chủ → Chương trình khuyến mại chỗ ở → bấm ảnh đầu tiên → kiểm tra URL /promotions/<id>.','Use case: áp vào chuỗi thao tác trang chủ → bấm banner → mở đúng trang chi tiết.'),
3:('Trang khuyến mãi trên điện thoại','F12 → bật Device toolbar → đặt 390 × 844 → mở trang khuyến mãi. Kiểm tra thanh cuộn ngang hoặc nội dung tràn.','Kiểm tra GUI/responsive: áp vào viewport 390 px; đây là một cấu hình màn hình, không phải biên miền dữ liệu nghiệp vụ.'),
4:('Mở form thêm khuyến mãi','Đăng nhập admin ở :5173 → Khuyến mãi → Khuyến mãi phòng → Thêm mới. Form phải mở và có các trường khuyến mãi. Đóng form để giữ dữ liệu.','Use case: thao tác nút Thêm mới và kết quả mở form. Không còn là test menu template cũ.'),
5:('Làm lại xóa ô tìm kiếm','Trong trang Khuyến mãi phòng, nhập vào ô bộ lọc cạnh nhãn Khuyến mãi; bấm Làm lại; kiểm tra ô đó rỗng. Không nhập vào ô Search ở thanh đầu trang.','Kiểm tra chức năng điều khiển: áp vào giá trị trước/sau khi bấm Làm lại.'),
6:('Gửi khi thiếu bình luận','Đăng nhập customer → mở khách sạn → Đánh giá → chọn 4 sao, để bình luận rỗng → Gửi đánh giá.','EP: lớp bình luận rỗng, đối chiếu lớp có nội dung. Bước bỏ trống bình luận là nơi áp dụng kỹ thuật.'),
7:('Khách chưa đăng nhập gửi đánh giá','Mở cửa sổ riêng tư, mở khách sạn → Đánh giá. Nếu hiện form thì thử 5 sao + Tốt rồi gửi; phải bị yêu cầu đăng nhập hoặc không có form.','EP: lớp người dùng chưa đăng nhập; áp vào trạng thái đăng nhập trước bước gửi.'),
8:('Gửi đánh giá 1 sao','Customer → Đánh giá → chọn đúng 1 sao, nhập Đánh giá 1 sao → gửi → kiểm tra một đánh giá 1 sao được lưu.','BVA: 1 là cận dưới hợp lệ của miền 1..5; áp tại thao tác chọn số sao.'),
9:('Gửi đánh giá 2 sao','Chọn 2 sao, nhập Đánh giá 2 sao rồi gửi.','Liệt kê giá trị trong miền hợp lệ: 2 nằm bên trong 1..5; không phải giá trị biên, cũng không phải một lớp tương đương mới.'),
10:('Gửi đánh giá 3 sao','Chọn 3 sao, nhập Đánh giá 3 sao rồi gửi.','Liệt kê giá trị trong miền hợp lệ: 3 là giá trị bên trong miền. Không gọi là BVA.'),
11:('Gửi đánh giá 4 sao','Chọn 4 sao, nhập Đánh giá 4 sao rồi gửi.','Liệt kê giá trị trong miền hợp lệ: 4 là giá trị bên trong miền. Không gọi là BVA.'),
12:('Gửi đánh giá 5 sao','Chọn 5 sao, nhập Đánh giá 5 sao rồi gửi.','BVA: 5 là cận trên hợp lệ của miền 1..5; áp tại thao tác chọn số sao.'),
13:('Bình luận một ký tự','Chọn 5 sao, gõ đúng A rồi gửi. Kiểm tra nội dung A được lưu và xuất hiện.','BVA: một ký tự là ngay trên biên rỗng của hợp đồng bình luận không trắng.'),
14:('Nhập 501 ký tự vào ô giới hạn 500','Chuẩn bị chuỗi A lặp 501 lần, dán vào ô bình luận; trước khi gửi phải còn 500 ký tự và bộ đếm 500/500. Chọn 5 sao, gửi; kiểm tra nội dung lưu dài 500.','BVA: 501 = max+1, đối chiếu SYS-RVP-43 tại 500 và SYS-RVP-42 tại 499. Kỹ thuật áp vào độ dài chuỗi, không áp vào số sao.'),
15:('Tiếng Việt và emoji','Chọn 5 sao, nhập Phòng đẹp, view biển 🌊 rồi gửi. Đọc lại dấu tiếng Việt và emoji.','EP: mẫu văn bản Unicode; kiểm tra lưu/hiển thị đúng ký tự. Một mẫu không chứng minh mọi Unicode đều đúng.'),
16:('Thẻ script là văn bản','Chọn 5 sao, nhập <script>alert(\'x\')</script>, gửi. Nội dung phải hiện như chữ, không bật hộp alert.','Mẫu đầu vào bảo mật / EP văn bản có markup: áp vào chuỗi script và việc không thực thi nó. Không phải chứng nhận chống mọi XSS.'),
17:('Bình luận toàn dấu cách','Chọn 5 sao, nhập năm dấu cách rồi gửi. Phải hiện cảnh báo và không có đánh giá mới.','EP: lớp chỉ có khoảng trắng, khác với chuỗi rỗng ở test 06; đều thuộc nhóm không hợp lệ theo quy tắc nonblank.'),
18:('Khách xem đánh giá','Chuẩn bị một đánh giá của customer; đăng xuất hoặc dùng cửa sổ riêng tư; mở lại cùng khách sạn.','EP: người chưa đăng nhập nhưng chỉ đọc; đừng nhầm với test 07 kiểm tra quyền ghi.'),
19:('Đánh giá đúng khách sạn','Tạo đánh giá trên khách sạn A; mở khách sạn B và tìm nội dung đó; không được xuất hiện.','EP theo đối tượng được đánh giá: khách sạn đích A so với khách sạn khác B; áp ở bước đổi khách sạn.'),
20:('Lưu form khuyến mãi rỗng','Admin → Khuyến mãi phòng → Thêm mới → không điền gì → bấm Lưu. Chụp các lỗi bắt buộc; đóng form.','EP: lớp dữ liệu thiếu các trường bắt buộc. Bước để trống rồi lưu là nơi áp dụng; không chỉ kiểm tra mở form.'),
21:('Gửi đánh giá hợp lệ và phản hồi thành công','Customer → chọn 5 sao → nhập Phòng sạch, nhân viên thân thiện → gửi. Kiểm tra cả nội dung trong danh sách lẫn thông báo thành công ngay sau bấm.','Use case luồng chính: dữ liệu hợp lệ và nút Gửi. Tiêu chí gồm nhiều điều kiện; thiếu thông báo vẫn FAIL dù dữ liệu đã lưu.'),
22:('Phòng được giảm 10%','Mở Grand Palace Hotel Hà Nội; ngày 10–12/12/2026, 2 người lớn, 1 phòng. Xem Phòng Tiêu chuẩn: giá gốc 800.000, giá giảm 720.000 và tên khuyến mãi.','Bảng quyết định: chiến dịch bật + còn hạn + phòng có liên kết → áp dụng giảm. Oracle tính toán: 800.000 × 0,9 = 720.000.'),
23:('Khuyến mãi hết hạn tại trang phòng','Trong dữ liệu thử, chuyển ngày kết thúc chiến dịch sang hôm qua; mở trang khách sạn cùng ngày lưu trú; chỉ còn giá gốc 800.000. Khôi phục ngày cũ sau test.','Bảng quyết định / kiểm tra trạng thái chuẩn bị sẵn: hết hạn → không giảm giá phòng. Vì test không quan sát cả trước và sau chuyển trạng thái, không nên gọi riêng nó là state-transition đầy đủ.'),
24:('Đếm khách sạn của chiến dịch','Mở /promotions/<id>, đọc số (N khách sạn). Đối chiếu số hotel_id khác nhau có phòng liên kết. Không dùng số phòng để so.','Use case + CheckDB: nơi đối chiếu là số khách sạn DISTINCT. CheckDB là cách xác minh dữ liệu, không phải một kỹ thuật black-box như EP/BVA.'),
25:('Đúng tên tác giả','Customer gửi một đánh giá; đối chiếu tên hiển thị với chính tài khoản đang đăng nhập. Không mặc định mọi dữ liệu seed đều ghi Nguyễn Văn A.','Kiểm tra nội dung theo use case: áp vào quan hệ người gửi → tác giả của review. Fixture hiện có thể hiển thị Văn A Nguyễn từ các trường tên đã lưu.'),
26:('Đếm số đánh giá','Bắt đầu bằng khách sạn không có review thực; gửi một review, kiểm tra số lượng review thực và bộ đếm lưu đều bằng 1.','Use case + CheckDB: sau bước tạo, đối chiếu bộ đếm với số dòng thật, không chỉ cộng 1 vào con số seed có sẵn.'),
27:('Tính lại điểm trung bình','Với fixture chỉ có một review 5 sao, kiểm tra avg_star = 5 và review_count = 1. Nếu test tay đang có nhiều review, tính SUM(rating)/COUNT trước khi kết luận.','Kiểm tra công thức / use case + CheckDB: áp vào phép trung bình cộng từ các review đã lưu. Test này không đòi điểm weighted_score ở thẻ khách sạn bằng avg_star.'),
28:('Trang khuyến mãi khách sạn','Mở chiến dịch loại hotel; kiểm tra tiêu đề Giảm 10% đặt phòng.','EP theo loại chiến dịch: hotel. Chỉ kiểm tra trang/tiêu đề, không chứng minh toàn bộ đặt phòng.'),
29:('Trang khuyến mãi vé máy bay','Mở chiến dịch loại flight (đọc ID trong danh sách admin/DB); kiểm tra tiêu đề Ưu đãi vé máy bay.','EP theo loại chiến dịch: flight. Đây là trang quảng bá, không phải kiểm thử mua vé máy bay.'),
30:('Trang khuyến mãi hoạt động','Mở chiến dịch loại activity; kiểm tra tiêu đề Ưu đãi hoạt động mùa đông.','EP theo loại chiến dịch: activity; giới hạn kiểm tra tiêu đề/trang.'),
31:('Trang khuyến mãi xe','Mở chiến dịch loại car; kiểm tra tiêu đề Giảm giá thuê xe.','EP theo loại chiến dịch: car; không suy ra luồng đặt xe đã được kiểm thử.'),
32:('Tính giá giảm trên mọi thẻ','Mở trang chiến dịch 10%; đối chiếu từng cặp giá gốc/giá giảm. Lần chạy ghi nhận 23 thẻ, tất cả bằng giá gốc × 0,9 trong sai số làm tròn 1 đồng.','Oracle tính toán: áp vào từng cặp giá. Một hàng quyết định của chiến dịch 10%, không có amount cap dương. Giá tính đúng vẫn có thể định dạng sai ở test 01.'),
33:('Trang chi tiết chiến dịch đã tắt','Trong dữ liệu thử đặt is_active=0 cho chiến dịch; mở trực tiếp /promotions/<id>. Không được còn badge phần trăm giảm giá như ưu đãi đang hoạt động. Khôi phục giá trị cũ.','Bảng quyết định: inactive → không quảng bá ưu đãi đang có hiệu lực; áp vào trạng thái trước khi mở trang. FAIL vì vẫn thấy badge.'),
34:('Trang chi tiết chiến dịch hết hạn','Chuyển ngày kết thúc sang hôm qua; mở trực tiếp trang chiến dịch. Không được còn badge giảm giá đang hoạt động. Khôi phục ngày cũ.','Bảng quyết định: expired → không quảng bá giảm giá. Khác test 23 vì ở trang chiến dịch, không phải khung giá phòng.'),
35:('Đúng thời gian áp dụng','Mở trang khách sạn có phòng khuyến mãi; đọc khoảng Từ ... đến ... và so với ngày bắt đầu/kết thúc chiến dịch.','Kiểm tra nội dung / CheckDB: áp vào hai ngày được hiển thị, không phải thử giá trị biên ngày.'),
36:('Badge ở kết quả tìm khách sạn','Mở tìm kiếm Hà Nội cùng dữ liệu lưu trú; tìm đúng khách sạn đang được giảm 10%; kiểm tra thẻ của chính khách sạn đó có thông tin giảm giá.','Use case tìm kiếm + tiêu chí nội dung nhóm: áp vào thẻ khách sạn đã xác định có chiến dịch, không quét phần trăm ở mọi nơi trên trang.'),
37:('Sửa review của chính mình','Gửi review của customer → bấm bút chì trên review đó → đổi thành Đã sửa → Lưu. Phải cập nhật ngay nội dung và giữ cùng ID/tác giả, không thêm dòng mới.','Use case / chuyển trạng thái có quan sát: review gốc → thao tác sửa → review đã sửa. CheckDB xác nhận giữ ID.'),
38:('Admin thấy danh sách khuyến mãi phòng','Admin :5173 → Khuyến mãi → Khuyến mãi phòng → tìm Giảm 10% đặt phòng.','Use case vai trò admin; kiểm tra danh sách quản lý, không phải quyền tạo/sửa/xóa của mọi role.'),
39:('Tổng số khuyến mãi phòng','Tại trang admin, đọc tổng số bản ghi dưới bảng; so với số chiến dịch loại HOTEL. Seed sạch đang có 1.','Use case + CheckDB: áp vào tổng bản ghi có lọc loại HOTEL; không so với tất cả các loại khuyến mãi.'),
40:('Không có nút sửa/xóa của người khác','Tạo review của customer, đăng xuất; đăng nhập owner rồi mở review đó. Không được có bút chì/thùng rác của review này.','EP theo tác giả: chính mình / tài khoản khác. Phạm vi chỉ là quyền điều khiển trên FE; API-REV-09/11 vẫn FAIL về quyền ở backend.'),
41:('Thời gian trang hiện giá','Mở trang khuyến mãi trong browser context mới; đo từ bắt đầu điều hướng tới giá đầu tiên xuất hiện. Ngưỡng nhóm là dưới 5.000 ms; đọc số đo thực tế mới nhất trong Actual bên dưới.','Kiểm tra phi chức năng Efficiency, không phải EP/BVA. Một phép đo cục bộ không phải kết quả chịu tải hay SLA production.'),
42:('Bình luận 499 ký tự','Chọn 5 sao, dán 499 chữ A, gửi; review phải lưu nguyên 499 chữ và xuất hiện.','BVA: 499 = max−1, ngay dưới cận trên 500; đối chiếu test 43/14.'),
43:('Bình luận 500 ký tự','Chọn 5 sao, dán đúng 500 chữ A, gửi; phải lưu nguyên 500 chữ.','BVA: 500 = max, cận trên hợp lệ; không nhầm với test nhập 501 nhưng FE cắt còn 500.'),
44:('Có bình luận nhưng chưa chọn sao','Customer nhập Missing rating probe, không chọn ngôi sao nào, bấm Gửi. Phải báo thiếu dữ liệu và không tạo review.','EP: lớp chưa chọn rating. FE không chọn sao tương ứng giá trị 0 nhưng thao tác khác với cố gửi rating=0 qua API.'),
45:('Hủy xóa review','Tạo review 4 sao của chính mình → thùng rác → Hủy; review, ID và thống kê phải giữ nguyên.','Chuyển trạng thái / nhánh quyết định: đang có review → mở xác nhận → chọn Hủy → vẫn tồn tại.'),
46:('Đồng ý xóa review cuối','Tạo review cuối cùng của mình → thùng rác → Xóa; review biến mất, tổng count=0, avg_star=0.','Chuyển trạng thái: tồn tại → xác nhận xóa → không còn review; CheckDB kiểm tra cả thống kê, không chỉ giao diện.'),
47:('Chiến dịch tắt không giảm giá phòng','Giữ ngày hợp lệ nhưng tắt chiến dịch; mở trang khách sạn. Giá phòng vẫn 800.000, không còn 720.000/tên khuyến mãi. Khôi phục trạng thái.','Bảng quyết định: chỉ đổi điều kiện active từ đúng sang sai; kiểm tra giá tại trang phòng, khác trang chiến dịch ở test 33.'),
48:('Chiến dịch chưa bắt đầu','Giữ active=1, đặt start ngày mai/end sau 30 ngày; mở trang khách sạn. Phòng chưa được giảm giá. Khôi phục ngày.','Bảng quyết định: enabled nhưng chưa tới start → không giảm. Không phải BVA thời gian vì chỉ chọn một ngày tương lai, không đo sát hai phía ranh giới.'),
49:('Phòng không được liên kết','Giữ chiến dịch bật/còn hạn; bỏ riêng liên kết Phòng Tiêu chuẩn trong fixture thử, mở khách sạn. Phòng đó phải giữ giá gốc. Khôi phục liên kết sau test.','Bảng quyết định: enabled + còn hạn nhưng linked=false → không giảm. Đây là điều kiện liên kết, không phải lỗi do chưa đăng nhập.'),
}

DEFVI={
'DEF-16':'Bỏ trường discount_amount: kỳ vọng vẫn tạo khuyến mãi phần trăm hợp lệ; thực tế xử lý thiếu giá trị gây HTTP 500.',
'DEF-17':'Ngày bắt đầu/kết thúc sai thứ tự hoặc bằng nhau vẫn được nhận; backend thiếu xác thực quan hệ hai ngày.',
'DEF-18':'101% vượt cận trên 100% nhưng hệ thống vẫn lưu.',
'DEF-19':'Tham chiếu đối tượng không tồn tại bị từ chối nhưng còn sót phần đầu chiến dịch; yêu cầu là từ chối và không để dữ liệu rác.',
'DEF-20':'Khách không có JWT vẫn tạo được chiến dịch quản lý; thiếu chặn quyền ở endpoint tạo.',
'DEF-60':'Tham số sort không hợp lệ gây 500; tiêu chí là phản hồi có kiểm soát (200 theo mặc định hoặc 400), không làm server lỗi.',
'DEF-61':'Không có JWT vẫn sửa/xóa/liên kết được dữ liệu quản lý; backend không thực thi quyền yêu cầu.',
'DEF-62':'Một phòng được liên kết trùng cùng chiến dịch; hợp đồng test yêu cầu từ chối liên kết thứ hai.',
'DEF-65':'Giảm phần trăm hoặc số tiền âm vẫn được lưu; thiếu chặn cận dưới.',
'DEF-301':'Rating 0 hoặc 6 vẫn trả 200 và tạo review. Miền nhóm chọn là số nguyên 1..5, nên Expected là 400 và không có dòng mới.',
'DEF-302':'Bình luận rỗng hoặc chỉ có dấu cách vẫn được backend lưu. FE chặn không có nghĩa backend cũng chặn.',
'DEF-303':'Tài khoản khác vẫn sửa hoặc xóa review của tác giả; phải từ chối 403/404 và giữ nguyên dữ liệu. Đây là lỗi phân quyền đối tượng nghiêm trọng.',
'DEF-26':'Giá gốc có phần lẻ như đ 1.466.666,667; tiêu chí nhóm yêu cầu VND nguyên, phân cách nghìn bằng dấu chấm. Số tiền giảm có thể đúng nhưng cách trình bày vẫn FAIL.',
'DEF-84':'Ở viewport 390 px, nội dung trang rộng tới 794 px trong lần chạy đã xác minh; có tràn ngang.',
'DEF-41':'Review được lưu và có trong danh sách nhưng không có thông báo thành công. Thiếu một phần của Expected nên FAIL.',
'DEF-90':'Chiến dịch tắt/hết hạn vẫn hiện badge giảm trên trang chi tiết chiến dịch. Trang giá phòng có thể xử lý đúng ở test khác.',
'DEF-91':'Thẻ khách sạn được xác định đang có ưu đãi lại không có badge giảm trong kết quả tìm kiếm; đây là tiêu chí nội dung nhóm, không phải chứng cứ tính tiền sai.',
}

UNIT_TITLES=[
'Tạo campaign hotel và liên kết đủ các phòng','Bỏ discount_amount nhưng vẫn tạo được giảm phần trăm','Thiếu danh sách phòng thì từ chối và không lưu campaign','Từ chối ngày kết thúc trước ngày bắt đầu','Từ chối phần trăm 101','Từ chối loại chiến dịch không hỗ trợ','Toàn ID phòng sai: không để sót campaign','Chọn phần trăm tốt nhất trong các chiến dịch đang hiệu lực','Không áp dụng chiến dịch đã tắt','Giảm phần trăm bị giới hạn bởi mức trần tiền',
'Tạo chiến dịch vé máy bay','Tạo chiến dịch hoạt động','Tạo chiến dịch xe','Thiếu danh sách chuyến bay thì từ chối','Thiếu danh sách ngày hoạt động thì từ chối','Thiếu danh sách xe thì từ chối','Thiếu tiêu đề chiến dịch','Thiếu ngày bắt đầu','Ngày sai định dạng','Phần trăm âm',
'Số tiền giảm âm','Phần trăm đúng 100','Phần trăm đúng 0','Ngày bắt đầu bằng ngày kết thúc','Giá trị giảm tại phòng ghi đè đầu chiến dịch','Một ID phòng hợp lệ và một ID sai','Chiến dịch tham chiếu chuyến bay không tồn tại','Chiến dịch bắt đầu ngày mai chưa có hiệu lực','Đọc chiến dịch chỉ giảm số tiền','Phần trăm tại phòng ghi đè phần trăm đầu chiến dịch',
'Phòng không có chiến dịch','Chọn chiến dịch tốt nhất cho ngày hoạt động','Lọc danh sách theo loại chiến dịch','Ẩn chiến dịch đã hết hạn trong bộ lọc','Sắp xếp tiêu đề giảm dần','Sắp xếp bằng tên trường không hợp lệ','Xem ID chiến dịch không tồn tại','Admin đổi tên chiến dịch','Khách không JWT sửa chiến dịch','Admin đổi ngày kết thúc thành trước ngày bắt đầu',
'Khách không JWT xóa chiến dịch','Admin xóa campaign và các liên kết phòng','Admin liên kết một phòng','Liên kết trùng cùng phòng/campaign','Khách không JWT liên kết phòng','Tính giảm chỉ theo số tiền trên booking','Chiến dịch 0% và 0 tiền không giảm giá','Chọn ưu đãi tốt hơn trong hai chiến dịch','Không áp dụng chiến dịch tắt','Giảm phần trăm với mức trần lớn hơn số giảm',
'Phần trăm tại phòng bằng 0 thì kế thừa header','Phần trăm tại phòng khác 0 thì ghi đè','Số tiền tại phòng bằng 0 thì kế thừa header','Số tiền tại phòng khác 0 thì ghi đè','Phòng không chọn chiến dịch hết hạn','Đúng thời điểm end_date vẫn còn hợp lệ theo quy tắc bao gồm cận','Admin sửa ID không tồn tại trả 404','Admin xóa ID không tồn tại trả 404','Không JWT thì không được tạo campaign quản lý']
API_TITLES=[
'Đọc danh sách khuyến mãi','Đọc chi tiết khuyến mãi','Admin tạo campaign hotel cho hai phòng','Tạo campaign hotel thiếu danh sách phòng','Ngày kết thúc trước ngày bắt đầu','Phần trăm giảm 101','Chỉ giảm phần trăm, bỏ trường số tiền','Loại campaign không hỗ trợ','Tạo campaign không có token','Đặt phòng có chiến dịch 10% được giảm đúng',
'Phân trang danh sách campaign','Lọc theo loại campaign - mẫu 1','Lọc theo loại campaign - mẫu 2','Lọc ngày campaign theo min_date','Sắp xếp campaign theo tiêu đề','Sắp xếp bằng trường không hợp lệ','Chi tiết ID 999999 không tồn tại','Chi tiết ID abc không hợp lệ','Admin tạo campaign vé máy bay','Admin tạo campaign xe',
'Admin tạo campaign hoạt động','Thiếu danh sách chuyến bay','Thiếu danh sách xe','Thiếu danh sách ngày hoạt động','Thiếu tiêu đề','Thiếu ngày bắt đầu','Ngày không tồn tại 31/02/2026','Phần trăm giảm âm -10','Số tiền giảm âm -1','Phần trăm đúng 100',
'Phần trăm đúng 0','Ngày bắt đầu bằng kết thúc','Giá trị tại phòng ghi đè đầu chiến dịch','Một ID phòng hợp lệ và một ID sai','ID chuyến bay không tồn tại','Admin đọc danh sách quản lý campaign','Admin đổi tên campaign','Khách không token sửa campaign','Đổi ngày kết thúc về trước ngày bắt đầu','Khách không token xóa campaign',
'Admin xóa campaign cùng liên kết phòng','Đọc danh sách liên kết giảm giá phòng','Admin liên kết phòng','Liên kết trùng cùng phòng','Khách không token liên kết phòng','Admin đổi mức giảm ở phòng','Admin bỏ liên kết phòng','Đọc danh sách khuyến mãi xe','Đọc danh sách khuyến mãi máy bay','Đọc danh sách khuyến mãi hoạt động']
UTREV=['Model tham chiếu đúng khách sạn','Serializer trả đúng thông tin khách sạn','Customer tạo review và cập nhật thống kê','Khách chưa xác thực không được tạo review','Từ chối rating 0','Từ chối rating 6','Từ chối bình luận rỗng','Từ chối bình luận toàn dấu cách','Tác giả sửa cùng review, không nhân đôi','Tài khoản khác không được sửa review','Tác giả xóa review cuối, thống kê về 0','Tài khoản khác không được xóa review','Giữ nguyên tiếng Việt và emoji','Lưu thẻ script như văn bản']
APIREV=['Khách chưa đăng nhập đọc được review','Customer tạo review và cập nhật thống kê','Khách chưa xác thực bị từ chối tạo review','Từ chối rating 0','Từ chối rating 6','Từ chối bình luận rỗng','Từ chối bình luận toàn dấu cách','Tác giả sửa đúng review hiện có','Tài khoản khác không được sửa review','Tác giả xóa review cuối','Tài khoản khác không được xóa review','Giữ nguyên Unicode','Lưu nguyên văn markup, chưa kết luận về FE XSS','Review không tồn tại trả 404']

CHAPTERS=[
('1. Ôn trong 90 phút',[
 '0–15 phút: phân biệt Review hoạt động SQA với review khách sạn; System/Unit/API và PASS/FAIL/N/A. Học sáu system FAIL hiện tại.',
 '15–35 phút: chạy demo FE test 06, 21, 22, 01. Sau đó xem 23 so với 34 và 40 so với API ownership để giải thích sự khác biệt.',
 '35–55 phút: đọc một test pytest, một request Postman và SQL CheckDB. Nói được fixture BEFORE → thao tác → assert → rollback AFTER bằng BEFORE.',
 '55–75 phút: ôn EP/BVA/bảng quyết định/chuyển trạng thái; chỉ đúng ô Input hoặc bước đang áp dụng. Đọc SQA Plan và McCall ở mục 8–9.',
 '75–90 phút: tự trả lời phần vấn đáp; mở HTML, gõ ID để tra từng case. Không cần thuộc mọi payload, nhưng phải nói được mục tiêu, dữ liệu, Expected, Actual và bằng chứng.',
]),
('2. Những con số cần nhớ',[
 'Phạm vi của bạn: System Reviews_Promos có 49 case: 43 PASS, 6 FAIL, không còn N/A. Unit/component Promotions 59 + Reviews 14 = 73 case: 52 PASS, 21 FAIL. API Promotions 50 + Reviews 14 = 64 case: 44 PASS, 20 FAIL.',
 'Toàn bộ suite đã chạy: unit/component 228 = 174 PASS + 54 FAIL; API 214 = 146 PASS + 68 FAIL. Đó là phạm vi năm backend module, rộng hơn phần Reviews_Promos của bạn.',
 f"Coverage statement: {DATA['coverage']['totals']['covered_lines']}/{DATA['coverage']['totals']['num_statements']} = {DATA['coverage']['totals']['percent_covered']:.2f}%, đo 15 file models/serializers/views của Hotels, Rooms, Bookings, Promotions, Reviews. Không lấy pass rate làm coverage; không nói 100% mọi đường đi.",
 'Rollback được xác minh: 228/228 unit, 214/214 API và khôi phục cả suite, 49/49 system tập trung. Rollback thành công không biến lỗi chức năng thành PASS.',
 'Các system module khác được giữ kết quả lịch sử của nhóm, không được nói tất cả vừa được chạy lại. Các con số mô tả đúng bản sửa ngày 28/11/2026, không phải bản 50 case cũ.',
]),
('3. Cách trình bày một test trong 30 giây',[
 'Công thức: “Em kiểm tra [mục tiêu]. Điều kiện là [precondition]. Em nhập [Input], thực hiện [Steps]. Expected là [kết quả cụ thể]. Actual quan sát được [bằng chứng]. Vì vậy [PASS/FAIL]. Kỹ thuật [tên] nằm ở [giá trị/bước cụ thể].”',
 'Ví dụ SYS-RVP-21: customer đăng nhập, nhập 5 sao và bình luận hợp lệ rồi gửi. Expected: lưu một review, hiện review, có thông báo thành công. Actual: đã lưu và hiện, nhưng không có thông báo. Kết luận FAIL vì thiếu feedback, không nói chức năng không lưu được.',
 'Input Data là giá trị/trạng thái đầu vào: 5 sao, chuỗi rỗng, JWT customer, ngày hết hạn. Steps là hành động theo thứ tự: mở trang, chọn sao, nhập, bấm Gửi. Expected đặt trước khi chạy; Actual ghi điều quan sát sau khi chạy.',
 'Negative test vẫn PASS nếu hệ thống từ chối dữ liệu sai đúng yêu cầu. FAIL nghĩa Actual vi phạm Expected; ERROR nghĩa hạ tầng/runner chưa cho kết luận đáng tin; NOT RUN là chưa chạy và phải có lý do.',
 'N/A chỉ khi không áp dụng hoặc chưa có tiêu chí đánh giá xác định theo quy ước báo cáo; không dùng để che lỗi đã chứng minh. Bản hiện tại không có N/A; các mục mơ hồ được ghi lịch sử retired, ngoài mẫu số.',
]),
('4. Black-box: nói đúng tên và chỉ đúng chỗ',[
 'Equivalence Partitioning (EP) chia miền đầu vào thành các lớp có kỳ vọng xử lý tương tự. SYS-06 bình luận rỗng, SYS-17 toàn khoảng trắng; API-REV-03 khách chưa đăng nhập; API-REV-09 người khác không phải tác giả. Chỉ vào giá trị hoặc trạng thái đó trong Input.',
 'Boundary Value Analysis (BVA) chọn sát ranh giới. Miền sao 1..5: SYS-08 dùng 1, SYS-12 dùng 5; API-REV-04 dùng 0, API-REV-05 dùng 6. Giới hạn FE 500: SYS-42=499, SYS-43=500, SYS-14=501. SYS-09/10/11 dùng 2/3/4 là giá trị giữa miền, không gọi là BVA.',
 'Decision table (bảng quyết định) xét tổ hợp điều kiện. Có giảm phòng khi active=true, start≤now≤end và linked=true. SYS-22 là hàng đúng; 23 hết hạn; 47 tắt; 48 chưa bắt đầu; 49 mất liên kết. Bộ này là các hàng chọn theo rủi ro, chưa vét cạn mọi tổ hợp và chưa chứng minh MC/DC.',
 'State transition kiểm tra thay đổi trạng thái qua hành động. SYS-45: có review → bấm xóa → Hủy → vẫn tồn tại. SYS-46: có review → xác nhận xóa → không còn. Nếu chỉ đặt sẵn campaign expired rồi mở trang thì gọi state-based/decision row, không nói đã chứng minh cả chuyển trạng thái.',
 'Use case kiểm tra luồng sử dụng như customer gửi review, admin mở form. GUI checklist kiểm tra định dạng và responsive. CheckDB là cách xác minh dữ liệu; McCall là mô hình chất lượng; hai thứ đó không phải EP/BVA. Không gán tên kỹ thuật cho đủ ô khi không thực sự áp dụng.',
 'Black-box là cách thiết kế test dựa vào hợp đồng đầu vào/đầu ra; vẫn có thể dùng EP/BVA cho unit hoặc API. White-box xét cấu trúc mã, ví dụ statement coverage. Không gọi mọi test pytest là white-box chỉ vì viết bằng Python; cũng không gọi coverage là một kỹ thuật black-box.',
]),
('5. Demo FE dễ thực hiện trong 8–10 phút',[
 'Chuẩn bị FE http://localhost:3000, admin http://localhost:5173, API :8000. Admin route là /room-promotion ở :5173; mở đường dẫn đó ở FE :3000 sẽ 404. Dùng seed/demo riêng; customer/admin/owner có mật khẩu 123456 trong dữ liệu local, không phải thông tin production.',
 'Các test tạo review giả định khách sạn đích ban đầu không có review thực. Nếu bạn đã test tay nhiều lần, xóa review tự tạo và khôi phục cấu hình trước ca kế tiếp. Seed có thể có bộ đếm mẫu không khớp số dòng review; ca thống kê sẽ đối chiếu số dòng thật. Không vừa chạy suite snapshot vừa thao tác tay trên cùng DB.',
 'PASS dễ nhất: SYS-06 chọn 4 sao, bỏ bình luận rỗng rồi gửi → cảnh báo và không thêm review. FAIL dễ nhất: SYS-21 nhập dữ liệu hợp lệ → có review mới nhưng thiếu thông báo thành công. Chờ vài giây và chụp ngay khu vực thông báo; chỉ nhìn ảnh sau cùng chưa đủ chứng minh toast chưa từng hiện.',
 'Tiếp theo SYS-22: giá 800.000 → 720.000 tại phòng đang có ưu đãi. Mở trang chiến dịch để demo SYS-01: chỉ rõ giá gạch ngang có phần lẻ. SYS-32 tính giá có thể PASS cùng lúc SYS-01 định dạng FAIL vì hai Expected khác nhau.',
 'Nếu được hỏi thêm, giải thích SYS-23 PASS tại trang phòng nhưng SYS-34 FAIL tại trang chiến dịch hết hạn; hoặc SYS-40 PASS ẩn nút trên FE nhưng API-REV-09/11 FAIL khi gọi backend trực tiếp. Đây là tính nhất quán giữa màn hình và giữa lớp FE/backend.',
 'Các test 23, 33, 34, 47, 48, 49 cần chuẩn bị trạng thái chiến dịch/liên kết qua admin nếu form hỗ trợ; nếu không, dùng fixture SQL ở DB thử. Đây là precondition, không giả vờ là thao tác khách hàng trên FE. Muốn demo ngắn, ưu tiên 06/21/22/01 không cần đổi trạng thái DB.',
 'Chụp ảnh có URL, vùng Input và kết quả rõ; giữ log pytest/Newman và SQL làm bằng chứng bổ sung. 49 ảnh Evidence hiện được gắn đúng SYS-RVP-01→49. Ảnh là bằng chứng giao diện tại một thời điểm, không tự chứng minh nội dung DB, rollback hay toàn bộ assertion.',
]),
('6. Unit/component: hiểu đúng mã và DB',[
 'Unit test kiểm tra một đơn vị như method/model/serializer. UT-REV-01 kiểm tra Review.get_service_instance trả đúng hotel. UT-PRM-51/52 kiểm tra quy tắc giá trị kế thừa/override của serializer. Nhiều ca dùng Django APIClient qua view + ORM + test DB: phải gọi chính xác là component test, không gọi tất cả là unit hàm thuần độc lập.',
 'pytest fixture dựng customer, admin, hotel, room và trạng thái cần thiết. Admin-labelled case hiện dùng tài khoản role Admin thật. Mỗi hàm/ca tham số có comment Test Case ID; tên hàm/biến nói rõ ý định; comment giải thích oracle và CheckDB, không chỉ lặp lại cú pháp.',
 'CheckDB: sau tạo review, kiểm tra user_id, hotel/service_ref_id, rating, comment và hotel.review_count/avg_star; sau sửa giữ ID, không nhân đôi; sau xóa cuối count=0/avg=0. Chỉ assert HTTP 200 chưa đủ.',
 'Rollback: fixture lấy BEFORE của mọi bảng SQLite (kể cả bảng nối và sequence), chạy test rồi rollback giao dịch, so hash/nội dung AFTER với BEFORE. Ngay cả ca assert FAIL vẫn chạy teardown. Đây là cơ chế kiểm thử; không có nghĩa code nghiệp vụ đã xử lý mọi giao dịch lỗi đúng.',
 'Lệnh ngắn: cd ReSQA-main/agoda-be; python -m pytest tests/unit/test_promotions.py tests/unit/test_promotions_ext.py tests/unit/test_promotions_contract.py tests/unit/test_reviews.py. Chỉ chạy tập con sẽ làm coverage khác số toàn suite; muốn tái tạo số đã báo cáo phải chạy python -m pytest tests/unit. Sao lưu reports trước demo vì runner sẽ ghi lại artefact của lần chạy mới.',
 'Minh họa FAIL: UT-PRM-59 không gửi JWT nhưng campaign vẫn được tạo (201 thay vì 401). UT-REV-05/06 nhận 0/6 sao; UT-REV-10/12 cho tài khoản khác sửa/xóa. Assert dừng ở lỗi đầu tiên, vì thế xem thêm db_after.json để biết dữ liệu thực sau request; đừng khẳng định mọi assert phía sau lỗi đã được chạy.',
]),
('7. Postman/Newman: request, response, CheckDB và cleanup',[
 'Postman collection là tập request và script JavaScript; Newman là trình chạy collection bằng dòng lệnh. Một test case có thể gồm nhiều HTTP request, nên 214 case không đồng nghĩa 214 request. Tất cả ca đều có ID và script tương ứng.',
 'Luồng: BEFORE snapshot → gọi API bằng JWT đúng actor → pm.test/pm.expect kiểm tra status/body → SQL CheckDB → restore snapshot → so mọi bảng bằng BEFORE. Runner còn giữ backup cả suite, bảo đảm restore trong finally nếu Newman gặp lỗi.',
 'HTTP: GET đọc; POST tạo; PATCH cập nhật một phần; DELETE xóa. 200/201/204 là các kiểu thành công khác nhau theo endpoint; 400 dữ liệu sai; 401 chưa xác thực; 403 đã xác thực nhưng không có quyền; 404 không có đối tượng hoặc che đối tượng. Với Review create của dự án này, contract thành công là 200, không áp đặt 201 cho mọi POST.',
 'API-REV-03 là PASS: không token → 401, SQL không có review mới. API-REV-05 là FAIL: token customer, rating=6 → thực tế 200 và có dòng mới, Expected 400/no row. API-REV-09: tạo bằng customer, sửa bằng owner → thực tế sửa được, Expected 403/404 và nguyên nội dung.',
 'Mở collection ReSQA-main/api-tests/Agoda_API_Tests.postman_collection.json trong Postman. Runner python run_api_tests.py dựng biến seed, JWT và helper. Không gửi JWT lên ảnh/báo cáo. helper chỉ dành cho DB local, không mở public.',
 'Lệnh đầy đủ: cd api-tests; npm ci; python run_api_tests.py. Đọc reports/case_results.json, newman.xml/newman.json, suite_rollback.json. Exit code khác 0 do assertion FAIL không có nghĩa bộ test không chạy; phân biệt lỗi request/runner với lỗi so sánh Expected.',
 'DB là SQLite ở biến SQA_DB_PATH (mặc định agoda-be/db.sqlite3). Có thể xem bằng DB Browser for SQLite, hoặc python/sqlite3. Khi demo chỉ dùng truy vấn SELECT. Ví dụ SELECT id,user_id,rating,comment,service_ref_id FROM reviews_review; SELECT id,review_count,avg_star FROM hotels_hotel;. SQL kiểm tra dữ liệu, không phải một bước người dùng trên FE.',
]),
('8. SQA Plan: nói được kế hoạch làm gì',[
 'SQA Plan là kế hoạch ai làm, làm gì, theo tiêu chuẩn nào, khi nào bắt đầu/dừng, dùng tài nguyên nào và đánh giá bằng gì. Nó bao trùm quy trình chất lượng; Test Plan tập trung vào hoạt động kiểm thử. Không dùng kết quả PASS của test để thay cho việc review kế hoạch.',
 'Đúng 11 mục trong 4_SQAPlan.docx hiện có: 1 Introduction (Scope/Objectives); 2 References; 3 Definitions and Acronyms; 4 Roles and Responsibilities; 5 Standards and Guidelines; 6 Quality Assurance Activities (Reviews, Testing Strategy, Tests); 7 Metrics; 8 Tools/Techniques/Methodologies; 9 Causal Analysis; 10 Subcontracted/Client-Supplied Product; 11 Training. Bản hiện có ghi v1.4 ngày 28/11/2026; tài liệu ôn không có nghĩa bản Word đã được sửa theo mọi test mới.',
 'RACI: Responsible trực tiếp làm; Accountable chịu trách nhiệm cuối; Consulted được hỏi ý kiến; Informed được thông báo. Mỗi hoạt động nên có một A; không tự ghi giảng viên đã duyệt nếu không có xác nhận.',
 'Entry ví dụ: FE/API chạy, seed đúng, role login được, backup/restore hoạt động, Expected có căn cứ. Suspend nếu server/browser hỏng hoặc rollback thất bại. Resume khi sửa điều kiện đó và chạy lại ca bị ảnh hưởng. FAIL do lỗi sản phẩm vẫn là kết quả hợp lệ nếu runner/evidence đáng tin.',
 'Exit của tài liệu: các case đã chạy/ghi rõ chưa chạy, bằng chứng và số liệu khớp. Acceptance/release gate là điều kiện phần mềm đủ chất lượng để phát hành. Nhóm phải xác lập ngưỡng và phê duyệt; đừng gọi ngưỡng 95% là yêu cầu của giảng viên nếu không có nguồn. Báo cáo có thể hoàn thành trong khi phần mềm còn Critical và chưa thể chấp nhận phát hành.',
 'Phân tích nguyên nhân: nhiều case FAIL có thể cùng một lỗi. Rating 0 và 6 dùng chung DEF-301; sửa/xóa review người khác dùng DEF-303. Triage → tìm nguyên nhân → sửa nghiệp vụ → retest ca lỗi → regression ca liên quan. Bản sửa này sửa script/tài liệu, không âm thầm sửa sản phẩm để tăng PASS.',
]),
('9. McCall: 3 nhóm, 11 yếu tố',[
 'McCall là mô hình phân loại chất lượng, không phải công cụ chạy test. Nhóm Product operation hỏi phần mềm hoạt động tốt thế nào; Product revision hỏi dễ thay đổi thế nào; Product transition hỏi chuyển sang môi trường/sử dụng khác thế nào.',
 'Operation: Correctness đúng yêu cầu (720.000, đúng tác giả); Reliability ổn định/xử lý lỗi (không vỡ khi input xấu); Efficiency dùng thời gian/tài nguyên hợp lý (ca render <5 giây); Integrity bảo vệ quyền/dữ liệu (không sửa review người khác); Usability dễ dùng (feedback và không tràn ngang).',
 'Revision: Maintainability dễ hiểu/sửa lỗi (comment, exception rõ); Flexibility dễ thích nghi yêu cầu (đổi cấu hình chiến dịch); Testability dễ kiểm chứng (fixture, ID, log, coverage, rollback).',
 'Transition: Portability chuyển môi trường được (hiện chỉ xác minh Windows/Chrome/local SQLite); Reusability tái sử dụng thành phần (helper/fixture chung); Interoperability tương tác hệ thống khác (FE↔API↔DB). Không nói đã đo Stripe/SMTP/AI thật khi chưa chạy.',
 'Đừng cho điểm chất lượng tùy ý bằng trung bình PASS của mọi cấp test. Chọn chỉ số tương ứng, nêu mức đo thực tế và giới hạn: một lần render nhanh không chứng minh chịu tải tốt; ẩn nút trên FE không chứng minh Integrity của backend.',
 'Khi mở 4_SQA.docx cũ: các số như API ≤500 ms, ≥200 requests/giây, CPU <70%, RAM ≤2 GB là target/đề xuất, chưa phải số đã đo. Công thức VAT 10% + phí 5% và hóa đơn điện tử trong bản đó chưa được xác nhận bằng bộ test Reviews_Promos; đừng dùng chúng làm Expected tính giá ở demo này. Đây là điểm cần đối chiếu nếu nhóm tiếp tục sửa toàn bộ báo cáo Word.',
]),
('10. Trả lời câu hỏi dễ bị hỏi xoáy',[
 '“Expected từ đâu?” → Một phần từ mô tả đồ án, một phần là tiêu chí nhóm công khai và hợp đồng giao diện quan sát được. Ví dụ 1..5 sao/nonblank/ownership là tiêu chí chọn để kiểm tra; 500 là contract của ô FE hiện tại, không nói thesis quy định backend luôn ≤500. Quy tắc chưa rõ như avg vs weighted được ghi câu hỏi, không kết luận lỗi tùy tiện.',
 '“Sao không còn N/A, test 16/27 đổi đâu?” → Bản cũ có đánh số khác. Old-16 thành current-14 (501/500 FE); old-27 về weighted score bị retired vì chưa rõ Expected. Current-16 là script-tag text, current-27 là avg_star, đều là test khác. Tra Case_ID_Map, không dùng ảnh/giải thích cũ cho ID mới.',
 '“Tôi từng gửi 999 ký tự được, sao nói PASS?” → Đó là quan sát phải giữ lại để đối chiếu đúng phiên bản và ô nhập. Bản đang xác minh có maxLength 500; script kiểm tra giá trị và counter trước gửi, rồi DB sau gửi. Nó không chứng minh API chặn >500. Nếu đúng bản hiện tại vẫn lưu 999 qua FE, chụp Input/Actual, kiểm tra DB và retest, không giữ PASS theo niềm tin.',
 '“Log/bằng chứng ở đâu?” → Native pytest execution.log/JUnit + coverage.json; Newman JSON/XML + SQL và rollback; system results.json + 49 screenshot đúng ID. Excel là bản tổng hợp từ dữ liệu đó. Ảnh chụp log không thay thế file log gốc.',
 '“Coverage cao thì đúng hết?” → Không. Coverage=statement được chạy/tổng statement trong scope; ca FAIL vẫn chạy code và tăng coverage. Pass rate=PASS/(PASS+FAIL). Coverage không phải tỷ lệ chức năng đúng và không phải branch/path coverage.',
 '“FE 40 PASS mà API phân quyền FAIL có mâu thuẫn?” → Không: FE chỉ ẩn nút; backend vẫn phải tự chặn. Gọi request trực tiếp vượt qua giao diện sẽ lộ lỗi. Đây là lý do phải kiểm thử nhiều cấp.',
 '“Đã chạy Stripe/AI/load/Selenium chưa?” → Trong lần xác minh tập trung này: không chạy thanh toán Stripe thật, không đo AI thật (USE_AI=False trả neutral), không có kết quả chịu tải JMeter hay Selenium mới. Bộ system dùng Playwright. File Information yêu cầu Selenium WebDriver/JMeter cho bài tổng thể; phải báo đúng đây là khoảng trống công cụ của bộ nộp hiện có, không gọi Playwright là Selenium.',
 '“Nhận xét chất lượng?” → Bạn tự diễn đạt từ bằng chứng: luồng review/campaign cơ bản và cleanup hoạt động, nhưng validation/ownership backend và một số UI chưa đạt. Ưu tiên lỗi Critical phân quyền trước lỗi badge/định dạng. Giảng viên yêu cầu nhóm tự viết kết luận; dùng số liệu làm căn cứ, không đọc một kết luận giả là nhận xét cá nhân.',
]),
]

def vi_explanation(r,level):
    if level=='system':
        _,steps,tech=SYSTEM[int(r['id'].split('-')[-1])]
        return steps,tech
    inp=r['input'];tech=r['technique']
    if 'BVA' in tech or 'boundary' in tech.lower():
        exp='BVA áp vào giá trị cụ thể trong Input: '+inp+'. Chỉ gọi là biên khi chỉ ra cận và khoảng cách tới cận; nếu chỉ là một giá trị hợp lệ bất kỳ thì đó là mẫu trong miền.'
    elif 'ownership' in tech.lower() or r['id'] in ['UT-REV-10','UT-REV-12','API-REV-09','API-REV-11']:
        exp='EP áp vào quan hệ tác giả: actor của bước sửa/xóa là tài khoản khác với người tạo. Kiểm tra cả từ chối request và dữ liệu còn nguyên.'
    elif 'EP' in tech or 'negative' in tech.lower():
        exp='EP: chọn đại diện của lớp dữ liệu/trạng thái cụ thể trong Input: '+inp+'. Lớp có thể hợp lệ (Unicode, bỏ trường tùy chọn) hoặc không hợp lệ (thiếu trường bắt buộc, sai quyền); phải so với Expected của chính ca này, không mặc định EP luôn là test âm.'
    elif 'state' in tech.lower():
        exp='Áp vào trạng thái chiến dịch/dữ liệu được chuẩn bị trong Input: '+inp+'. Nếu không quan sát một hành động chuyển trước/sau, chỉ gọi kiểm tra theo trạng thái.'
    else:
        exp='Kiểm tra chức năng/hợp đồng tại dữ liệu ghi trong Input: '+inp+'. Đối chiếu đúng trường/công thức và DB trong Expected; CheckDB/rollback là cách xác minh, không tự trở thành EP/BVA.'
    steps=('Mở file target, tìm đúng comment Test Case ID, xem fixture và từng assert. Chạy pytest theo ID; đối chiếu DB/rollback.' if level=='unit' else
           'Mở folder đúng ID trong collection; xem actor/JWT, method, endpoint, body và từng pm.test. Chạy qua runner để có SQL CheckDB/rollback; không chỉ bấm Send rồi bỏ cleanup.')
    return steps,exp

def main():
    OUT.mkdir(exist_ok=True)
    css='''*{box-sizing:border-box}body{overflow-wrap:anywhere;font:17px/1.65 Arial,sans-serif;color:#152238;background:#f5f7fb;margin:0}main{max-width:1080px;margin:auto;padding:32px}h1{font-size:34px;line-height:1.2}h2{margin-top:40px;color:#143868}h3{margin-bottom:8px}p{margin:10px 0}a{color:#0759ad}nav{display:flex;gap:12px;flex-wrap:wrap}section,article{background:white;padding:24px;margin:20px 0;border-radius:10px;border:1px solid #d9e2ee}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f2f5f9;padding:14px;font:14px/1.5 Consolas,monospace}input,select,button{font:inherit;padding:10px;max-width:100%;border:1px solid #a8b8cc;border-radius:5px}.controls{position:sticky;top:0;background:#f5f7fb;padding:12px 0;z-index:2}.PASS{border-left:6px solid #338052}.FAIL{border-left:6px solid #bb3131}.tag{display:inline-block;background:#e8eef8;padding:3px 10px;border-radius:5px;font-weight:bold}details{margin:12px 0}summary{cursor:pointer;font-weight:bold}table{display:block;overflow-x:auto;border-collapse:collapse;width:100%}th,td{border:1px solid #cbd5e1;padding:10px;text-align:left}small{color:#52657a}@media(max-width:600px){main{padding:16px}section,article{padding:16px}h1{font-size:28px}}@media print{body{background:white}main{padding:0}.controls,nav,button{display:none}section,article{break-inside:avoid}#lookup{display:none}}'''
    out=['<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Ôn cấp tốc Reviews_Promos - bản đã xác minh</title><style>'+css+'</style><main><h1>Ôn cấp tốc Reviews_Promos</h1><p>Bản 28/11/2026 · Số ID và kết quả khớp Excel đã sửa · Học lý thuyết, demo và giải thích bằng chứng.</p><nav><a href="#theory">Ôn nhanh</a><a href="#failed">6 system FAIL</a><a href="#lookup">Tra 186 test case</a><a href="OnTap_Reviews_Promos_VI.pdf">PDF để in</a></nav>']
    out.append('<div id="theory">')
    for title,paras in CHAPTERS:
        out.append('<section><h2>'+html.escape(title)+'</h2>'+''.join('<p>'+html.escape(p)+'</p>' for p in paras)+'</section>')
    out.append('</div><section id="failed"><h2>6 system FAIL cần nói rõ</h2><table><tr><th>ID</th><th>Vì sao FAIL</th><th>Kỹ thuật nằm ở đâu</th></tr>')
    for r in DATA['system']:
        if r['status']=='FAIL':out.append('<tr><td>'+r['id']+'</td><td>'+html.escape(DEFVI[CASE_DEFECT[r['id']]])+'</td><td>'+html.escape(SYSTEM[int(r['id'].split('-')[-1])][2])+'</td></tr>')
    out.append('</table></section><div id="lookup"><h2>Tra từng case đúng ID mới</h2><p>49 System + 73 Unit/component + 64 API = 186 mục tra cứu. Nội dung Input/Expected/Actual tiếng Anh giữ đúng bản nộp; hướng dẫn và giải thích bằng tiếng Việt ở ngay phía trên. Mỗi mục có thể mở toàn bộ chi tiết.</p><div class="controls"><input id="q" placeholder="Nhập ID, ví dụ SYS-RVP-21 hoặc rating" aria-label="Tìm test"><select id="level"><option value="">Mọi cấp</option><option>system</option><option>unit</option><option>api</option></select><select id="status"><option value="">Mọi kết quả</option><option>PASS</option><option>FAIL</option></select><button onclick="document.querySelectorAll(\'article details\').forEach(x=>x.open=true)">Mở chi tiết</button><span id="count"></span></div>')
    for level in ['system','unit','api']:
        for r in DATA[level]:
            if level!='system' and r['module'] not in ['Promotions','Reviews']:continue
            steps,tech=vi_explanation(r,level);did=CASE_DEFECT.get(r['id']);reason=DEFVI.get(did,'Đối chiếu Expected với Actual và assertion lỗi bên dưới; không suy từ tên test.')
            number=int(r['id'].split('-')[-1])
            title=(SYSTEM[number][0] if level=='system' else (UNIT_TITLES if r['module']=='Promotions' else UTREV)[number-1] if level=='unit' else (API_TITLES if r['module']=='Promotions' else APIREV)[number-1])
            searchable=html.escape(' '.join([r['id'],r['objective'],r['input'],title]),quote=True)
            out.append(f'<article class="{r["status"]}" data-level="{level}" data-status="{r["status"]}" data-search="{searchable}"><span class="tag">{level.upper()} · {r["status"]}</span><h3>{r["id"]} — {html.escape(title)}</h3><p><b>Cách làm/đọc test:</b> {html.escape(steps)}</p><p><b>Kỹ thuật nằm ở đâu:</b> {html.escape(tech)}</p>')
            if r['status']=='FAIL':out.append('<p><b>Vì sao FAIL ('+str(did)+'):</b> '+html.escape(reason)+'</p>')
            out.append('<details><summary>Input · Steps/Target · Expected · Actual gốc</summary>')
            for label,key in [('Input Data','input'),('Steps' if level!='unit' else 'Target code','steps' if level!='unit' else 'target'),('Expected','expected'),('Actual','actual')]:
                out.append('<p><b>'+label+'</b></p><pre>'+html.escape(str(r.get(key,'')))+'</pre>')
            out.append('</details></article>')
    out.append('</div><section><h2>Tự kiểm tra trước khi lên báo cáo</h2>')
    for question,answer in [
       ('Vì sao SYS-06 là negative test mà PASS?','Dữ liệu thiếu bình luận phải bị từ chối; thực tế từ chối đúng và không thêm review.'),
       ('Vì sao SYS-21 FAIL dù thấy review mới?','Expected gồm lưu + hiển thị + thông báo thành công; thiếu thông báo nên FAIL.'),
       ('Case nào dùng BVA 500?','SYS-42 dùng 499, SYS-43 dùng 500, SYS-14 nhập 501 nhưng FE nhận/lưu 500.'),
       ('API ownership khác với ẩn nút FE thế nào?','Ẩn nút chỉ là UI. Backend phải kiểm tra tác giả từ JWT và đối tượng; request trực tiếp vẫn có thể sửa nếu thiếu check.'),
       ('Rollback có phải chỉ xóa review mới?','Không; phải trả mọi dữ liệu bị ảnh hưởng về BEFORE, gồm thống kê khách sạn, liên kết và sequence.'),
       ('Coverage có đủ nói đúng hết không?','Không; đó là statement coverage của 15 file scope, không phải pass rate hay chứng minh mọi đường đi.'),
       ('Integrity thuộc nhóm nào của McCall?','Product operation; kiểm soát quyền và bảo vệ dữ liệu, ví dụ không sửa/xóa review của người khác.'),
       ('Nêu một giới hạn của bộ kiểm thử hiện tại?','Không xác minh Stripe/AI thật, production load hoặc Selenium/JMeter trong lần xác minh tập trung; system module khác giữ lịch sử nhóm.'),
    ]:out.append('<details><summary>'+html.escape(question)+'</summary><p>'+html.escape(answer)+'</p></details>')
    out.append('</section><small>Nguồn ôn: Excel đã sửa, script và native artefacts trong ReSQA-main; hướng dẫn Information của SQA_CLC_H99_10.2026.xlsx; bài giảng BG HP TTTN 2 CNPM 2020 final.pdf. Tài liệu ôn do ChatGPT/Codex hỗ trợ; nhóm cần tự hiểu và tự đưa ra kết luận khi báo cáo.</small></main><script>function filter(){let q=document.querySelector("#q").value.toLowerCase(),l=document.querySelector("#level").value,s=document.querySelector("#status").value,n=0;document.querySelectorAll("article").forEach(a=>{let ok=(!q||a.dataset.search.toLowerCase().includes(q))&&(!l||a.dataset.level===l)&&(!s||a.dataset.status===s);a.hidden=!ok;if(ok)n++});document.querySelector("#count").textContent=" "+n+" case"}document.querySelectorAll("#q,#level,#status").forEach(e=>e.addEventListener("input",filter));filter()</script></html>')
    (OUT/'OnTap_Reviews_Promos_VI.html').write_text(''.join(out),encoding='utf8')
    pdf()
    print('Created study HTML + PDF at '+str(OUT))

def pdf():
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, KeepTogether
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib import colors
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.pagesizes import A4
    pdfmetrics.registerFont(TTFont('ArialVI','C:/Windows/Fonts/arial.ttf'))
    pdfmetrics.registerFont(TTFont('ArialVIB','C:/Windows/Fonts/arialbd.ttf'))
    styles={'title':ParagraphStyle('title',fontName='ArialVIB',fontSize=25,leading=30,spaceAfter=15),
            'h2':ParagraphStyle('h2',fontName='ArialVIB',fontSize=16,leading=21,spaceBefore=12,spaceAfter=10,keepWithNext=True),
            'body':ParagraphStyle('body',fontName='ArialVI',fontSize=11,leading=16,spaceAfter=10),
            'small':ParagraphStyle('small',fontName='ArialVI',fontSize=9,leading=13,spaceAfter=7)}
    story=[Paragraph('Ôn cấp tốc Reviews_Promos',styles['title']),Paragraph('Bản đồng bộ 28/11/2026 · Đọc theo thứ tự, sau đó dùng HTML tra đúng ID.',styles['body'])]
    for title,paras in CHAPTERS:
        story.append(Paragraph(escape(title),styles['h2']))
        for p in paras:story.append(Paragraph(escape(p),styles['body']))
    story.append(Paragraph('Tra cứu đầy đủ',styles['h2']))
    story.append(Paragraph('Mở OnTap_Reviews_Promos_VI.html để tìm toàn bộ 186 case: 49 system, 73 unit/component và 64 API. Mỗi case có chỉ dẫn, chỗ áp dụng kỹ thuật, Input, Expected, Actual và lý do FAIL. Các ID cũ đối chiếu trong Case_ID_Map của Excel system.',styles['body']))
    story.append(PageBreak());story.append(Paragraph('Sáu system FAIL: nói trong 1 phút',styles['h2']))
    for r in DATA['system']:
        if r['status']!='FAIL':continue
        n=int(r['id'].split('-')[-1]);story.append(Paragraph(r['id']+' — '+escape(SYSTEM[n][0]),styles['h2']))
        story.append(Paragraph(escape(DEFVI[CASE_DEFECT[r['id']]]),styles['body']))
        story.append(Paragraph(escape(SYSTEM[n][2]),styles['body']))
    def footer(canvas,doc):
        canvas.setFont('ArialVI',9);canvas.setFillColor(colors.HexColor('#52657a'));canvas.drawString(42,24,'Reviews_Promos · học từ bằng chứng, không học thuộc kết luận');canvas.drawRightString(A4[0]-42,24,str(doc.page))
    SimpleDocTemplate(str(OUT/'OnTap_Reviews_Promos_VI.pdf'),pagesize=A4,rightMargin=44,leftMargin=44,topMargin=42,bottomMargin=43,title='Ôn cấp tốc Reviews_Promos',author='Group 4 - study aid with ChatGPT/Codex assistance').build(story,onFirstPage=footer,onLaterPages=footer)

if __name__=='__main__':main()
