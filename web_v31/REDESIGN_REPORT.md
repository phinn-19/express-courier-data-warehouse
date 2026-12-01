# Bàn giao redesign ExpressCourier Operations Intelligence v3.1

Đã triển khai trực tiếp trong `web_v31/`, giữ FastAPI + HTML/CSS/JavaScript và kết nối dữ liệu thật. Không sửa database, tạo Mart, sửa Fact/Dimension/dbt/runner, commit hoặc push. Nhánh `feature/v3-1-t07` và HEAD giữ nguyên.

## Giao diện và sáu trang

Thiết kế theo mockup: sidebar navy có thể thu gọn, menu điện thoại, nền sáng, card 14px, border/shadow nhẹ, teal/cyan/blue, Be Vietnam Pro tiếng Việt và Lucide. ECharts có tooltip/legend, loading skeleton và trạng thái chờ dữ liệu riêng. Các giá trị bộ lọc, tên kho, nhãn dịch vụ và kết quả KPI lấy từ nguồn.

| Trang | Chức năng đã triển khai |
|---|---|
| Tổng quan | Sáu KPI đăng ký, sparkline/YoY khi có dữ liệu, xu hướng vận đơn, donut thành phố nhận, bốn tóm tắt nghiệp vụ và bốn Mart card theo nhóm người dùng. Trạng thái kết nối, thời điểm đọc/đồng bộ, cutoff và độ phủ. |
| Giao nhận | Nhu cầu, dịch vụ, SLA, đơn đã giao, giao lại, hoàn, lý do thất bại, thời gian giao/độ phủ; bảng xếp hạng khu vực. Drill năm/tháng/tuần/ngày và cùng kỳ. |
| Vận hành kho | Thời gian từng công đoạn, tỷ trọng cùng full-sort cohort, nhập/xuất, tồn đầu/cuối tại biên, công suất phân loại và ngày-kho chạm giới hạn, heatmap, chờ theo kho. Tổng dwell mỗi vận đơn ghi riêng ngày/population/bộ lọc. |
| Trung chuyển | Kiện đến/đã khởi hành, chuyến, chờ, vận chuyển, fill rate, luồng Sankey và bảng tuyến chờ cao. Không tạo tuyến liên tỉnh; ngày arrive/depart/trip-start được ghi rõ. |
| Nhân sự & kế hoạch | Workload theo vai trò/kỳ, cao điểm ISO và cùng tuần năm trước, so tháng 7/2025–2024, ca ghi nhận/làm/vắng, năng suất/định mức/khả thi, bảng đề xuất giờ/ca. What-if chọn kho/vai trò, số ca thêm, giờ/ca và định mức. |
| Data Explorer | Chọn Mart/View, nhiều Measure cùng grain, 1–2 Dimension, nhiều giá trị filter, slice/dice, drill/roll-up, pivot, Line/Bar/Stacked Bar/Area/Donut/Table, CSV và định nghĩa/công thức/đơn vị/aggregation. |

## Kết quả kiểm thử thực tế

| Kiểm tra | Kết quả lượt đã thực thi thành công |
|---|---|
| Unit/API hiện có và bổ sung | 36/36 PASS; 9 bài cũ giữ nguyên |
| Chrome: fixture riêng 0/9, 4/9, 9/9 view | 137/137 PASS |
| Chrome: dữ liệu SQL thật, sáu trang và responsive | 72/72 PASS |
| Bổ sung bảng xếp hạng, donut và mobile | 5/5 PASS |
| SQL SELECT độc lập đối chiếu API | 5/5 PASS |
| Nhãn tiếng Việt và biểu đồ/bảng tuần ISO bản cuối | 4/4 PASS |
| JavaScript exception / console error trong hai lượt browser chính | 0 / 0 |
| Cú pháp Python và hai file JavaScript | PASS |
| Docker build | PASS |
| Docker Linux smoke, không database/mạng ngoài, PORT=10123 | 5/5 HTTP 200; fixture và secrets không nằm trong image |

Kiểm tra responsive tại 1680, 1366, 1024, 768 và 390px. Unit test gồm weighted ratio/mẫu 0, tồn không cộng qua ngày, opening+new, ISO week, grain/coverage, allowlist, multi-filter, YoY, cube/pivot, CSV/BOM/formula injection, What-if/hard capacity, đọc nền không chặn, stale snapshot, mock cloud, publish atomic và từ chối grain sai. Một cảnh báo deprecation của Starlette/httpx trong test client, không có lỗi test.

