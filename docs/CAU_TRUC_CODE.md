# Cấu trúc firmware và backend

Sau đợt sắp xếp 07/12/2026, app trong `mobile/` và hợp đồng MQTT/HTTP giữ nguyên. Không đổi ngưỡng hoặc định dạng raw, LittleFS, NVS, MongoDB. Không cần xóa dữ liệu hay cấu hình lại tài khoản.

## Backend

```text
iot_lab/
├── collector.py              Lệnh chạy collector (entrypoint)
├── mobile_api.py             Entry ASGI: mobile_api:app
├── mobile_push.py            Lệnh chạy worker push
├── zalo_notifications.py     Lệnh chạy worker/thiết lập Zalo
├── preprocess.py             Lệnh tiền xử lý tùy chọn
├── web.py                    Lệnh chạy Streamlit cũ
├── backend/
│   ├── config.py             Đọc .env và xác định đường dẫn gốc iot_lab
│   ├── data/
│   │   ├── model.py          Kiểm tra payload raw và định danh gói
│   │   ├── storage.py        MongoDB, inbox, projection, index và TTL
│   │   └── frames.py         Ghép gói thành RED/IR và các lần đọc nhiệt độ
│   ├── analysis/
│   │   ├── physiology.py     BPM, SpO₂, nhiệt độ và cổng chất lượng
│   │   └── preprocess.py     Tiền xử lý phục vụ nghiên cứu
│   ├── ingestion/
│   │   └── collector.py      Callback MQTT, lưu bền vững, ACK và vòng worker
│   ├── api/
│   │   ├── app.py            Khởi tạo FastAPI và đăng ký các route /v1
│   │   ├── auth.py           Kiểm tra tài khoản, bearer key và quyền thiết bị
│   │   ├── schemas.py        Kiểu dữ liệu đầu vào Pydantic
│   │   ├── measurements.py   Truy vấn phiên, tính kết quả và cache
│   │   └── web.py            Static /web/, header và CORS
│   ├── services/
│   │   ├── monitoring.py     Lịch đo, nhắc đo, cảnh báo ngưỡng và outbox
│   │   ├── alerts.py         Sự kiện SOS/ngã, trạng thái và lệnh tắt còi
│   │   ├── steps.py          Lưu và tổng hợp số bước theo ngày
│   │   └── overview_state.py Trợ giúp trình bày lịch/trạng thái đo
│   ├── notifications/        Push và Zalo; không tự bật gửi thông báo
│   └── legacy/               Streamlit, thành phần UI và CSS cũ
├── tests/                    Unit test, UI test, integration và C++ native
├── check_*.py                Công cụ kiểm tra kết nối
├── configure_mqtt_cloud.py   Thiết lập MQTT hiện có
├── demo.py, simulate.py      Dữ liệu thử và mô phỏng có nhãn riêng
├── .env                     Cấu hình riêng, không chuyển vị trí
└── requirements*.txt         Dependencies hiện có
```

Các file entrypoint ngắn ở gốc là có chủ đích để giữ lệnh chạy cũ. Logic chỉ nằm trong `backend/`; không sửa hai bản song song. Code mới và test import theo package, ví dụ `from backend.analysis.physiology import analyze`.

Luồng dữ liệu: `ingestion/collector` → `data/model` → `data/storage` → ACK cho ESP32. Khi đọc kết quả: `data/frames` → `analysis/physiology` → `api/measurements` → app/web. Collector cũng dùng chung thuật toán khi đối chiếu lịch và cảnh báo.

Ngưỡng CV hiện tại là `MAX_IBI_CV = 0.35`, tuần hoàn là `MIN_AUTOCORRELATION = 0.5` trong `analysis/physiology.py`; yêu cầu hai BPM khớp nhau vẫn tắt. Nhiệt độ vẫn là trung vị bề mặt của cả phiên, không có offset mới. Tăng `VERSION` khi thay đổi cách tính hoặc ngưỡng để cache được tính lại.

## Firmware

