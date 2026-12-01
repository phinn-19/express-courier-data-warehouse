# ExpressCourier Operations Intelligence v3.1

Website BI dùng FastAPI + HTML/CSS/JavaScript, giữ 9 Data Mart View và grain T06. Chỉ đọc SQL Server local; cloud đọc snapshot PostgreSQL. Không tạo/sửa Fact, Dimension hoặc Mart. Không có dữ liệu giả trong ứng dụng production.

## Chạy trên Windows

```powershell
# Chạy từ root bản bàn giao ExpressCourierDW_v3_1
& .\.venv\Scripts\python.exe -m pip install -r .\web_v31\requirements.txt
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
$env:SQLSERVER_SERVER = 'LAPTOP-FEPL79DG\SQLEXPRESS'
$env:PYTHONUTF8 = '1'
& .\.venv\Scripts\python.exe -B -m uvicorn app:app --app-dir .\web_v31 --host 127.0.0.1 --port 8000
```

Mở **http://127.0.0.1:8000**. Hoặc chạy `& .\web_v31\run_local.ps1`. Cần Microsoft ODBC Driver 17/18 và Windows authentication. Database bắt buộc `ExpressCourierDW_V3_1`. Có thể cấu hình chuỗi `SQLSERVER_CONNECTION_STRING` qua môi trường; không commit chuỗi chứa mật khẩu. Không cần Node/npm để chạy website. ECharts, Lucide và Be Vietnam Pro được lưu tại `static/vendor/` cùng giấy phép.

`.env.example` chỉ là danh sách tham khảo; ứng dụng không tự đọc file `.env`. Cấu hình qua biến môi trường PowerShell hoặc Render. `DATABASE_URL` có giá trị thì chọn CLOUD; không có thì LOCAL. `DASHBOARD_REFRESH_SECONDS` mặc định 60 (tối thiểu 30), `DATA_STALE_SECONDS` mặc định 900 (tối thiểu 60). Cache được kiểm tra sau 30 giây; đọc nền không chặn UI, nên bản trước vẫn được phục vụ trong lúc SQL đọc lại hoặc khi lỗi. Thay `registry.json` cần khởi động lại backend; biểu đồ/Measure trong Explorer tự sinh từ metadata, không cần sửa frontend.

## Sáu trang

| Trang | Chức năng |
|---|---|
| Tổng quan | Sáu KPI đăng ký, xu hướng vận đơn, phân bố thành phố nhận, bốn tóm tắt nghiệp vụ và bốn lối vào Mart. Hiển thị thời điểm nguồn, cutoff, kết nối và độ phủ. |
| Giao nhận | Nhu cầu/YoY, dịch vụ, SLA, giao lại, hoàn, lý do thất bại, lead time, xếp khu vực theo tỷ lệ trễ. Khoảng thời gian và cấp năm/tháng/tuần/ngày. |
| Vận hành kho | Thời gian từng công đoạn, tỷ trọng cùng full-sort cohort, nhập/xuất, tồn đầu/cuối tại biên, heatmap công suất, ngày-kho chạm giới hạn, so chờ theo kho. Tổng lưu kho theo vận đơn có nhãn/ngày/population riêng. |
| Trung chuyển | Kiện đến/đã khởi hành, số chuyến, chờ, thời gian chuyển, fill rate, luồng Sankey nguồn→đích thực tế, xếp tuyến theo thời gian chờ. Không tạo tuyến liên tỉnh. |
| Nhân sự & kế hoạch | Khối lượng theo vai trò/kỳ, cao điểm ISO, so tháng 7/2025–2024, số ca ghi nhận/làm/vắng, năng suất, định mức và khả thi, bảng đề xuất giờ/ca bổ sung. What-if chọn kho/vai trò, số ca, giờ/ca, định mức. |
| Data Explorer | Chọn Mart/View, nhiều Measure cùng grain, 1–2 Dimension, lọc nhiều giá trị, slice/dice, drill-down/roll-up thời gian, pivot, Line/Bar/Stacked Bar/Area/Donut/Table, CSV và định nghĩa/công thức/đơn vị/aggregation. |

