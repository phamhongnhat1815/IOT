# SIGNAL LAB — Hệ thống IoT thu thập và phân tích tín hiệu PPG, nhiệt độ

**Bản đọc thuyết trình dựa trên 12 slide, có bổ sung phần ứng dụng ở đầu.**

- Học viện Công nghệ Bưu chính Viễn thông, Khoa Công nghệ thông tin 1.
- Học phần: IoT và ứng dụng — INT14149.
- Giảng viên hướng dẫn: TS. Nguyễn Tài Tuyên.
- Thời gian: Hà Nội, tháng 11/2026.
- Công nghệ chính: ESP32, MQTT qua TLS, Python Collector, MongoDB và Streamlit.

## Phần mở đầu bổ sung: Ứng dụng thực tế và ý tưởng vòng cổ cho người cao tuổi

Kính thưa thầy và các bạn, trước khi đi vào chi tiết kỹ thuật, nhóm em xin giới thiệu một hướng ứng dụng thực tế của đề tài: phát triển thiết bị thành một chiếc vòng cổ hỗ trợ theo dõi người cao tuổi.

Trong sinh hoạt hằng ngày, đặc biệt khi người cao tuổi ở nhà một mình, người thân khó có thể theo dõi thường xuyên. Khi xảy ra một tình huống như té ngã hoặc cần trợ giúp, việc gửi thông tin kịp thời đến người chăm sóc là mục tiêu mà nhóm muốn hướng tới.

Từ nguyên mẫu hiện tại, nhóm định hướng thu gọn phần cứng thành một thiết bị đeo ở cổ, có thể hỗ trợ các chức năng sau:

- **Cảnh báo nghi ngã:** sử dụng cảm biến chuyển động để nhận biết chuỗi chuyển động bất thường. Thiết bị cho người đeo một khoảng thời gian để hủy nếu nhận diện nhầm, sau đó phát cảnh báo và gửi sự kiện về hệ thống.
- **Thu thập dữ liệu phục vụ theo dõi sức khỏe:** ghi nhận tín hiệu PPG và nhiệt độ theo từng phiên. Từ tín hiệu đủ chất lượng, hệ thống có thể ước tính nhịp tim và SpO₂ để người chăm sóc xem lại diễn biến.
- **Nút khẩn cấp SOS:** người đeo có thể chủ động bấm nút khi cần hỗ trợ, kể cả khi hệ thống chưa nhận diện được tình huống bất thường.
- **Theo dõi từ xa:** người thân hoặc người chăm sóc có thể xem các phiên đo và sự kiện cảnh báo trên giao diện web. Các kênh gửi thông báo trực tiếp đến điện thoại có thể được bổ sung ở giai đoạn tiếp theo.
- **Nhắc đo theo lịch:** hệ thống phát lời nhắc bằng còi để hỗ trợ duy trì việc đo định kỳ.

Ví dụ, khi người đeo bị nghi ngờ té ngã, thiết bị sẽ chờ trong khoảng thời gian cho phép hủy. Nếu người dùng không hủy, thiết bị bật còi và ghi nhận sự kiện để hệ thống theo dõi. Trong trường hợp người đeo cảm thấy cần giúp đỡ nhưng không bị ngã, họ vẫn có thể dùng nút SOS để chủ động báo động.

Để thực hiện ý tưởng này, nhóm cần tiếp tục hoàn thiện kích thước, pin, cách đeo và kết nối khi sử dụng thực tế. Đặc biệt, phần cảm biến PPG cần vị trí tiếp xúc phù hợp với da. Việc đeo thiết bị ở cổ không tự bảo đảm đo được PPG ổn định, nên thiết kế có thể cần một điểm đo riêng để người dùng đặt ngón tay khi bắt đầu phiên.

**Đây là hướng ứng dụng đề xuất.** Nguyên mẫu hiện tại vẫn đo theo phiên và cần RESET để bắt đầu đo. SpO₂ chưa được hiệu chuẩn, độ chính xác các chỉ số và khả năng phát hiện ngã cần được đánh giá thêm trước khi sử dụng để hỗ trợ chăm sóc thực tế.

Từ ý tưởng đó, phần tiếp theo trình bày cách hệ thống hiện tại thu thập, lưu trữ, truyền và phân tích dữ liệu.

## 1. Giới thiệu đề tài

