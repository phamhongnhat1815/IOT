# Đề xuất nhóm 1: Cảnh báo khẩn cấp kèm vị trí đến người thân

Ngày lập: 18/11/2026. Nhân sự: 2 người.

Đây là tài liệu thiết kế để nhóm xem xét, chưa phải chức năng đã triển khai. Phần “hiện có” được đối chiếu với code trong workspace; phần “đề xuất” là công việc mới. Không sửa code hay cấu hình thiết bị trong lần lập tài liệu này.

## 1. Mục tiêu và giá trị

Phát triển Signal Lab thành thiết bị đeo có khả năng thông báo SOS/nghi ngã đến người thân, kèm vị trí và quy trình tiếp nhận hỗ trợ. Người thân không phải mở dashboard liên tục mới biết có sự cố.

Một sự cố cần trả lời được: Ai gặp sự cố? Sự cố gì? Xảy ra khi nào? Vị trí được ghi nhận khi nào? Ai đã tiếp nhận?

Tên đề tài đề xuất: **Thiết bị hỗ trợ khẩn cấp phát hiện sự cố và gửi cảnh báo kèm vị trí đến người thân.**

## 2. Những gì dự án đã có

| Thành phần | Hiện trạng đã kiểm tra | Cách kế thừa |
|---|---|---|
| ESP32 và cảm biến gia tốc/gyro | Firmware theo dõi chuyển động liên tục; hỗ trợ một số ID MPU, gồm 0x68/0x70/0x74 | Giữ driver và bộ phát hiện hiện tại, kiểm tra đúng module thực tế |
| SOS | Nhấn ngắn kích hoạt báo động; giữ khoảng 2 giây để hủy/tắt | Giữ thao tác, bổ sung đưa sự kiện đến người thân |
| Phát hiện nghi ngã | Chuỗi gia tốc, va chạm, xoay và bất động; có cửa sổ hủy 6 giây sau khi nhận diện | Kế thừa, không gọi là phát hiện ngã đã được xác thực |
| Đèn/còi | Báo động cục bộ, có ưu tiên hơn lời nhắc | Giữ độc lập với dịch vụ gửi tin |
| Chống mất sự kiện | NVS journal, event ID, revision active/cleared, gửi lại và application ACK | Giữ cơ chế lưu bền vững, không xóa/sửa snapshot cũ tùy tiện |
| Backend | Collector nhận MQTT/TLS, lưu MongoDB trước khi ACK | Tạo tác vụ thông báo từ sự kiện đã lưu |
| Web | Xem SOS/ngã, gửi lệnh tắt đúng alarm ID và chờ thiết bị xác nhận | Bổ sung vị trí, người nhận và trạng thái hỗ trợ |

File liên quan: `firmware/HealthRawDirect/{HealthRawDirect.ino,Wearable.h,FallDetector.h,AlertJournal.h,WearableConfig.h}`, `iot_lab/{collector.py,alerts.py,storage.py,web.py}`.

Hiện chưa có module GNSS, dịch vụ Telegram/Zalo, danh sách người thân hoặc quy trình xác nhận tiếp nhận. Không tính lại chức năng SOS/ngã sẵn có thành đóng góp mới.

## 3. Phạm vi nên chốt

### Bản bắt buộc để nghiệm thu

1. Một kênh Telegram hoạt động trên điện thoại thật.
2. Đọc vị trí từ module GNSS thật, gửi bản đồ và thời điểm lấy vị trí.
3. Gửi cảnh báo ngay khi backend nhận sự kiện, không chờ GNSS.
4. Cập nhật vị trí cho đúng sự cố khi có tọa độ hợp lệ.
5. Cấu hình người thân, xác nhận tiếp nhận và nhắc lại có giới hạn.
6. Lưu lịch sử gửi, tiếp nhận, kết thúc hỗ trợ và trạng thái còi riêng biệt.
7. Thử mất mạng, gửi lại, reset và khôi phục.

### Phần mở rộng

- Kênh Zalo chính thức sau khi kiểm tra quyền tài khoản/API và điều kiện gửi tin.
- Kết nối di động để hoạt động ngoài vùng Wi-Fi.
- Cập nhật vị trí định kỳ trong thời gian sự cố còn mở, với giới hạn pin và thời gian.

Nếu nhóm muốn tuyên bố “hỗ trợ người đeo ngoài đường mà không cần điện thoại”, kết nối di động phải trở thành yêu cầu bắt buộc, không còn là mở rộng.

## 4. Phần cứng và kết nối

