# Giải thích code nhúng thiết bị đeo cổ

Tài liệu mô tả bản đang có sau khi hoàn tác riêng lần rà soát stage=2. Không phải phiên bản ESP32 đo xong deep sleep ngày đầu. Các phần giám sát MPU, SOS, LED, lưu cảnh báo V3 và MQTT vẫn được giữ. Thay đổi file trên máy không tự thay firmware đã nạp vào ESP32.

## 1. Thiết bị làm gì?

Thiết bị có ba nhiệm vụ chạy cùng nhau:

- Theo dõi chuyển động và nút SOS; điều khiển còi/LED.
- Khi khởi động/RESET, yêu cầu một lượt thu IR/RED và nhiệt độ. Chỉ đo khi cảm biến sẵn sàng, không có báo động, không lỗi lưu trữ và đã gửi hết dữ liệu chờ.
- Kết nối MQTT qua TLS, gửi dữ liệu, nhận xác nhận lưu và lệnh tắt báo động.

ESP32 thu giá trị IR/RED từ MAX30102, không tính trực tiếp BPM hoặc SpO₂. Web Python dùng các mẫu đó để tính các ước tính. MLX90614 đo nhiệt độ vật thể/bề mặt và môi trường. Các dòng IMU trên Serial không phải dữ liệu gia tốc gửi định kỳ lên server; firmware chỉ gửi sự kiện ngã/SOS và trạng thái tắt cảnh báo.

## 2. Thư mục

```text
firmware/HealthRawDirect/
├── HealthRawDirect.ino       Điểm vào và điều phối đo/lưu/gửi
├── FirmwareTypes.h         Cấu trúc phiên IR/RED, nhiệt độ, CRC
├── WearableConfig.h        GPIO, ngưỡng ngã thử nghiệm, thời gian, chế độ mô phỏng
├── FallDetector.h          Máy trạng thái nhận dạng chuỗi chuyển động
├── MpuProfile.h            Nhận dạng MPU6050 / MPU6500 / MPU6515
├── AlertJournal.h          Cấu trúc và bộ mã hóa/giải mã cảnh báo V3
├── Wearable.h              MPU, SOS, LED/còi, NVS, tác vụ giám sát
├── WiFiConfig.h            Tên/mật khẩu Wi-Fi riêng
├── MqttCloud.h             Broker, TLS port, tài khoản, CA riêng
├── README.md               Mô tả kỹ thuật và giới hạn
├── HUONG_DAN_THU.md        Hướng dẫn nạp và thử
└── GIAI_THICH_CODE_NHUNG.md Tài liệu này
```

Các file .h do dự án viết là các module/header tự định nghĩa, chưa phải các gói thư viện Arduino cài riêng. `#include "...h"` đưa nội dung module vào chương trình khi biên dịch. Nhiều hàm và biến trong Wearable.h được định nghĩa trực tiếp trong header, phụ thuộc các đối tượng đã khai báo ở .ino; đây chưa phải một thư viện độc lập có thể include từ nhiều .cpp tùy ý.

## 3. Vai trò từng header

### FirmwareTypes.h

Định nghĩa:

- `Pair`: một cặp giá trị RED và IR.
- `Temperature`: chỉ số mẫu đi kèm lần đo, thời gian đọc, nhiệt độ vật thể và môi trường.
- `RawSession`: toàn bộ một phiên, gồm ID thiết bị/phiên, 1.500 cặp mẫu, mảng nhiệt độ, mốc thời gian các gói và CRC.
- `SAMPLE_HZ=100`, `SESSION_PAIRS=1500`, `PAIRS_PER_BATCH=50`, tương ứng 30 gói/phiên.
- `crc32Update()` và `sessionCrc()`: phát hiện dữ liệu lưu bị thay đổi/hỏng. CRC không phải mã hóa hay chữ ký bảo mật.

`#pragma pack` và `static_assert(sizeof(RawSession)==12632)` giữ định dạng nhị phân ổn định để đọc phiên đã lưu trước đó. Không tùy ý đổi cấu trúc khi ESP32 còn phiên chờ.

