# Kiểm tra riêng MAX30102 và GY-906 trên bàn

Sketch này tách phần cảm biến khỏi Wi-Fi/MQTT/MPU/SOS để xác định lỗi thu mẫu. Không sửa firmware chính HealthRawDirect và không sửa EEPROM MLX90614. Khi nạp sketch này, thiết bị tạm thời KHÔNG có chức năng SOS/ngã/nhắc lịch/gửi web. Thử trên bàn; sau đó nạp lại HealthRawDirect.ino. Giữ partition cũ và Erase All Flash Disabled để bảo toàn dữ liệu cũ.

## Nạp

Mở SensorDiagnostics.ino trong thư mục này, chọn board ESP32 Dev Module đúng phần cứng. Thư viện: SparkFun MAX3010x; Wire có sẵn. Dây SDA21/SCL22, GND chung; giữ nguồn cảm biến hiện có, không tự đổi sang 5V. Serial Monitor **115200 baud**, Newline. Cần thấy `PEC SELFTEST=OK` và I2C 0x57/0x5A.

## 1. Kiểm tra nhiệt độ độc lập

Mặc định MAX30102 shutdown, mỗi giây in `TEMP`. Tách GY-906 khỏi bo nóng, đợi ổn định và hướng cảm biến vào một tờ giấy/vật mờ để trong phòng, đủ che vùng nhìn. Ghi lại 5-10 dòng TEMP. Sau đó hướng vào lòng bàn tay, không chạm mặt cảm biến, ghi khoảng cách và thêm 5-10 dòng.

Các trường:

- objectC: nhiệt độ vật thể đo được.
- ambientC: nhiệt độ cảm biến dùng để bù, không phải một nhiệt kế không khí độc lập.
- PEC=OK: dữ liệu I2C khớp checksum SMBus; không chứng minh đã hiệu chuẩn nhiệt đúng.
- emissivity: giá trị đọc từ EEPROM, chỉ đọc, không thay đổi.
- BUS/SHORT READ/PEC ERROR: cần xem đường I2C, nguồn và dây trước khi phân tích nhiệt độ.

Nếu đo vật trong phòng vẫn ra 40-50C trong khi ambient khoảng 25-30C, cần kiểm tra nguồn đúng theo mã chip/module, cấu hình emissivity và module với nguồn nhiệt tham chiếu. Chưa có cơ sở để chọn hệ số bù. GY-906 cấp 3V3 chưa đủ để xác định nguồn đúng cho mọi biến thể chip/module; cần mã in trên linh kiện hoặc tài liệu module.

## 2. Kiểm tra MAX30102

Gửi `MAX_ON`: MAX chạy cùng dòng LED và tốc độ như firmware chính (LED code60, trung bình4, sample400 -> đầu ra danh định100Hz, ADC range4096).

Đặt board trên bàn và đỡ tay cố định. Che đầu đo MAX bằng đầu ngón tay, giữ lực nhẹ và đều, tránh ánh sáng mạnh trực tiếp. Ghi 5-10 dòng PPG_STATS.

`clipped` là số mẫu chạm trần ADC262143. Nền cao gần trần làm thiếu khoảng dự phòng; có trần thật phải xử lý thu mẫu trước. `n` khoảng100 mỗi báo cáo một giây là kiểm tra sơ bộ, không thay thế kiểm tra đầy đủ FIFO/timing của firmware chính.

Gửi `RANGE8` để so sánh dải ADC8192, giữ nguyên dòng LED và tốc độ. Đây chỉ là thử nghiệm headroom trong sketch chẩn đoán, chưa thay cấu hình chính và không bảo đảm sóng sẽ có chu kỳ. `RANGE4` quay về4096. Sau khi đổi range, đợi tay ổn định rồi ghi thêm 5-10 dòng. Đếm ADC sẽ đổi theo dải, không so sánh số đếm tuyệt đối như cùng cấu hình.

`RAW_ON` in `PPG,seq,ir,red` từng mẫu để xuất dữ liệu phân tích sau; `RAW_OFF` tắt. RAW không tính BPM/SpO2 và không publish MQTT.

`MAX_OFF` tắt MAX để đối chiếu nhiệt độ khi có/không có MAX hoạt động. Một khác biệt giữa hai chế độ chưa chứng minh nguyên nhân là quang học; cần xét nhiệt và nguồn.

## Gửi kết quả

Cần TEMP khi MAX_OFF + đo vật trong phòng, TEMP khi hướng vào tay, PPG_STATS ở RANGE4 và RANGE8, cùng khoảng cách đo và mã MLX90614 nếu đọc được. Từ dữ liệu này mới quyết định chỉnh cấu hình lấy mẫu, xử lý phần cứng hay hiệu chuẩn. Không sửa số đã lưu trên MongoDB để làm kết quả trông ổn định hơn.
