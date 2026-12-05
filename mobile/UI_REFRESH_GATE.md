GATE: OPEN 21 (rounds used up)

# Kiểm tra bản làm mới Signal Lab — 04/12/2026

Đã chạy đủ 3 vòng; gate website chưa PASS. Vòng cuối dùng web export tại http://127.0.0.1:8766/; không còn overlay Metro hoặc route unmatched. Ảnh và test thành phần không thay cho kiểm tra Android thật. Không sửa kit hoặc ẩn thành phần khỏi checker.

## Thiết kế và điều chỉnh cho native

Software native, không bán phần mềm trên trang giới thiệu. Brand deal giữ #166958, nền #f3f6f5, ink #16362e, surface #e7f0eb, muted #43564b. Be Vietnam Pro Regular/Medium local giữ dấu tiếng Việt; Funnel từ dealer không được dùng. Thẻ nhịp mạch xanh đậm, SpO₂ xanh lam, nhiệt độ đất nung, vận động lime nhạt. Giọng văn là tên tác vụ, số liệu và trạng thái có bằng chứng. Không hero, shader, moment, scene, ảnh stock, contact .example, domain canonical hoặc thương hiệu mới. Không có dữ kiện giả định mới, slot/ảnh cần khách hàng bổ sung.

Các finding main/section/.wrap, hero-screen, container và moment áp bố cục website lên View/ScrollView và bottom tab. Heading-scale chê số đo lớn hơn tiêu đề là chủ ý ưu tiên dữ liệu. Card-visual/no-visual không nhận icon dạng font của Ionicons. Overlap/cut cần phân biệt hai lớp icon active/inactive của Expo Router, và phần nội dung bị clip tạm trong vùng cuộn; không tuyên bố đã xác nhận mọi trạng thái cuộn trên điện thoại thật. Đã tăng tương phản chữ phụ theo vòng kiểm tra thứ hai.

## Waiver — 2 finding cụ thể

- **copy-headline**: Tên màn hình tác vụ Tổng quan phải giữ theo app native hiện có, không phải headline bán phần mềm.
  Vị trí: `div.css-g5y9jx.r-1kihuf0 > div.css-g5y9jx.r-1i71y14 > div.css-g5y9jx:nth-of-type(2) > h1.css-146c3p1.r-1h9w6q7 "Tổng quan"`

- **moment-none**: App Android theo dõi thiết bị cần thao tác và số đo rõ ràng, không có section hay moment quảng cáo.
  Vị trí: `(the page)`

## Toàn bộ finding còn mở

### 1. overlap-text — 1440, 390 px

Vị trí: `div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-1p0dtai "  Tổng quan   Cảnh báo   Sức khỏe "`

lies over the text "" (div.css-g5y9jx:nth-of-type(1) > div.css-146c3p1.r-lrvibr)

Đề xuất gốc: move the box off the text (or the text off the box)

### 2. overlap-text — 1440, 390 px

Vị trí: `div.css-g5y9jx.r-h0d30l > div.css-g5y9jx.r-1awozwy:nth-of-type(2) > div.css-g5y9jx > div.css-146c3p1.r-lrvibr ""`

lies over the text "" (div.css-g5y9jx > div.css-146c3p1.r-lrvibr)

Đề xuất gốc: move the box off the text (or the text off the box)

### 3. no-visual — 1440, 390 px

Vị trí: `div#root "Tổng quan"`

no picture, effect or mock in this section; a feature section needs a visual

Đề xuất gốc: give the section a visual: a UI fragment on a ground, real icons, or a photograph that fits

### 4. card-visual — 1440, 390 px

Vị trí: `div.css-g5y9jx.r-1kihuf0 > div.css-g5y9jx:nth-of-type(2) > div.css-g5y9jx:nth-of-type(2) > div.css-g5y9jx.r-18u37iz "Nhịp mạch  76 bpm Kết quả từ phiên đo I"`

3 cards hold only text: no picture, icon, UI fragment or effect in any of them

Đề xuất gốc: give the cards a visual: an inset panel with a UI fragment, a photograph or real icons