Đề tài của nhóm là “Hệ thống IoT thu thập và phân tích tín hiệu”, với tên gọi Signal Lab. Hệ thống tập trung vào tín hiệu PPG và nhiệt độ, đồng thời tích hợp giám sát chuyển động và nút SOS.

Mục tiêu là xây dựng một luồng xử lý hoàn chỉnh: thu tín hiệu tại thiết bị, truyền về máy chủ, lưu trữ dữ liệu và cung cấp giao diện để xem lại, phân tích theo từng phiên đo.

## 2. Bài toán, mục tiêu và phạm vi

Bài toán đặt ra là đưa tín hiệu từ thiết bị thành dữ liệu có thể lưu giữ và xem lại, thay vì chỉ hiển thị tại thời điểm đo.

Hệ thống thu PPG và nhiệt độ theo từng phiên. Trong quá trình hoạt động, thiết bị vẫn giám sát cảm biến chuyển động MPU và nút SOS. Phiên đo cùng các sự kiện được lưu lại để có thể gửi tiếp khi kết nối bị gián đoạn.

Trên giao diện web, người dùng có thể đặt lịch, theo dõi lời nhắc và xem cảnh báo. Theo nội dung báo cáo, nguyên mẫu đã được thử nghiệm trên người thật. Tuy nhiên, nhóm vẫn cần đánh giá thêm độ chính xác của các chỉ số và khả năng phát hiện ngã.

## 3. Kiến trúc toàn hệ thống

Hệ thống gồm năm thành phần chính:

1. **ESP32:** kết nối cảm biến, thu dữ liệu, xử lý sự kiện và lưu dữ liệu cục bộ bằng LittleFS hoặc NVS tùy loại dữ liệu.
2. **MQTT qua TLS:** truyền dữ liệu và lệnh giữa thiết bị với phía máy chủ.
3. **Collector viết bằng Python:** nhận dữ liệu, kiểm tra, lưu vào cơ sở dữ liệu và gửi xác nhận.
4. **MongoDB:** lưu dữ liệu gốc và thông tin cảnh báo.
5. **Streamlit:** cung cấp giao diện xem phiên đo, lịch đo, thông báo và dữ liệu.

Nguyên tắc quan trọng là Collector chỉ gửi ACK sau khi đã lưu dữ liệu. ACK là thông điệp xác nhận để thiết bị biết gói dữ liệu đã được phía máy chủ tiếp nhận và lưu lại.

Collector chạy nền, đồng thời kiểm tra lịch đo, thông báo và ngưỡng theo chu kỳ 15 giây. Vì vậy, các luồng xử lý nền vẫn hoạt động khi người dùng đóng giao diện web.

## 4. Phần cứng và kết nối

ESP32 kết nối với các cảm biến qua bus I²C, sử dụng SDA ở GPIO 21, SCL ở GPIO 22 và tốc độ 100 kHz.

| Thành phần | Vai trò và cấu hình |
| --- | --- |
| MAX30102 | Thu tín hiệu RED và IR, địa chỉ I²C `0x57` |
| GY-906 / MLX90614 | Đo nhiệt độ, địa chỉ I²C `0x5A` |
| MPU | Đo gia tốc và tốc độ góc, địa chỉ I²C `0x68` |
| Nút SOS | GPIO 33, nối GND và sử dụng điện trở kéo lên nội bộ |
| Còi | GPIO 25, hoạt động ở mức LOW, dùng cho báo động và nhắc đo |
| LED đỏ | GPIO 26, bật ở mức HIGH |
| LED xanh lá | GPIO 27, bật ở mức HIGH |
| LED xanh lam | GPIO 32, bật ở mức HIGH |

Các cảm biến cung cấp dữ liệu đo và chuyển động. Nút SOS cho phép người dùng chủ động báo động, còn còi và LED phản hồi trạng thái ngay trên thiết bị.

## 5. Vòng đời và dữ liệu của một phiên đo

Mỗi lần RESET, thiết bị thực hiện một phiên gồm 1.500 cặp mẫu RED/IR với tần số danh định 100 Hz. Thời gian thu tương ứng khoảng 15 giây. Dữ liệu được chia thành 30 gói, mỗi gói chứa 50 cặp mẫu. Nhiệt độ được lấy mẫu khoảng 1 Hz.

Sau khi khởi động, thiết bị giám sát và kết nối, sau đó ưu tiên gửi dữ liệu còn tồn đọng. Nếu dữ liệu cũ chưa gửi xong, thiết bị chưa bắt đầu phiên đo mới.

