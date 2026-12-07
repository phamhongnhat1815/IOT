# Phân tích phiên IR/RED và nhiệt độ trên web

Phiên bản `ppg-v5.2-trial-cv035-no-bpm-agreement`, cập nhật 07/12/2026. Thuật toán chung trong `backend/analysis/physiology.py` được mobile API, collector Monitor và web gọi, dùng raw từ MongoDB; không yêu cầu quyền ghi Atlas và không sửa firmware. Không ghi đè raw hoặc tự lưu các ước tính vào database. Có thể tải JSON phân tích trên tab Dữ liệu thô.

## 1. Nhiệt độ: dùng trung vị, không dùng mẫu cuối hoặc lấy cực đại

Với15 lần đọc, dùng **trung vị các mẫu vật thể hợp lệ**, đếm theo `temperature_at_ms` để một phép đọc được gửi lại trong nhiều gói không bị tính nhiều lần. Chấp nhận số lần đọc thực tế của phiên, không giả thêm để đủ15.

Hiển thị thêm số mẫu, min/max, IQR và trung bình trong chi tiết. Không âm thầm bỏ các mẫu lệch bằng IQR. Trung vị giảm ảnh hưởng của vài mẫu lệch; min/max làm chúng vẫn nhìn thấy. Ví dụ14 mẫu34,2°C và một mẫu80°C: trung vị34,2°C, còn trung bình~37,25°C. Cần kiểm tra mẫu80, không kết luận nó là giá trị sinh lý thật hoặc giả chỉ từ thống kê.

Tiêu chí “dao động nhỏ” khởi đầu: ít nhất5 lần đọc hợp lệ, IQR≤0,3°C và max−min≤1°C. Đây là tiêu chí kỹ thuật do dự án đề xuất, chưa phải chuẩn y tế; cần điều chỉnh dựa trên dữ liệu kiểm chứng.

Nhiệt độ GY-906 là **nhiệt độ vật thể/bề mặt**. Median không biến nó thành thân nhiệt. Nhiệt độ môi trường được thống kê riêng, không trộn vào nhiệt độ vật thể. Chưa có hiệu chuẩn thân nhiệt nên không áp37,5/38°C hoặc ngưỡng hạ thân nhiệt lên số đo này; không cộng một offset tùy ý.

## 2. Nhịp mạch và SpO₂

Chỉ phân tích phiên đủ và liên tục; dùng Fs từ metadata. Firmware vẫn thu 15 giây/1.500 cặp ở 100 Hz. Backend yêu cầu đủ 8 giây phân tích cộng hai biên lọc 0,75 giây (khoảng 9,5 giây tổng tối thiểu); không rút ngắn cửa sổ 8 giây để lách yêu cầu này. Từ chối mẫu thiếu/chồng/không hữu hạn, ADC chạm biên hoặc đoạn phẳng≥0,2s. Các cổng chất lượng là engineering baseline, có thể từ chối cả một số phép đo sinh lý thật, cần kiểm chứng tỷ lệ từ chối.

Nhánh xử lý: detrend → Butterworth band-pass 0,5–5Hz zero-phase **một lần trên cả phiên** → loại 0,75 giây ở mỗi biên → xét cửa sổ 8 giây, bước trượt 0,5 giây → dò đỉnh hai cực tính và đối chiếu autocorrelation trong từng cửa sổ. Không lọc lại hoặc cắt tiếp hai biên của từng cửa sổ. Với phiên 15 giây/100 Hz có 12 cửa sổ từ [0,75; 8,75) đến [6,25; 14,25). BPM và SpO₂ chọn cửa sổ độc lập. Trong riêng cửa sổ SpO₂, RED và IR luôn lấy cùng khoảng thời gian; DC, AC RMS và ratio tính từ chính đoạn này.

BPM chọn riêng trong các cửa sổ đạt cổng nhịp: ưu tiên CV khoảng nhịp thấp hơn, rồi tự tương quan cao hơn và độ lệch giữa hai cách tính BPM thấp hơn. Kết quả SpO₂ của cửa sổ không tác động đến xếp hạng BPM. Cổng dao động tối thiểu của BPM dùng IR, không dùng RMS RED để loại một cửa sổ nhịp hợp lệ.

SpO₂ chọn riêng trong các cửa sổ đạt đầy đủ cổng SpO₂ (bao gồm nhịp đạt chất lượng tại chính cửa sổ đó, AC RMS RED >=1, tương quan RED/IR >=0,8 và ratio/kết quả hợp lệ). Ưu tiên tương quan RED/IR cao hơn, rồi tự tương quan cao hơn, CV nhịp thấp hơn và độ lệch BPM thấp hơn. Không dùng BPM của một đoạn khác để vượt cổng chất lượng cho cửa sổ SpO₂. Hai cửa sổ có thể khác nhau, hoặc trùng nhau nếu cùng tốt nhất.