### 5. heading-scale — 1440, 390 px

Vị trí: `div.css-g5y9jx.r-18u37iz > div.css-g5y9jx.r-y47klf:nth-of-type(1) > div.css-g5y9jx:nth-of-type(2) > div.css-146c3p1.r-112d4r8 "76"`

the figure "76" is set at 48px, larger than the h1 (30px) (and 1 more like it: "97.2")

Đề xuất gốc: set figures below the h1: a stat reads as data, not as the headline

### 6. off-grid — 1440 px

Vị trí: `div.css-g5y9jx.r-1kihuf0 > div.css-g5y9jx.r-1i71y14 > div.css-g5y9jx.r-1awozwy:nth-of-type(3) > div.css-146c3p1.r-n5g4ij "Dữ liệu minh họa, không lấy từ thiết bị."`

left edge at 384px, 24px off a common edge of its section at 360px (9 elements, like div.css-146c3p1.r-lrvibr)

Đề xuất gốc: move it onto the page margin, or the column edge its section uses

### 7. hero-screen — 1440 px

Vị trí: `div.css-g5y9jx.r-1p0dtai > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0:nth-of-type(1) > a.css-g5y9jx.r-1otgn73 "Tổng quan"`

"Tổng quan" ends at 880px, below the hero's content line at 876px (the 900px screen less 24px) (SR-1)

Đề xuất gốc: keep the hero's content between the nav and 24px above the fold (and the action bar): shorten the picture or the text; a docked strip 96px at most

### 8. hero-screen — 1440 px

Vị trí: `div.css-g5y9jx.r-1p0dtai > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0:nth-of-type(2) > a.css-g5y9jx.r-1otgn73 "Cảnh báo"`

"Cảnh báo" ends at 880px, below the hero's content line at 876px (the 900px screen less 24px) (SR-1)

Đề xuất gốc: keep the hero's content between the nav and 24px above the fold (and the action bar): shorten the picture or the text; a docked strip 96px at most

### 9. hero-screen — 1440 px

Vị trí: `div.css-g5y9jx.r-1p0dtai > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0:nth-of-type(3) > a.css-g5y9jx.r-1otgn73 "Sức khỏe"`

"Sức khỏe" ends at 880px, below the hero's content line at 876px (the 900px screen less 24px) (and 2 more like it: "Lịch đo", "Cài đặt") (SR-1)

Đề xuất gốc: keep the hero's content between the nav and 24px above the fold (and the action bar): shorten the picture or the text; a docked strip 96px at most

### 10. one-section — 1440 px

Vị trí: `div#root > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx "Signal LabMinh họaTổng quanChỉ số gần n"`

a band: a box 100% of the section wide on a ground of its own that holds only text: the section's own ground is the band (SR-4)

Đề xuất gốc: put every block of <main> in a <section>, and give a band its own section instead of a ground inside one

### 11. one-section — 1440 px

Vị trí: `div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0 "Signal LabMinh họaTổng quanChỉ số gần n"`

a band: a box 100% of the section wide on a ground of its own that holds only text: the section's own ground is the band (SR-4)

Đề xuất gốc: put every block of <main> in a <section>, and give a band its own section instead of a ground inside one

### 12. one-section — 1440 px

Vị trí: `div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-1p0dtai > div.css-g5y9jx.r-13awgt0 "Signal LabMinh họaTổng quanChỉ số gần n"`

a band: a box 100% of the section wide on a ground of its own that holds only text: the section's own ground is the band (and 2 more like it: "Signal LabMinh họaTổng ", "Signal LabMinh họaTổng ") (SR-4)

Đề xuất gốc: put every block of <main> in a <section>, and give a band its own section instead of a ground inside one

### 13. container-edges — 1440 px

Vị trí: `div#root "Signal LabMinh họaTổng quanChỉ số gần n"`

the content of section 1 runs 340px from the left and 340px from the right (read from its outermost blocks: no .wrap): the margin is 64-120px at 1440px (one container, equal margins, 2px either way) (SR-6)