Sau khi thu xong, thiết bị lưu phiên rồi truyền dữ liệu. Thiết bị giữ phiên cho đến khi nhận đủ ACK. Nếu quá trình gửi chưa hoàn tất, thiết bị tự thử lại và vẫn tiếp tục giám sát.

Đo xong, thiết bị chuyển sang giám sát liên tục và không sử dụng deep sleep. Khi có SOS, nghi ngã hoặc lỗi MPU, xử lý báo động được ưu tiên. Phiên đang đo dở trong RAM sẽ bị hủy.

Một điểm cần lưu ý khi sử dụng là lời nhắc chỉ phát còi. Người dùng vẫn phải RESET để bắt đầu đo, hệ thống chưa tự khởi động phiên theo lịch.

## 6. Phát hiện nghi ngã và thao tác SOS

MPU lấy mẫu với tần số danh định 100 Hz. Thuật toán phát hiện nghi ngã dựa trên một chuỗi điều kiện: theo dõi chuyển động, nhận biết va chạm trong cửa sổ thời gian, sau đó xem xét thay đổi hướng hoặc quay cùng trạng thái gần như đứng yên.

Khi các điều kiện phù hợp, thiết bị chuyển sang trạng thái nghi ngã và chờ người dùng hủy trong 6 giây. Trong thời gian này, LED đỏ sáng. Nếu hết thời gian mà người dùng không hủy, thiết bị mới bật còi và ghi sự kiện ở trạng thái `active`.

Nếu việc đọc MPU bị gián đoạn quá 100 ms, hệ thống đặt lại chuỗi nhận dạng. Cách xử lý này tránh nối dữ liệu mới với chuỗi dữ liệu cũ đã bị ngắt.

Với nút SOS, thao tác nhấn rồi thả tạo báo động ngay. Giữ nút trong 2 giây dùng để hủy hoặc tắt báo động.

Slide mô tả thuật toán đã được thẩm định khi đeo ở cổ. Tuy vậy, báo cáo cũng xác định khả năng phát hiện ngã vẫn cần đánh giá thêm. Vì thế, kết quả của hệ thống được trình bày là **phát hiện nghi ngã**, chưa khẳng định phát hiện chính xác mọi trường hợp.

## 7. Lưu phiên và gửi lại theo ACK

Để lưu phiên, LittleFS thực hiện theo trình tự: dữ liệu trong RAM được ghi thành tệp `.tmp`, đi qua bước CRC rồi chuyển sang tệp `.ready` để chuẩn bị gửi.

Kết nối MQTT sử dụng TLS và xác minh chứng chỉ CA cùng hostname. Gói dữ liệu gốc được gửi ở QoS 0. Độ tin cậy của việc lưu phiên được bổ sung bằng cơ chế ACK ở tầng ứng dụng.

Phía Collector xử lý theo thứ tự:

1. Kiểm tra gói và lưu vào `raw_inbox` trong MongoDB.
2. Sau khi thao tác ghi hoàn tất với `w=1, j=True`, gửi ACK ở QoS 1.
3. Tạo dữ liệu phục vụ truy vấn, hay projection, sau bước ACK.

Nếu ACK bị mất, thiết bị gửi lại gói. Khi gói có cùng định danh `identity` và cùng giá trị kiểm tra nội dung `digest`, Collector gửi lại ACK. Nếu cùng định danh nhưng khác digest, Collector từ chối gói.

Thiết bị chỉ xóa phiên sau khi nhận đủ 30 ACK khớp. Cơ chế này giúp việc xóa dữ liệu dựa trên xác nhận lưu từ máy chủ.

## 8. Lịch đo, nhắc còi và cảnh báo

Người dùng cấu hình lịch theo giờ, ngày và khoảng chờ. Collector kiểm tra lịch mỗi 15 giây và gửi lệnh nhắc qua kênh `control` ở QoS 1.

ESP32 lưu 16 ID trong NVS để hỗ trợ nhận diện lệnh đã xử lý. Mỗi lần nhắc, còi kêu tối đa 10 giây.

Trạng thái xử lý lời nhắc gồm `pending`, `published` và `confirmed`, tương ứng với đang chờ, đã phát lệnh và đã nhận xác nhận từ thiết bị.

