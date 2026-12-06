# Đề xuất nhóm 2: Trợ lý đánh giá sức khỏe ban đầu tại nhà

Ngày lập: 18/11/2026. Nhân sự: 2 người.

Đây là thiết kế phát triển từ Signal Lab hiện tại, chưa phải chức năng đã triển khai. “Bác sĩ tại gia” là ý tưởng trải nghiệm sản phẩm; tên học thuật đề xuất là **Hệ thống hỗ trợ đánh giá sức khỏe ban đầu dựa trên triệu chứng, chỉ số sinh lý và hồ sơ cá nhân**.

## 1. Mục tiêu

Một thiết bị đo dùng chung trong gia đình, mỗi người có hồ sơ riêng. Khi cần đánh giá sức khỏe, người dùng chọn mình, khai triệu chứng, trả lời câu hỏi bổ sung, đo chỉ số và nhận bản tóm tắt có giải thích để theo dõi hoặc trao đổi với nhân viên y tế.

Giá trị nằm ở việc ghép **đúng người — đúng triệu chứng — đúng phiên đo — đúng diễn biến**, thay vì chỉ hiển thị ba con số hoặc trả về tên bệnh từ vài ô lựa chọn.

Đầu ra gồm thông tin cần chú ý, dữ liệu còn thiếu và hướng xử trí ban đầu theo quy tắc được rà soát. Không tự kê đơn hay khẳng định bệnh từ dữ liệu nguyên mẫu.

## 2. Nền tảng đã làm và phần còn thiếu

| Hiện có trong dự án | Kế thừa | Phần phát triển mới |
|---|---|---|
| MAX30102 thu IR/RED | Pipeline thu và gửi raw | Ghép lượt đo với người và lần đánh giá |
| GY-906/MLX90614 | Nhiệt độ vật thể và môi trường | Hiển thị đúng loại nhiệt độ; không suy ra sốt |
| 1.500 cặp mẫu, danh định 100 Hz | Một phiên khoảng 15 giây, 30 gói × 50 cặp | Điều phối nhiều lượt đo của nhiều người |
| MQTT/TLS, flash và ACK | Gửi lại an toàn khi mất mạng | Metadata người/lần đánh giá có định danh bền vững |
| `physiology.py` | Ước tính nhịp mạch/SpO₂, cổng chất lượng | Dùng kết quả có provenance, không sửa cổng để ép ra số |
| Streamlit 4 tab | Khung giao diện và biểu đồ | Luồng đánh giá, hồ sơ cá nhân, báo cáo |
| Lịch đo/thông báo | Worker và lưu lịch sử | Lịch cá nhân, chỉ số và diễn biến theo người |

Hiện dữ liệu chủ yếu định danh bằng `device_id/session_id`; chưa có patient ID, assessment ID, bảng triệu chứng, bộ hỏi thích ứng hay bộ quy tắc đánh giá chuyên biệt. Cảnh báo vượt ngưỡng hiện tại không tương đương hệ thống đánh giá lâm sàng.

## 3. Phần cứng: bỏ MPU/GNSS được, nhưng phải sửa firmware

Bản để bàn dùng ESP32 + MAX30102 + MLX90614; không cần GNSS vì không giải quyết định vị. MPU cũng không bắt buộc nếu không làm phát hiện ngã/chuyển động.

Tuy nhiên `HealthRawDirect.ino` hiện chỉ bắt đầu thu khi có điều kiện `mpuHealthy.load()`, và đường lỗi chuyển động có thể làm hủy phiên. Không thể tháo MPU rồi dùng nguyên firmware hiện tại.

Đề xuất tạo cấu hình build `HOME_ASSESSMENT` tách khỏi `WEARABLE_EMERGENCY`:

- Bản tại nhà không khởi tạo/chờ MPU và không chạy bộ phát hiện ngã.
- Điều kiện đo dựa trên cảm biến đo cần thiết, tiếp xúc ngón tay, trạng thái flash và yêu cầu đo hợp lệ.
- Rà soát mọi nhánh phụ thuộc MPU, không chỉ xóa một điều kiện ở loop.
- Giữ kiểm tra gap/FIFO/clipping/tính liên tục PPG, không giả dữ liệu MPU khỏe.
- Quy định rõ nút trên bản tại nhà: bắt đầu/hủy đo; tránh giữ tên SOS cho nút đã đổi ý nghĩa.
- Bản wearable của nhóm 1 vẫn giữ MPU và SOS như hiện tại.

