# Bước chân và thuật toán ngã — 06/12/2026

Ứng dụng chính là `mobile/` (React Native/Expo). Luồng dữ liệu: MPU → ESP32 → MQTT → collector → MongoDB → mobile API → app. Không cần chạy web Streamlit. Thuật toán ngã đã cập nhật v3: giám sát cả lúc đang đi, bỏ đứng yên ban đầu và bỏ ước tính độ hạ/vận tốc.

## Đếm bước

`firmware/HealthRawDirect/src/domain/StepDetector.h` xử lý độ lớn `sqrt(ax²+ay²+az²)` với đơn vị g, không phụ thuộc chọn riêng trục X/Y/Z. Mẫu danh định 100 Hz, khoảng cách mẫu quá 100 ms khởi động lại bộ lọc/chuỗi bước. Đây là thuật toán kỹ thuật thử nghiệm, chưa có dữ liệu xác nhận trên thiết bị đeo cổ thực.

1. Khởi động bộ lọc khoảng 1 giây.
2. Lọc nền trọng lực với hằng số thời gian 0,8 giây; lọc mượt tín hiệu với hằng số 0,04 giây.
3. Tín hiệu động = tín hiệu mượt trừ nền. Đi qua ngưỡng +0,10 g tạo ứng viên; phải giảm xuống ≤0,02 g mới được tạo ứng viên tiếp.
4. Khoảng cách ứng viên hợp lệ 300–1.500 ms, tương đương khoảng 40–200 bước/phút. Bắt đầu từ ứng viên thứ ba, chu kỳ mới phải trong khoảng 60–160% chu kỳ trước.
5. Xác nhận khi đủ 3 ứng viên có nhịp liên tiếp, cộng cả 3 bước đầu; sau đó cộng từng bước. Dừng quá 1.500 ms sẽ bắt đầu chuỗi mới. Một hoặc hai bước rời rạc có thể không được tính.
6. Mẫu không hữu hạn, gia tốc <0,2 g hoặc ≥2,5 g hủy chuỗi bước. Tạm ngừng đếm khi đang báo động/trong thời gian chờ sau hủy. Không thêm từ thao tác SOS hay sự kiện ngã.