Bấm điểm/cột của biểu đồ thời gian để drill-down. Nút bảng trong mỗi biểu đồ mở dữ liệu và CSV. Roll-up trong Explorer chuyển ngày→tuần→tháng→năm. Hai Dimension hiển thị pivot; không tự SUM lại các ô để tính tổng. CSV chứa toàn bộ kết quả dù chart thanh chỉ hiển thị 12 nhóm đứng đầu hoặc pivot chỉ hiển thị 30 nhóm cột. Chọn nhiều giá trị Dimension bằng Ctrl/⌘; bỏ hết lựa chọn nghĩa là tất cả.

## Ngữ nghĩa và giới hạn có chủ đích

- Giữ nguyên tên 9 view, grain, date basis, cột và tất cả công thức đã có trong registry. Chỉ thêm bốn Measure SUM từ cột cơ sở T04/T06: `success_attempt_count`, `capacity_reached_flag` (lọc ngày công suất hợp lệ), `worked_shift_count`, `absent_shift_count`. Không yêu cầu cột mới từ T11.
- Tỷ lệ/TB tính từ SUM tử và SUM mẫu trên cùng tập. NULL hoặc mẫu 0 trả NULL, không hiển thị 0 giả. Tồn cuối kỳ dùng snapshot ngày cuối; max/avg cộng ngang kho cùng ngày trước. Nhu cầu = tồn đầu kỳ + mới trong kỳ. Không AVG của AVG, không SUM tỷ lệ, không join các Fact/View khác grain.
- Registry chưa duyệt tỷ lệ giao thành công theo vận đơn: Overview dùng **số đơn đã giao thành công**. Giao lại và hoàn có mẫu số khác nhau. Chất lượng cohort ghi nhận kết quả tới cutoff nên độ dài theo dõi hai năm có thể khác nhau.
- Bộ lọc được dựng từ nhãn và giá trị dữ liệu thật. Thành phố của giao nhận là **thành phố nhận**; trung chuyển là **thành phố nguồn**. Dịch vụ trên Overview chỉ áp cho giao nhận; các card khác ghi rõ không áp lọc dịch vụ. Kho/loại lượt không áp cho tổng lưu kho theo vận đơn; chiều kiện không áp cho chuyến.
- Q5 gồm PICKUP, SORT, DELIVERY và TRANSFER theo T06. RETURN nằm trong DELIVERY; view hiện không tách riêng loại RETURN. Không tự bịa phần khối lượng Return. Nhu cầu trung chuyển chưa khởi hành theo kỳ không có trong 9 view; chỉ hiển thị số đang chờ tại cutoff có nhãn toàn mạng, không áp filter kỳ.
- Kịch bản What-if dùng nhu cầu lịch sử, không phải dự báo. Ca bổ sung là tổng ca trong kỳ, không phải số nhân viên tuyển. Giờ thêm phân đều số ngày; SORT lấy MIN(năng lực nhân sự, công suất kho) từng ngày rồi cộng kỳ. Chưa mô phỏng thời điểm việc đến hoặc xếp lịch ca. Thiếu coverage/định mức thì từ chối. TRANSFER không có định mức nên không tính thiếu ca, kể cả người dùng nhập rate tùy ý.
- Không xếp hạng tốc độ tuyến theo thời lượng chuyển cố định của kịch bản. Xếp theo **thời gian chờ** được phép. Năng lực xác định một phần không được gọi là đầy đủ. Coverage ngoài view/ngày vẫn cần đối soát T11–T12; web luôn công bố giới hạn.
- Khi thiếu view/cột, UI vẫn đủ sáu trang và ghi chờ/sai hợp đồng. Nếu nguồn mất kết nối sau lần đọc tốt, giữ snapshot gần nhất và đánh dấu cũ. Không có Preview Mode trong production. Fixture chỉ nằm trong `tests/` và bị loại khỏi Docker image.

