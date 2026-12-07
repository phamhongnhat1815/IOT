# Signal Lab — ứng dụng Android

Giao diện người dùng ngày 05/12/2026: cả 5 tab dùng nội dung ngắn gọn, nền sáng và màu xanh đồng nhất. Đã bỏ chế độ xem trước, số liệu và tình huống thử khỏi ứng dụng. Chưa kết nối thì hiện lời nhắc kết nối; ngắt kết nối xóa dữ liệu khỏi màn hình. APK cũ cần build lại để nhận bản này. Các ảnh trong [bản UI gọn trước đó](UI_COMPACT.md) là ảnh lịch sử.

Giao diện mới nhất: xem [bố cục, ảnh so sánh và kiểm tra của bản làm mới](UI_REFRESH.md). Bản này dùng thẻ chỉ số có điểm nhấn, menu nổi và nhóm biểu mẫu rõ hơn; các chức năng hiện có được giữ lại.

Ứng dụng React Native/Expo viết bằng TypeScript, dành cho người thân theo dõi thiết bị. Đây là app native, không phải WebView bọc Streamlit. Không có GPS. Thuật toán BPM/SpO₂ và ngưỡng chất lượng được giữ nguyên; collector nhận thêm bản tin bước chân từ ESP32.

## Đã triển khai

- 5 màn hình: Tổng quan, Cảnh báo, Sức khỏe, Lịch đo, Cài đặt.
- Chỉ hiển thị dữ liệu từ API/MongoDB sau khi kết nối. Không tự tạo số liệu hoặc thay thế dữ liệu thiếu bằng dữ liệu mẫu. Fixture trong `src/demo.ts` chỉ còn dùng cho kiểm thử.
- Phiên đo gần nhất, lịch sử còn raw, kết quả có cổng chất lượng và thời gian máy chủ nhận theo UTC+7. Không suy ra thiết bị online từ phiên đo cũ.
- SOS/nghi ngã: xem sự cố, tiếp nhận theo danh tính được backend cấp, kết thúc với kết quả đã liên hệ/đã hỗ trợ/báo nhầm. Tiếp nhận và kết thúc không tự tắt còi. Nút **Tắt còi** riêng cho phép người ở cạnh hỗ trợ ngay gửi yêu cầu; nếu chưa ở cạnh thì không bấm và giữ còi để thu hút trợ giúp.
- Lịch đo: thêm, sửa, bật/tắt, xóa; tiếp tục dùng `Monitor` và collector hiện có. Xem thông báo nhắc đo/bỏ lịch/vượt ngưỡng và đánh dấu đã đọc. Ngưỡng vẫn cấu hình trên web.
- Quyền xem thiết bị bằng mã riêng cho từng người thân, danh sách thiết bị được backend cho phép. Mã lưu bằng SecureStore trên Android. Chưa có đăng ký/quên mật khẩu/ghép QR công khai.
- Đếm bước từ MPU trên ESP32: firmware → MQTT `/steps` → collector → API → Tổng quan/Sức khỏe. Số bước hôm nay, lịch sử 7 ngày (ngày thiếu là `null`), thời điểm máy chủ nhận và quãng đường ước tính. Chưa có bản tin thật thì API vẫn trả `unsupported`, `total: null`. Thuật toán thử nghiệm, chưa xác nhận độ chính xác trên người đeo.
- Đăng ký thông báo đẩy trên điện thoại, worker gửi qua Expo Push có hàng đợi MongoDB, retry/expiry, kiểm tra ticket/receipt. Mặc định tắt, cần cấu hình Expo/FCM và chạy worker riêng. Chưa kiểm chứng gửi tới điện thoại thật.

## 1. Xem thử ngay, chưa cần ESP32 hay MongoDB

Máy cần Node.js tương thích Expo SDK 58 (đã dùng Node 22.23.4 khi kiểm tra).

```powershell
cd mobile
npm ci
npm start
```

Cài Expo Go **tương thích SDK 58** trên Android, điện thoại và laptop cùng Wi-Fi, quét QR của Metro. Nếu Expo Go từ cửa hàng chưa cùng SDK, chọn bản Android tương thích trên https://expo.dev/go hoặc dùng development build. Expo Go dùng để thử giao diện; không kiểm tra remote push bằng Expo Go.

App chưa liên kết sẽ hiển thị màn hình kết nối và không gọi API. Vào Cài đặt, nhập địa chỉ API, mã truy cập và thiết bị để bắt đầu. Không có nút tạo SOS/ngã thử trong giao diện người dùng. Muốn xem các màn hình có dữ liệu cần API đang chạy và tài khoản được cấp quyền.

