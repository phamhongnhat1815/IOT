GATE: OPEN 20 (rounds used up)

# Kết quả checker website trên preview app native

Đã chạy đủ 3 vòng, không có waiver. Không sửa kit hoặc thêm markup để vượt kiểm tra. Gate không PASS. Dưới đây là đầy đủ 20 finding còn mở và 6 cảnh báo.

Sau vòng cuối, rà ảnh phát hiện nhãn tab cần căn giữa theo icon ở bố cục rộng. Đã sửa đúng lỗi menu này để đáp ứng yêu cầu kiểm tra menu, chụp lại các kích thước bị ảnh hưởng và kiểm tra TypeScript/xuất bundle. Không mở lại vòng gate hoặc coi kết quả cũ là PASS cho bản cuối.

## Cách đọc

- React Native dùng View, ScrollView và bottom tab: các yêu cầu HTML main/section/.wrap, hero bán hàng, moment và ảnh quảng cáo không phù hợp phạm vi giữ nguyên công nghệ.
- off-grid tính cả khoảng chừa cho icon; heading-scale yêu cầu số liệu nhỏ hơn tiêu đề, trong khi app chủ ý làm số đo dễ đọc.
- Icon tab có hai lớp active/inactive chồng đúng vị trí để chuyển trạng thái, được Expo Router tự dựng (TabBarIcon.js). Không phải hai icon cùng xuất hiện.
- cut-text và overlap-text gần đáy vùng cuộn cần phân biệt nội dung đang ngoài ScrollView với lỗi bị che vĩnh viễn. Ảnh viewport và test thành phần không chứng minh mọi trạng thái cuộn trên Android thật; mục này cần kiểm tra tiếp trên thiết bị.
- Layout chạy cùng gate, còn finding container/no .wrap. Full consistency với các thao tác HTML form/reduced-motion/scroll chưa chạy; thay kiểm tra biểu mẫu bằng test thành phần React Native đúng công nghệ.

## Toàn bộ finding còn mở

### 1. overlap-text — 1440, 390 px

Vị trí: `a.css-view-g5y9jx.r-touchAction-1otgn73 > div.css-view-g5y9jx.r-height-h0d30l > div.css-view-g5y9jx.r-alignItems-1awozwy:nth-of-type(2) > div.css-text-146c3p1.r-userSelect-lrvibr ""`

Checker: lies over the text "" (div.css-view-g5y9jx.r-alignItems-1awozwy:nth-of-type(1) > div.css-text-146c3p1.r-userSelect-lrvibr)

Đề xuất gốc: move the box off the text (or the text off the box)

### 2. cut-text — 1440 px

Vị trí: `div.css-view-g5y9jx.r-alignSelf-1kihuf0 > div.css-view-g5y9jx:nth-of-type(5) > div.css-view-g5y9jx.r-alignItems-1awozwy > h1.css-text-146c3p1.r-color-1ex0qom "Vận động hôm nay"`

Checker: cut 10px at the bottom by the overflow of div.css-view-g5y9jx.r-bottom-1p0dtai > div.css-view-g5y9jx.r-flex-13awgt0 > div.css-view-g5y9jx.r-flex-13awgt0 > div.css-view-g5y9jx.r-WebkitOverflowScrolling-150rngu (and 1 more like it: "Minh họa")

Đề xuất gốc: give the text room: no overflow clipping a line, no line past its box

### 3. no-visual — 1440, 390 px

Vị trí: `div#root "Tổng quan"`

Checker: no picture, effect or mock in this section; a feature section needs a visual

Đề xuất gốc: give the section a visual: a UI fragment on a ground, real icons, or a photograph that fits

### 4. copy-headline — 1440 px

Vị trí: `div.css-view-g5y9jx.r-alignSelf-1kihuf0 > div.css-view-g5y9jx.r-gap-16pcm1t > div.css-view-g5y9jx:nth-of-type(2) > h1.css-text-146c3p1.r-color-1ex0qom "Tổng quan"`