`SoundMode` là tên enum từ phiên bản cũ. Trong bản hiện tại `MEASURING` và `WAITING` chủ yếu biểu thị trạng thái LED, không làm còi báo đo/gửi. Còi được điều khiển bởi trạng thái báo động.

### WearableConfig.h

Chứa GPIO, mức kích LED, thời gian giữ nút 2 giây, thời gian chờ hủy 6 giây, `trialFallConfig()` và cờ cho phép lệnh mô phỏng. Đây là nơi đọc các tham số trước khi tìm vào thuật toán.

| Chức năng | GPIO |
|---|---:|
| SDA chung | 21 |
| SCL chung | 22 |
| Còi I/O | 25 |
| LED đỏ | 26 |
| LED xanh lá | 27 |
| LED xanh dương | 32 |
| Nút SOS nối xuống GND | 33 |

LED mặc định bật ở HIGH với GPIO -> điện trở -> LED -> GND. Còi hiện bật ở LOW.

### FallDetector.h

`FallConfig` chứa các ngưỡng; `valid()` kiểm tra tham số có hợp lệ về mặt giá trị. Nó không chứng minh ngưỡng phù hợp cho người đeo.

`FallDetector::update()` nhận thời gian cùng sáu số ax/ay/az/gx/gy/gz. Hàm trả true khi chuỗi đạt điều kiện nghi ngã. `reset()` hủy chuỗi đang xét.

Gia tốc tổng A = sqrt(ax² + ay² + az²), tốc độ quay tổng W = sqrt(gx² + gy² + gz²). Các tổng này giúp xét độ lớn chuyển động thay vì phụ thuộc một trục duy nhất.

Cập nhật v3: `IDLE → MOVEMENT → POST_IMPACT`, sau đó bất động liên tục mới trả true. Không cần đứng yên ban đầu; không ước tính hướng thẳng đứng, độ hạ hay vận tốc. MOVEMENT cần gia tốc tổng <0,65g liên tục 80ms **hoặc** gyro tổng >=150 độ/s liên tục 80ms, rồi va chạm >2,5g trong 1200ms. Mẫu va chạm không được đồng thời tạo bằng chứng chuyển động trước nó. Xem WearableConfig.h cho ngưỡng thử; bất động sau va chạm vẫn bắt buộc.

### MpuProfile.h

`mpuModelName()` chỉ chấp nhận ID đã hỗ trợ: 0x68 MPU6050, 0x70 MPU6500, 0x74 MPU6515. `mpuHasAccelFilter()` cho biết dòng nào cần thanh ghi lọc gia tốc riêng. Module đang dùng trả 0x74, nên được cấu hình như MPU6515/họ MPU6500; địa chỉ I²C vẫn là 0x68 khi AD0 nối GND. ID chip và địa chỉ I²C là hai thông tin khác nhau.

### AlertJournal.h

`AlertRecord` là một sự kiện: ID, loại fall/sos, trạng thái active/cleared, revision, thời gian và ID lệnh tắt nếu có.

`AlertJournal` chứa cảnh báo hiện tại, phase, dấu đã đưa vào hàng đợi và tối đa 32 bản ghi chờ ACK. Một báo động có thể tạo hai bản ghi active/cleared; 32 bản ghi không đồng nghĩa 32 lần ngã hoàn chỉnh.

Các hàm `alertRecordValid()`/`alertJournalValid()` kiểm tra nội dung. `encodeAlertJournal()`/`decodeAlertJournal()` ghi/đọc V3 bằng từng trường rõ ràng, tránh phụ thuộc padding của struct. `decodeLegacyAlertJournal()` đọc các định dạng cũ 16/32 bản ghi nếu CRC và nội dung hợp lệ.

### Wearable.h

Kết hợp phần cứng và thuật toán:

| Nhóm | Các hàm chính | Vai trò |
|---|---|---|
| Khởi tạo/giám sát | startWearable, wearableTask | Tạo tài nguyên, nạp cảnh báo, đọc nút/MPU và điều khiển đầu ra |
| MPU | scanWearableBus, initMpu, mpuRead, mpuReadByte, mpuWrite | Tìm cảm biến, nhận dạng, cấu hình và đọc dữ liệu |
| Cảnh báo | createAlert, clearAlert, appendAlert, pendingAlerts | Tạo/hủy/tắt và quản lý hàng chờ |
| Lưu trữ | loadAlerts, persistAlerts | Đọc/ghi NVS, chuyển định dạng cũ |
| Truyền sự kiện | publishAlert, alertAck | Gửi lại tới khi có ACK và ghi nhận ACK |
| LED/Serial | writeIndicator, serialWearable | Xuất mức GPIO; xử lý LED_TEST, TIME, SIM_FALL/SIM_SOS |

## 4. Thư viện ngoài và thư viện có sẵn

| Thư viện | Công dụng |
|---|---|
| SparkFun MAX3010x (`MAX30105.h`) | Điều khiển MAX30102; tên header MAX30105 không có nghĩa dùng sai cảm biến |
| Adafruit MLX90614 | Đọc cảm biến nhiệt độ GY-906 |
| Adafruit BusIO | Phụ thuộc của thư viện Adafruit |
| PubSubClient | MQTT publish/subscribe, xử lý CONNECT và gói nhận |
| ArduinoJson 7 | Tạo/đọc JSON của mẫu đo, sự kiện, ACK và lệnh |
| Wire | I²C cho ba cảm biến |
| WiFi / WiFiClientSecure | Wi-Fi và kết nối TLS có kiểm tra CA/hostname |
| LittleFS | File chứa phiên đo thô trong flash |
| Preferences | Dữ liệu cảnh báo trong NVS |
| FreeRTOS | Task, mutex và queue |
| atomic | Cờ dùng chung giữa task |
| time / sys/time | Giờ cho TLS; NTP hoặc đặt giờ thủ công |

Không cài thêm thư viện MPU: dự án đọc thanh ghi MPU trực tiếp bằng Wire. Các include esp_sleep/driver GPIO còn được dùng để bỏ trạng thái giữ chân của bản cũ lúc khởi động; bản hiện tại không gọi deep sleep sau đo.

## 5. Khởi động và ba luồng xử lý

`setup()` chạy một lần sau bật nguồn/RESET:

1. Chuẩn bị còi, Serial 9600 và bus I²C.
2. `startWearable()`: tạo mutex/queue, đọc journal NVS, khôi phục báo động, khởi tạo MPU và tạo task giám sát.
3. Kiểm tra cấu hình riêng; thiết lập TLS, MQTT và callback.
4. Tạo task mạng.
5. Mount LittleFS, kiểm tra/khôi phục file phiên tạm.
6. Khởi tạo MLX/MAX, kiểm tra cấu hình MAX đọc lại.
7. Trả về để Arduino gọi `loop()` lặp mãi.

| Luồng | Nơi thực hiện | Nhiệm vụ |
|---|---|---|
| Luồng Arduino | setup/loop, core 1 | Đo MAX/nhiệt độ, ghi file, gửi lại phiên cũ |
| Giám sát wearable | wearableTask, core 1, ưu tiên cao hơn loop | Chu kỳ danh định 10ms: nút SOS, MPU, ngã, LED/còi |
| Mạng nền | networkTask, core 0 | Duy trì kết nối, xử lý MQTT và gửi cảnh báo |

Trong lúc upload, luồng chính cũng dùng MQTT dưới mutex. Không phải mọi lệnh mạng đều chỉ chạy ở core 0. Tác vụ tách riêng giúp tiếp tục giám sát khi luồng gửi đang chờ, nhưng lỗi bus, flash hoặc RESET vẫn có thể gây gián đoạn.

Mutex là khóa để hai task không truy cập cùng tài nguyên cùng lúc: sensorMutex bảo vệ Wire; mqttMutex bảo vệ client MQTT/TLS; alertMutex bảo vệ journal và bộ đệm mã hóa. Queue chuyển lệnh tắt từ callback mạng sang task giám sát. Các cờ atomic như emergency/captureInterrupted truyền trạng thái giữa task.