Preview trình duyệt (không thay thế thử Android): `npm run web`. Có thể xem trạng thái chưa kết nối và biểu mẫu. Không lưu mã truy cập trong trình duyệt; API hiện không bật CORS cho website, vì vậy kiểm tra kết nối dữ liệu thật bằng APK Android.

## 2. Nối dữ liệu thật

Luồng: **ESP32 → MQTT → collector → MongoDB → mobile API → app**. Lịch/cảnh báo tiếp tục chạy nền trong collector; app không phải chạy liên tục.

Cài phần API từ thư mục gốc:

```powershell
.\iot_lab\.venv\Scripts\python.exe -X utf8 -m pip install -r iot_lab/requirements-mobile.txt
```

Giữ nguyên `.env` hiện có. Xem `iot_lab/mobile.env.example` và thêm `MOBILE_USERS` vào `.env` đó. **Thay mã mẫu**, API từ chối mã bắt đầu bằng `REPLACE_`. Tạo mã bằng:

```powershell
.\iot_lab\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
```

Ví dụ cấu trúc (mã phải do bạn tự sinh):

```text
MOBILE_USERS={"<ma-ngau-nhien-tu-32-ky-tu>":{"id":"caregiver-1","name":"Nguoi than 1","devices":["esp32-01"]}}
MOBILE_PUSH_ENABLED=false
```

Thêm người thân bằng một cặp mã/thông tin mới, ID riêng và danh sách thiết bị rõ ràng. Không đặt tài khoản MongoDB hay mật khẩu MQTT vào app. Cấp MongoDB cho tiến trình API đúng quyền đọc dữ liệu và ghi các collection mobile/lịch/thông báo cần dùng. Quyền dữ liệu trong API này đang ở mức thiết bị: người thân được liên kết có thể sửa lịch chung và đánh dấu thông báo chung là đã đọc; chưa có phân vai quản trị/xem riêng.

Mở các terminal riêng trong `iot_lab`:

```powershell
.\run_collector.bat
```

```powershell
.\run_mobile_api.bat
```

API nghe cổng **8000**; Streamlit vẫn ở 8501 và không cần mở để app hoạt động. Cho phép cổng 8000 trong firewall **chỉ trên mạng thử tin cậy**, không mở ra Internet. Không tự chỉnh firewall bằng code.

Trên app → Cài đặt → Kết nối thiết bị:

- Địa chỉ API: `http://<IP-LAN-laptop>:8000`, ví dụ `http://192.168.1.10:8000`.
- Android Emulator: `http://10.0.2.2:8000`.
- Nhập mã truy cập được cấp và thiết bị, hoặc để trống thiết bị để lấy thiết bị đầu tiên được cấp.
- Lưu và kiểm tra kết nối. Không dùng `localhost` trên điện thoại để chỉ laptop.

HTTP nội bộ truyền mã truy cập chưa mã hóa; chỉ dùng cho demo trong mạng tin cậy. App cho HTTP ở IP nội bộ, còn tên miền Internet bắt buộc HTTPS. Chạy thật cần reverse proxy HTTPS, quản lý/thu hồi tài khoản, giới hạn truy cập và rà soát bảo mật. Không đưa cổng 8000 trực tiếp ra Internet.

Đổi mạng có thể đổi IP laptop: sửa địa chỉ API trong app. Khi đổi người dùng/máy chủ hoặc ngắt kết nối, app hủy đăng ký push cũ trước; cần liên lạc được backend cũ nếu điện thoại đã đăng ký push.

Raw có TTL theo cấu hình dự án (mặc định 7 ngày). Danh sách phiên trong app hiện lấy tối đa 30 phiên còn raw, chưa phải kho lịch sử sức khỏe dài hạn. Trạng thái firmware online chưa có heartbeat xác thực; app ghi chưa xác minh, không gán nhãn xanh từ số đo cũ.

## 3. Tạo APK cài trên điện thoại khác

Đã có cấu hình Expo Build/EAS `preview` tạo APK và `production` tạo AAB. Chưa có APK trong bản bàn giao này: máy chưa có Android SDK, chưa đăng nhập/cấu hình tài khoản Expo và Android credentials.

```powershell
cd mobile
npx eas-cli@latest login
npx eas-cli@latest build:configure
npm run build:apk
```

Thao tác này dùng dịch vụ build bên ngoài, cần tài khoản/quyền phù hợp; tự kiểm tra hạn mức/chi phí trước khi chạy. Expo sẽ gắn project ID với tài khoản của nhóm; không dùng project của người khác. Giữ khóa ký và cấu hình riêng ngoài Git.