Đề xuất gốc: use one container on every section and the nav (.wrap): one margin left and right, 64-120px on a desktop, 16-24px on a phone

### 14. container-edges — 1440 px

Vị trí: `div#root > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx "Signal LabMinh họaTổng quanChỉ số gần n"`

a box runs 0-1440px, outside the container lines of section 1 at 340-1100px: full width is for background layers and grounds only (SR-6)

Đề xuất gốc: keep it inside the container lines (.wrap): full width is for background layers and grounds only

### 15. container-edges — 1440 px

Vị trí: `div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0 "Signal LabMinh họaTổng quanChỉ số gần n"`

a box runs 0-1440px, outside the container lines of section 1 at 340-1100px: full width is for background layers and grounds only (and 3 more like it: "Signal LabMinh họaTổng ", "Signal LabMinh họaTổng ", "Signal LabMinh họaTổng ") (SR-6)

Đề xuất gốc: keep it inside the container lines (.wrap): full width is for background layers and grounds only

### 16. container-edges — 1440 px

Vị trí: `div.css-g5y9jx.r-1kihuf0 > div.css-g5y9jx.r-1i71y14 > div.css-g5y9jx:nth-of-type(2) > h1.css-146c3p1.r-1h9w6q7 "Tổng quan"`

the h1 starts 20px right of the container's left: every h1 and h2 starts on it, 2px either way (SR-6)

Đề xuất gốc: start the text on the container's left, or on the one split line every split shares

### 17. container-edges — 1440 px

Vị trí: `div.css-g5y9jx:nth-of-type(2) > div.css-g5y9jx.r-1awozwy > div.css-g5y9jx > h1.css-146c3p1.r-1h9w6q7 "Phiên đo gần nhất"`

the h1 starts 20px right of the container's left: every h1 and h2 starts on it, 2px either way (and 1 more like it: "Vận động hôm nay") (SR-6)

Đề xuất gốc: start the text on the container's left, or on the one split line every split shares

### 18. row-lines — 1440 px

Vị trí: `div.css-g5y9jx.r-1kihuf0 > div.css-g5y9jx:nth-of-type(2) > div.css-g5y9jx:nth-of-type(2) > div.css-g5y9jx.r-18u37iz "Nhịp mạch76bpmKết quả từ phiên đo IRSpO"`

a row of 2 items: its first item starts at 360px, the container's left line at 340px; its last item ends at 1080px, the container's right line at 1100px (2px either way) (SR-7)

Đề xuất gốc: start the row's first item on the container's left line and end its last on the right line, every item one height

### 19. row-lines — 1440 px

Vị trí: `div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-13awgt0 > div.css-g5y9jx.r-1p0dtai > div.css-g5y9jx.r-13awgt0 "Tổng quanCảnh báoSức khỏeLịch đo"`

a row of 5 items: its first item starts at 352px, the container's left line at 340px; its last item ends at 1088px, the container's right line at 1100px (2px either way) (SR-7)

Đề xuất gốc: start the row's first item on the container's left line and end its last on the right line, every item one height

### 20. off-grid — 390 px

Vị trí: `a.css-g5y9jx.r-1otgn73 > div.css-g5y9jx.r-h0d30l > div.css-g5y9jx.r-1awozwy:nth-of-type(1) > div.css-g5y9jx ""`

left edge at 24.5px, 4.5px off a common edge of its section at 20px (11 elements, like div.css-g5y9jx.r-y47klf); 1 more in this section off the grid too (div.css-146c3p1.r-n5g4ij at 44px)

Đề xuất gốc: move it onto the page margin, or the column edge its section uses

### 21. container — 1440, 390 px

Vị trí: `page`

no .wrap

Đề xuất gốc: put the content in one .wrap

## Cảnh báo giữ lại

- **copy-buttons** — "Lịch sử" does not start with a verb (book, buy, try, start, get, see...)

- **heading-scale** — figures in 3 sizes, 34, 36, 48px ("97.2" at 34px, "76" at 48px)

- **stagger** — 3 rows start at 2 different left offsets (+0, +0, +11px)