| Thành phần | Vai trò | Quyết định |
|---|---|---|
| ESP32 hiện tại | Điều khiển và MQTT | Kế thừa |
| MPU hiện tại | Nhận diện nghi ngã | Kế thừa |
| Nút, còi, LED | SOS và cảnh báo tại chỗ | Kế thừa |
| Module GNSS giao tiếp UART | Lấy vĩ độ/kinh độ, trạng thái fix và thời gian | Bổ sung; chọn model sau khi kiểm tra nguồn, anten và thư viện |
| Nguồn/pin phù hợp | Cấp nguồn khi đeo | Kiểm tra dòng tiêu thụ, thời gian hoạt động và sụt áp |
| Kết nối Internet | Chuyển cảnh báo đến backend | Wi-Fi cho bản thử; di động hoặc điện thoại cho phạm vi rộng |

Chưa chốt mã module hay sơ đồ chân khi chưa biết board sẽ mua. Chân I2C 21/22, còi 25, LED 26/27/32 và SOS 33 đang dùng; UART mới phải được kiểm tra tránh xung đột, chân flash và chân ảnh hưởng khởi động. Xác minh mức logic 3,3 V và yêu cầu nguồn của board thực tế.

GNSS không tự gửi dữ liệu qua Internet. Trong nhà hoặc giữa các tòa nhà có thể không có fix đáng tin cậy; không cam kết định vị chính xác từng phòng. Nếu yêu cầu chính là tìm người trong nhà, phải khảo sát phương án định vị trong nhà riêng, không coi GNSS là đã giải quyết.

## 5. Kiến trúc đề xuất

```text
MPU / SOS → logic báo động + NVS → MQTT event → collector → MongoDB
GNSS → bộ đọc UART không chặn → MQTT location → collector → MongoDB
                                                       ↓
                                              worker gửi thông báo
                                                       ↓
                                            Telegram → người thân
                                                       ↓
                                         xác nhận → lịch sử hỗ trợ
```

Worker chạy nền, không phụ thuộc trình duyệt Streamlit đang mở. Lỗi API nhắn tin không được chặn nhận MQTT, ACK lưu dữ liệu hay tác vụ MPU/SOS.

## 6. Luồng sử dụng

### 6.1. Đăng ký thiết bị và người thân

1. Quản lý gán thiết bị cho một người đeo.
2. Người thân chủ động mở bot và đăng ký bằng mã ghép nối có hạn dùng.
3. Backend xác nhận quyền liên kết, lưu Telegram user/chat ID và thứ tự liên hệ.
4. Gửi tin thử để xác nhận cấu hình; không suy ra cấu hình đúng chỉ từ việc lưu chat ID.

### 6.2. SOS/nghi ngã

1. SOS kích hoạt ngay; nghi ngã đi qua cửa sổ hủy sẵn có.
2. Thiết bị lưu sự kiện và bật báo động cục bộ theo logic hiện tại.
3. Backend lưu bền vững, ACK thiết bị, tạo tác vụ thông báo.
4. Tin đầu ghi loại sự kiện và trạng thái vị trí, kể cả chưa có fix.
5. Có vị trí hợp lệ thì bổ sung/cập nhật bản đồ, giữ nguyên mã sự cố.
6. Người thân nhấn “Đã tiếp nhận”; backend lưu ai và lúc nào.
7. Người hỗ trợ đánh dấu kết thúc, ghi kết quả như “đã liên hệ”, “báo nhầm” hoặc “đã hỗ trợ”.

Không tự kết thúc hỗ trợ chỉ vì còi đã tắt. Không tự tắt còi chỉ vì người thân đã tiếp nhận. Lệnh tắt còi tiếp tục dùng giao thức command và xác nhận cleared hiện có.

### 6.3. Chưa ai tiếp nhận

Đề xuất thử nghiệm: nhắc sau 60 giây, chuyển người thứ hai sau 120 giây; giới hạn số lần gửi và cho cấu hình. Đây là tham số demo, không phải thời hạn an toàn được chứng minh. Worker phải khôi phục lịch nhắc sau khi restart.

## 7. Vị trí và thời gian

Phân biệt ba trạng thái: có vị trí mới hợp lệ; chỉ có vị trí cuối; chưa có vị trí. Không dùng 0,0 thay cho thiếu vị trí và không ghi “hiện tại” cho tọa độ cũ.

Dữ liệu đề xuất: `location_id`, `device_id`, `event_id`, `latitude`, `longitude`, `fix_at`, `received_at`, `fix_valid`, `fix_quality`, `source`. Nếu module cung cấp HDOP hoặc độ chính xác ước tính thì lưu riêng đúng ý nghĩa; HDOP không phải sai số mét đã được bảo đảm.

Vị trí phải gắn đúng event ID. Một fix trước sự cố chỉ được mô tả là vị trí ghi nhận trước sự cố. Một fix sau sự cố không được mô tả chắc chắn là nơi ngã. Nếu đồng hồ không đồng bộ, lưu uptime/boot ID và ghi thời gian chưa xác minh.

Đề xuất ngưỡng “vị trí gần đây” ban đầu 60 giây để thử nghiệm, phải cấu hình và đánh giá sau đo thực tế.