APK preview là bản có JavaScript đi kèm, không cần laptop chạy Metro khi sử dụng. Tuy nhiên ở chế độ dữ liệu thật vẫn cần API, collector, MongoDB và kết nối mạng. Cài APK lên máy khác được; mỗi điện thoại cần cấu hình kết nối, quyền theo dõi và đăng ký push của chính nó.

Build tại máy Windows cũng được nếu cài đủ JDK/Android SDK, dùng `npx expo run:android --variant release` rồi kiểm tra cấu hình ký. `expo export --platform android` chỉ tạo JS/Hermes bundle, **không tạo APK**.

## 4. Thông báo đẩy — cần cấu hình trước khi sử dụng

### Lựa chọn tắt còi trên app

Trong tab Cảnh báo, nút **Tắt còi** xuất hiện khi báo động còn active, cho cả SOS và nghi ngã. Người dùng xác nhận riêng; app tạo yêu cầu rồi cho tiếp tục thao tác, không bắt chờ ESP32. API `POST /v1/devices/{device}/alerts/{event}/silence` kiểm tra quyền thiết bị và dùng cùng `alert_commands`/`iot/<device>/command` của web. Collector phải đang chạy; không cần sửa firmware.

Yêu cầu có hạn 60 giây; bấm lại khi còn lệnh chờ không tạo lệnh mới. App chỉ báo đã gửi yêu cầu, không tự ghi thiết bị đã tắt. Khi hết hạn chưa có phản hồi có thể gửi lại. Chỉ sự kiện cleared từ ESP32 mới cập nhật trạng thái đã tắt; trạng thái hỗ trợ vẫn độc lập. Các báo động còn active vẫn hiện trong danh sách mặc định dù đã kết thúc hỗ trợ. Cần khởi động lại API và build/cài APK mới để dùng nút này.

### Cấu hình push

1. Tạo/liên kết Expo project của nhóm; cấu hình `extra.eas.projectId` qua công cụ Expo.
2. Tạo Firebase Android app khớp package **vn.signallab.care**, lấy `google-services.json` và cấu hình `android.googleServicesFile` trong cấu hình Expo; file đã được Git ignore.
3. Chạy `npx eas-cli@latest credentials --platform android`, chọn profile `preview` → Google Service Account → Push Notifications (FCM V1), rồi tải khóa dịch vụ lên Expo. Service account và khóa ký không được commit hoặc đưa vào APK. `.easignore` ở gốc repository cho phép đưa riêng `mobile/google-services.json` vào bản build dù Git bỏ qua file này; các file khóa riêng và `.env` vẫn bị loại.
4. Build lại APK/development build. Expo Go trên Android không hỗ trợ remote push ở SDK này.
5. Đặt `MOBILE_PUSH_ENABLED=true` trong `.env`, khởi động lại API, chạy **một** `run_mobile_push.bat` cùng collector và API. Nếu bật enhanced push security của Expo thì cấu hình `EXPO_ACCESS_TOKEN` ở backend.
6. Trên điện thoại thật vào Cài đặt → Cho phép và đăng ký thông báo, cấp quyền Android. Worker chỉ đẩy sự kiện mới từ lúc đăng ký; không gửi hàng loạt lịch sử cũ.
7. Tạo SOS thật từ thiết bị trong môi trường thử → khóa màn hình/đưa app xuống nền → kiểm tra điện thoại nhận → bấm vào thông báo → mở Cảnh báo và tiếp nhận đúng sự cố.

Một mã truy cập có thể dùng trên nhiều điện thoại; mỗi token push đăng ký riêng. Khi đổi/thu hồi quyền người thân trong `.env`, khởi động lại API và worker. Danh sách người dùng không tự reload khi sửa file.

Worker gửi nội dung khóa màn hình ngắn, không đưa số đo riêng tư vào push. `provider_accepted`/`provider_confirmed` chỉ là xác nhận từ dịch vụ, không chứng minh người dùng đã đọc hay tiếp nhận. Mất mạng/force-stop/tắt quyền/thay đổi cài đặt Android có thể làm trễ hoặc không nhận; app vẫn đối soát lịch sử khi mở lại. Timeout sau khi dịch vụ đã nhận có thể gây gửi trùng khi retry, không cam kết exactly-once.

Collection thêm: `mobile_care_cases`, `mobile_push_tokens`, `mobile_push_jobs`, `mobile_push_state`. Không thay ý nghĩa các collection raw/alarm hiện có. Cần chốt chính sách lưu dữ liệu trước vận hành dài hạn.

Tài liệu: https://docs.expo.dev/push-notifications/push-notifications-setup/ và https://docs.expo.dev/push-notifications/sending-notifications/.

## 5. Bước chân từ thiết bị đeo