Không nhân đôi toàn bộ firmware rồi sửa tùy ý. Tách phần thu mẫu/lưu/gửi dùng chung và phần hành vi theo cấu hình; kiểm tra biên dịch cả hai bản khi thay phần dùng chung.

## 4. Phạm vi cho hai người

### Bắt buộc

1. Nhiều hồ sơ người dùng trên một thiết bị.
2. Tạo một lần đánh giá độc lập, lưu triệu chứng và hoàn cảnh.
3. Bảng hỏi theo nhánh, có câu trả lời “không biết”.
4. Bắt đầu và ghép phiên đo đúng lần đánh giá.
5. Kiểm tra chất lượng, nhận biết thiếu chỉ số và hỗ trợ đo lại.
6. Bộ quy tắc có phiên bản, lý do và nguồn tham khảo.
7. Dòng thời gian theo người và phiếu tóm tắt tải xuống.

### Giới hạn phiên bản đầu

Thiết kế dữ liệu có thể mở rộng, nhưng bộ quy tắc đầu tiên chỉ cho người trưởng thành từ 18 tuổi trong phạm vi đã được rà soát. Chọn một luồng đầy đủ trước, đề xuất nhóm triệu chứng hô hấp; luồng hồi hộp là phần tiếp theo khi đủ công sức và nguồn chuyên môn.

Trẻ em, thai kỳ/hậu sản, đang dùng oxy hoặc tình trạng đặc biệt ngoài phạm vi: vẫn có thể lưu thông tin, nhưng không áp dụng máy móc kết quả tự động. Hiển thị rõ ngoài phạm vi đánh giá và hướng đến nhân viên y tế.

Không triển khai dự đoán phần trăm mắc bệnh khi chưa có dữ liệu huấn luyện/kiểm định. Không dùng mô hình ngôn ngữ tự sinh chẩn đoán hoặc lời khuyên thuốc. Nếu bổ sung AI diễn đạt sau này, chỉ cho tóm tắt dữ liệu/quy tắc đã có, giữ truy xuất nguồn.

## 5. Hành trình người dùng

### Bước 1 — Chọn người

Hiển thị tên/biệt danh, mã hồ sơ và thông tin phân biệt. Người dùng xác nhận trước khi đo. Tạo mã hồ sơ duy nhất, không dùng tên làm khóa vì có thể trùng tên.

### Bước 2 — Khai lý do cần đánh giá

Chọn nhóm triệu chứng, thời điểm bắt đầu, diễn biến tốt lên/xấu đi, mức ảnh hưởng sinh hoạt, hoàn cảnh xuất hiện và ghi chú. Không ép người dùng chọn một bệnh có sẵn.

### Bước 3 — Hỏi bổ sung theo nhánh

Ví dụ thiết kế cho nhóm hô hấp: ho, cảm giác khó thở, thời điểm xuất hiện, khi nghỉ hay hoạt động, diễn biến và triệu chứng kèm theo. Nội dung cụ thể phải dựa trên nguồn chuyên môn và được rà soát; ví dụ trong tài liệu là khung sản phẩm, chưa phải bảng phân loại đã xác nhận.

Thực hiện sàng lọc dấu hiệu cần hỗ trợ khẩn trước khi bắt đầu đo. Nếu câu trả lời khớp quy tắc khẩn đã phê duyệt, hiển thị hướng dẫn tìm hỗ trợ ngay, không yêu cầu chờ đủ dữ liệu cảm biến. Người dùng có thể thoát và liên hệ hỗ trợ ở mọi bước.

### Bước 4 — Đo

Web kiểm tra thiết bị có sẵn, đặt quyền sử dụng tạm thời cho lần đánh giá, hướng dẫn đặt ngón tay/điều kiện đo nhiệt độ. Hiển thị đang chờ, đang thu, đang gửi, đang phân tích. Không gọi MQTT ACK là đã đo xong.

### Bước 5 — Xem kết quả có giải thích