Kiểm tra chỉ đọc xác nhận đủ 9/9 view thực tế với cột/grain hợp lệ theo validator web và publication binding thống nhất. Đây không phải tuyên bố nghiệm thu nghiệp vụ T11/T12. Đối chiếu tháng 7/2025: SQL/API cùng ghi nhận 9.893 vận đơn; on-time 56,4818631492%; tồn cuối kỳ NULL; fill rate 15,5619266055%; năng suất 3,2054665410 tác vụ/giờ. Những giá trị này chỉ nằm trong bằng chứng kiểm thử, không hardcode vào dashboard.

Lượt đo ban đầu health từng chờ khoảng 89 giây do đọc trọn 9 view đồng bộ. Đã chuyển đọc nguồn sang background single-flight: UI/API trả ngay, giữ snapshot tốt gần nhất và đánh dấu lỗi/stale nếu kết nối hỏng. Lần đầu hiển thị chờ tới khi đọc xong; không tuyên bố bản thân SQL đã được tăng tốc xuống một thời gian chưa đo.

Các lần kiểm tra đầu có lỗi chờ thao tác bất đồng bộ, vị trí click menu hoặc harness CSV. Đã sửa loading khi chuyển trang, giữ draft What-if và chờ response/DOM cụ thể trong test. Bước tạo nhãn/báo cáo ban đầu còn bị PowerShell đổi chữ tiếng Việt thành dấu hỏi; đã sửa sang UTF-8 và kiểm tra lại nhãn/đơn vị. Kết quả PASS được lưu riêng theo lượt thực thi thành công. Docker ban đầu gặp quyền truy cập daemon, sau đó build và smoke đã chạy thành công bằng quyền hợp lệ.

## Hợp đồng dữ liệu

Giữ nguyên `MART_WEB_CONTRACT.md`, tên 9 view, grain, cột, date basis và mọi công thức cũ. Chỉ thêm bốn Measure từ cột cơ sở T04/T06:

- `success_attempt_count`: SUM số lần giao thành công, đơn vị lượt.
- `capacity_reached_flag`: SUM ngày-kho chạm giới hạn, chỉ trên ngày công suất hợp lệ.
- `worked_shift_count`: SUM ca làm việc.
- `absent_shift_count`: SUM ca vắng mặt.

Không yêu cầu T11 tạo cột/view mới. API cũ còn tương thích, filter nhận thêm list[string]. Thêm `/api/batch`, `/api/cube`, `/api/cube/export`, `/api/what-if`; metadata bổ sung công thức, định nghĩa, additivity, aggregation, validity và trạng thái nguồn. Cube luôn thuộc một view, không join khác grain. Mỗi ô tính từ hàng nguồn; không SUM lại tỷ lệ/TB/snapshot. Stacked Bar từ chối rate/average/snapshot; hai Dimension dùng pivot; donut dùng một Measure cộng được.

Measure mới đăng ký đúng metadata có thể xuất hiện ở Explorer sau backend restart mà không viết biểu đồ riêng. Không suy ra công thức từ kiểu dữ liệu số. Cột số chưa đăng ký chỉ được báo như ứng viên.

## Giới hạn cần phân biệt

- Registry chưa duyệt tỷ lệ giao thành công theo vận đơn: Overview dùng số đã giao. Giao lại và hoàn có mẫu số khác nhau.
- RETURN thuộc vai trò DELIVERY theo T06, chưa có Dimension loại tác vụ để tách khối lượng Return trong view này. Số ca ghi nhận chưa phải số ca kế hoạch tương lai. Không tự tạo Measure hoặc dự báo giả.
- Nhu cầu trung chuyển chưa khởi hành theo kỳ chưa có trong 9 view; chỉ có tóm tắt đang chờ tại cutoff toàn mạng, không áp filter kỳ/tuyến. Không xếp hạng tốc độ theo thời gian chuyển cố định.
- What-if là kịch bản lịch sử. Giờ thêm phân đều ngày; SORT lấy MIN(năng lực nhân sự, công suất kho) từng ngày rồi cộng kỳ. Chưa mô phỏng thời điểm việc đến và lịch ca. Thiếu coverage/định mức thì từ chối. TRANSFER không có định mức, không ước tính thiếu ca. Ca bổ sung không phải số nhân viên tuyển.
- Coverage ngoài view, unknown-presence và tính đầy đủ scaffold vẫn cần T11/T12 đối soát. NULL được giữ nguyên.
- Chưa deploy Render hoặc thực hiện sync PostgreSQL thật do chưa có cloud đích/credentials. Chưa xác minh tắt máy local rồi cloud phục vụ snapshot cũ, lịch sync thực tế, RAM/dung lượng/thời gian trên đúng gói Render. Mock test và Docker smoke không thay thế cloud end-to-end.
- Browser dùng Chrome Windows; chưa kiểm tra thiết bị Safari/iOS hoặc Firefox thật.