- **copy-length** — 1 section over 90 words a screen outside the UI mocks ("Tổng quan" 138); 138 words a screen across the page (138 words in 1 screens): a tech page says it in about 80 or fewer

- **progress-bar** — a progress or meter bar on the page, like the one in "3.240 bước Mục tiêu 6.000 bước": the house rules have no drag or progress bars

- **skip-link** — the first Tab stop is "Lịch sử", not a skip link: a keyboard user tabs through the whole nav on every visit

- **page-meta** — no <meta name="description">: a search result and a shared link show a scrap of the page instead

- **share-meta** — the head lacks og:title, og:description, og:image, twitter:card, theme-color: a shared link shows no picture or title of its own

- **copy-stat-strip** — stat strip x1

Giữ Lịch sử là nhãn điều hướng hiện có; số đo và các ghi chú minh họa không phải nội dung quảng cáo; nhịp mạch lớn là điểm tập trung. Tiến độ bước được vẽ bằng View native và có accessibilityValue, không đổi sang progress HTML chỉ để qua checker. Các cảnh báo skip-link/head/share dành cho website; phiên bản bàn giao là app native. Không bỏ chú thích SpO₂ chưa hiệu chuẩn hay minh họa để giảm số chữ.

## Perf của preview production

Script nguyên bản, 3 lượt tại mỗi chiều rộng; dữ liệu đầy đủ ở shots/refresh-perf.json. Đây là HTTP server kiểm tra cục bộ, không cấu hình gzip. Số liệu React Native Web không đại diện cho tốc độ khởi động hoặc GPU của APK.

### 1440 px
- WARN — total transfer: 2315.7 KiB html 1.6K  js 1668.8K  font 643.8K  other 1.6K
- FAIL — JS parsed: 1667.7 KiB 6 files, 1668.8K gz
- WARN — font families: 3 BeVietnamPro, BeVietnamProMedium, ionicons
- FAIL — font bytes: 643.8 KiB
- PASS — FCP (CPU, relative): 468 ms runs 3, 460..480
- PASS — LCP (CPU, relative): 844 ms runs 3, 828..868, h1.css-146c3p1
- PASS — layout shift: 0.006 runs 3, 0.006..0.006; at load 0.006
- PASS — broken requests: 0

### 390 px
- WARN — total transfer: 2315.7 KiB html 1.6K  js 1668.8K  font 643.8K  other 1.6K
- FAIL — JS parsed: 1667.7 KiB 6 files, 1668.8K gz
- WARN — font families: 3 BeVietnamPro, BeVietnamProMedium, ionicons
- FAIL — font bytes: 643.8 KiB
- PASS — FCP (CPU, relative): 484 ms runs 3, 476..496
- PASS — LCP (CPU, relative): 872 ms runs 3, 844..892, h1.css-146c3p1
- PASS — layout shift: 0.000 runs 3, 0.000..0.000; at load 0.000
- PASS — broken requests: 0

Perf không PASS: JavaScript React Native Web và font vượt ngân sách website của skill; tổng transfer và số family font có WARN. BeVietnamPro và BeVietnamProMedium là hai weight được React Native đăng ký riêng, cộng Ionicons. Không giảm SDK, bỏ icon hay thay font giữa các trạng thái để làm vừa checker. Không có request hỏng, WebGL hoặc ảnh không tải.

## Phạm vi kiểm tra

Gate gồm consistency quick và layout ở 1440/390, có kiểm tra overflow 320. Full consistency cho HTML forms/reduced-motion/scroll chưa chạy riêng; menu và biểu mẫu được kiểm tra bằng 6 test thành phần React Native. Có ảnh trước/sau 5 route và các kích thước 320/390/768/820/1024/1440. Typecheck, lint, 5 test client API/dependency, web export và bundle Android đạt. Xem UI_REFRESH.md. Chưa kiểm chứng APK/Android thật, bàn phím, mức phóng chữ lớn, Back, SecureStore, API/MongoDB/ESP32 hoặc push thực tế.