## 6. Luồng đo MAX30102 và nhiệt độ

`measurementRequested=true` khi boot. `loop()` kiểm tra:

```text
Có lỗi raw flash / journal? -> Chặn lượt đo, giữ dữ liệu
Có phiên raw chờ? -> Gửi phiên cũ, chưa đo mới
Có báo động / sự kiện chưa ACK? -> Chờ xử lý và gửi hết
MAX/MLX/MPU chưa sẵn sàng? -> Chờ hoặc báo lỗi
Đủ điều kiện -> acquireSession()
```

Trong `acquireSession()`:

1. Báo trạng thái đo (LED xanh dương), đánh thức MAX và xóa FIFO cũ.
2. Đọc IR/RED liên tục; chỉ bắt đầu phiên sau IR vượt 50.000 ổn định 1 giây và có nhiệt độ hợp lệ gần đây.
3. `beginCapture()` tạo ID phiên ngẫu nhiên và chuẩn bị vùng RAM.
4. `drainFifo()` lấy mẫu từ FIFO; `acceptPair()` đưa từng cặp vào session.
5. Mục tiêu 1.500 cặp ở đầu ra danh định 100Hz, khoảng 15 giây thu thực tế. Thời gian chờ đặt tay hoặc đo lại không nằm trong 15 giây này.
6. Đọc nhiệt độ khoảng mỗi giây, giữ chỉ số mẫu tương ứng.
7. Nhấc tay, FIFO tràn hoặc gián đoạn thu >100ms: hủy phiên RAM và thu lại. Có SOS/ngã hoặc MPU lỗi: dừng lượt đang thu để ưu tiên giám sát.
8. Đủ mẫu thì shutdown MAX, trả phiên cho `commitSession()` lưu flash.

Bản này chờ lấy mẫu thô; không đợi kết quả BPM/SpO₂ hợp lệ mới coi là đã thu xong.

## 7. Lưu và gửi phiên đo

```text
RAM -> tính CRC -> file .tmp -> đóng và đọc kiểm tra -> đổi tên .ready
```

File .tmp hợp lệ sau mất nguồn có thể được khôi phục thành .ready. File lỗi được giữ để kiểm tra. Phiên đang thu trong RAM có thể mất nếu cắt nguồn trước khi commit.

`uploadSession()` chia 1.500 mẫu thành 30 gói, mỗi gói 50 cặp IR/RED cùng metadata và nhiệt độ phù hợp. Gửi lên `iot/esp32-01/raw`.

Collector Python xác thực, lưu MongoDB rồi gửi ACK về `iot/esp32-01/ack`. Firmware kiểm tra topic, ID phiên, batch_index, sample_count=50 và saved=true; device_id nếu có phải khớp.

Gửi lại cùng gói sau khoảng 2 giây nếu chưa ACK. Thời gian chờ ACK tối đa 120 giây tính từ lần publish thành công đầu tiên; mỗi lượt gửi/replay có ngân sách 300 giây. Các kiểm tra ngân sách nằm giữa các lời gọi, không phải ngắt cứng một hàm mạng đang block.

Chỉ xóa file khi đủ 30 ACK. Hết thời gian thì giữ file, nghỉ khoảng 30 giây trước lượt replay tiếp theo. Collector xử lý trùng theo danh tính gói. `mqtt.publish()` trả true chỉ là bước truyền, không chứng minh MongoDB đã lưu.

Sau một lượt đo thành công `measurementRequested=false`: thiết bị tiếp tục giám sát. RESET tạo yêu cầu đo mới; không tự đo liên tiếp.

## 8. Ngã và SOS

Máy trạng thái `stage` trong FallDetector:

| Stage | Điều kiện/hành động |
|---|---|
| 0 IDLE | Giám sát liên tục, kể cả đang đi. A<0,65g trong 80ms hoặc W>=150 độ/s trong 80ms thì sang MOVEMENT. |
| 1 MOVEMENT | Tìm va chạm A>2,5g ở mẫu sau trong 1200ms; hết thời gian thì reset. |
| 2 POST_IMPACT | Trong 3 giây: bất động 800ms liên tục, abs(A-1g)<0,20g, W<25 độ/s, vector gia tốc ổn định trong 0,20g so với lúc bắt đầu khoảng bất động. |