## Chạy website và deploy Render

Lệnh đầy đủ, cài requirements và hướng dẫn cấu hình ở [README.md](README.md). Khởi động từ gốc dự án sau khi cài requirements:

```powershell
Set-Location D:\ExpressCourierDW
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
$env:SQLSERVER_SERVER = 'LAPTOP-FEPL79DG\SQLEXPRESS'
& .\.venv\Scripts\python.exe -B -m uvicorn app:app --app-dir .\web_v31 --host 127.0.0.1 --port 8000
```

Mở http://127.0.0.1:8000. Render: Root Directory `web_v31`, Dockerfile `./Dockerfile`, `DATABASE_URL` là Internal PostgreSQL URL; health check `/`. Máy local dùng External URL qua môi trường để chạy `sync.py --watch 300`. Không mở SQL Server ra Internet, không đưa URL/mật khẩu vào Git. Publish đủ 9 view trong một transaction; heartbeat cập nhật thời điểm kiểm tra nguồn khi số liệu không đổi.

## Danh sách file

Các file chỉnh sửa và tạo mới được liệt kê dưới đây. `.qa/` là môi trường kiểm thử gitignored. Dockerfile, requirements production, run_local, hợp đồng Mart và hai file test cũ có SHA-256 không đổi. Hash và kết quả máy đọc trong [evidence/verification.json](evidence/verification.json).

Thiết kế áp dụng skill Sites theo workflow local-only và unslop của Damir Sokolovsky (@heydamir), CC BY 4.0. Thư viện/font có giấy phép trong `static/vendor/`. Ảnh [desktop](evidence/overview-real.png) và [mobile](evidence/staff-mobile-real.png) dùng dữ liệu SQL thật.

### File chỉnh sửa

- `web_v31\.dockerignore`
- `web_v31\.gitignore`
- `web_v31\app.py`
- `web_v31\engine.py`
- `web_v31\README.md`
- `web_v31\registry.json`
- `web_v31\store.py`
- `web_v31\sync.py`
- `web_v31\static\app.js`
- `web_v31\static\index.html`
- `web_v31\static\style.css`

### File tạo

- `web_v31\.env.example`
- `web_v31\REDESIGN_REPORT.md`
- `web_v31\evidence\browser-final-additions.json`
- `web_v31\evidence\browser-fixture.json`
- `web_v31\evidence\browser-real.json`
- `web_v31\evidence\browser-weekly.json`
- `web_v31\evidence\docker-smoke.json`
- `web_v31\evidence\overview-real.png`
- `web_v31\evidence\sql-api.json`
- `web_v31\evidence\staff-mobile-real.png`
- `web_v31\evidence\unit-results.xml`
- `web_v31\evidence\verification.json`
- `web_v31\requirements-test.txt`
- `web_v31\static\charts.js`
- `web_v31\static\favicon.svg`
- `web_v31\static\vendor\ECHARTS-LICENSE.txt`
- `web_v31\static\vendor\FONT-LICENSE.txt`
- `web_v31\static\vendor\LUCIDE-LICENSE.txt`
- `web_v31\static\vendor\be-vietnam-pro-latin-400.woff2`
- `web_v31\static\vendor\be-vietnam-pro-latin-500.woff2`
- `web_v31\static\vendor\be-vietnam-pro-latin-600.woff2`
- `web_v31\static\vendor\be-vietnam-pro-latin-700.woff2`
- `web_v31\static\vendor\be-vietnam-pro-vietnamese-400.woff2`
- `web_v31\static\vendor\be-vietnam-pro-vietnamese-500.woff2`
- `web_v31\static\vendor\be-vietnam-pro-vietnamese-600.woff2`
- `web_v31\static\vendor\be-vietnam-pro-vietnamese-700.woff2`
- `web_v31\static\vendor\echarts.min.js`
- `web_v31\static\vendor\lucide.min.js`
- `web_v31\tests\__init__.py`
- `web_v31\tests\browser_check.py`
- `web_v31\tests\browser_weekly.py`
- `web_v31\tests\check_sql_api.py`
- `web_v31\tests\container_smoke.py`
- `web_v31\tests\fixtures.py`
- `web_v31\tests\serve_fixture.py`
- `web_v31\tests\test_redesign.py`