Checker: "Tổng quan" does not name what is sold (ung dung theo doi thiet bi cho nguoi than, ung, dung, theo, from flags); only the line under it does

Đề xuất gốc: put the category noun in the h1 (and who it is for, or where), in 2 to 8 words

### 5. heading-scale — 1440, 390 px

Vị trí: `div.css-view-g5y9jx.r-backgroundColor-14lw9ot > div.css-view-g5y9jx.r-alignItems-1awozwy:nth-of-type(1) > div.css-view-g5y9jx:nth-of-type(3) > div.css-text-146c3p1.r-color-1ex0qom "76"`

Checker: the figure "76" is set at 30px, larger than the h1 (28px) (and 1 more like it: "97.2")

Đề xuất gốc: set figures below the h1: a stat reads as data, not as the headline

### 6. off-grid — 1440, 390 px

Vị trí: `div.css-view-g5y9jx.r-alignSelf-1kihuf0 > div.css-view-g5y9jx.r-gap-16pcm1t > div.css-view-g5y9jx.r-alignItems-1awozwy:nth-of-type(3) > div.css-text-146c3p1.r-color-n5g4ij "Dữ liệu minh họa, không lấy từ thiết bị."`

Checker: left edge at 284px, 24px off a common edge of its section at 260px (13 elements, like div.css-text-146c3p1.r-userSelect-lrvibr)

Đề xuất gốc: move it onto the page margin, or the column edge its section uses

### 7. moment-none — 1440 px

Vị trí: `(the page)`

Checker: a software page (--type) deals no moment: every kind carries one, two on a long page (moments.md)

Đề xuất gốc: deal one (moments.mjs pick --page software) and mount it in its own section

### 8. hero-screen — 1440 px

Vị trí: `div.css-view-g5y9jx.r-bottom-1p0dtai > div.css-view-g5y9jx.r-flex-13awgt0 > div.css-view-g5y9jx.r-flex-13awgt0:nth-of-type(1) > a.css-view-g5y9jx.r-touchAction-1otgn73 "Tổng quan"`

Checker: "Tổng quan" ends at 892px, below the hero's content line at 876px (the 900px screen less 24px) (SR-1)

Đề xuất gốc: keep the hero's content between the nav and 24px above the fold (and the action bar): shorten the picture or the text; a docked strip 96px at most

### 9. hero-screen — 1440 px

Vị trí: `div.css-view-g5y9jx.r-bottom-1p0dtai > div.css-view-g5y9jx.r-flex-13awgt0 > div.css-view-g5y9jx.r-flex-13awgt0:nth-of-type(2) > a.css-view-g5y9jx.r-touchAction-1otgn73 "Cảnh báo"`

Checker: "Cảnh báo" ends at 892px, below the hero's content line at 876px (the 900px screen less 24px) (SR-1)

Đề xuất gốc: keep the hero's content between the nav and 24px above the fold (and the action bar): shorten the picture or the text; a docked strip 96px at most

### 10. hero-screen — 1440 px

Vị trí: `div.css-view-g5y9jx.r-bottom-1p0dtai > div.css-view-g5y9jx.r-flex-13awgt0 > div.css-view-g5y9jx.r-flex-13awgt0:nth-of-type(3) > a.css-view-g5y9jx.r-touchAction-1otgn73 "Sức khỏe"`

Checker: "Sức khỏe" ends at 892px, below the hero's content line at 876px (the 900px screen less 24px) (and 7 more like it: "Lịch đo", "Cài đặt", "") (SR-1)

Đề xuất gốc: keep the hero's content between the nav and 24px above the fold (and the action bar): shorten the picture or the text; a docked strip 96px at most

### 11. one-section — 1440 px

