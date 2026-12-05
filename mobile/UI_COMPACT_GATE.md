GATE: OPEN 20 (rounds used up)

# Kiểm tra UI gọn — 05/12/2026

Gate đã chạy đủ 3 vòng, còn 20 finding mở, 3 waiver. Không sửa kit, không thêm HTML giả hoặc ẩn nội dung để vượt checker. Native View/ScrollView và bottom tab được giữ nguyên. Một lượt browser check đầy đủ của gate được tái sử dụng khi chỉ thay waiver ở hai vòng sau; không gọi đó là ba lượt test browser mới.

## Thiết kế và phạm vi

Software native: brand xanh #166958, nền #f3f6f5, ink #16362e, surface #e7f0eb, muted #43564b. Dealer brand giữ nhận diện; Be Vietnam Pro Regular/Medium local tiếp tục thay Funnel vì dấu tiếng Việt. Bố cục gọn, nhịp mạch ngang, cặp chỉ số phụ, Sức khỏe chia Phiên đo/Vận động; disclosure cho thông tin phụ. Giọng văn là tên tác vụ và trạng thái dữ liệu. Không hero/ảnh stock/shader/scene/moment marketing, không contact .example/domain canonical, tên hoặc dữ kiện giả định, slot/tài sản chờ khách hàng.

## Waiver cụ thể

- **moment-none**: App native tác vụ không có section marketing hoặc moment quảng cáo.
  Vị trí: `(the page)`

- **copy-headline**: Tổng quan là tên màn hình chức năng, không phải headline bán phần mềm.
  Vị trí: `div.css-g5y9jx.r-1kihuf0 > div.css-g5y9jx.r-1cmwbt1 > div.css-g5y9jx:nth-of-type(2) > h1.css-146c3p1.r-1h9w6q7 "Tổng quan"`

- **heading-scale**: Số đo là thông tin chính của app theo dõi, chủ ý lớn hơn tiêu đề điều hướng để đọc nhanh.
  Vị trí: `div.css-g5y9jx.r-18u37iz > div.css-g5y9jx.r-1867qdf:nth-of-type(1) > div.css-g5y9jx:nth-of-type(2) > div.css-146c3p1.r-112d4r8 "76"`

## Finding còn mở

### 1. overlap-text — 1440, 390 px

Vị trí: `div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-1p0dtai "  Tổng quan   Cảnh báo   Sức khỏe "`

lies over the text "DEMO-01 · Chưa xác minh online" (button.css-g5y9jx.r-1loqt21 > div.css-146c3p1.r-n5g4ij)

Đề xuất gốc: move the box off the text (or the text off the box)

### 2. overlap-text — 1440, 390 px

Vị trí: `div.css-g5y9jx.r-h0d30l > div.css-g5y9jx.r-1awozwy:nth-of-type(2) > div.css-g5y9jx > div.css-146c3p1.r-lrvibr ""`

lies over the text "" (div.css-g5y9jx > div.css-146c3p1.r-lrvibr)

Đề xuất gốc: move the box off the text (or the text off the box)

### 3. no-visual — 1440, 390 px

Vị trí: `div#root "Tổng quan"`

no picture, effect or mock in this section; a feature section needs a visual

Đề xuất gốc: give the section a visual: a UI fragment on a ground, real icons, or a photograph that fits

### 4. off-grid — 1440 px

Vị trí: `div.css-g5y9jx.r-1kihuf0 > div.css-g5y9jx.r-1cmwbt1 > div.css-g5y9jx.r-1awozwy:nth-of-type(3) > div.css-146c3p1.r-n5g4ij "Dữ liệu minh họa, không lấy từ thiết bị."`

left edge at 382px, 24px off a common edge of its section at 358px (10 elements, like div.css-146c3p1.r-lrvibr)

Đề xuất gốc: move it onto the page margin, or the column edge its section uses

### 5. hero-screen — 1440 px