Hiển thị chỉ số, chất lượng, thông tin đáng chú ý, lý do và dữ liệu còn thiếu. Nếu thiếu chỉ số thì ghi thiếu; không thay null bằng 0, không gọi là bình thường vì chưa tìm thấy bất thường.

Các mức đầu ra dự kiến: cần hỗ trợ khẩn; cần được nhân viên y tế đánh giá; theo dõi theo hướng dẫn đã rà soát; không đủ dữ liệu/ngoài phạm vi. Tên gọi và quy tắc phân mức cần người có chuyên môn rà soát trước sử dụng thật. Không hiển thị “an toàn” chỉ từ số đo nguyên mẫu.

### Bước 6 — Lưu và xem diễn biến

Lưu lần đánh giá, liên kết các lần đo lại và cho xuất bản tóm tắt. Khi người dùng quay lại, xem được những gì thay đổi so với lần trước mà không trộn dữ liệu người khác.

## 6. Gắn đúng phiên đo: công việc kỹ thuật quan trọng nhất

Không được chọn “phiên mới nhất của thiết bị” rồi mặc định đó là người vừa bấm đo. Dữ liệu offline có thể gửi lại sau, hoặc người khác đang dùng thiết bị.

Đề xuất hợp đồng:

1. Backend tạo `assessment_id` và `request_id`, khóa thiết bị bằng lease có thời hạn.
2. Gửi `measurement_request` trên topic mới `iot/<device>/measurement_control`, có ID và hạn dùng, không retain.
3. ESP32 xác minh yêu cầu, tạo `session_id` và lưu ánh xạ request/session trước khi bắt đầu thu.
4. ESP32 gửi trạng thái trên `iot/<device>/measurement_status`: accepted/busy/rejected/acquiring/uploading/complete/failed; accepted chưa có nghĩa là có kết quả.
5. Backend lưu ánh xạ device/session/request/assessment. Chỉ complete khi đủ raw và phân tích xong; trạng thái thiết bị complete đơn lẻ không thay thế kiểm tra đủ dữ liệu.
6. Yêu cầu gửi lại cùng request ID phải trả trạng thái cũ, không tạo lượt đo mới. Lease hết hạn hay web đóng không được gán một phiên đang chạy sang người mới.

Thiết bị chỉ cần biết mã opaque, không cần tên hay bệnh sử. Đề xuất giữ layout nhị phân `RawSession` hiện tại (12.632 byte, version 1), lưu metadata request/session trong manifest riêng có version và checksum, có chính sách khôi phục khi reset giữa ghi manifest và ghi raw. Không thay struct trực tiếp vì có phiên tồn flash.

`model.validate()` hiện không giữ patient/request/assessment tùy ý từ raw; vì vậy metadata phải có đường nhận/lưu rõ ràng. Khi status mất, thiết bị phải gửi lại hoặc backend có cơ chế đối soát, không suy bằng giờ nhận.

Khi không có mạng, bản đầu có thể chỉ cho phép đo không gán người và chờ xác nhận sau; không tự hoàn tất đánh giá từ dữ liệu chưa đối soát. Phiên khởi động theo hành vi cũ cũng phải ghi “chưa gán”, không tự gắn vào hồ sơ đang mở.

Lời nhắc đo `control/control_ack` đang có chỉ phát còi. Không tái sử dụng ngầm thành lệnh bắt đầu đo; giữ nguyên ngữ nghĩa và ACL cũ.

## 7. Hồ sơ dữ liệu đề xuất

| Collection | Trường/nội dung chính |
|---|---|
| `patients` | ID, tên hiển thị, năm/ngày sinh khi cần, thông tin nền liên quan, phạm vi đồng ý |
| `assessments` | patient ID, triệu chứng, câu trả lời, thời gian, phiên bản bảng hỏi, trạng thái |
| `measurement_requests` | request ID, assessment ID, thiết bị, lease, hạn dùng, trạng thái |
| `session_assignments` | unique device/session ID, request ID, assessment ID, thời điểm và nguồn xác nhận |
| `assessment_results` | chỉ số, chất lượng, calibration status, rule IDs, lý do, dữ liệu thiếu và version |
| `assessment_audit` | lịch sử chỉnh hồ sơ, sửa gán nhầm và người thực hiện |