Nếu động lại hoặc vector đổi quá ngưỡng, bắt đầu lại khoảng bất động. Stage 2 chưa phải báo động. Đủ chuỗi thì update trả true, task gọi createAlert("fall",true).

`alarm`/journal.phase là trạng thái khác:

- 0: không báo động.
- 1: nghi ngã, nháy đỏ nhưng còi im; chờ hủy 6 giây.
- 2: báo động hoạt động, còi và LED đỏ nhấp nháy.

Bấm ngắn SOS (nhấn rồi thả) tạo cảnh báo ngay, không đợi 6 giây. Nút được chống dội khoảng 30ms. Giữ 2 giây trong khi có cảnh báo sẽ hủy/tắt; giữ lâu khi đang không báo động không tạo SOS khi thả.

Giữ 2 giây là tắt báo động, không tắt nguồn. Sau hủy có 6 giây tránh lập tức nhận lại cùng chuyển động. RESET khôi phục cảnh báo đã lưu chứ không mặc định xóa nó.

Đây là thuật toán ngưỡng thử nghiệm v3. Mẫu gần 0g được chấp nhận; mất mẫu >100ms hoặc dữ liệu không hữu hạn hủy chuỗi. Đã bỏ điều kiện đứng yên trước ngã và tích phân ước tính độ hạ/vận tốc. Thuật toán có thể phát hiện chuỗi bắt đầu khi đang đi, nhưng vẫn bỏ sót ngã mềm, không có bằng chứng chuyển động đủ mạnh hoặc người tiếp tục cử động. Thiết bị bị thả/đung đưa mạnh có thể gây báo nhầm; cần dữ liệu thực để hiệu chỉnh.

## 9. Gửi sự kiện và tắt từ web

Firmware lưu snapshot hiện tại và các bản ghi sự kiện vào NVS. V3 dùng khóa journal_v3; dữ liệu cũ hợp lệ được chuyển đổi, khóa journal gốc được giữ.

```text
Ngã/SOS -> lưu sự kiện -> MQTT event -> collector -> MongoDB -> event_ack
```

Sự kiện chờ gửi lại mỗi 2 giây đến khi có ACK đúng ID/revision. Sau khi ghi nhận ACK bền vững mới bỏ bản ghi khỏi hàng chờ. ACK lưu sự kiện không tự tắt còi. Tắt tại nút hoặc web tạo bản ghi cleared để server biết trạng thái mới.

| Topic cho thiết bị esp32-01 | Chiều |
|---|---|
| iot/esp32-01/raw | ESP32 -> collector: IR/RED/nhiệt độ |
| iot/esp32-01/ack | Collector -> ESP32: xác nhận gói đo |
| iot/esp32-01/event | ESP32 -> collector: ngã/SOS/đã tắt |
| iot/esp32-01/event_ack | Collector -> ESP32: xác nhận lưu sự kiện |
| iot/esp32-01/command | Collector -> ESP32: yêu cầu tắt từ web |

Web tạo lệnh trong MongoDB, collector gửi MQTT, ackCallback kiểm tra thiết bị/action/hạn lệnh rồi chuyển queue. wearableTask kiểm tra đúng alarm ID trước khi clearAlert. Web chỉ coi đã tắt khi nhận sự kiện cleared từ ESP32. Lệnh hết hạn hoặc chưa nhận xác nhận không được coi là đã tắt.

## 10. Bảng hàm trong HealthRawDirect.ino