```text
firmware/HealthRawDirect/
├── HealthRawDirect.ino       setup(), loop(), điều phối và thứ tự include
├── WiFiConfig.h             Wi-Fi riêng, giữ nguyên vị trí
├── MqttCloud.h              MQTT/TLS riêng, giữ nguyên vị trí
└── src/
    ├── config/
    │   ├── DeviceConfig.h   Device ID, chân cảm biến/còi, thời gian và giới hạn gửi
    │   └── WearableConfig.h GPIO LED/SOS và cấu hình ngã thử nghiệm
    ├── domain/
    │   ├── FirmwareTypes.h  Kiểu dữ liệu raw và CRC, giữ nguyên layout
    │   ├── FallDetector.h   Máy trạng thái phát hiện ngã
    │   ├── StepDetector.h   Thuật toán đếm bước
    │   ├── MpuProfile.h     Nhận dạng dòng MPU
    │   ├── AlertJournal.h   Codec nhật ký cảnh báo V3
    │   └── Reminder.h       Cache nhắc đo và chính sách âm thanh
    └── runtime/
        ├── State.h          Đối tượng phần cứng và trạng thái dùng chung
        ├── SessionStorage.h Kiểm tra, phục hồi và lưu phiên vào LittleFS
        ├── Acquisition.h    Đọc FIFO RED/IR và nhiệt độ mỗi giây
        ├── Mpu.h            Khởi tạo và đọc thanh ghi MPU
        ├── Steps.h          Snapshot số bước NVS và gửi MQTT
        ├── Alerts.h         Lưu cảnh báo, chuyển trạng thái và gửi sự kiện
        ├── Wearable.h       Tác vụ MPU/SOS, điều khiển LED/còi, Serial
        ├── Reminders.h      Nhận lệnh nhắc đo, lưu chống trùng, ACK
        └── Network.h        Kết nối MQTT/TLS, callback, gửi raw và retry
```

Mở `HealthRawDirect.ino` như trước và giữ nguyên cả thư mục `src/`. Arduino hỗ trợ header trong `src`; không copy riêng file `.ino`. Các header runtime được include đúng thứ tự trong một translation unit, phụ thuộc trạng thái chung trong `State.h`; không include chúng tùy ý từ nhiều `.cpp`. Các header domain dùng chung với test C++ native.

Không thay đổi firmware đang nằm trên ESP32 cho đến khi Upload. Đợt này chỉ sắp xếp code, không yêu cầu nạp lại để đổi thuật toán backend. Không erase flash/NVS.

## Chạy và kiểm tra

Trong `iot_lab`, mỗi tiến trình dùng một terminal:

```bash
./.venv/bin/python collector.py
./.venv/bin/python -m uvicorn mobile_api:app --host 0.0.0.0 --port 8000 --no-access-log
```

Web: http://127.0.0.1:8000/web/. Chỉ giữ một collector và một API trên cùng cổng. Khởi động lại các tiến trình để dùng cấu trúc source mới. Các lệnh Windows `.bat` được giữ nguyên.

Từ gốc dự án:

```bash
./iot_lab/.venv/bin/python -B -m unittest discover -s iot_lab/tests -v
node --test web_dashboard/tests/client.test.mjs
```

Test dùng DB/HTTP giả; các test ngã, bước và nhắc đo biên dịch C++ trên máy. Test tích hợp MQTT riêng: `./iot_lab/.venv/bin/python iot_lab/tests/run_system_test.py` (cần `requirements-mqtt-test.txt` và quyền mở socket local). Không chạy worker thật để kiểm thử refactor.

Python định dạng bằng Black (cấu hình tại `iot_lab/pyproject.toml`); firmware dùng clang-format theo `firmware/.clang-format`, giữ nguyên thứ tự include. Không định dạng hay sửa hai header chứa thông tin riêng.

## Kết quả xác minh đợt sắp xếp

- 124 unit/regression test Python, 6 test client web và 13 test tích hợp với broker MQTT thật trên localhost/DB giả đạt.
- Các luồng Streamlit demo, MongoDB giả và mất kết nối đạt qua entrypoint cũ.
- So sánh trực tiếp trước/sau refactor trên 30 tín hiệu xác định: toàn bộ kết quả phân tích giống nhau, gồm chất lượng, cửa sổ, đỉnh và lý do lỗi.
- Firmware HealthRawDirect biên dịch với `esp32:esp32:esp32`, Arduino-ESP32 3.3.12. Flash 1.128.458 byte, RAM tĩnh 72.092 byte. Các test C++ ngã, bước và nhắc đo cũng đạt.
- Chưa nạp bản sắp xếp vào phần cứng; không thực hiện kiểm thử với dữ liệu cảm biến mới hoặc gửi thông báo thật.