Giữ raw là bằng chứng gốc, không sửa raw để đổi người. Sửa gán nhầm cần quyền, lý do và audit; kết quả cũ bị đánh dấu cần tính lại. Một assessment có nhiều lượt đo lại, giữ được toàn bộ lịch sử thay vì ghi đè kết quả thất bại.

Thời gian UTC trong lưu trữ, UTC+7 trên giao diện. Tách `measured_at`, `received_at`, `reported_symptom_onset`; nếu không biết giờ đo thật thì ghi chưa xác minh. Firmware hiện chưa có giờ đo tuyệt đối đáng tin cậy cho mọi phiên offline, nên đây là phần cần bổ sung chứ không phải dữ liệu đã sẵn có.

## 8. Logic đánh giá có thể kiểm tra

Thứ tự đề xuất:

1. Kiểm tra phạm vi đối tượng và dữ liệu khai báo.
2. Sàng lọc dấu hiệu khẩn từ triệu chứng theo quy tắc đã rà soát.
3. Kiểm tra đủ phiên, chất lượng, độ mới và trạng thái hiệu chuẩn từng chỉ số.
4. Đối chiếu triệu chứng với dữ liệu đo đủ điều kiện sử dụng.
5. Bổ sung diễn biến cá nhân nếu đủ lịch sử tương đương.
6. Xuất nhận xét kèm lý do và thiếu sót; không để số đo có vẻ bình thường hạ mức khẩn từ triệu chứng.

Mỗi quy tắc lưu: `rule_id`, version, đối tượng áp dụng, điều kiện, trường còn thiếu, mức đầu ra, câu giải thích, nguồn, ngày rà soát và người rà soát. Quy tắc chưa được rà soát chỉ dùng bộ dữ liệu minh họa, không giới thiệu là tư vấn đã kiểm chứng.

Ví dụ đầu ra minh họa, không phải chẩn đoán:

> Bạn ghi nhận triệu chứng tăng so với lần trước. Phiên đo này chưa có SpO₂ đủ điều kiện sử dụng; hệ thống không thể dùng số đo để giảm mức chú ý từ triệu chứng. Các câu trả lời và kết quả đo được lưu trong phiếu tóm tắt để trao đổi với nhân viên y tế.