Vị trí: `div.css-g5y9jx.r-1p0dtai > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0:nth-of-type(1) > a.css-g5y9jx.r-1otgn73 "Tổng quan"`

"Tổng quan" ends at 880px, below the hero's content line at 876px (the 900px screen less 24px) (SR-1)

Đề xuất gốc: keep the hero's content between the nav and 24px above the fold (and the action bar): shorten the picture or the text; a docked strip 96px at most

### 6. hero-screen — 1440 px

Vị trí: `div.css-g5y9jx.r-1p0dtai > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0:nth-of-type(2) > a.css-g5y9jx.r-1otgn73 "Cảnh báo"`

"Cảnh báo" ends at 880px, below the hero's content line at 876px (the 900px screen less 24px) (SR-1)

Đề xuất gốc: keep the hero's content between the nav and 24px above the fold (and the action bar): shorten the picture or the text; a docked strip 96px at most

### 7. hero-screen — 1440 px

Vị trí: `div.css-g5y9jx.r-1p0dtai > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0:nth-of-type(3) > a.css-g5y9jx.r-1otgn73 "Sức khỏe"`

"Sức khỏe" ends at 880px, below the hero's content line at 876px (the 900px screen less 24px) (and 2 more like it: "Lịch đo", "Cài đặt") (SR-1)

Đề xuất gốc: keep the hero's content between the nav and 24px above the fold (and the action bar): shorten the picture or the text; a docked strip 96px at most

### 8. one-section — 1440 px

Vị trí: `div#root > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx "Signal LabMinh họaTổng quanChỉ số gần n"`

a band: a box 100% of the section wide on a ground of its own that holds only text: the section's own ground is the band (SR-4)

Đề xuất gốc: put every block of <main> in a <section>, and give a band its own section instead of a ground inside one

### 9. one-section — 1440 px

Vị trí: `div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0 "Signal LabMinh họaTổng quanChỉ số gần n"`

a band: a box 100% of the section wide on a ground of its own that holds only text: the section's own ground is the band (SR-4)

Đề xuất gốc: put every block of <main> in a <section>, and give a band its own section instead of a ground inside one

### 10. one-section — 1440 px

Vị trí: `div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-1p0dtai > div.css-g5y9jx.r-13awgt0 "Signal LabMinh họaTổng quanChỉ số gần n"`

a band: a box 100% of the section wide on a ground of its own that holds only text: the section's own ground is the band (and 2 more like it: "Signal LabMinh họaTổng ", "Signal LabMinh họaTổng ") (SR-4)

Đề xuất gốc: put every block of <main> in a <section>, and give a band its own section instead of a ground inside one

### 11. container-edges — 1440 px

Vị trí: `div#root "Signal LabMinh họaTổng quanChỉ số gần n"`

the content of section 1 runs 340px from the left and 340px from the right (read from its outermost blocks: no .wrap): the margin is 64-120px at 1440px (one container, equal margins, 2px either way) (SR-6)

Đề xuất gốc: use one container on every section and the nav (.wrap): one margin left and right, 64-120px on a desktop, 16-24px on a phone

### 12. container-edges — 1440 px

Vị trí: `div#root > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx "Signal LabMinh họaTổng quanChỉ số gần n"`

a box runs 0-1440px, outside the container lines of section 1 at 340-1100px: full width is for background layers and grounds only (SR-6)

Đề xuất gốc: keep it inside the container lines (.wrap): full width is for background layers and grounds only

### 13. container-edges — 1440 px

Vị trí: `div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0 "Signal LabMinh họaTổng quanChỉ số gần n"`

a box runs 0-1440px, outside the container lines of section 1 at 340-1100px: full width is for background layers and grounds only (and 3 more like it: "Signal LabMinh họaTổng ", "Signal LabMinh họaTổng ", "Signal LabMinh họaTổng ") (SR-6)

