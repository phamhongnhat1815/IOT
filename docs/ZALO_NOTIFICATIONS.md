# Kênh thông báo Zalo — 05/12/2026

Backend có kênh gửi độc lập qua API chính thức Zalo Bot. Không sửa collector, firmware, thuật toán/cổng chất lượng hay kênh Expo Push. Đọc `alert_states` (SOS/nghi ngã) và `notifications` (đến giờ/bỏ lịch/vượt ngưỡng) do luồng hiện có tạo. Không tự tính ngưỡng lại.

## Cấu hình ban đầu

Thêm các biến từ `iot_lab/zalo.env.example` vào **file .env đang có**, không thay cả file. Token nằm ở backend, không đưa vào APK/Git hoặc ảnh chụp. Cần cài môi trường `iot_lab/requirements-mobile.txt` hiện có (httpx/pymongo/python-dotenv), không có dependency Zalo ngoài.

1. Tạo bot theo [tài liệu chính thức](https://bot.zapps.me/docs/create-bot/), đặt token vào `ZALO_BOT_TOKEN`.
2. Trong PowerShell ở `iot_lab`, chạy `./run_zalo_setup.bat`; lúc đang chờ, nhắn một tin cho bot. `getMe` kiểm tra token; `getUpdates` đọc tin riêng. Mã 408 là không có tin mới trong cửa sổ chờ, không phải token sai. Không tự xóa webhook: long polling và webhook loại trừ nhau. Đây là công cụ setup/development, không phải listener production.
3. Chọn đúng người gửi, đặt `ZALO_CHAT_ID`; đặt `ZALO_DEVICES` là danh sách ID thiết bị được quản trị viên cho phép, ngăn cách dấu phẩy. Không tự đăng ký người lạ nhắn cho bot. Không tự chọn chat nhóm/bot. Giữ `ZALO_ENABLED=false` trước khi kiểm chứng người nhận.
4. Chạy `./run_zalo_test.bat`: **lệnh này chủ động gửi một tin thử** tới chat đã cấu hình. Nội dung ghi rõ THỬ NGHIỆM, không giả sự kiện sức khỏe. Chỉ khi thấy tin ở đúng Zalo của mình mới tiếp tục.
5. Đặt `ZALO_ENABLED=true`, chạy `./run_zalo_notifications.bat` và để tiến trình chạy song song collector. Không phụ thuộc việc mở Streamlit/app. Đây là tiến trình trên máy backend: tắt máy/dừng worker thì không gửi; muốn vận hành liên tục cần máy chủ chạy liên tục.

## Phạm vi và trạng thái

- Hỗ trợ nhiều người nhận qua mã mời một lần; thiết bị được phép do quản trị viên cấp. Chưa có nút liên kết Zalo trong app, chưa sửa giao diện/APK. Xem phần đăng ký và báo cáo hằng ngày ở cuối tài liệu.
- Chỉ tự xếp hàng sự kiện cảnh báo mới từ lúc worker khởi động/đăng ký; không phát lại cảnh báo cũ khi bật worker hoặc cấp quyền cho người mới. Job cảnh báo lưu trong `zalo_jobs`, có hạn gửi 15 phút hoặc `expires_at` của lời nhắc. Báo cáo hằng ngày có cửa sổ gửi riêng bên dưới. Job dọn sau 30 ngày.
- Khóa chống trùng: người nhận + loại nguồn + thiết bị + ID nguồn. Claim job nguyên tử. Hủy job nếu thông báo đã đọc/hủy/hết hạn, sự cố đã hết active/đã kết thúc hỗ trợ hoặc thiết bị bị rút quyền trước lúc gửi. Không đổi trạng thái đọc của app hoặc gửi lệnh tắt còi.
- Không gửi số đo sức khỏe chi tiết vào Zalo; chỉ loại sự kiện, ID thiết bị, thời gian máy chủ nhận UTC+7 và đề nghị kiểm tra.
- `provider_accepted` nghĩa là Zalo API trả `ok` và `message_id`, **không chứng minh người nhận đã đọc/nghe hoặc đã đo**.
- `pending/retry/sending/provider_accepted/failed/unknown/cancelled/expired` lưu ở MongoDB. Retry chỉ khi kết nối chưa thiết lập, tối đa 5 lần. Timeout sau khi gửi hoặc crash đang gửi chuyển `unknown`, **không tự phát lại** vì API không cung cấp idempotency trong tài liệu đã kiểm tra. Không hứa hẹn exactly-once hay giao tin chắc chắn. Trường hợp `unknown` cần kiểm tra Zalo trước khi quản trị viên xử lý lại.
- Phản hồi lỗi chỉ ghi trạng thái/mã lỗi, không in URL chứa token hoặc nguyên response. `httpx/httpcore` logging bị tắt cho script này. Có thể gặp lỗi quota/quyền người nhận theo chính sách Zalo; không thử dồn dập khi bị từ chối.

## Đã kiểm chứng

79 test Python đạt (11 test mới cho Zalo), chạy với MongoDB giả và HTTP/mock, không gửi tin ra ngoài. Bao gồm giữ kín token trong lỗi, hạn quyền theo thiết bị/người nhận, chống trùng, hủy theo trạng thái nguồn, expiry, retry, timeout/crash không phát lại và getUpdates 408.

Thử đọc thật: `getMe` xác thực bot thành công, `getUpdates` nhận được tin riêng từ Dominhvu. Đã lưu chat và cấu hình thiết bị `esp32-01` theo thiết bị hiện có trong MongoDB; gửi tự động vẫn tắt. Chưa thực hiện `sendMessage` thật, chưa chạy worker trên dữ liệu thật, chưa kiểm chứng nhận khi app ở nền hoặc mất mạng ngoài thực tế. Không tạo cảnh báo giả trong MongoDB sản phẩm để test.

## Tài liệu giao thức

Mẫu tin được chuẩn hóa theo từng sự kiện: tiêu đề `SIGNAL LAB | ...`, thiết bị, thời gian ghi nhận UTC+7 và hành động phù hợp. Nhắc đo không lặp câu kết luận y khoa; bỏ lịch nói rõ chưa có phiên trong khoảng chờ; vượt ngưỡng hướng người nhận xem chỉ số/ngưỡng trong app; SOS yêu cầu liên hệ người đeo; nghi ngã giữ rõ trạng thái chưa xác nhận ngã. Không bổ sung số đo chi tiết vào tin Zalo.

Thay đổi mẫu tin: 13 test riêng cho kênh Zalo đạt, gồm kiểm tra hành động theo từng loại sự kiện, thời gian UTC+7 và không khẳng định người đeo đã ngã. Không gửi SOS/ngã giả ra Zalo để kiểm thử. Khởi động lại **worker Zalo** để dùng mẫu mới cho các job tạo tiếp theo; không cần restart collector hoặc build APK. Tin đã gửi và text của job đã xếp hàng trước đó không tự đổi.

- [getUpdates](https://bot.zapps.me/docs/apis/getUpdates/) — long polling cho setup; production nhận tin dùng webhook.
- [sendMessage](https://bot.zapps.me/docs/apis/sendMessage/) — `chat_id`, `text`, kết quả `message_id`, tính hạn mức gửi.
- [Bảng mã lỗi](https://bot.zapps.me/docs/error-code/) — 408 không có update, 410 chat không hợp lệ, 422 chưa được phép gửi, 429 quota, 503 bảo trì.

Lưu ý: nút **Thử SOS** trong chế độ Minh họa chỉ thay bộ nhớ app, không ghi sự kiện backend, nên không kích hoạt worker Zalo. Dùng lệnh tin thử để kiểm tra kênh, sau đó kiểm tra sự kiện thật/luồng tích hợp trong môi trường thử riêng.

## Đăng ký nhiều người nhận bằng tin nhắn

Đặt `ZALO_REGISTRATION_ENABLED=true`, rồi khởi động lại worker Zalo. Một listener long polling riêng nhận tin và phản hồi; không chặn vòng gửi cảnh báo. Chỉ chạy một worker; không chạy `--discover` hay bot consumer khác cùng lúc. Đây là chế độ local/thử nghiệm theo tài liệu Zalo, không tự cấu hình/xóa webhook. Khi triển khai production cần endpoint webhook HTTPS công khai có xác thực `X-Bot-Api-Secret-Token`; bản này chưa triển khai webhook.

Tại thư mục dự án IOT, quản trị viên chạy:

```powershell
.\iot_lab\run_zalo_invite.bat esp32-01
```

Chương trình tạo lệnh `DANGKY <mã>` có hiệu lực 10 phút, chỉ dùng một lần. Gửi riêng lệnh đó cho người được phép; người nhận mở bot và nhắn nguyên lệnh. Không chia sẻ mã công khai. Chỉ hash được lưu trong `zalo_invites`; mã chỉ cấp các thiết bị nằm trong `ZALO_DEVICES` của quản trị viên. Nhắn hello chỉ hiện hướng dẫn, không tự cấp quyền. Hiện chưa giới hạn mã mời theo tên hiển thị (tên Zalo không phải định danh tin cậy); người giữ mã có thể đổi lấy quyền nên phải gửi riêng đúng người.

- `HUY`: dừng nhận cảnh báo/báo cáo, hủy job chưa gửi. Không thu hồi được tin đã gửi hoặc đang gửi.
- `TRANGTHAI`: xem các thiết bị đang được nhận.
- Đăng ký lại sau hủy cần mã mời mới. Tài khoản gốc trong `.env` được chuyển sang `zalo_subscribers` một lần; restart không tự bật lại nếu người nhận đã hủy.
- Quyền được kiểm tra lại trước khi gửi từng job; mỗi người có job riêng, không gửi trùng cho một người vì có hai người đăng ký.
- Tin nhóm, sender khác chat riêng, tin quá cũ, invite đã dùng/hết hạn và replay cũ không được cấp quyền. Reply không chắc chắn không tự phát lại. Nội dung thô và mã mời nguyên văn không lưu trong inbox; chỉ giữ lệnh/hash và ID để chống trùng.

## Báo cáo bước chân lúc 23:00

```env
ZALO_DAILY_ENABLED=true
ZALO_DAILY_TIME=23:00
```

Sau khi restart worker, bot gửi một bản chụp số bước của **ngày hiện tại** cho từng người nhận còn quyền, theo Asia/Bangkok (UTC+7). Chống trùng theo người nhận + thiết bị + ngày, kể cả restart. Có cửa sổ gửi bù tối đa một giờ sau giờ hẹn nhưng không qua ngày mới; nếu worker tắt cả cửa sổ thì không tự gửi lại các ngày cũ. Không phụ thuộc trình duyệt/APK nhưng máy backend phải chạy.

Báo cáo đọc trực tiếp `step_days`, cùng nguồn dữ liệu thiết bị mà API/app sử dụng. Collector lưu snapshot theo thiết bị, ngày UTC+7 và `counter_epoch`; giá trị lớn nhất trong mỗi epoch được giữ lại để chống đếm trùng khi gửi lại. Zalo cộng các epoch trong ngày, không cộng bước của ngày khác, thiết bị khác hoặc `unassigned` chưa xác định ngày. Không cần ghi thêm collection `device_daily_steps`.

```text
device_id: ID thiết bị
day: floor((UnixSeconds + 25200) / 86400)
counter_epoch: định danh bộ đếm của thiết bị
total: số nguyên không âm, tối đa 1000000
received_at: BSON datetime UTC lúc collector nhận snapshot
```

Backend kiểm tra số bước nguyên không âm và thời điểm nhận hợp lệ trong ngày, không ở tương lai. Thiếu dữ liệu hoặc có bản ghi không hợp lệ thì báo chưa có dữ liệu hợp lệ; chỉ hiển thị 0 khi thiết bị thực sự gửi 0. Tin nhắn ghi thời điểm cập nhật mới nhất, vì đây là tổng tại giờ gửi báo cáo, không bao gồm hoạt động chưa được thiết bị gửi lên hoặc phát sinh sau 23:00. Worker dùng cấu hình `MONGO_URI` và `MONGO_DB` hiện có, cần quyền đọc `step_days` cùng quyền quản lý các collection Zalo.

Kiểm tra ngày 07/12/2026: **28 test Zalo đạt** bằng MongoDB/HTTP giả, gồm snapshot qua validator và `save_steps` tới hàng đợi/gửi báo cáo, replay, tạo lại bộ đếm, ngày UTC+7, số 0, dữ liệu thiếu và quyền người nhận. Chưa kiểm chứng gửi báo cáo 23:00 với thiết bị và tài khoản thật trong lần sửa này.

Để áp dụng thay đổi, dừng worker Zalo cũ và chạy lại **một** worker bằng `.\iot_lab\run_zalo_notifications.bat`. Giữ `ZALO_ENABLED=true`, `ZALO_DAILY_ENABLED=true`, `ZALO_DAILY_TIME=23:00` trong `.env`. Không cần build lại APK. Collector và worker phải dùng cùng cơ sở dữ liệu; máy backend phải hoạt động và kết nối mạng trong cửa sổ gửi.