Đánh giá từ xa cần quan tâm mức độ triệu chứng và tốc độ diễn biến; tham khảo [NICE NG237](https://www.nice.org.uk/guidance/ng237/chapter/Recommendations). Hướng dẫn này thuộc phạm vi nhiễm trùng hô hấp nghi ngờ, không phải căn cứ cho toàn bộ các bệnh hoặc mọi nhóm người.

## 9. Giới hạn cảm biến cần thể hiện trong sản phẩm

### MAX30102

Giữ `physiology.py` và cổng chất lượng hiện tại. `spo2_valid` chỉ cho biết đạt điều kiện kỹ thuật, không khẳng định độ chính xác lâm sàng; code hiện giữ `calibration_status=unvalidated` và `clinical_level=null`.

Trong phiên bản nguyên mẫu, SpO₂ hiển thị là ước tính nghiên cứu và không được dùng để trấn an hay đưa ra quyết định điều trị. Chưa sao chép nhãn màu/ngưỡng nghiên cứu hiện có thành quy tắc y khoa tự động. Muốn nâng phạm vi sử dụng cần đối chiếu tham chiếu, đánh giá sai số, tỷ lệ từ chối và rà soát chuyên môn. FDA lưu ý pulse oximeter có nguy cơ sai số trong một số điều kiện: [FDA](https://www.fda.gov/medical-devices/products-and-medical-procedures/pulse-oximeters).

Nhịp mạch PPG không phải ECG, không kết luận rối loạn nhịp từ phiên ngắn này. Việc mất đỉnh hoặc dao động có thể do nhiễu hoặc sinh lý, chưa đủ để gọi tên nguyên nhân.

### MLX90614

Hiện là nhiệt độ bề mặt/vật thể. Không cộng offset tùy ý thành thân nhiệt, không áp ngưỡng sốt lên số đo đang có. Có thể bổ sung trường nhập tay từ nhiệt kế dùng đo thân nhiệt, ghi nguồn/đơn vị/thời gian và không trộn với MLX90614. Đây là lựa chọn tăng tính thực tế mà chưa cần mua module mới.

### Thiếu chỉ số khác

Không có huyết áp, nhịp thở đã kiểm chứng hoặc ECG. Không tính đủ NEWS2 hay bộ điểm yêu cầu các dữ liệu chưa đo. Không suy huyết áp từ PPG nếu chưa có phương pháp được xác thực.

## 10. Phân tích diễn biến cá nhân

Giai đoạn đầu làm biểu đồ lịch sử kèm triệu chứng và hoàn cảnh, so sánh với lần trước. Giai đoạn sau mới làm mức nền từ các phiên đạt chất lượng ở điều kiện tương đương, dùng thống kê bền vững như trung vị/IQR và công bố số phiên sử dụng.

Không đủ phiên thì ghi chưa đủ mức nền. Không cập nhật mức nền tự động bằng mọi dữ liệu lúc người dùng đang có triệu chứng vì có thể làm “bình thường hóa” diễn biến xấu. Mức nền là ngữ cảnh bổ sung, không thay ngưỡng/quy tắc đã rà soát và không chứng minh cảm biến chính xác.

## 11. Giao diện và bản tóm tắt

Đề xuất thêm mục Hồ sơ gia đình và Đánh giá sức khỏe; vẫn giữ các tab kỹ thuật hiện có. Luồng đánh giá hiển thị từng bước, nút quay lại, hủy và cảnh báo ngoài phạm vi.

Phiếu HTML in được hoặc tải xuống trong bản đầu gồm: người được đánh giá; thời gian; lý do; triệu chứng; câu trả lời quan trọng; kết quả có đơn vị và chất lượng; nguồn số đo; diễn biến; lý do mức chú ý; dữ liệu thiếu; phiên bản quy tắc và ghi chú giới hạn. PDF là mở rộng, không cần chặn nghiệm thu vì chưa làm xuất PDF.

Không đặt token, raw JSON hay công thức xử lý tín hiệu trong luồng người dùng. Vẫn cho tải dữ liệu kỹ thuật ở tab Dữ liệu để nhóm nghiên cứu kiểm tra.

## 12. Chia việc và kế hoạch dự kiến

| Mốc | Người 1: hồ sơ/bảng hỏi/quy tắc | Người 2: firmware/pipeline/giao diện kết quả |
|---|---|---|
| Tuần 1 | Chốt một nhóm triệu chứng, nguồn, mô hình patient/assessment | Tách cấu hình không MPU, thiết kế request/session |
| Tuần 2 | Form hồ sơ, hỏi theo nhánh, bộ quy tắc có version | Lệnh đo, manifest, chống lặp, lưu ánh xạ |
| Tuần 3 | Lý do kết quả, thiếu dữ liệu, audit và lịch sử | Ghép phân tích, đo lại, biểu đồ và phiếu tóm tắt |
| Tuần 4 | Rà soát nội dung và bộ ca kiểm thử | Test nhiều người/offline/reset, demo và báo cáo |

Lịch trên là dự kiến cho bản tối thiểu; luồng triệu chứng thứ hai, hiệu chuẩn và AI không tính vào cam kết 4 tuần. Hai người cùng thống nhất hợp đồng dữ liệu và kiểm thử gán đúng người từ tuần đầu.

## 13. Kiểm thử và tiêu chí nghiệm thu

| Ca kiểm thử | Kết quả cần đạt |
|---|---|
| Hai người dùng lần lượt cùng ESP32 | Không trộn lịch sử hoặc kết quả |
| Hai trình duyệt cùng yêu cầu đo | Một yêu cầu được chấp nhận; yêu cầu còn lại báo bận |
| MQTT gửi lại request | Không tạo thêm phiên đo |
| Phiên offline cũ về trong lúc người mới đo | Không tự gán cho người mới |
| Reset giữa tạo manifest và thu/gửi raw | Khôi phục hoặc đánh dấu chưa gán; không đoán ánh xạ |
| Tín hiệu kém hoặc thiếu gói | Không sinh chỉ số giả; cho đo lại và giữ lượt lỗi |
| Có dấu hiệu khẩn từ bảng hỏi | Hiển thị xử trí ngay, không chờ hoàn tất đo |
| Số đo có vẻ bình thường nhưng triệu chứng đáng lo | Không tự hạ mức cần chú ý |
| Thiếu câu trả lời/không biết | Ghi rõ dữ liệu thiếu; không mặc định “không có” |
| Người ngoài phạm vi | Không áp quy tắc người trưởng thành thông thường |
| Chỉ có nhiệt độ MLX | Không kết luận sốt hoặc thân nhiệt bình thường |
| Sửa gán nhầm | Có audit, đánh dấu kết quả phải tính lại |

Bộ ca quy tắc cần được người có chuyên môn rà soát hoặc ghi rõ chưa được rà soát. Test phần mềm chỉ chứng minh thực thi đúng quy tắc đã viết, không chứng minh quy tắc đúng y khoa. Đối chiếu thiết bị tham chiếu là một hạng mục nghiên cứu riêng; không suy độ chính xác từ waveform tổng hợp.

Không thử bằng cách yêu cầu người dùng gây khó thở, giảm oxy hoặc tự tạo tình trạng nguy hiểm. Dùng dữ liệu mô phỏng có nhãn cho tình huống hiếm/nguy cấp.

## 14. Bảo vệ hồ sơ và giữ lịch sử

Hồ sơ sức khỏe cần quyền truy cập theo người/hộ gia đình; chọn tên trên dropdown không phải xác thực. Tài khoản MongoDB chỉ đọc hiện tại không đủ để tạo hồ sơ, ghi triệu chứng hay sửa ánh xạ. Quyền ghi cần được giới hạn đúng collection, không cấp toàn DB chỉ để tiện demo.

Raw hiện có TTL mặc định khoảng 7 ngày trong lớp lưu trữ. Nếu cần diễn biến dài hạn, phải chốt thời gian lưu kết quả/assessment riêng và thông báo khi raw gốc đã hết hạn; không hứa xem lại sóng nhiều tháng khi chưa thay chính sách lưu. Giữ version thuật toán và trạng thái hiệu chuẩn trong bản tóm tắt để vẫn hiểu kết quả sau này.

Không đưa hồ sơ thật vào repository hay dữ liệu demo. Có chức năng sửa/xóa theo quyền và chính sách lưu; nếu xuất báo cáo phải xác nhận đúng người trước khi tải.

## 15. Kịch bản demo và đóng góp mới

1. Tạo hai hồ sơ A/B.
2. A khai triệu chứng, hệ thống hỏi bổ sung và bắt đầu đo.
3. Phiên đầu tín hiệu kém → không kết luận, yêu cầu đo lại.
4. Phiên tiếp theo đủ dữ liệu → kết quả có giải thích và phiếu tóm tắt.
5. B đo trên cùng thiết bị → lịch sử tách riêng.
6. Phát lại một phiên cũ → không gán nhầm cho B.
7. Dùng hồ sơ mô phỏng có dấu hiệu khẩn → hướng dẫn tìm hỗ trợ ngay trước lượt đo.

Đóng góp mới: quản lý nhiều người; quy trình hỏi triệu chứng thích ứng; liên kết đo có định danh; đánh giá có lý do và nguồn; lịch sử phục vụ trao đổi khi khám. Không trình bày như đã chẩn đoán bệnh tự động.

## 16. Nguồn và quyết định cần chốt

- Nội bộ: [phân tích chỉ số và giới hạn](../iot_lab/ANALYSIS.md), [khảo sát thuật toán](THUAT_TOAN_BPM_SPO2_VA_NGUONG_THAM_KHAO.md), [firmware](../firmware/HealthRawDirect/README.md), `iot_lab/{model.py,physiology.py,monitoring.py,storage.py}` và `FirmwareTypes.h`.
- [NICE NG237](https://www.nice.org.uk/guidance/ng237/chapter/Recommendations): tham khảo thiết kế đánh giá triệu chứng hô hấp và chuyển khám; cần điều chỉnh phạm vi, không sao chép sang mọi bệnh.
- [FDA — Pulse Oximeters](https://www.fda.gov/medical-devices/products-and-medical-procedures/pulse-oximeters): giới hạn và nguy cơ sai số SpO₂.

Cần chốt trước triển khai: nhóm triệu chứng đầu tiên; ai rà soát bảng hỏi/quy tắc; cách xác thực trong gia đình; có dùng nhiệt kế tham chiếu không; thời gian lưu hồ sơ; quyền bắt đầu đo và cách xử lý phiên chưa gán người.