Không xếp hạng theo giá trị BPM/SpO₂ trông bình thường hoặc SpO₂ cao hơn. Nếu chỉ BPM đạt thì giữ BPM, SpO₂ trả null; nếu không đoạn nhịp nào đạt thì cả hai thiếu kết quả. Mức tham khảo tổng hợp được tính lại từ hai giá trị cuối cùng. Đây là quy tắc xếp hạng kỹ thuật, không xác nhận độ chính xác. Không hạ các ngưỡng hiện có. Các kiểm tra phiên đủ/liên tục, ADC chạm biên, dữ liệu không hữu hạn và đoạn phẳng vẫn áp dụng cho phiên gốc trước khi chọn cửa sổ.

Thông tin hai cửa sổ (`quality.bpm_window`, `quality.spo2_window`) và số cửa sổ đã xét chỉ nằm trong kết quả backend, không thêm vào response API mobile và không thêm nội dung hiển thị trên app. Đường cong chẩn đoán vẫn chứa cả phiên; timestamp đỉnh thuộc cửa sổ BPM được chọn và giữ mốc thời gian gốc. Nhiệt độ tiếp tục tổng hợp toàn phiên, độc lập cửa sổ PPG.

Collector lưu `analysis_version` trong `session_summaries` để tính lại khi nâng thuật toán, tránh cache kết quả cũ dù số gói không đổi. Không sửa raw hoặc xóa thông báo lịch sử. Sau cập nhật cần khởi động lại cả collector lẫn mobile API.

Khoảng mô hình30–240bpm; ngoài khoảng không đồng nghĩa bình thường. Bản v4 kết hợp bộ dò đỉnh cục bộ với bộ dò vùng xung theo nguyên lý ERMA; đây là bản điều chỉnh cho pipeline hiện có, **không phải triển khai nguyên bản Elgendi/MSPTD hoặc thuật toán đã xác nhận lâm sàng**.

- Nhịp mạch: `60/median(IBI_seconds)`. Cần ít nhất5 đỉnh để kiểm tra.
- Kiểm tra khởi đầu: autocorrelation≥0,5; sai khác giữa peak/auto không quámax(5bpm,10%); CV của IBI≤0,25. Biến thiên mạnh có thể do tín hiệu hoặc nhịp thực; code không chẩn đoán nguyên nhân.
- DC là trung bình raw. AC dùng RMS sau detrend/lọc; yêu cầu mức dao động tối thiểu để tránh chia gần0.
- `R=(AC_red/DC_red)/(AC_ir/DC_ir)`; SpO₂ baseline=`−45.060R²+30.354R+94.845`.
- Chỉ báo số SpO₂ khi nhịp đạt điều kiện, tương quan RED/IR≥0,8, R trong miền tham khảo của công thức và kết quả trong(0,100]. Không clip số về95–100.

Hệ số trên lấy cảm hứng từ mã tham khảo RF/Maxim, **chưa hiệu chuẩn lại với module và định nghĩa AC có band-pass hiện tại**. `spo2_valid` trong JSON chỉ là đạt cổng kỹ thuật, không phải xác nhận đúng lâm sàng. `calibration_status=unvalidated`, `clinical_level=null` luôn được giữ trong phiên bản này. Dữ liệu tổng hợp có thể không đủ điều kiện dù từng gói nhận MQTT hợp lệ.

Không dùng bản MinMax/rolling của `preprocess.py` để tính AC/DC. Bộ lọc zero-phase thích hợp phân tích offline một phiên; chưa phải thuật toán stream từng mẫu hoặc giám sát cấp cứu liên tục.

## 3. Ba mức màu là quy tắc tham khảo, không phải chẩn đoán

| Chỉ số ước tính đạt cổng kỹ thuật | Bình thường | Cảnh báo | Nguy hiểm |
|---|---|---|---|
| Nhịp mạch, người lớn lúc nghỉ | 60–100 | Ngoài60–100, trừ vùng Nguy hiểm | ≤40 hoặc≥131 |
| SpO₂ thử nghiệm | ≥95 | >92 và<95 | ≤92 |

Các từ trong bảng là **nhãn đối chiếu của giao diện nghiên cứu**, không phải khả năng dự báo bệnh đã được xác nhận. Nhịp lấy khoảng nghỉ của AHA và mốc lệch lớn của pulse NEWS2 để minh họa; không phải tổng NEWS2. SpO₂ tham khảo NHS COVID tại nhà; không áp dụng đồng loạt cho trẻ em, mọi bệnh phổi, người đang thở oxy hoặc mọi độ cao. Các khoảng dùng số chưa làm tròn, nên92,5 và94,5 thuộc Cảnh báo, không có khoảng hở do làm tròn.