## 8. Giao thức và cơ sở dữ liệu

### Không nhét tọa độ vào event cũ rồi kỳ vọng backend tự nhận

`alerts.validate_event()` hiện chỉ trả về các trường cho phép; trường tọa độ thêm tùy ý sẽ bị bỏ. Event được lưu bất biến và có digest, nên gửi lại cùng event/revision với nội dung khác có thể gây xung đột nếu đổi hợp đồng.

Đề xuất tách topic mới: `iot/<device>/location` và `iot/<device>/location_ack`. Schema có version, location ID và event ID. Collector kiểm tra topic/device khớp, tọa độ hữu hạn đúng miền, kích thước payload và định dạng thời gian; lưu bền vững trước ACK. Cấp ACL bổ sung hai phía.

Thiết bị giữ bản tin vị trí chưa ACK trong hàng đợi có giới hạn, không ghi flash theo từng câu NMEA. Nếu đầy hàng đợi, ưu tiên giữ sự kiện SOS và snapshot vị trí liên quan; báo lỗi, không ghi đè sự kiện chưa xác nhận. Bổ sung namespace/version lưu trữ riêng, không phá journal cũ.

| Collection mới đề xuất | Nội dung |
|---|---|
| `device_assignments` | Người đeo và khoảng thời gian được gán thiết bị |
| `care_contacts` | Người nhận, kênh, quyền và thứ tự ưu tiên |
| `event_locations` | Vị trí theo sự cố, unique device/location ID |
| `delivery_jobs` | Hàng đợi bền vững, lần thử, lần tiếp theo, lỗi và message ID |
| `care_cases` | Trạng thái tiếp nhận/xử lý, unique device/event ID |
| `care_actions` | Nhật ký ai thao tác gì và lúc nào |

Không đổi ý nghĩa `alert_events`, `alert_states`, `alert_commands` đang dùng. Khi đổi người đeo, sự kiện offline gửi lại phải đối chiếu gán thiết bị tại thời điểm xảy ra; nếu không xác minh được thì hiển thị chưa xác định người, không gán theo người đang đeo hiện tại.

Worker đối soát các alert đã lưu để tạo đủ delivery job nếu crash giữa lưu alert và tạo job. Khóa chống trùng theo sự cố/người nhận/loại tin/lần nhắc. API bên ngoài có thể đã nhận dù client timeout, nên không tuyên bố bảo đảm gửi đúng một lần; lưu dấu vết và hạn chế trùng khi thử lại.

## 9. Telegram và Zalo

Telegram là kênh nghiệm thu đầu tiên: gửi nội dung, vị trí và nút callback. Có thể dùng long polling cho backend chạy local, không cần mở endpoint Internet; chỉ một worker nhận update, lưu offset và chống xử lý lặp. Callback phải kiểm tra Telegram user/chat có quyền với sự cố, không tin mỗi event ID do client gửi.

Phân biệt: đã lưu backend; API chấp nhận gửi; người thân đã tiếp nhận; hỗ trợ đã kết thúc. API gửi thành công không chứng minh người dùng đã đọc.

Zalo được thiết kế như adapter thứ hai, không hứa dùng tài khoản cá nhân để tự động gửi. Trước triển khai cần xác minh OA/app, quyền gửi, loại tin, hạn mức/chi phí và vòng đời token theo tài liệu chính thức lúc đó. Lỗi kênh Zalo không làm dừng Telegram.

## 10. Giao diện và nội dung tin

Web thêm khu vực Người thân, Vị trí sự cố và Theo dõi hỗ trợ trong tab Thông báo. Hiển thị mã sự cố, trạng thái thiết bị, trạng thái gửi tin và trạng thái hỗ trợ riêng.

Ví dụ tin minh họa:

> SOS từ thiết bị của người dùng A. Máy chủ nhận lúc 14:20. Vị trí cuối ghi nhận lúc 14:18, chưa có vị trí mới. Mở bản đồ để tham khảo. [Đã tiếp nhận]

Địa chỉ đường suy từ tọa độ, nếu có, chỉ là thông tin bổ sung. Không để dịch vụ đổi tọa độ thành địa chỉ làm chậm tin SOS.

## 11. Chia việc và kế hoạch dự kiến

| Mốc | Người 1: firmware/phần cứng | Người 2: backend/web |
|---|---|---|
| Tuần 1 | Kiểm tra module, nguồn, đọc UART và độ ổn định fix | Bot, liên kết người thân, thống nhất schema |
| Tuần 2 | MQTT vị trí, lưu/ACK, xử lý mất mạng | Delivery worker, chống trùng, gửi bản đồ |
| Tuần 3 | Tích hợp SOS/ngã, đo ảnh hưởng lên tác vụ hiện tại | Callback, nhắc/chuyển người, dashboard |
| Tuần 4 | Thử ngoài trời/trong nhà và nguồn pin | Thử restart, API lỗi, hoàn thiện báo cáo/demo |