Đề xuất gốc: keep it inside the container lines (.wrap): full width is for background layers and grounds only

### 14. container-edges — 1440 px

Vị trí: `div.css-g5y9jx.r-1kihuf0 > div.css-g5y9jx.r-1cmwbt1 > div.css-g5y9jx:nth-of-type(2) > h1.css-146c3p1.r-1h9w6q7 "Tổng quan"`

the h1 starts 18px right of the container's left: every h1 and h2 starts on it, 2px either way (SR-6)

Đề xuất gốc: start the text on the container's left, or on the one split line every split shares

### 15. container-edges — 1440 px

Vị trí: `div.css-g5y9jx:nth-of-type(2) > div.css-g5y9jx.r-1awozwy > div.css-g5y9jx > h1.css-146c3p1.r-1h9w6q7 "Phiên đo gần nhất"`

the h1 starts 18px right of the container's left: every h1 and h2 starts on it, 2px either way (and 1 more like it: "Vận động hôm nay") (SR-6)

Đề xuất gốc: start the text on the container's left, or on the one split line every split shares

### 16. row-lines — 1440 px

Vị trí: `div.css-g5y9jx.r-1kihuf0 > div.css-g5y9jx:nth-of-type(2) > div.css-g5y9jx:nth-of-type(2) > div.css-g5y9jx.r-18u37iz "Nhịp mạch76bpmSpO₂ ước tính97.2%Nhiệt "`

a row of 2 items: its first item starts at 358px, the container's left line at 340px; its last item ends at 1082px, the container's right line at 1100px (2px either way) (SR-7)

Đề xuất gốc: start the row's first item on the container's left line and end its last on the right line, every item one height

### 17. row-lines — 1440 px

Vị trí: `div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-1p0dtai > div.css-g5y9jx.r-13awgt0 "Tổng quanCảnh báoSức khỏeLịch đo"`

a row of 5 items: its first item starts at 352px, the container's left line at 340px; its last item ends at 1088px, the container's right line at 1100px (2px either way) (SR-7)

Đề xuất gốc: start the row's first item on the container's left line and end its last on the right line, every item one height

### 18. cut-text — 390 px

Vị trí: `div.css-g5y9jx.r-1kihuf0 > div.css-g5y9jx.r-18u37iz > div.css-g5y9jx:nth-of-type(2) > div.css-146c3p1.r-n5g4ij "Chưa đủ thông tin để kết luận sức khỏe b"`

cut 11px at the bottom by the overflow of div.css-g5y9jx.r-1p0dtai > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-150rngu

Đề xuất gốc: give the text room: no overflow clipping a line, no line past its box

### 19. off-grid — 390 px

Vị trí: `a.css-g5y9jx.r-1otgn73 > div.css-g5y9jx.r-h0d30l > div.css-g5y9jx.r-1awozwy:nth-of-type(1) > div.css-g5y9jx ""`

left edge at 24.5px, 6.5px off a common edge of its section at 18px (12 elements, like div.css-g5y9jx:nth-of-type(1)); 1 more in this section off the grid too (div.css-146c3p1.r-n5g4ij at 42px)

Đề xuất gốc: move it onto the page margin, or the column edge its section uses

### 20. container — 1440, 390 px

Vị trí: `page`

no .wrap

Đề xuất gốc: put the content in one .wrap

## Cách đọc và giới hạn

no-visual/hero-screen/one-section/container/row-lines/off-grid chủ yếu áp quy tắc landing page vào app tác vụ, tính cả khoảng đệm icon và View. overlap-text ở menu có hai lớp icon active/inactive của Expo Router; clipping nội dung dưới ScrollView cần phân biệt với nội dung bị che vĩnh viễn. Không tự đánh dấu tất cả là PASS: cần kiểm tra cuộn, focus, bàn phím và cỡ chữ trên Android thật. Không đổi thứ tự dữ liệu/hiển thị thiếu số chỉ để xóa finding.