Đã thêm `StepDetector.h` và `Steps.h`; app không dùng cảm biến bước chân của điện thoại. Chi tiết thuật toán, giao thức, giới hạn và cách thử: [đếm bước và thuật toán ngã hiện tại](../docs/BUOC_CHAN_VA_THUAT_TOAN_NGA.md).

- Nạp lại firmware; chạy collector mới và API mới, rồi build/cập nhật app. Không cần chạy Streamlit.
- Broker cần cho ESP32 publish `iot/<device_id>/steps`, collector subscribe `iot/+/steps`. Giữ quyền của raw/ACK/SOS/lịch hiện có.
- MongoDB: cho collector ghi `step_days`, `step_devices`; API đọc hai collection này. Worker Zalo đọc trực tiếp `step_days` để gửi báo cáo lúc 23:00, không cần collection `device_daily_steps` cũ.
- Counter lũy kế theo ngày UTC+7 và `counter_epoch` bền vững. Backend lấy giá trị lớn nhất cho mỗi ngày/epoch rồi cộng các epoch; gửi trùng/gửi cũ không tăng lại tổng. Ngày chưa có dữ liệu giữ `null`.
- NVS checkpoint theo chu kỳ khoảng 30 giây, chỉ ghi khi thay đổi và trước khi publish. Reset đột ngột có thể mất bước từ sau checkpoint cuối; tác vụ mạng bị chặn có thể kéo dài chu kỳ này. Không ghi flash theo từng bước.
- Giữ 8 bucket ngày trên thiết bị để gửi lại offline; ngày cũ bị thay thế khi bucket được dùng lại sau 8 ngày. Backend giữ các ngày đã nhận. Không cam kết thu hồi dữ liệu chưa gửi sau thời gian offline dài hơn bộ đệm.
- Bước trước khi đồng bộ giờ được giữ riêng ở `unassigned`, không tự gán vào hôm nay. Lùi đồng hồ qua ngày đã có cũng chuyển các bước phát sinh vào nhóm này.
- `distance_m = total × 0.65`: giả định độ dài **mỗi bước**, không phải quãng đường đo bằng định vị. Hệ số thử nằm trong `iot_lab/steps.py`; cần hiệu chỉnh bằng quãng đường biết trước cho người đeo.
- `stale` khi máy chủ quá 120 giây chưa nhận bản tin; `sensor_ok` báo trạng thái MPU tại lần gửi. Các trường này không biến trạng thái toàn thiết bị thành online đã xác minh.

## 6. Kiểm thử và giới hạn bàn giao

```powershell
cd mobile
npm run typecheck
npm run lint
npm test
npm run test:ui
npm run export:android
```

Từ thư mục gốc:

```powershell
.\iot_lab\.venv\Scripts\python.exe -X utf8 -m unittest discover -s iot_lab/tests -v
```

Đã kiểm tra ở lần triển khai API: 68 test Python của dự án đạt (16 test API mobile/worker mới). Test API dùng MongoDB trong bộ nhớ và HTTP giả, không ghi MongoDB thật, không gửi push ra ngoài. Bao gồm quyền theo thiết bị, tiếp nhận đồng thời/idempotency, đóng hỗ trợ không tắt còi, lịch, thiếu dữ liệu, phân tích PPG thật trên mẫu tổng hợp, retry và receipt push. Dependency `minimatch` của `@expo/fingerprint` được override lên 11.0.10; không hạ SDK Expo.

Lần chỉnh giao diện ngày 04/12/2026: TypeScript, ESLint, 5 test client API/dependency và 5 test thành phần menu/biểu mẫu đạt; xuất bundle Android thành công. Đã chụp trước/sau cả 5 màn hình bằng preview trình duyệt. Xem [ảnh, kết quả và giới hạn kiểm tra giao diện](UI_REVIEW.md). Cây dependency sau khi thêm bộ test UI có 18 advisory moderate ở công cụ kiểm thử; không còn áp dụng kết quả 0 advisory của bản cũ.

Chưa kiểm chứng: giao diện tương tác/hiển thị trên Android thật, APK native, SecureStore trên máy thật, push qua FCM/Expo thực tế, kết nối với ESP32 và MongoDB đang vận hành. Preview và test thành phần không thay thế kiểm thử trên điện thoại.

Trước báo cáo: thử trên đúng APK và điện thoại sẽ dùng, thêm thiết bị thứ hai, kiểm tra mạng API, quyền thông báo, SOS thật, nhận khi app ở nền, tiếp nhận/kết thúc, lịch đo và mất mạng. Đếm bước đã có thuật toán thử nghiệm; cần đối chiếu bước thực trước khi báo cáo độ chính xác.