Đây là ước lượng để lập kế hoạch, chưa phải cam kết. Nếu thêm modem di động, phải dự phòng công sức cho nguồn, SIM, anten, TLS và reconnect. Hai người cùng kiểm thử đầu cuối; không chỉ ghép hai phần ở ngày cuối.

## 12. Tiêu chí nghiệm thu

| Tình huống | Kết quả cần chứng minh |
|---|---|
| SOS online, GNSS chưa fix | Có tin cảnh báo mà không chờ tọa độ |
| Có fix sau tin đầu | Bản đồ cập nhật đúng sự cố, thời gian rõ ràng |
| Mất tín hiệu GNSS trong nhà | Không bịa vị trí; ghi chưa có fix hoặc vị trí cuối |
| Mất Wi-Fi rồi khôi phục | Còi vẫn hoạt động; sự kiện phát lại không mở lại case đã đóng |
| MQTT phát lại cùng sự kiện | Không tạo nhiều case hoặc nhiều tin đầu không kiểm soát |
| API timeout/giới hạn tốc độ | Retry có giới hạn và backoff, không chặn collector |
| Người không được liên kết nhấn callback | Bị từ chối và không thay đổi trạng thái |
| Backend restart sau lưu alert | Worker khôi phục công việc còn thiếu |
| Tiếp nhận trên điện thoại | Ghi đúng người/thời gian, không tự tắt còi |
| Tắt còi từ web | Chỉ xác nhận khi thiết bị gửi cleared đúng alarm |

Mục tiêu thử nghiệm nội bộ: trong mạng ổn định, đo độ trễ từ backend nhận đến API chấp nhận với ít nhất 20 lần thử, báo trung vị và giá trị lớn nhất; có thể đặt mục tiêu 10 giây nhưng không coi đó là SLA. Đo riêng thời gian GNSS có fix và sai lệch so với điểm tham chiếu; điện thoại chỉ là đối chiếu thực dụng, không phải chuẩn đo đạc.

Không yêu cầu người cao tuổi thực hiện ngã. SIM_FALL chỉ kiểm tra luồng phần mềm; thử chuyển động an toàn không thay thế đánh giá độ nhạy trên người.

## 13. Bảo vệ dữ liệu và vận hành

Token nằm ở backend và file cấu hình riêng, không trong firmware hay repository. Chỉ người được liên kết được xem vị trí; không đưa bệnh sử không cần thiết vào tin nhắn. Vị trí chỉ thu theo phạm vi đã đồng ý; không bật theo dõi liên tục mặc định.

Chốt thời gian lưu vị trí và nhật ký trước triển khai; không dùng vô hạn chỉ vì alert hiện chưa có TTL. Cần backend luôn chạy để gửi tin; web local hiện chưa tự trở thành dịch vụ trực tuyến cho người ngoài truy cập.

## 14. Kịch bản trình bày

Đeo/mang nguyên mẫu đến vị trí thử ngoài trời → nhấn SOS → điện thoại nhận tin → mở bản đồ → xác nhận tiếp nhận → web đổi trạng thái → tắt báo động theo luồng hiện có. Sau đó che/mất GNSS và thử lại để chứng minh hệ thống vẫn báo SOS; tắt Internet rồi bật lại để chứng minh phục hồi.

Đóng góp mới của nhóm: định vị có ngữ cảnh thời gian, chuyển cảnh báo ra điện thoại, hàng đợi gửi bền vững và vòng đời hỗ trợ có người tiếp nhận.

## 15. Nguồn và điểm còn phải chốt

- Nền tảng dự án: [firmware hiện tại](../firmware/HealthRawDirect/README.md), [lịch/nhắc đo](LICH_DO_VA_THONG_BAO.md), `iot_lab/backend/services/alerts.py`, `iot_lab/backend/data/storage.py`.
- [Telegram Bot API](https://core.telegram.org/bots/api): phương thức gửi tin/vị trí và xử lý callback.
- [GPS.gov — Accuracy](https://archive.gps.gov/systems/gps/performance/accuracy/): ảnh hưởng vật cản và môi trường trong nhà.
- [Zalo For Developers — mã lỗi và điều kiện API](https://stc-developers.zdn.vn/docs/v2/official-account/phu-luc/ma-loi): cần dùng phiên bản API và quyền phù hợp, kiểm tra lại tài liệu khi tích hợp.

Trước mua linh kiện cần chốt: dùng trong nhà hay ngoài trời; có cần chạy độc lập điện thoại không; model GNSS/modem; nguồn pin; ngân sách; tài khoản nhận tin. Tài liệu chưa đưa giá vì chưa có cấu hình phần cứng được chọn.