## API

| Endpoint | Ý nghĩa |
|---|---|
| `GET /api/health` | Trạng thái nguồn `ready`, `waiting` hoặc `degraded`, số view và freshness. HTTP 200 thể hiện API còn hoạt động, không khẳng định dữ liệu đã đủ. |
| `GET /api/metadata` | Contract thực tế, Measure có cột hỗ trợ, công thức/định nghĩa/đơn vị/aggregation, cột thiếu và ứng viên chưa đăng ký. |
| `GET /api/options?view=...` | Dimension allowlist và giá trị/nhãn từ nguồn. |
| `POST /api/query`, `/api/export` | Giữ tương thích request cũ; mở rộng giá trị filter từ string thành string hoặc list[string]. |
| `POST /api/batch` | Tối đa 80 truy vấn độc lập, đọc cùng payload; mỗi truy vấn báo kết quả hoặc lỗi riêng. |
| `POST /api/cube`, `/api/cube/export` | Tối đa 8 Measure, 2 Dimension, **một view**, tối đa một cấp thời gian. Mỗi ô tính lại từ hàng nguồn. |
| `POST /api/staffing`, `/api/what-if` | Nhu cầu/năng lực riêng kho/vai trò, tham số What-if được kiểm tra giới hạn; không ghi database. |

Không có API SQL tùy ý. View/Measure/Dimension được kiểm tra allowlist; SQL local chỉ nội suy tên view cố định đã đăng ký, tham số khác dùng parameter binding. Snapshot V2 PostgreSQL ghi các chunk gzip vào `bytea`, dùng parameter binding `%s`. CSV UTF-8 BOM, có chặn formula injection cho nhãn Dimension. Thông tin xác thực không trả về client/log lỗi đồng bộ.

## Render: PostgreSQL + Docker Web Service

1. Tạo PostgreSQL trên Render; lưu Internal và External Database URL trong nơi quản lý bí mật. Không mở SQL Server local ra Internet.
2. Tạo Web Service từ repository/branch bạn tự chọn. Runtime **Docker**, Root Directory **web_v31**, Dockerfile **./Dockerfile**. Đặt `DATABASE_URL` bằng **Internal Database URL** trong Render Environment. Tùy chọn `DASHBOARD_REFRESH_SECONDS=60`, `DATA_STALE_SECONDS=900`. Docker CMD lắng nghe `0.0.0.0` và `${PORT:-10000}`. Không nhập URL bí mật vào source hoặc Docker build argument tự tạo.
3. Health check Render dùng `/` để kiểm tra web còn phục vụ ngay khi chưa có nguồn; `/api/health` dành để quan sát readiness/freshness. Render có thể khởi động bình thường trước khi có snapshot. Không cần persistent disk cho web vì snapshot ở PostgreSQL.
4. Chạy đồng bộ trên máy cạnh SQL Server sau khi 9 view đúng hợp đồng và đã đối soát. Nhập External URL bằng SecureString để không ghi URL vào command history:

```powershell
Set-Location .\web_v31  # bắt đầu từ root bản bàn giao
$secureUrl = Read-Host 'Render External PostgreSQL URL' -AsSecureString
$env:DATABASE_URL = [System.Net.NetworkCredential]::new('', $secureUrl).Password
$env:PYTHONUTF8 = '1'
& ..\.venv\Scripts\python.exe -B sync.py --watch 300
```

`SYNC PASS` xuất bản đủ 9 view trong một transaction. `HEARTBEAT PASS` cập nhật thời điểm kiểm tra nguồn ngay cả khi số liệu không đổi. Nếu lỗi, giữ bản cũ. Khi máy local tắt, Render phục vụ snapshot PostgreSQL cuối cùng và báo cũ khi quá hạn. Đồng bộ web không thay thế ETL. Để chỉ chạy một lần, bỏ `--watch 300`. Không chạy sync khi chưa có database cloud đích được chỉ định.

### Snapshot V2 hiện hành