Vị trí: `div#root > div.css-view-g5y9jx.r-flex-13awgt0 > div.css-view-g5y9jx.r-flex-13awgt0 > div.css-view-g5y9jx "Signal Lab /Minh họaTổng quanChỉ số gần "`

Checker: a band: a box 100% of the section wide on a ground of its own that holds only text: the section's own ground is the band (SR-4)

Đề xuất gốc: put every block of <main> in a <section>, and give a band its own section instead of a ground inside one

### 12. one-section — 1440 px

Vị trí: `div.css-view-g5y9jx.r-flex-13awgt0 > div.css-view-g5y9jx > div.css-view-g5y9jx.r-flex-13awgt0 > div.css-view-g5y9jx.r-flex-13awgt0 "Signal Lab /Minh họaTổng quanChỉ số gần "`

Checker: a band: a box 100% of the section wide on a ground of its own that holds only text: the section's own ground is the band (SR-4)

Đề xuất gốc: put every block of <main> in a <section>, and give a band its own section instead of a ground inside one

### 13. one-section — 1440 px

Vị trí: `div.css-view-g5y9jx.r-flex-13awgt0 > div.css-view-g5y9jx.r-flex-13awgt0 > div.css-view-g5y9jx.r-bottom-1p0dtai > div.css-view-g5y9jx.r-flex-13awgt0 "Signal Lab /Minh họaTổng quanChỉ số gần "`

Checker: a band: a box 100% of the section wide on a ground of its own that holds only text: the section's own ground is the band (and 2 more like it: "Signal Lab /Minh họaTổng", "Signal Lab /Minh họaTổng") (SR-4)

Đề xuất gốc: put every block of <main> in a <section>, and give a band its own section instead of a ground inside one

### 14. container-edges — 1440 px

Vị trí: `div#root "Signal Lab /Minh họaTổng quanChỉ số gần "`

Checker: the content of section 1 runs 0px from the left and 0px from the right (read from its outermost blocks: no .wrap): the margin is 64-120px at 1440px (one container, equal margins, 2px either way) (SR-6)

Đề xuất gốc: use one container on every section and the nav (.wrap): one margin left and right, 64-120px on a desktop, 16-24px on a phone

### 15. container-edges — 1440 px

Vị trí: `div.css-view-g5y9jx.r-alignSelf-1kihuf0 > div.css-view-g5y9jx.r-gap-16pcm1t > div.css-view-g5y9jx:nth-of-type(2) > h1.css-text-146c3p1.r-color-1ex0qom "Tổng quan"`

Checker: the h1 starts 260px right of the container's left: every h1 and h2 starts on it, 2px either way (SR-6)

Đề xuất gốc: start the text on the container's left, or on the one split line every split shares

### 16. container-edges — 1440 px

Vị trí: `div.css-view-g5y9jx:nth-of-type(3) > div.css-view-g5y9jx.r-alignItems-1awozwy > div.css-view-g5y9jx > h1.css-text-146c3p1.r-color-1ex0qom "Phiên đo gần nhất"`

Checker: the h1 starts 260px right of the container's left: every h1 and h2 starts on it, 2px either way (SR-6)

Đề xuất gốc: start the text on the container's left, or on the one split line every split shares

### 17. container-edges — 1440 px

Vị trí: `div.css-view-g5y9jx.r-alignSelf-1kihuf0 > div.css-view-g5y9jx:nth-of-type(5) > div.css-view-g5y9jx.r-alignItems-1awozwy > h1.css-text-146c3p1.r-color-1ex0qom "Vận động hôm nay"`

Checker: the h1 starts 260px right of the container's left: every h1 and h2 starts on it, 2px either way (SR-6)

Đề xuất gốc: start the text on the container's left, or on the one split line every split shares

### 18. overlap-text — 390 px

Vị trí: `div.css-view-g5y9jx.r-flex-13awgt0 > div.css-view-g5y9jx.r-flex-13awgt0 > div.css-view-g5y9jx.r-flex-13awgt0 > div.css-view-g5y9jx.r-bottom-1p0dtai "  Tổng quan   Cảnh báo   Sức khỏe "`