| Hàm/lớp | Vai trò |
|---|---|
| CooperativeSecureClient::available | Đọc lượng byte có sẵn; nhường CPU khi chưa có byte để vòng chờ MQTT không quay liên tục |
| buzzerWrite | Chuyển trạng thái bật/tắt thành mức GPIO theo BUZZER_ON_LEVEL |
| fatal | Báo lỗi, dừng luồng chính, vẫn để các task đã khởi tạo tiếp tục chạy |
| identifierValid | Kiểm tra độ dài và bộ ký tự của ID thiết bị/phiên/lệnh |
| sessionValid | Kiểm tra schema, số mẫu, nhiệt độ và CRC của phiên |
| loadSession | Đọc file vào biến session và kiểm tra hợp lệ |
| rootPath | Chuẩn hóa đường dẫn file về dạng bắt đầu bằng / |
| mountStorage | Mount LittleFS không tự format; chờ lệnh FORMAT nếu mount thất bại |
| recoverTemporaryFiles | Khôi phục file .tmp hoàn chỉnh; giữ file lỗi |
| listPending | Liệt kê các file raw .ready đang chờ |
| commitSession | Ghi phiên từ RAM vào .tmp, kiểm tra rồi đổi thành .ready |
| readRegister | Đọc một thanh ghi MAX30102 qua I²C |
| readSurfaceTemperature | Đọc vật thể/môi trường và kiểm tra giá trị hữu hạn, phạm vi |
| resetCapture | Hủy phiên RAM, xóa FIFO và trở lại chờ tiếp xúc ổn định |
| beginCapture | Tạo phiên mới và ID, ghi nhiệt độ ban đầu |
| acceptPair | Kiểm tra IR/tiếp xúc và thêm một cặp RED/IR |
| drainFifo | Đọc FIFO MAX; kiểm tra tràn, I²C và gián đoạn thu |
| acquireSession | Điều phối thu đủ 1.500 cặp, cập nhật nhiệt độ và xử lý đo lại/ngắt khẩn |
| ackCallback | Phân loại ACK đo, ACK sự kiện, lệnh điều khiển; xác thực trước khi cập nhật |
| networkReady | Theo thứ tự Wi-Fi -> giờ NTP -> TLS/MQTT -> subscribe -> xử lý gói nhận |
| makePayload | Tạo JSON cho một batch 50 mẫu |
| uploadSession | Gửi 30 batch tuần tự, retry và chờ ACK |
| flushPending | Đọc/gửi các file phiên chờ; chỉ xóa sau đủ ACK |
| networkTask | Chạy kết nối và sự kiện nền, cập nhật cờ còn sự kiện đang gửi |
| setup | Khởi tạo phần cứng, bộ nhớ, task, MQTT và cấu hình cảm biến |
| reportMeasurementWait | In nguyên nhân chưa đo: lỗi lưu, cảm biến, báo động hoặc backlog |
| loop | Điều phối replay, quyết định có được đo mới, thu/lưu một lượt rồi tiếp tục giám sát |

## 11. Các trạng thái nên đọc trên Serial

- IMU: đọc được gia tốc/con quay, xem stage và alarm.
- MEASUREMENT INIT: MAX/MLX và cấu hình thu có sẵn sàng không.
- MEASUREMENT WAIT/BLOCKED: vì sao yêu cầu đo chưa được thực hiện.
- CAPTURE / samples=.../1500: đang thu dữ liệu thật.
- FLASH SAVED: phiên đã lưu vào flash.
- ACK ... 30/30: toàn bộ phiên được server xác nhận.
- EVENT SENT: đã publish sự kiện, chưa đồng nghĩa lưu thành công.
- EVENT ACK ... pending=0: sự kiện chờ đã được xác nhận hết.
- MQTT state=-2: kết nối transport thất bại; -4: hết thời gian chờ phản hồi MQTT.
- NTP WAIT: chưa có giờ dùng cho TLS; TIME <Unix seconds> cho phép đặt giờ thủ công từ máy tin cậy.
- LED_TEST: thử từng màu, không dùng để kết luận thuật toán ngã hoạt động chính xác.

Thứ tự đọc code gợi ý: WearableConfig.h -> setup/loop -> acquireSession -> commitSession/flushPending -> networkReady/ackCallback -> wearableTask -> FallDetector -> AlertJournal. Như vậy sẽ hiểu luồng nghiệp vụ trước, rồi mới đọc chi tiết lưu trữ nhị phân.
