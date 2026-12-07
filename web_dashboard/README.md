# Signal Lab — web chạy cùng API với app

Web theo dõi được phục vụ ngay bởi FastAPI đang có. Không cần Node, npm, Streamlit hoặc một server web thứ hai để sử dụng; Node chỉ dùng chạy test client khi phát triển. Không đưa source, cấu hình hoặc dữ liệu lên dịch vụ hosting ngoài.

## Chạy trên Mac

Giữ một collector hoạt động trong terminal riêng:

```bash
cd /Users/m1/Desktop/IOT/iot_lab
./.venv/bin/python collector.py
```

Chạy API trong terminal thứ hai. Nếu API cũ đang chạy, Ctrl+C rồi chạy lại để nhận route web mới:

```bash
cd /Users/m1/Desktop/IOT/iot_lab
./.venv/bin/python -m uvicorn mobile_api:app --host 0.0.0.0 --port 8000 --no-access-log
```

Trên Mac mở **http://127.0.0.1:8000/web/**. Truy cập `/` cũng chuyển tới web. Trên thiết bị khác cùng Wi-Fi mở `http://<IP-LAN-của-Mac>:8000/web/` khi máy chủ/mạng đã cho phép truy cập cổng này. Không tự thay firewall hoặc mở cổng router ra Internet.

## Kết nối dữ liệu thật

Nhấn **Kết nối thiết bị**. Địa chỉ API mặc định là cùng máy chủ đang phục vụ trang; giữ giá trị này khi dùng cấu hình trên. Nhập **mã truy cập giống trên app**, thiết bị được lấy từ danh sách backend cho phép. Không nhập mật khẩu MongoDB, MQTT hoặc token Zalo.

API cần có `MOBILE_USERS` hợp lệ trong `iot_lab/.env` hoặc môi trường tiến trình, xem `iot_lab/mobile.env.example`. Không dùng chuỗi `REPLACE_` làm mã thật. Nếu chưa cấu hình tài khoản, API vẫn có thể mở giao diện nhưng các yêu cầu dữ liệu trả 401. Sau khi đổi cấu hình, restart API. Không có tài khoản mặc định và không tự tạo khóa trong lần bổ sung web này.

Mã truy cập chỉ giữ trong bộ nhớ tab, không ghi localStorage/sessionStorage/cookie. Tải lại trang cần nhập lại; ngắt kết nối xóa dữ liệu khỏi giao diện. Không có dữ liệu mẫu hoặc chế độ tự bịa số trong web sử dụng thật.

## Chức năng

- Tổng quan: phiên gần nhất, chỉ số có cổng chất lượng, bước chân và sự cố cần chú ý.
- Hồ sơ sức khỏe: lịch sử hiển thị trực tiếp BPM, SpO₂, nhiệt độ bề mặt và lý do thiếu chỉ số; chọn xem từng phiên còn raw (danh sách backend giới hạn 30 phiên), lý do thiếu kết quả và nhiệt độ chưa ổn định.
- Vận động: số bước theo ngày, lịch sử 7 ngày, quãng đường ước tính, dữ liệu cũ/MPU gián đoạn và bước chưa có ngày. Ngày thiếu giữ dấu —, không biến thành số 0.
- Cảnh báo: SOS/nghi ngã, tiếp nhận, kết thúc hỗ trợ, gửi yêu cầu tắt còi, đọc thông báo nhắc đo/vượt ngưỡng. Yêu cầu tắt còi có hộp xác nhận; chỉ ESP32 mới xác nhận đã tắt. Tiếp nhận/kết thúc hỗ trợ không tự tắt còi.
- Lịch đo: thêm, sửa, bật/tắt, xóa; dùng chung lịch với app, giờ UTC+7.
- Tải lại dữ liệu mỗi 15 giây khi tab hiển thị; quay về tab cũng refresh. Lỗi mạng hiển thị cảnh báo và thời điểm lần tải thành công trước, không biến số đo cũ thành dữ liệu mới.

Ngắt/chuyển tài khoản hoặc đổi thiết bị hủy yêu cầu đang chờ và xóa dữ liệu cũ; phản hồi từ thiết bị trước không được cập nhật vào thiết bị mới. Nút liên kết API không phải trạng thái online được xác minh của ESP32.

## Cấu trúc và tích hợp

`dist/index.html`, `styles.css`: bố cục responsive, font Be Vietnam Pro từ app, không có font/script bên thứ ba.

`dist/app.mjs`: các màn hình, state, dialog, polling và thao tác với API.

`dist/client.mjs`: URL, xác thực qua header, timeout, escape HTML và các helper chỉ số. Không đặt secret trong URL.

`iot_lab/mobile_api.py` là entrypoint; `iot_lab/backend/api/` phục vụ static tại `/web/`; các endpoint `/v1` và phân quyền hiện có được giữ nguyên. Lịch sử gọi `sessions?include_results=true` để lấy cả ba chỉ số bằng một yêu cầu; API giữ cache tối đa 128 kết quả theo phiên, số gói, thời điểm nhận và phiên bản thuật toán. Khi có thêm gói sẽ tính lại. PPG v5.2 giữ nguyên ngưỡng và vẫn tắt yêu cầu hai BPM khớp nhau; chỉ làm rõ lý do bị loại ở bước kiểm tra khoảng nhịp. Không sửa bước chân, firmware hoặc app mobile. Không thêm nội dung cửa sổ phân tích PPG lên web.

Web cùng origin không cần CORS. Trường hợp triển khai giao diện trên origin khác về sau, có thể đặt `MOBILE_WEB_ORIGINS=https://<origin-chính-xác>` (nhiều origin phân cách bằng dấu phẩy); mặc định không mở CORS. Không chấp nhận wildcard, credential hoặc path trong origin. Bản local không cần biến này.

## Kiểm tra

```bash
node --check web_dashboard/dist/app.mjs
node --test web_dashboard/tests/client.test.mjs
./iot_lab/.venv/bin/python -B -m unittest discover -s iot_lab/tests -p test_web_dashboard.py -v
./iot_lab/.venv/bin/python -B -m unittest discover -s iot_lab/tests -p test_mobile_api.py -v
```

6 test client và 4 test route web đạt. Toàn bộ 124 test Python đạt bằng lệnh unittest thông thường sau khi sắp xếp source. Dùng test client/DB giả; không gửi MQTT, thông báo hoặc lệnh thiết bị thật.

Đã kiểm tra trình duyệt desktop với API/DB giả riêng: trạng thái chưa kết nối, đăng nhập, dữ liệu và cảnh báo ngưỡng, biểu đồ bước, tạo lịch, tiếp nhận sự cố, xem phiên, đổi sang thiết bị không có dữ liệu. Dữ liệu QA chỉ trong bộ nhớ của tiến trình thử tại cổng riêng, không có trong source frontend hoặc DB thật. Chưa kiểm chứng đồng bộ toàn tuyến với ESP32 thật trên web và chưa kiểm chứng hiển thị trên điện thoại thật.