Việc broker nhận thông điệp chưa chứng minh ESP32 đã nhận. Thông điệp `control_ack` xác nhận thiết bị nhận lời nhắc, nhưng chưa chứng minh người dùng đã nghe hoặc đã thực hiện đo.

SOS và nghi ngã có mức ưu tiên cao hơn lời nhắc. Việc xác nhận tắt báo động vẫn dựa trên cặp lệnh `command` và sự kiện `cleared` khớp nhau.

## 9. Dữ liệu gốc và phân tích tín hiệu

Trước khi phân tích, hệ thống ghép dữ liệu, loại trùng và kiểm tra khoảng trống. Nếu thiếu mẫu PPG, hệ thống không nội suy để bù vào các mẫu đã mất.

Dữ liệu gốc được giữ nguyên để đối chiếu. Các bước tiền xử lý phục vụ khảo sát gồm IQR, trung bình trượt, sai phân và chuẩn hóa Min–Max. Dữ liệu đã xử lý được lưu riêng, kèm phiên bản và hash để có thể truy lại cách xử lý.

Khi tín hiệu đủ chất lượng, hệ thống ước tính các chỉ số:

- **Nhịp tim, đơn vị BPM:** dựa trên phát hiện đỉnh và tự tương quan.
- **SpO₂:** dựa trên tỷ số AC/DC của tín hiệu RED và IR.
- **Nhiệt độ:** lấy trung vị của các mẫu hợp lệ, không trùng nhau.

SpO₂ hiện chưa được hiệu chuẩn. Chức năng Monitor chỉ cảnh báo trên các chỉ số hợp lệ. Các kết quả cần được kiểm chứng thêm về độ chính xác.

## 10. Dashboard và trải nghiệm sử dụng

Giao diện Streamlit gồm bốn tab:

| Tab | Nội dung |
| --- | --- |
| Tổng quan | Theo dõi các phiên đo và chỉ số |
| Lịch đo | Cấu hình lịch theo từng thiết bị |
| Thông báo | Xem thông báo, SOS và sự kiện nghi ngã |
| Dữ liệu | Xem và xuất dữ liệu dạng CSV hoặc JSON |

Ngưỡng cảnh báo được cấu hình riêng. Giao diện giúp người dùng theo dõi kết quả, xem lại sự kiện và lấy dữ liệu ra để phân tích thêm.

## 11. Kiểm thử và kiểm chứng

Theo nội dung slide, nhóm đã chạy lại kiểm thử tại commit `25787c0`, bao gồm phần lịch đo, nhắc còi và giao diện mới.

Quá trình kiểm chứng đi qua bốn lớp:

1. **Serial trên thiết bị:** kiểm tra dữ liệu raw, NVS và trạng thái ACK.
2. **Collector:** kiểm tra dữ liệu gốc, sự kiện và nguyên tắc lưu rồi mới ACK.
3. **MongoDB:** kiểm tra gói dữ liệu, revision, identity và digest.
4. **Dashboard:** kiểm tra phiên đo, cảnh báo, các cờ trạng thái và xác nhận tắt.

Báo cáo ghi nhận các kiểm thử tự động, tích hợp MQTT và kiểm thử UI đã đạt. Đây là kết quả được nêu trong slide, không phải kết quả chạy kiểm thử lại khi biên soạn tài liệu này.

## 12. Kết luận và hướng phát triển

Signal Lab đã xây dựng luồng thu thập, lưu giữ và phân tích dữ liệu theo phiên, đồng thời hỗ trợ giám sát chuyển động, SOS, lịch đo và nhắc còi.

Các ưu tiên tiếp theo là thử nghiệm khi mất mạng hoặc mất nguồn, hiệu chỉnh phát hiện ngã và các chỉ số, sau đó đánh giá khi vận hành thực tế.

Về ứng dụng, nhóm định hướng phát triển nguyên mẫu thành vòng cổ hỗ trợ người cao tuổi. Thiết bị có thể kết hợp cảnh báo nghi ngã, nút khẩn cấp và thu thập dữ liệu phục vụ theo dõi sức khỏe từ xa. Để đạt được mục tiêu này, nhóm cần hoàn thiện thiết kế đeo, vị trí đo, thời lượng pin và độ tin cậy của cảnh báo.

Những nội dung đó là hướng phát triển đề xuất, chưa phải kết quả đã hoàn thành của nguyên mẫu hiện tại.

Em xin cảm ơn thầy và các bạn đã lắng nghe.
