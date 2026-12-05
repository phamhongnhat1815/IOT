# Rà soát giao diện Signal Lab — 04/12/2026

## Thay đổi

Đổi font sang Be Vietnam Pro Regular/Medium, đóng gói tại `assets/fonts` để dùng cùng font trên Android và preview. Giữ xanh thương hiệu, tăng tương phản chữ, giảm bo tròn và bỏ mảng trang trí tối lớn. Tiêu đề ngắn theo đúng tác vụ. Ba chỉ số được gom thành ba dòng trong một bảng dễ quét mắt; cảnh báo đang mở vẫn được ưu tiên trước chỉ số.

Thanh điều hướng giữ đủ 5 mục và đường dẫn `/`, `/alerts`, `/health`, `/schedules`, `/settings`. Nhãn được dành đủ chỗ ở chiều rộng 320 px, có safe area phía dưới. Các ô nhập có trạng thái focus và lỗi ngay cạnh trường; nhập sai không làm mất nội dung. Quy tắc kiểm tra giờ, ngày, khoảng chờ, địa chỉ API và mục tiêu bước vẫn giữ nguyên.

Không sửa firmware, API, collector, ngưỡng/chất lượng BPM–SpO₂, dữ liệu mẫu hoặc luồng MQTT trong lần chỉnh giao diện này. Không thêm tính năng. SOS/nghi ngã, lịch, tiếp nhận hỗ trợ, thông báo và các phần chờ tích hợp phần cứng giữ nguyên phạm vi hiện có.

## Ảnh trước và sau

Các ảnh chụp từ bản React Native Web cùng mã màn hình, không phải ảnh chụp điện thoại Android. Màn hình dùng ScrollView nội bộ; ảnh là vùng nhìn tại thời điểm chụp, không phải ảnh toàn bộ nội dung đã cuộn.

| Màn hình | Trước | Sau |
|---|---|---|
| Tổng quan | [Ảnh](shots/before/home-390.png) | [Ảnh](shots/after/home-390.png) |
| Cảnh báo | [Ảnh](shots/before/alerts-390.png) | [Ảnh](shots/after/alerts-390.png) |
| Sức khỏe | [Ảnh](shots/before/health-390.png) | [Ảnh](shots/after/health-390.png) |
| Lịch đo | [Ảnh](shots/before/schedules-390.png) | [Ảnh](shots/after/schedules-390.png) |
| Cài đặt | [Ảnh](shots/before/settings-390.png) | [Ảnh](shots/after/settings-390.png) |

Tổng quan còn được chụp ở [320](shots/after/home-320.png), [768](shots/after/home-768.png), [820](shots/after/home-820.png), [1024](shots/after/home-1024.png), [1440](shots/after/home-1440.png) px. Mỗi ảnh được chụp bằng script `shoot.mjs` nguyên bản của skill.

## Menu và biểu mẫu

`npm run test:ui`: 5 test thành phần đạt; chạy trên React Native test renderer, không phải thao tác trên điện thoại thật.

1. Bấm đủ 5 mục menu với Expo Router thật trong test; mỗi mục đến đúng đường dẫn cũ.
2. Giờ `25:00` và khoảng chờ `0` hiện lỗi; sửa thành `09:15`/20 phút thì lưu; sửa `10:30`, tắt lịch và xóa lịch đều cập nhật đúng.
3. Bỏ chọn cả 7 ngày bị từ chối. Hủy chỉnh sửa giữ nguyên lịch `08:00` có sẵn.
4. Mục tiêu bước `0` và địa chỉ API sai hiện lỗi tại trường. Nội dung nhập được giữ, không tự đổi sang dữ liệu thật; lưu mục tiêu demo 7000 thành công.
5. Thử SOS minh họa → tiếp nhận → đã hỗ trợ → xem lịch sử. Kết thúc hỗ trợ vẫn không tạo xác nhận tắt còi từ ESP32.

Test sử dụng demo trong bộ nhớ, mock SecureStore và xác nhận native; không ghi MongoDB, không gọi ESP32, không gửi push. File test: `tests/screens.test.tsx`.

## Kiểm tra mã và đóng gói

- `npm test`: 5/5 test client API/dependency đạt.
- `npm run typecheck`: đạt.
- `npm run lint`: đạt.
- `expo export --platform android --output-dir dist/android`: đạt, xuất bundle Hermes cùng font. Đây chưa phải file APK.
- `git diff --check`: đạt ở các file được Git theo dõi.

Có 18 cảnh báo npm mức moderate trong cây dependency công cụ Jest/glob/minimatch tại lần kiểm tra này. Không chạy `audit fix --force` hoặc đổi SDK để xử lý ngoài phạm vi giao diện. Con số 0 advisory ở bản bàn giao trước không còn đại diện cho cây dependency sau khi thêm bộ test UI.

## Kiểm tra bằng skill

Đã áp dụng `design-taste-frontend` cho hệ chữ, màu, khoảng cách và cách viết nhãn. Các quy tắc hero/ảnh/moment/section dành cho website quảng cáo được điều chỉnh theo yêu cầu giữ công nghệ và chức năng app. Không dựng thêm landing page, không bỏ cảnh báo minh họa để làm vừa checker.

Kết quả chi tiết của gate, toàn bộ finding còn mở và lý do nằm trong [UI_GATE_REPORT.md](UI_GATE_REPORT.md). Không coi việc test thành phần đạt là gate website đã PASS. Không áp dụng waiver bao phủ nhiều finding, không sửa bộ kiểm tra.

Perf đã chạy thử trên web export nhưng mở /index.html thành route unmatched của Expo Router; kết quả đó không đo được app và đã loại khỏi đánh giá. Chưa có kết luận về hiệu năng app trên Android.

## Cần kiểm tra trên thiết bị thật

APK Android, font ở mức phóng chữ lớn, bàn phím và trường đang focus, nút Back, safe area với các chế độ điều hướng Android, SecureStore, thông báo ở nền, API/MongoDB đang vận hành và ESP32. Chưa có kết quả kiểm chứng những mục này trong lần chỉnh giao diện.

Chạy thử preview: `cd mobile`, `npm ci`, `npm run web`. Chạy Android: `npm start`, mở bằng Expo Go tương thích SDK hoặc development build theo README. Không dùng dữ liệu minh họa để xác nhận chức năng phần cứng.
