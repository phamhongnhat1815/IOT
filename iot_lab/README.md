# Signal Lab — backend Python

ESP32 → MQTT/TLS → collector → MongoDB → FastAPI → app và web. Web hiện tại dùng chung API tại `http://127.0.0.1:8000/web/`; không cần Streamlit hoặc server web thứ hai.

## Cấu trúc source

Logic được nhóm trong `backend/`: `data`, `analysis`, `ingestion`, `api`, `services`, `notifications`. Dashboard Streamlit trước đây nằm trong `backend/legacy/`. Xem [sơ đồ thư mục và vị trí cần sửa](../docs/CAU_TRUC_CODE.md).

Các file `collector.py`, `mobile_api.py`, `mobile_push.py`, `zalo_notifications.py`, `preprocess.py`, `web.py` ở gốc là entrypoint giữ tương thích lệnh cũ. `.env`, đường dẫn CA, dữ liệu và tài khoản giữ nguyên vị trí.

## Chạy app và web trên Mac

Chạy mỗi lệnh trong một terminal tại `iot_lab`; chỉ giữ một collector:

```bash
./.venv/bin/python collector.py
./.venv/bin/python -m uvicorn mobile_api:app --host 0.0.0.0 --port 8000 --no-access-log
```

Mở `http://127.0.0.1:8000/web/`, dùng cùng mã truy cập với app. Trên Windows dùng `run_collector.bat` và `run_mobile_api.bat`. Xem [hướng dẫn web](../web_dashboard/README.md). Khởi động lại collector/API sau khi thay code hoặc cấu hình.

## Cấu hình

Dùng `configure_mqtt_cloud.py` theo [MQTT_INTERNET.md](MQTT_INTERNET.md). Mẫu `.env.example` chứa cấu hình tham khảo, không phải tài khoản hoạt động. Script giữ nguyên cấu hình MongoDB đang có, ghi thông tin broker vào `.env` và `../firmware/HealthRawDirect/MqttCloud.h`. Không chia sẻ hai file này hoặc `.env.before-cloud`.

MongoDB mặc định: `mongodb://127.0.0.1:27017`, database `signal_lab`. Đường dẫn CA trong `.env` có thể tương đối với thư mục `iot_lab`. TLS luôn kiểm tra chứng chỉ.

## Cài đặt và chạy dashboard Streamlit cũ (tùy chọn)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe check_connection.py --init
.\.venv\Scripts\python.exe configure_mqtt_cloud.py
.\.venv\Scripts\python.exe check_mqtt.py
```

MongoDB Windows Service phải chạy. Sau khi kiểm tra MQTT báo OK:

- Terminal 1: `.\run_collector.bat`, chờ `MQTT subscribed to iot/+/raw`.
- Terminal 2: `.\run.bat`, mở http://127.0.0.1:8501.
- Nạp/bật ESP32. Trên web chọn MongoDB, tải lại trang rồi chọn thiết bị và phiên.

Chỉ chạy một collector. Khởi động lại collector sau khi thay `.env`. `requirements.lock.txt` ghi phiên bản môi trường Windows đã dùng; `requirements.txt` chứa phạm vi phiên bản hỗ trợ.

## Dữ liệu và ACK

| Collection | Mục đích |
|---|---|
| raw_inbox | Gói gốc, unique theo thiết bị/phiên/batch, ghi bền vững trước ACK |
| raw_timeseries | Time-Series dữ liệu gốc |
| processed_timeseries | Kết quả tiền xử lý |
| processed_registry | Nhận diện phiên bản đã xử lý |
| quarantine | Báo cáo thông điệp lỗi, không lưu nguyên payload |

TTL mặc định 7 ngày, xóa bất đồng bộ bởi MongoDB. Inbox là nguồn phục hồi projection. Reader loại trùng theo batch_id nếu Time-Series bị lặp vật lý sau crash.

Topic dữ liệu `iot/<device_id>/raw`, ACK `iot/<device_id>/ack`. Hỗ trợ payload trực tiếp và các định dạng cũ `ppg_raw`/`raw_batch`. Mỗi phiên firmware có 30 gói × 50 cặp IR/RED, kèm tần số và metadata. Thời gian nhận UTC được lưu riêng với millis/micros của thiết bị; không suy tốc độ lấy mẫu từ thời điểm MQTT nhận gói.

Collector chỉ phát ACK sau khi lưu MongoDB bền vững. Thiết bị chỉ xóa phiên flash sau đủ 30 ACK. Gửi lại cùng nội dung được loại trùng; cùng định danh nhưng khác nội dung bị từ chối. Xem [firmware](../firmware/HealthRawDirect/README.md) để biết cách xử lý offline và chờ online.

## Dashboard Streamlit cũ và tiền xử lý

Web có ba chỉ số nhịp mạch, SpO₂ ước tính và trung vị nhiệt độ bề mặt. Nguồn **Minh họa** không phải dữ liệu thiết bị thật. SpO₂ chưa hiệu chuẩn, nhiệt độ không phải thân nhiệt, không có chẩn đoán. Xem [ANALYSIS.md](ANALYSIS.md) để biết cổng chất lượng và công thức. Xem chỉ số không cần quyền ghi Atlas; dữ liệu thô, CSV và tiền xử lý nằm trong tab Dữ liệu. Lịch đo/thông báo dùng các collection mới và cần quyền ghi khi chỉnh sửa.

```powershell
.\.venv\Scripts\python.exe preprocess.py --device esp32-01 --session SESSION_ID
```

Tiền xử lý giữ raw: IQR đánh dấu ngoại lệ; rolling mean, delta và MinMax ở bản phân tích riêng. Không nội suy PPG qua đoạn thiếu; nhiệt độ resample 1s, chỉ lấp một ô thiếu nội bộ.

Kiểm tra pipeline bằng dữ liệu mô phỏng có nhãn riêng:

```powershell
.\.venv\Scripts\python.exe simulate.py --realtime
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

`data/` chứa log, CA và cài đặt ngưỡng cục bộ, không đưa lên Git. MongoDB lưu database ngoài thư mục này.
