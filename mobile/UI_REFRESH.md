# Giao diện Signal Lab — bản làm mới 04/12/2026

Bản này thay bố cục của bản giao diện phẳng trước: thẻ nhịp mạch xanh đậm làm điểm tập trung; SpO₂ và nhiệt độ nằm thành cặp thẻ gọn. Vận động dùng nền lime nhạt và tiến độ theo đúng số bước/mục tiêu đang có. Thông tin thiết bị được đặt sau chỉ số để phần đầu màn hình tập trung vào kết quả.

Thanh điều hướng nổi có nền ở mục đang chọn, nhãn luôn ở dưới icon trên điện thoại lẫn tablet; giới hạn chiều rộng cùng cột nội dung ở preview rộng. Lịch đo có giờ lớn, icon và chip ngày lặp. Cảnh báo dùng khối thử tình huống màu ấm và cạnh nhấn cho thông báo chưa đọc. Cài đặt chia nhóm bằng icon, ô nhập có nền nhẹ và giữ lỗi tại trường.

Giữ font Be Vietnam Pro local, màu thương hiệu #166958 và toàn bộ stack Expo/React Native. Không thêm dependency. Không thay route, API, trạng thái ứng dụng, firmware, thuật toán, cổng chất lượng, số đo mẫu hoặc quy tắc biểu mẫu. Không tạo đồ thị PPG giả hoặc khẳng định thiết bị online. Màu thẻ dùng để phân nhóm dữ liệu, không thay kết luận về sức khỏe.

## Ảnh đối chiếu với bản ngay trước lần làm mới này

Ảnh lấy từ React Native Web dùng cùng màn hình native, không phải ảnh APK trên điện thoại. Bộ ảnh sau dùng web export tại đường dẫn gốc `/` và route thực tế, không có overlay phát triển của Metro. Ảnh là viewport, nội dung tiếp theo có thể cần cuộn.

| Màn hình | Bản trước | Bản mới |
|---|---|---|
| Tổng quan | [Ảnh](shots/refresh-before/home-390.png) | [Ảnh](shots/refresh-after/home-390.png) |
| Cảnh báo | [Ảnh](shots/refresh-before/alerts-390.png) | [Ảnh](shots/refresh-after/alerts-390.png) |
| Sức khỏe | [Ảnh](shots/refresh-before/health-390.png) | [Ảnh](shots/refresh-after/health-390.png) |
| Lịch đo | [Ảnh](shots/refresh-before/schedules-390.png) | [Ảnh](shots/refresh-after/schedules-390.png) |
| Cài đặt | [Ảnh](shots/refresh-before/settings-390.png) | [Ảnh](shots/refresh-after/settings-390.png) |

Tổng quan: [320](shots/refresh-after/home-320.png), [768](shots/refresh-after/home-768.png), [820](shots/refresh-after/home-820.png), [1024](shots/refresh-after/home-1024.png), [1440](shots/refresh-after/home-1440.png) px.

## Kiểm chứng

- 6 test thành phần: menu đủ 5 route; lịch thêm/sửa/bật/tắt/xóa; giờ/khoảng chờ/ngày lặp không hợp lệ; hủy form; form nguồn API/mục tiêu bước; tiếp nhận và kết thúc SOS minh họa. Test bổ sung kiểm tra số đo bị thiếu vẫn có lý do, không tự hiện số mẫu hoặc thông báo vượt ngưỡng.
- 5 test client API/dependency đang có được chạy lại.
- TypeScript và lint được chạy trước bàn giao.
- Web export và bundle Hermes Android được xuất để kiểm tra biên dịch; không phải APK.
- Không ghi MongoDB thật, không gửi push, không thay dữ liệu thực hoặc dùng ESP32 để chạy test giao diện.

Kết quả checker skill và perf được ghi riêng trong [UI_REFRESH_GATE.md](UI_REFRESH_GATE.md), gồm cả các finding chưa đạt và giới hạn khi áp bộ kiểm tra website cho app native. Không coi test thành phần hoặc bundle là đã kiểm chứng Android thật.

Kết quả cuối: TypeScript/lint, 6 test thành phần, 5 test client API/dependency và xuất bundle đều đạt. Gate còn 21 finding mở, 2 waiver dành riêng cho tiêu đề màn hình tác vụ và yêu cầu moment quảng cáo. Perf preview cũng chưa đạt ngân sách JavaScript/font của checker website; không phải kết luận hiệu năng APK.

## Còn cần điện thoại thật

Bàn phím và cuộn tới trường đang nhập, kích thước chữ hệ thống, vùng cử chỉ/điều hướng Android, nút Back, font trên APK, SecureStore, API/MongoDB/ESP32 thực và thông báo khi app ở nền. Phần đếm bước thật vẫn chờ firmware như trước.

Hai thư mục ảnh cũ `shots/before` và `shots/after`, cùng `UI_REVIEW.md`, là kết quả của lượt giao diện trước. Tài liệu này và `shots/refresh-*` là lượt mới.