Phương pháp phát hiện đỉnh, kiểm tra khoảng thời gian và nhịp lặp dựa trên nguyên lý pedometer; không phải triển khai nguyên bản thuật toán của hãng. Tham khảo: [Analog Devices AN-2554](https://www.analog.com/en/resources/app-notes/an-2554.html).

Treo cổ lỏng, lắc có nhịp, đi xe hoặc động tác lặp vẫn có thể đếm nhầm. Đi chậm hơn khoảng hỗ trợ, bước nhẹ hoặc đi vài bước rồi dừng có thể bị bỏ sót. Va chạm chưa đạt điều kiện báo ngã cũng có thể làm mất phần bước chưa xác nhận. Không có bản đồ/định vị hoặc suy ra vị trí trong nhà ở lần này.

## Lưu và gửi

`Steps.h` dùng namespace NVS riêng `slab-steps`, snapshot có magic/CRC và epoch ngẫu nhiên 16 ký tự hex. Epoch giữ nguyên khi reboot; chỉ tạo mới khi chưa có snapshot. Snapshot lỗi được giữ nguyên, tắt đếm/gửi thay vì tự xóa dữ liệu. Lỗi bước chân không làm tắt SOS/phát hiện ngã.

- Counter theo ngày UTC+7, giữ 8 bucket bằng `day % 8`. Bucket được thay khi sang ngày cách 8 ngày. Mỗi bucket giới hạn 1.000.000 bước; bộ đếm không tràn vòng.
- Mẫu chưa có giờ hợp lệ hoặc đồng hồ lùi qua ngày đã lưu: đếm riêng `unassigned`, không suy đoán ngày. Hai ứng viên đầu được cộng vào ngày xác nhận ứng viên thứ ba, vì vậy sát nửa đêm có thể lệch tối đa hai ứng viên giữa hai ngày.
- Checkpoint khoảng 30 giây trên task mạng; ghi khi thay đổi, trước publish. Không ghi NVS trong hàm xử lý mẫu. Reset/mất nguồn có thể mất phần RAM chưa checkpoint. Nếu task mạng bị chặn, chu kỳ có thể dài hơn 30 giây.
- Publish snapshot không retained mỗi chu kỳ; MQTT publish thành công chưa chứng minh MongoDB đã lưu. Snapshot được gửi lặp lại trong các chu kỳ tiếp theo; backend dùng `$max` cho từng thiết bị/epoch/ngày để chống trùng và lệch thứ tự. Không có ACK ứng dụng riêng cho bước chân; không cam kết giữ mọi dữ liệu nếu offline vượt dung lượng bộ đệm.
- Các bản tin cũ đã xuất bản luôn là snapshot đã checkpoint. Khôi phục từ checkpoint không làm đếm lại phần tổng đã xuất bản. Erase NVS tạo epoch mới; backend cộng các epoch cho cùng thiết bị/ngày.

Topic mới: `iot/<device_id>/steps`. Cần mở quyền publish cho ESP32 và subscribe cho collector trên broker. Không thay quyền/giao thức raw, alert hay lịch.

Payload mẫu cấu trúc (số bước minh họa giao thức, không tự đưa vào dữ liệu thật):

```json
{"schema_version":1,"device_id":"esp32-01","counter_epoch":"0123456789abcdef","algorithm":"magnitude_rhythm_trial_v1","sensor_ok":true,"unassigned":0,"days":[{"day":20793,"total":123}]}
```

`day = floor((UnixSeconds + 25200) / 86400)`. Backend từ chối ngày tương lai. Collection `step_days` và `step_devices` dùng `_id` xác định duy nhất; collector cần quyền ghi, API cần quyền đọc. Báo cáo Zalo lúc 23:00 đọc trực tiếp `step_days`, cộng các epoch của cùng thiết bị/ngày và ghi thời điểm cập nhật mới nhất; không dùng collection `device_daily_steps` cũ.

API overview trả tổng hôm nay, ngày tương ứng, lịch sử 7 ngày (thiếu là `null`), `updated_at` theo thời điểm máy chủ nhận, `sensor_ok`, `stale` sau 120 giây và số bước chưa xác định ngày. Không tự biến dữ liệu thiếu thành số 0. Quãng đường = số bước × 0,65 m, chỉ là ước tính với hệ số giả định trong `iot_lab/steps.py`, cần hiệu chỉnh bằng quãng đường biết trước.

## Phát hiện ngã hiện tại

Source: `FallDetector.h`, cấu hình `trialFallConfig()` trong `WearableConfig.h`. Bản v3 không yêu cầu đứng yên ban đầu, không tích phân gia tốc và không tính độ hạ/vận tốc. Đây là phát hiện **nghi ngã** bằng chuỗi chuyển động, không xác nhận ngã.

| Trạng thái | Điều kiện / hành vi |
|---|---|
| IDLE → MOVEMENT | Gia tốc tổng <0,65g liên tục ít nhất 80ms **hoặc** gyro tổng >=150°/s liên tục ít nhất 80ms. Không cần có khoảng đứng yên trước đó. |
| MOVEMENT → POST_IMPACT | Va chạm gia tốc tổng >2,5g ở mẫu sau trong 1200ms kể từ khi bằng chứng chuyển động đạt ngưỡng. Va chạm đơn lẻ không tự khởi tạo và hoàn tất chuỗi. |
| POST_IMPACT → nghi ngã | Trong 3000ms sau va chạm, abs(A-1g)<0,20g, gyro <25°/s và vector gia tốc nằm trong 0,20g so với khi bắt đầu khoảng bất động, liên tục ít nhất 800ms. |

Bất động **sau** va chạm vẫn được giữ để lọc báo nhầm, khác với điều kiện đứng yên ban đầu đã bỏ. Tín hiệu gia tốc thấp và xoay nhanh là hai nhánh thay thế; không bắt buộc mọi cú ngã phải có pha gần rơi tự do. Ngưỡng và nhánh gyro là lựa chọn kỹ thuật thử nghiệm. Nguyên lý gia tốc thấp → va chạm → bất động được mô tả trong [tài liệu Analog Devices](https://www.analog.com/en/resources/analog-dialogue/articles/detecting-falls-3-axis-digital-accelerometer.html).

Mẫu NaN/vô hạn, gián đoạn >100ms, cấu hình sai hoặc hết thời gian reset chuỗi. Mẫu 0g vẫn hợp lệ. Sau reset tiếp tục giám sát, không chờ đứng yên. Log stage mới: 0=IDLE, 1=MOVEMENT, 2=POST_IMPACT; đã bỏ log ước tính độ hạ/vận tốc.

`Wearable.h`: khi detector trả true, tạo pending và cho 6 giây hủy; giữ SOS 2 giây để hủy/tắt. Hết 6 giây chuyển active, lưu sự kiện, bật báo động và gửi MQTT. SOS ngắn vẫn active trực tiếp. Sau hủy chặn nhận lại 6 giây; bước chân cũng tạm reset trong thời gian này.

Event mới có tiền tố `wm3-`, detector `pendant_motion_impact_trial_v3`. Collector phải cập nhật trước firmware; vẫn nhận v1/v2 để replay NVS cũ. Định dạng journal NVS không đổi, không erase/format.

Đã loại bỏ rào cản đứng yên trước ngã khi đang đi; chưa bảo đảm nhận mọi cú ngã. Ngã mềm/chậm, không đủ gia tốc thấp/xoay nhanh, không đủ va chạm hoặc vẫn cử động sau va chạm có thể bị bỏ sót. Thiết bị treo cổ, bị thả hoặc hoạt động mạnh có thể báo nhầm. Kiểm thử tổng hợp đi bộ/ngồi xuống/va chạm rời rạc không thay thế đo thực tế.

## Thử trên thiết bị thật

1. Nạp firmware mới, giữ NVS và file raw hiện có; khởi động collector/API mới, build/cập nhật app. Không tự format/erase flash.
2. Mở Serial 9600 baud: kiểm tra `MPU OK`, `STEPS: trial detector ready`; bước được xác nhận có dòng `STEPS +... day=... total=...`.
3. Đeo đúng vỏ/vị trí cuối cùng, đứng yên 10 giây rồi đi đếm tay 100 bước ở tốc độ thường/chậm, lặp nhiều lần. Đối chiếu số bước app sau tối thiểu 30 giây và một lần refresh. Sai số = `abs(đếm được - thực tế) / thực tế × 100%`.
4. Thử đứng yên lâu, ngồi xuống/đứng lên, lắc không đều, quay người và đeo khi đi xe; ghi riêng số bước giả. Không suy ra hiệu quả từ tín hiệu mô phỏng.
5. Thử mất Wi-Fi rồi đi, kết nối lại, restart sau checkpoint và gửi lại snapshot cũ. Tổng không được tăng vì replay. Thử gần nửa đêm UTC+7 và khi thiết bị chưa có giờ.
6. Kiểm tra phát hiện ngã với mô hình/thiết bị có đệm bảo vệ; không yêu cầu người thật tự ngã. Xem thêm hướng dẫn thử firmware hiện có.

## Kiểm tra khi triển khai

- Arduino CLI build `esp32:esp32:esp32` đạt, khoảng 86% flash chương trình và 22% RAM tĩnh; chưa nạp lên thiết bị thật.
- TypeScript, Expo lint, 5 test client API và 11 test giao diện đạt. Test giao diện mới kiểm tra dữ liệu bước thật, ngày thiếu, dữ liệu cũ và quãng đường ước tính.
- 100 test Python đạt khi cố định **đồng hồ TTL của mongomock** ở ngày fixture Zalo (05/12/2026). Chạy toàn bộ theo đồng hồ thực ngày 06/12 có 97 đạt và 3 lỗi Zalo cũ vì mã mời fixture bị TTL xóa; không sửa code Zalo để che vấn đề này. Các test bước chân/API/ngã đều đạt với đồng hồ thực.
- Test C++ dùng tín hiệu tổng hợp: đứng yên, đi thường, đi chậm, đổi hướng đặt cảm biến, nhiễu nhẹ, chuyển động rời rạc, mất mẫu, mẫu lỗi/va chạm và tràn `millis()`.
- Kiểm thử backend dùng MongoDB trong bộ nhớ/MQTT giả, xác nhận snapshot gửi trùng/lệch thứ tự, epoch mới, UTC+7, ngày thiếu và phân quyền API. Không gửi MQTT thật, không ghi MongoDB thật, không gửi thông báo.
- Chưa xác nhận sai số với người đeo, độ bền NVS khi cắt nguồn, hoạt động toàn tuyến với broker/ESP32 thực hay APK trên điện thoại.

Cập nhật kiểm thử v3: thêm chuỗi đang đi → ngã theo cả nhánh gia tốc thấp và nhánh gyro, khởi động ngay trong chuyển động, va chạm đơn lẻ, bằng chứng ngắt quãng, hết cửa sổ, bất động có thay đổi vector, mất mẫu, timestamp trùng và tràn millis; kiểm tra replay đồng thời cả ba phiên bản detector. Không sửa thuật toán bước chân ở lần cập nhật v3.

Kết quả cập nhật v3: 9 test wearable/giao thức đạt với đồng hồ thực, gồm bộ C++ mới; build ESP32 đạt (86% flash chương trình, 22% RAM tĩnh). Toàn bộ 101 test Python đạt với đồng hồ TTL mongomock cố định theo fixture Zalo như mô tả phía trên. Chưa nạp/kiểm tra trên thiết bị thật.
