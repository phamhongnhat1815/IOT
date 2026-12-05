# Signal Lab — bản giao diện gọn ngày 05/12/2026

Giữ nền sáng, xanh thương hiệu và font Be Vietnam Pro. Giảm chiều cao đầu trang, padding, bo góc và kích thước thẻ; nhịp mạch chuyển sang bố cục ngang. Tổng quan nhìn được cả ba chỉ số và thẻ vận động ở viewport 390×844 trong chế độ demo.

Sức khỏe có hai chế độ **Phiên đo / Vận động**. Bộ chọn phiên hiện ngày giờ đang xem; mở để chọn bằng nút Xem đang có. Kết quả được chọn giữ nguyên khi đổi chế độ. Số lượng mẫu, mã phiên và giải thích thời gian nằm trong **Chi tiết phiên đo**. Cảnh báo chất lượng và dữ liệu thiếu vẫn hiển thị cạnh chỉ số, không bị giấu trong phần mở rộng.

Thông tin thiết bị/người theo dõi và điều kiện push/giới thiệu được gom thành mục mở rộng. Nguồn dữ liệu, trường nhập, lỗi, nút lưu và thao tác SOS/lịch đo giữ nguyên. Disclosure có vùng bấm tối thiểu 48 px và trạng thái expanded cho trợ năng. Không thêm dependency, AI, thuật toán hoặc dữ liệu mẫu mới; không sửa API/collector/firmware.

## Ảnh trước và sau

| Màn hình | Trước | Sau |
|---|---|---|
| Tổng quan | [Ảnh](shots/compact-before/home-390.png) | [Ảnh](shots/compact-after/home-390.png) |
| Sức khỏe | [Ảnh](shots/compact-before/health-390.png) | [Ảnh](shots/compact-after/health-390.png) |
| Cảnh báo | [Ảnh](shots/compact-before/alerts-390.png) | [Ảnh](shots/compact-after/alerts-390.png) |
| Lịch đo | [Ảnh](shots/compact-before/schedules-390.png) | [Ảnh](shots/compact-after/schedules-390.png) |
| Cài đặt | [Ảnh](shots/compact-before/settings-390.png) | [Ảnh](shots/compact-after/settings-390.png) |

Tổng quan còn có ảnh ở 320, 768, 820, 1024, 1440 trong `shots/compact-after`. Ảnh viewport từ web export dùng cùng mã màn hình native; không phải chụp trên Android thật. Nội dung trong ScrollView vẫn cần cuộn.

## Kiểm tra

- 8 test thành phần React Native đạt: 6 test menu/form/SOS/dữ liệu thiếu đang có và 2 test mới cho disclosure, chọn phiên/chuyển chế độ xem mà giữ kết quả.
- 5 test client API/dependency đạt.
- TypeScript và ESLint đạt.
- Web export và bundle Hermes Android xuất thành công; chưa build APK mới lên EAS.
- Checker skill và perf: xem [UI_COMPACT_GATE.md](UI_COMPACT_GATE.md), không tuyên bố website gate PASS hoặc đã thử Android thật.

## APK đang cài

APK đã build trước đó không tự cập nhật theo source hoặc preview này. Muốn thử bản UI mới trên điện thoại cần build/cài lại APK; xem trước ở `http://127.0.0.1:8766/`. Không tạo thêm build EAS trong lần chỉnh giao diện này.

Chưa kiểm chứng trên thiết bị thật: bàn phím, cỡ chữ hệ thống lớn, safe area/Back, SecureStore, push ở nền, API/MongoDB và ESP32. Các giới hạn bước chân/online/SpO₂ của bản trước giữ nguyên.