Checker: lies over the text "Chưa đủ thông tin để kết luận sức khỏe b" (div.css-view-g5y9jx > div.css-text-146c3p1.r-color-n5g4ij)

Đề xuất gốc: move the box off the text (or the text off the box)

### 19. cut-text — 390 px

Vị trí: `div.css-view-g5y9jx.r-alignSelf-1kihuf0 > div.css-view-g5y9jx.r-flexDirection-18u37iz > div.css-view-g5y9jx > div.css-text-146c3p1.r-color-n5g4ij "Chưa đủ thông tin để kết luận sức khỏe b"`

Checker: cut 10px at the bottom by the overflow of div.css-view-g5y9jx.r-bottom-1p0dtai > div.css-view-g5y9jx.r-flex-13awgt0 > div.css-view-g5y9jx.r-flex-13awgt0 > div.css-view-g5y9jx.r-WebkitOverflowScrolling-150rngu

Đề xuất gốc: give the text room: no overflow clipping a line, no line past its box

### 20. container — 1440, 390 px

Vị trí: `page`

Checker: no .wrap

Đề xuất gốc: put the content in one .wrap

## Cảnh báo giữ lại

- **copy-buttons** — "Lịch sử" does not start with a verb (book, buy, try, start, get, see...)

- **copy-length** — 1 section over 90 words a screen outside the UI mocks ("Tổng quan" 131); 131 words a screen across the page (131 words in 1 screens): a tech page says it in about 80 or fewer

- **skip-link** — the first Tab stop is "Lịch sử", not a skip link: a keyboard user tabs through the whole nav on every visit

- **page-meta** — no <meta name="description">: a search result and a shared link show a scrap of the page instead

- **share-meta** — the head lacks og:title, og:description, og:image, twitter:card, an icon, theme-color: a shared link shows no picture or title of its own

- **copy-stat-strip** — stat strip x1

Lịch sử là tên điều hướng đang có; giữ yêu cầu không đổi đường dẫn. Nội dung dài gồm số liệu và chú thích minh họa cần thiết cho app, không phải nội dung bán hàng. Skip-link/share-meta/page-meta dành cho trang web, bản này bàn giao app native. copy-stat-strip nhận các chỉ số demo 76/97.2/34.1 là dải số quảng cáo; đây là dữ liệu minh họa có nhãn, đã có trước, được giữ nguyên.

## Thiết kế và tài sản

Software native. Giữ brand xanh #166958, nền #f7f9f8; dealer ban đầu soot/pale-lime/Funnel được điều chỉnh về nhận diện hiện có. Be Vietnam Pro Regular/Medium thay Funnel để thống nhất dấu tiếng Việt; font local và giấy phép OFL ở assets/fonts. Giọng văn: tên tác vụ, câu ngắn, tránh hứa hẹn sức khỏe. Không hero/ground shader/moment/scene hoặc ảnh stand-in. Không tên mới, contact .example, miền canonical, dữ kiện giả định mới hoặc tài sản còn chờ cung cấp.

## Hiệu năng và phạm vi

Đã thử perf 3 lượt ở 1440/390 với web export, nhưng script mở đường dẫn /index.html: Expo Router xem đó là route không tồn tại và render màn hình unmatched (không tải font app, chỉ có asset unmatched). Kết quả có 2 FAIL về lượng JavaScript và 2 WARN ảnh thiếu kích thước, được lưu để truy vết ở shots/perf-invalid-route.json; loại khỏi đánh giá hiệu năng của app. Không dùng các số FCP/LCP của trang unmatched để tuyên bố app nhanh. Chưa có số đo hiệu năng app hợp lệ hoặc profiling GPU/Android thật. Xem UI_REVIEW.md để biết kiểm tra chức năng và giới hạn.