`snapshot_v2.py` lưu `public.ecdw_web_snapshot_v2(part text PRIMARY KEY, payload bytea NOT NULL)`. Mỗi View được chuyển thành danh sách cột và mảng giá trị, chia tối đa **2.000 hàng/chunk** rồi nén gzip mức 5 (`mtime=0`). Part `@manifest` chứa metadata, danh sách chunk/số dòng mỗi View, binding, cutoff, freshness và `_snapshot_digest`. Digest dùng nhận biết nội dung/metadata nguồn không đổi, không thay thế kiểm chứng nguồn SQL.

Writer kiểm đủ 9 View và grain trước khi ghi, giữ `pg_advisory_xact_lock(746321901)`, thay toàn bộ part trong **một transaction**. Lỗi trước commit giữ snapshot cũ. Reader mở transaction **REPEATABLE READ, READ ONLY** để manifest và chunk cùng một commit; thiếu part, sai số cột hoặc số dòng thì từ chối. Payload V1 JSONB chỉ là fallback đọc tương thích khi chưa có snapshot V2, không phải cơ chế ghi hiện tại.

Khi digest không đổi, reader tái sử dụng rows đã giải nén và cập nhật metadata heartbeat; cache giữ bản đọc tốt gần nhất khi nguồn lỗi. `CompactRow` dùng chung index cột và tái sử dụng giá trị lặp để giảm RAM. Tuy nhiên Web vẫn giữ toàn bộ snapshot đã giải nén trong RAM; chunking không biến ứng dụng thành truy vấn streaming PostgreSQL. Cần đo RAM/dung lượng/thời gian đồng bộ trên đúng gói Render trước khi cam kết phù hợp gói nhỏ.

Demo do chủ dự án cung cấp: [expresscourier-bi.onrender.com](https://expresscourier-bi.onrender.com). Phiên đóng gói không thay Render, không khởi động thêm sync và chưa kiểm chứng cloud parity/live freshness. **42/42 unit/API/transport tests** dùng fixture/connection giả đã đạt; không thay cho PostgreSQL cloud test thật. Test transport bao gồm chunk roundtrip, Unicode/NULL, thiếu chunk, sai row/column count, heartbeat reuse và transaction lỗi upload.

Tài liệu chính thức đã tham khảo: [Docker trên Render](https://render.com/docs/docker), [PORT](https://render.com/docs/environment-variables), [Health checks](https://render.com/docs/health-checks), [Secrets](https://render.com/docs/configure-environment-variables).

## Kiểm thử lại

```powershell
Set-Location .\web_v31  # bắt đầu từ root bản bàn giao
& ..\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-test.txt
& ..\.venv\Scripts\python.exe -B -m pytest tests -q
node --check static/app.js
node --check static/charts.js
```

Kiểm thử trình duyệt dùng Chrome cài trên Windows. Nguồn fixture độc lập (không kết nối database), mở PowerShell riêng:

```powershell
Set-Location .\web_v31  # bắt đầu từ root bản bàn giao
& ..\.venv\Scripts\python.exe -B -m uvicorn tests.serve_fixture:app --host 127.0.0.1 --port 8013
```

Trong cửa sổ thứ hai cùng thư mục:

```powershell
& ..\.venv\Scripts\python.exe -B tests/browser_check.py
```

Để kiểm tra dữ liệu thật, khởi động production app trên cổng 8014 rồi chạy:

```powershell
& ..\.venv\Scripts\python.exe -B tests/browser_check.py --url http://127.0.0.1:8014 --real
& ..\.venv\Scripts\python.exe -B tests/check_sql_api.py http://127.0.0.1:8014
```

Kết quả máy đọc và ảnh nằm trong `.qa/` (gitignored); bản bàn giao gọn trong `evidence/` và `REDESIGN_REPORT.md`. Script test không tự mở database ghi. Docker build khi daemon hoạt động:

```powershell
docker build --tag expresscourier-web-v31 --file .\Dockerfile .
```