## Cảnh báo giữ lại

- **copy-buttons**: "Lịch sử" does not start with a verb (book, buy, try, start, get, see...)

- **copy-length**: 1 section over 90 words a screen outside the UI mocks ("Tổng quan" 122); 122 words a screen across the page (122 words in 1 screens): a tech page says it in about 80 or fewer

- **progress-bar**: a progress or meter bar on the page, like the one in "3.240 bước Mục tiêu 6.000 bước": the house rules have no drag or progress bars

- **skip-link**: the first Tab stop is "Lịch sử", not a skip link: a keyboard user tabs through the whole nav on every visit

- **page-meta**: no <meta name="description">: a search result and a shared link show a scrap of the page instead

- **share-meta**: the head lacks og:title, og:description, og:image, twitter:card, theme-color: a shared link shows no picture or title of its own

- **copy-stat-strip**: stat strip x1

Giữ Lịch sử là tên nút chức năng đang có; các ghi chú minh họa, chưa hiệu chuẩn và trạng thái chưa xác minh là thông tin thật của app. Progressbar dùng View native với accessibilityRole/accessibilityValue; không thay bằng HTML riêng. Skip link/head/share meta là tiêu chí website, không phải yêu cầu APK.

## Xác minh chức năng

8 test native đạt, bao gồm disclosure hiển thị/ẩn nội dung và expanded state, chuyển chế độ Sức khỏe giữ phiên được chọn, cùng 6 test menu/form/SOS/dữ liệu thiếu trước đó. 5 test client API/dependency, TypeScript, lint và web/Android bundle export đạt. Không dùng MongoDB/ESP32 thật hoặc gửi push. Full consistency HTML forms/reduced-motion/scroll chưa chạy riêng ngoài gate; không coi test component là kiểm chứng điện thoại. APK build cũ không chứa bản chỉnh này.

## Perf preview production

Script nguyên bản chạy 3 lượt mỗi kích thước tại /, không phải route unmatched. HTTP server kiểm tra cục bộ không gzip. JSON đầy đủ ở shots/compact-perf.json.

### 1440 px
- WARN — total transfer: 2316.1 KiB html 1.6K  js 1669.2K  font 643.8K  other 1.6K
- FAIL — JS parsed: 1668.1 KiB 6 files, 1669.2K gz
- WARN — font families: 3 BeVietnamPro, BeVietnamProMedium, ionicons
- FAIL — font bytes: 643.8 KiB
- PASS — FCP (CPU, relative): 484 ms runs 3, 484..496
- PASS — LCP (CPU, relative): 860 ms runs 3, 860..892, div.css-146c3p1
- PASS — layout shift: 0.006 runs 3, 0.006..0.006; at load 0.006
- PASS — broken requests: 0

### 390 px
- WARN — total transfer: 2316.1 KiB html 1.6K  js 1669.2K  font 643.8K  other 1.6K
- FAIL — JS parsed: 1668.1 KiB 6 files, 1669.2K gz
- WARN — font families: 3 BeVietnamPro, BeVietnamProMedium, ionicons
- FAIL — font bytes: 643.8 KiB
- PASS — FCP (CPU, relative): 480 ms runs 3, 468..484
- PASS — LCP (CPU, relative): 856 ms runs 3, 836..872, div.css-146c3p1
- PASS — layout shift: 0.000 runs 3, 0.000..0.000; at load 0.000
- PASS — broken requests: 0

Perf còn 4 FAIL (JS/font ở hai kích thước) và 4 WARN (transfer/font family). Runtime React Native Web và font vượt ngân sách website của checker; hai weight Be Vietnam Pro được đăng ký như hai family, cộng Ionicons. Không có request hỏng. Không suy hiệu năng Android từ số đo preview và không tuyên bố perf PASS. Kiểm thử trên điện thoại/APK vẫn chưa thực hiện cho bản này.