Không có mức màu y khoa cho nhiệt độ bề mặt. Nhận xét tổng hợp nêu cả ba, giữ dòng “Chưa có kết luận y khoa”, lấy mức đối chiếu cao hơn của pulse/SpO₂ khi có đủ thông tin. Thiếu một chỉ số không được suy ra mức Bình thường; giá trị null khác0. Nhiệt độ vật thể thiếu5 mẫu cũng không được tổng hợp thành mức Bình thường. Không coi nhịp bình thường là lý do bỏ qua SpO₂ thấp; cũng không suy sốt, COVID hay bệnh tim từ ba thẻ số.

Nguồn và giới hạn đã tổng hợp tại [khảo sát thuật toán](../docs/THUAT_TOAN_BPM_SPO2_VA_NGUONG_THAM_KHAO.md). Nguồn chính: [AHA](https://www.heart.org/en/health-topics/high-blood-pressure/the-facts-about-high-blood-pressure/all-about-heart-rate-pulse), [RCP NEWS2](https://www.rcp.ac.uk/media/a4ibkkbf/news2-final-report_0_0.pdf), [NHS](https://www.england.nhs.uk/coronavirus/wp-content/uploads/sites/52/2020/12/C1634-suspected-Coronavirus-important-information-to-keep-you-safe-at-home-V8_210422.pdf), [RF](https://github.com/aromring/MAX30102_by_RF), [ADI về hiệu chuẩn](https://www.analog.com/en/resources/technical-articles/2022/07/16/12/29/guidelines-for-spo2-measurement--maxim-integrated.html).

Nếu có triệu chứng nghiêm trọng thì cần hỗ trợ y tế, không chờ số liệu nguyên mẫu hoặc bỏ qua triệu chứng vì màu xanh. Cần đối chiếu thiết bị tham chiếu, đánh giá sai số và tỷ lệ từ chối trước khi dùng để cảnh báo thực tế.

## 4. Chạy bản mới và kiểm tra

Tại `iot_lab`:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\run.bat
```

SciPy là dependency trực tiếp mới (môi trường hiện có đã có SciPy). Chọn MongoDB để xem phép đo thật; nguồn Minh họa có banner riêng và chỉ dùng kiểm tra giao diện. Web có ba thẻ, nhận xét, sóng đã lọc, raw và dữ liệu xử lý riêng; CSV raw và JSON phân tích tải được bằng tài khoản chỉ đọc.

Kiểm tra:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -B tests/test_ui.py
```

Tests dùng waveform tổng hợp có nhịp biết trước, hai cực tính/tần số mẫu khác nhau; kiểm tra ratio, khoảng ngưỡng, gap, clipping, flatline, nhiễu, hai kênh bất đồng và median nhiệt độ có mẫu lệch. Đây không phải kiểm chứng độ chính xác trên người hoặc so với SaO₂.


## Kiểm thử cập nhật cửa sổ 8 giây (06/12/2026)

13 test PPG đạt: nhiều tốc độ mẫu/cực tính/nhịp, chọn đoạn giữa khi hai đầu nhiễu, giữ nguyên raw, cùng cửa sổ cho RED/IR và ratio, đủ 800 mẫu ở 100Hz, timestamp đỉnh, giữ thiếu kết quả khi không có đoạn đạt, và không rút 8 giây thành 6,5 giây. Test API xác nhận không thêm thông tin cửa sổ vào response mobile; test Monitor xác nhận nâng phiên bản tính lại cache một lần dù số gói không đổi.

Toàn bộ 106 test Python đạt khi cố định riêng đồng hồ TTL của mongomock theo fixture Zalo cũ (05/12/2026); đây là cách xử lý kiểm thử đã ghi nhận trước đó, không sửa logic Zalo. So sánh chỉ đọc 5 phiên DB hiện có: thuật toán cũ có 1/5 phiên đạt cổng BPM và SpO₂, thuật toán mới có 2/5. Kết quả này chỉ phản ánh cổng kỹ thuật trên tập nhỏ, chưa xác minh độ chính xác với thiết bị tham chiếu. Không ghi DB hoặc gửi thông báo trong quá trình so sánh.


Cập nhật chọn độc lập v3: test tín hiệu IR giữ nguyên nhưng RED bị nhiễu đầu phiên xác nhận cửa sổ BPM không dịch chuyển theo RED, cửa sổ SpO₂ chọn được đoạn khác đủ tương quan, tỷ lệ RED/IR của riêng đoạn đó khớp kết quả SpO₂ và timestamp đỉnh thuộc đoạn BPM. Kiểm tra riêng trường hợp BPM hợp lệ nhưng không có cửa sổ SpO₂ đạt; API vẫn không xuất metadata hai cửa sổ ra app.


## Bộ dò nhịp bổ sung v4 — 06/12/2026

`_pulse_region_peaks` dùng nguyên lý hai trung bình trượt theo [Elgendi et al. 2013](https://doi.org/10.1371/journal.pone.0076585): giữ phần dương theo từng cực tính, bình phương, tính trung bình trượt 111ms và 667ms, ngưỡng dài cộng 2% năng lượng trung bình. Mỗi vùng vượt ngưỡng dài ít nhất 111ms chỉ chọn một đỉnh mạnh. Đỉnh còn phải có prominence >=0,5 độ lệch chuẩn và cách các đỉnh đã chọn ít nhất 250ms. Không dùng chu kỳ tự tương quan để ép khoảng cách các đỉnh. Đây là bản điều chỉnh dùng bộ lọc 0,5–5Hz đang có, không phải tái hiện chính xác bài báo (không lấy kết quả đánh giá của bài báo làm độ chính xác của dự án).

Mỗi cửa sổ xét cả hai cực tính với hai bộ dò: đỉnh cục bộ và vùng xung. Đối chiếu với các cực đại tự tương quan đạt đồng thời >=0,5 và >=90% cực đại tốt nhất; không chỉ cố định một cực đại ngay từ đầu. Chọn cặp đạt đủ cổng BPM trước, sau đó ưu tiên CV thấp, độ lệch BPM chuẩn hóa nhỏ và tự tương quan cao. Giữ CV <=0,25, sai khác <=max(5bpm,10%), khoảng 30–240bpm và ít nhất 5 đỉnh. Không cộng/trừ/nhân/chia BPM để khớp; nếu các cách vẫn không đồng thuận thì không trả số. Trường `harmonic_disagreement_seen` chỉ là chẩn đoán đã gặp ứng viên gần lệch hai lần, không tự sửa nhịp.

BPM/SpO₂ vẫn chọn cửa sổ 8 giây độc lập theo quy tắc v3; SpO₂ chỉ dùng RED/IR đồng bộ trong chính cửa sổ đạt chất lượng của nó. Metadata `bpm_peaks`, `peak_method`, `autocorrelation_lag_samples` và cờ lệch bội chỉ ở backend; không thêm nội dung app. Nâng `VERSION` để Monitor tự vô hiệu cache cũ khi khởi động lại.

19 test PPG đạt, thêm tín hiệu 60bpm có đỉnh phụ (hai cực tính, nhiều biên độ), nhịp 45/52/105/120/200 không tự chia đôi hoặc nhân đôi, vùng xung không khóa theo tự tương quan và tín hiệu còn mơ hồ vẫn bị từ chối. So sánh chỉ đọc 8 phiên raw với v3: 2/8 → 3/8 đạt cổng BPM/SpO₂; các phiên mới nhất và phiên `f848ca7327a35bbe` vẫn bị từ chối. Đây chỉ là tỷ lệ qua cổng trên tập nhỏ, chưa xác nhận đúng bằng máy tham chiếu. Không ghi DB, tự khởi động worker hay gửi thông báo khi so sánh.


## Thử nghiệm v5 — tạm tắt kiểm tra hai BPM phải khớp

Theo yêu cầu đo thử ngày 06/12/2026, đã comment dòng điều kiện đầy đủ trong `_estimate_window` và thay bằng `30 <= bpm <= 240 and cv <= MAX_IBI_CV` (hiện là 0,35 theo yêu cầu ngày 07/12). Chỉ điều kiện `difference <= max(5, .1*bpm)` không còn loại ứng viên. Muốn bật lại, khôi phục dòng `passed` được comment ngay phía trên và tăng `VERSION` để vô hiệu cache.

BPM trả về vẫn tính từ trung vị khoảng cách đỉnh, không lấy trung bình với BPM tự tương quan. Vẫn tính tự tương quan, độ lệch và dùng độ lệch làm tiêu chí phụ khi xếp hạng; metadata `bpm_agreement_required=false` chỉ ở backend. Giữ cổng tuần hoàn >=0,5; CV đã được nới lên <=0,35 ngày 07/12, tối thiểu 5 đỉnh, kiểm tra raw và các cổng SpO₂ còn lại. SpO₂ vẫn yêu cầu BPM của chính cửa sổ đó đạt theo cổng thử nghiệm đã nới, vì vậy việc tắt điều kiện cũng có thể làm thêm phiên SpO₂ được trả số.

Đây là chế độ đo thử có thể chấp nhận BPM gấp đôi/nửa nhịp thật nếu dò sai đỉnh. Tỷ lệ trả số tăng không chứng minh tăng độ chính xác. Cần đối chiếu máy đo trước khi coi là kết quả đã xác nhận. Không thay firmware/app, không tự khởi động lại worker và không ghi lại raw trong lần sửa này; cần restart collector và API để áp dụng.
