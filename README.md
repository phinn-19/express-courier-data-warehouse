# ExpressCourierDW v3.1 — Kho dữ liệu chuyển phát nhanh

![Python 3.12](docs/images/badges/python.svg) ![SQL Server 2022](docs/images/badges/sql-server.svg) ![dbt](docs/images/badges/dbt.svg) ![FastAPI](docs/images/badges/fastapi.svg) ![Apache ECharts](docs/images/badges/echarts.svg)
![PostgreSQL](docs/images/badges/postgresql.svg) ![Docker](docs/images/badges/docker.svg) ![Render](docs/images/badges/render.svg) ![PowerShell](docs/images/badges/powershell.svg)
![12 bảng chiều](docs/images/badges/dimensions.svg) ![6 bảng sự kiện](docs/images/badges/facts.svg) ![4 Data Mart](docs/images/badges/data-marts.svg) ![9 View](docs/images/badges/sql-views.svg) ![2024–2025](docs/images/badges/data-period.svg)

**Bài tập lớn môn Kho dữ liệu — Nhóm 06, nhóm lớp 01.**

Hệ thống xây dựng kho dữ liệu để phân tích hoạt động giao nhận chuyển phát nhanh nội thành Hà Nội và TP.HCM trong giai đoạn 2024–2025. Dữ liệu được mô phỏng theo nghiệp vụ lấy hàng, vận hành kho, trung chuyển, giao hàng và hoàn hàng.

**[Mở website phân tích](https://expresscourier-bi.onrender.com/)** · [Mã nguồn](https://github.com/phinn-19/express-courier-data-warehouse/tree/submission/v3-1-final)

## Mục lục

- [Cài đặt và chạy chương trình](#cài-đặt-và-chạy-chương-trình)
- [Chức năng chính](#chức-năng-chính)
- [Kiến trúc và mô hình dữ liệu](#kiến-trúc-và-mô-hình-dữ-liệu)
- [Dữ liệu và công nghệ](#dữ-liệu-và-công-nghệ)
- [Cấu trúc mã nguồn](#cấu-trúc-mã-nguồn)
- [Kiểm thử và đánh giá](#kiểm-thử-và-đánh-giá)
- [Hạn chế](#hạn-chế)
- [Thành viên và phân công](#thành-viên-và-phân-công)

## Cài đặt và chạy chương trình

### Cách 1 — Xem website trực tuyến

Truy cập **https://expresscourier-bi.onrender.com/**. Không cần cài đặt phần mềm hoặc đăng nhập. Website sử dụng dữ liệu lưu trên PostgreSQL nên máy nguồn không cần hoạt động liên tục.

> **Lưu ý:** Render Free tự ngủ sau 15 phút không có truy cập. Lần mở đầu tiên có thể mất khoảng một phút hoặc lâu hơn. Trong lúc nạp dữ liệu, website có thể tạm báo chưa đủ 9 View hoặc chưa có dữ liệu. Chờ hệ thống khởi tạo và nhấn Làm mới; nếu cần, làm mới thêm một lần. Nếu vẫn chưa có dữ liệu, xem [trạng thái dịch vụ](https://expresscourier-bi.onrender.com/api/health) hoặc sử dụng cách 2. PostgreSQL Free có thời hạn sử dụng; phương án chạy trên máy cá nhân không phụ thuộc Render.

### Cách 2 — Chạy website trên máy cá nhân

Sử dụng kho dữ liệu đã được sao lưu trong bản nộp. Không cần chạy lại ETL, cài dbt, Docker hoặc PostgreSQL để sử dụng website local.

**Bước 1. Chuẩn bị môi trường**

| Phần mềm | Yêu cầu |
|---|---|
| Hệ điều hành | Windows, PowerShell 5.1 trở lên |
| Cơ sở dữ liệu | SQL Server 2022 Express hoặc phiên bản SQL Server 2022 tương thích |
| Quản lý cơ sở dữ liệu | SQL Server Management Studio (SSMS) |
| Kết nối Python với SQL Server | Microsoft ODBC Driver 18 for SQL Server |
| Môi trường Python | Python 3.12 |

Cần quyền phục hồi cơ sở dữ liệu và đọc dữ liệu DW/Mart/audit, Internet để cài thư viện Python, và nên có ít nhất 20 GB trống tại nơi giải nén và lưu cơ sở dữ liệu.

**Bước 2. Giải nén bản nộp**

Giải nén `Nhom06.zip` vào thư mục mới. Mở thư mục chứa `README.md`, `web_v31/` và `backup/`.

Tệp sao lưu nằm tại `backup/ExpressCourierDW_V3_1_Submission_20261201_165438.bak` (khoảng 4,17 GiB sau giải nén). Bản mã nguồn trên GitHub không chứa tệp này; cần lấy tệp từ ZIP đầy đủ được cung cấp cùng bài tập lớn.

**Bước 3. Phục hồi kho dữ liệu bằng SSMS**

1. Mở SSMS, kết nối SQL Server bằng Windows Authentication. Ghi lại tên Server name đã kết nối thành công.
2. Nhấn chuột phải vào Databases → Restore Database. Chọn Device → nút `...` → Add và chọn tệp `.bak`. Nếu SQL Server không đọc được tệp, đặt tệp vào thư mục Backup mặc định của instance (có thể tra cứu bằng `SELECT SERVERPROPERTY('InstanceDefaultBackupPath');`).
3. Đặt tên database đích chính xác là **`ExpressCourierDW_V3_1`**. Nếu tên đã tồn tại, không ghi đè; sử dụng instance riêng chưa có database cùng tên.
4. Trong tab Files, chọn Relocate all files to folder hoặc chỉnh cả hai đường dẫn MDF/LDF sang thư mục dữ liệu của SQL Server trên máy đang sử dụng. Không giữ đường dẫn ổ D của máy nhóm nếu thư mục không tồn tại.
5. Trong tab Options, giữ RESTORE WITH RECOVERY, không chọn Overwrite (WITH REPLACE). Kiểm tra lại đường dẫn và bấm OK.

Sau khi phục hồi, mở New Query trong SSMS và kiểm tra:

```sql
USE [ExpressCourierDW_V3_1];
SELECT COUNT(*) AS dimension_count FROM sys.tables
WHERE schema_id = SCHEMA_ID('dw') AND name LIKE 'dim[_]%';
SELECT COUNT(*) AS fact_count FROM sys.tables
WHERE schema_id = SCHEMA_ID('dw') AND name LIKE 'fact[_]%';
SELECT COUNT(*) AS mart_view_count FROM sys.views
WHERE SCHEMA_NAME(schema_id) LIKE 'mart[_]%';
```

Kết quả tương ứng phải là **12, 6, 9**. Nếu không khớp, kiểm tra lại database đã phục hồi trước khi mở website.

**Bước 4. Cài thư viện Python**

Mở PowerShell ngay tại thư mục chứa README (không phải thư mục `web_v31/`). Chạy:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\web_v31\requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

Nếu đã có môi trường `.venv` với thư viện phù hợp, không cần tạo lại. Nếu `py -3.12` không hoạt động, kiểm tra Python Launcher hoặc sử dụng lệnh `python` sau khi xác nhận `python --version` là 3.12.x.

**Bước 5. Khởi động website**

Thay `localhost\SQLEXPRESS` bằng đúng Server name đã kết nối ở bước 3. Nếu sử dụng instance mặc định, tên có thể là `localhost`.

```powershell
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
Remove-Item Env:SQLSERVER_CONNECTION_STRING -ErrorAction SilentlyContinue
$env:SQLSERVER_SERVER = 'localhost\SQLEXPRESS'
$env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe -B -m uvicorn app:app --app-dir .\web_v31 --host 127.0.0.1 --port 8000
```

Mở trình duyệt tại **[http://127.0.0.1:8000](http://127.0.0.1:8000)**. Giữ cửa sổ PowerShell mở trong khi sử dụng. Nhấn Ctrl+C để dừng website.

**Bước 6. Kiểm tra website**

- Mở [API trạng thái local](http://127.0.0.1:8000/api/health); khi sẵn sàng, `status` là `ready`, `available` và `expected` đều bằng 9, `connection_error` là false.
- Chọn tháng 7/2025, toàn bộ khu vực và dịch vụ. Trang Giao nhận có 9.893 vận đơn, trong đó 9.704 đơn đã giao.
- Thử lọc dữ liệu, phân tích OLAP, xuất CSV hoặc What-if. Nếu biểu đồ đường chỉ có một điểm, đổi chiều thời gian sang ngày/tuần hoặc chọn biểu đồ cột.

Nếu website chưa có dữ liệu, kiểm tra tên SQL Server, tên database, quyền Windows đối với các bảng/view, và ODBC Driver. Bản sao lưu đã phục hồi thành công trên máy nhóm; chưa kiểm thử toàn bộ quá trình cài mới và chạy website trên một máy khác.

### Cách 3 — Kiểm tra mã nguồn và quy trình xử lý dữ liệu (tùy chọn)

Không cần thực hiện phần này nếu chỉ muốn sử dụng website ở cách 1 hoặc cách 2. Dùng thư mục giải nén riêng, chưa có môi trường ảo, để cài đầy đủ công cụ và kiểm thử:

```powershell
.\setup.ps1 -Install -IncludeTests
.\run_pipeline.ps1 -Stage Environment -Execute
.\run_pipeline.ps1 -Stage Raw -SourceOnly -Execute
.\run_pipeline.ps1 -Stage Validate -Execute
.\run_pipeline.ps1 -Stage All -Plan
```

`All -Plan` hiển thị thứ tự xử lý; các bước ghi SQL của bản bàn giao chưa hỗ trợ thực thi end-to-end trên môi trường tùy ý. Xem [hướng dẫn điều phối và kiểm thử](PIPELINE_RUNBOOK.md) và [hướng dẫn môi trường tái lập](docs/REBUILD_ISOLATION.md).

## Chức năng chính

| Chức năng | Nội dung phân tích |
|---|---|
| Tổng quan | Khối lượng vận đơn, chất lượng giao nhận, kho và nhân sự |
| Giao nhận | SLA, thời gian giao, giao lại, hoàn hàng; so sánh theo khu vực và thời gian |
| Vận hành kho | Thời gian lưu kho, luồng nhập/xuất, tồn kho và công đoạn xử lý |
| Trung chuyển | Luồng vận chuyển, thời gian chờ và tải chuyến |
| Nhân sự và kế hoạch | Khối lượng công việc, năng suất, năng lực ca và kịch bản bổ sung nguồn lực |
| Khám phá dữ liệu (Data Explorer) | OLAP: lọc, phân nhóm, drill-down, roll-up, pivot và xuất CSV |

![Giao diện tổng quan](web_v31/evidence/overview-real.png)

## Kiến trúc và mô hình dữ liệu

```mermaid
flowchart LR
    A[16 CSV nguồn] --> B[Python: nạp dữ liệu]
    B --> C[dbt: chuẩn hóa và kiểm tra chất lượng]
    C --> D[SQL Server: kho dữ liệu]
    D --> E[4 Data Mart / 9 View]
    E --> F[FastAPI / ECharts local]
    E --> G[Đồng bộ snapshot]
    G --> H[PostgreSQL trên Render]
    H --> I[Website trực tuyến]
```

### Kho dữ liệu đa chiều

Kho dữ liệu gồm 12 Dimension và 6 Fact, 18 khóa chính và 48 khóa ngoại được xác thực. SCD Type 0/1; không kết nối trực tiếp các Fact khác mức chi tiết. Tổng số dòng Fact là 1.289.914, không phải số vận đơn.

| Fact | Mức chi tiết | Số dòng |
|---|---|---:|
| `fact_shipment_lifecycle` | Một vận đơn | 183.434 |
| `fact_task` | Một nhiệm vụ | 684.254 |
| `fact_hub_visit` | Một lượt vận đơn qua kho | 263.751 |
| `fact_courier_trip` | Một chuyến vận chuyển | 119.294 |
| `fact_employee_shift` | Một ca nhân viên | 36.257 |
| `fact_hub_daily` | Một kho/ngày | 2.924 |

### Mô hình hình sao (Star Schema)

![Mô hình hình sao của fact_task](docs/images/schema-report/02_Star_task.png)

Các sơ đồ chi tiết: [Vận đơn](docs/images/schema-report/01_Star_shipment_lifecycle.png) · [Nhiệm vụ](docs/images/schema-report/02_Star_task.png) · [Lượt qua kho](docs/images/schema-report/03_Star_hub_visit.png) · [Chuyến vận chuyển](docs/images/schema-report/04_Star_courier_trip.png) · [Ca nhân viên](docs/images/schema-report/05_Star_employee_shift.png) · [Kho theo ngày](docs/images/schema-report/06_Star_hub_daily.png).

### Mô hình chòm sao (Galaxy Schema)

![Mô hình chòm sao ExpressCourierDW](docs/images/schema-report/Galaxy_ExpressCourierDW.png)

Xem [đặc tả thiết kế và Bus Matrix](docs/v3_1/ExpressCourierDW_v3_1_T05_DESIGN_REVISED.md) để tra cứu các chiều dùng chung, vai trò khóa ngoại và chỉ số vật lý.

### Các Data Mart

| Data Mart | Đối tượng sử dụng | Nội dung | Số View |
|---|---|---|---:|
| `mart_delivery` | Nhóm giao nhận | Chất lượng giao hàng và giao lại | 2 |
| `mart_hub` | Nhóm vận hành kho | Luồng và thời gian xử lý tại kho | 2 |
| `mart_transfer` | Nhóm trung chuyển | Luồng, thời gian chờ và chuyến | 3 |
| `mart_staff` | Nhóm quản lý nhân sự và kế hoạch | Khối lượng công việc và năng lực | 2 |

Chi tiết chỉ số và công thức: [đặc tả Data Mart](docs/v3_1/ExpressCourierDW_v3_1_T06_MART_CONTRACT.md), [tầng ngữ nghĩa](web_v31/registry.json).

## Dữ liệu và công nghệ

Bộ dữ liệu `data/ExpressCourierDW_v3_1_data.zip` chứa 16 CSV nguồn với 2.272.919 dòng, 16 CSV sạch tham chiếu và nhật ký lỗi mô phỏng. Bộ sinh dữ liệu dùng seed cố định; 32/32 CSV tái lập khớp SHA-256. Dữ liệu sạch chỉ dùng để kiểm chứng, không dùng để sửa dữ liệu ETL. Kỳ quan sát kết thúc tại 01/01/2026.

| Công nghệ | Phiên bản sử dụng / vai trò |
|---|---|
| Python | 3.12.10; sinh và nạp dữ liệu |
| SQL Server | 2022 Express 16.0.1000.6, compatibility 160; lưu kho dữ liệu |
| pandas / pyodbc | 3.1.1 / 5.3.0 cho bộ nạp; ODBC Driver 18 |
| dbt | dbt-core 1.12.6, dbt-sqlserver 1.12.2, pyodbc 5.4.0, PyYAML 6.0.3 trong môi trường riêng |
| PowerShell | 5.1 trở lên; điều phối và kiểm tra |
| FastAPI / Uvicorn | 0.165.0 / 0.55.0; cung cấp API và website |
| Giao diện | HTML, CSS, JavaScript, ECharts; thư viện giao diện đã đi kèm mã nguồn |
| PostgreSQL / psycopg | Lưu snapshot trực tuyến; psycopg 3.3.9, phiên bản máy chủ chưa xác nhận |
| Docker / Render | Đóng gói website trực tuyến, ảnh nền `python:3.12-slim` |

Phiên bản thư viện trực tiếp của bộ nạp và dbt được quy định trong `requirements-v31-loader.txt`, `requirements-v31-dbt.txt`; website dùng `web_v31/requirements.txt` với khoảng phiên bản, chưa khóa toàn bộ phụ thuộc gián tiếp.

## Cấu trúc mã nguồn

```text
ExpressCourierDW_v3_1/
├── README.md                 Hướng dẫn sử dụng
├── setup.ps1                 Cài môi trường phát triển
├── run_pipeline.ps1          Điều phối công đoạn và kiểm tra
├── data/                     CSV nén và bộ sinh dữ liệu
├── config/                   Cấu hình, đặc tả dữ liệu
├── scripts/v31/              Nạp và xử lý dữ liệu bằng Python
├── dbt/v3_1/                 Chuẩn hóa, Staging, kiểm tra chất lượng
├── dbt/v3_1_t10/             Mô hình Dimension/Fact và kiểm thử
├── sql/v3_1/                 SQL xây dựng kho dữ liệu và Data Mart
├── pipeline/                 Kiểm tra, điều phối, đóng gói
├── web_v31/                  Backend, giao diện và đồng bộ cloud
├── docs/                     Tài liệu thiết kế
├── evidence/                 Minh chứng, kế hoạch thực thi, kiểm thử
└── backup/                   Tệp .bak (chỉ có trong ZIP đầy đủ)
```

Tệp quan trọng: [hướng dẫn pipeline](PIPELINE_RUNBOOK.md), [mô tả cấu trúc](REPOSITORY_STRUCTURE.md), [kiểm tra bàn giao](SUBMISSION_READINESS.md), [tài liệu Web BI](web_v31/README.md). Các tài liệu này chứa chi tiết kỹ thuật dành cho người cần tìm hiểu sâu hơn.

## Kiểm thử và đánh giá

| Hạng mục | Kết quả |
|---|---|
| Mô hình kho dữ liệu | 12 Dimension, 6 Fact, 18 PK, 48 FK; 4 Data Mart/9 View |
| Tái lập dữ liệu nguồn | 32/32 CSV khớp mã băm |
| Kiểm thử Web | 44/44 kiểm thử đơn vị và API đạt |
| Sao lưu và phục hồi | Phục hồi thành công trong 75,819 giây trên máy nhóm; số dòng 6 Fact và cấu trúc DW khớp |
| Điều phối | Có thứ tự công đoạn, kiểm tra điều kiện, ghi log và dừng khi lỗi; các bước ghi SQL còn giới hạn |
| Tối ưu | 6 chỉ mục SQL; tải các phần snapshot bằng một truy vấn và lập chỉ mục ngày trong bộ nhớ |

<details>
<summary>Bảng đánh giá hiệu năng truy vấn SQL và kế hoạch thực thi</summary>

| Truy vấn | Trước (ms) | Sau (ms) | Giảm thời gian | Lượt đọc trước | Lượt đọc sau | Kế hoạch thực thi |
|---|---:|---:|---:|---:|---:|---|
| Q1_july_yoy | 138.185 | 62.083 | 55.07% | 5041 | 260 | [trước](evidence/index_plans/before_Q1_july_yoy.sqlplan) / [sau](evidence/index_plans/after_Q1_july_yoy.sqlplan) |
| Q2_delivery_attempts | 231.986 | 32.462 | 86.01% | 38784 | 197 | [trước](evidence/index_plans/before_Q2_delivery_attempts.sqlplan) / [sau](evidence/index_plans/after_Q2_delivery_attempts.sqlplan) |
| Q3_hub_stages | 74.519 | 19.014 | 74.48% | 8759 | 286 | [trước](evidence/index_plans/before_Q3_hub_stages.sqlplan) / [sau](evidence/index_plans/after_Q3_hub_stages.sqlplan) |
| Q4_transfer_load | 37.809 | 3.016 | 92.02% | 2637 | 103 | [trước](evidence/index_plans/before_Q4_transfer_load.sqlplan) / [sau](evidence/index_plans/after_Q4_transfer_load.sqlplan) |
| Q5_peak_week | 322.946 | 29.858 | 90.75% | 77354 | 240 | [trước](evidence/index_plans/before_Q5_peak_week.sqlplan) / [sau](evidence/index_plans/after_Q5_peak_week.sqlplan) |
| Q6_staff_capacity | 4864.727 | 4070.708 | 16.32% | 724620 | 651025 | [trước](evidence/index_plans/before_Q6_staff_capacity.sqlplan) / [sau](evidence/index_plans/after_Q6_staff_capacity.sqlplan) |

Thời gian trung vị với bộ nhớ đệm đã nạp; kết quả trước/sau của cả sáu truy vấn khớp nhau. Đây là phép đo SQL, không phải thời gian tải website. Chi tiết tại [minh chứng nghiệm thu](evidence/accepted/) và [kế hoạch thực thi](evidence/index_plans/).

</details>

## Hạn chế

- Dữ liệu và định mức nhân sự mang tính mô phỏng; What-if đánh giá kịch bản trên dữ liệu lịch sử, không phải dự báo hoặc lập lịch thực tế. Vai trò TRANSFER chưa có định mức.
- Bản sao lưu đã được phục hồi thử trên cùng máy. Chưa kiểm chứng đầy đủ quá trình chạy trên máy mới; chưa hỗ trợ tái lập ETL end-to-end trên môi trường tùy ý. Giới hạn và phương án xử lý được trình bày tại [tài liệu kỹ thuật](docs/REBUILD_ISOLATION.md).
- Website trực tuyến có độ trễ khởi động và giới hạn tài nguyên/thời hạn Render Free. Xem lưu ý ở phần cài đặt và chạy chương trình.

## Thành viên và phân công

**Nhóm 06 – Nhóm lớp 01**

Giảng viên hướng dẫn: TS. Nguyễn Thị Thu Hiên.

| STT | Họ và tên | MSSV | Vai trò chính | Công việc được phân công | Tỷ lệ đóng góp |
|---:|---|---|---|---|---:|
| 1 | Bùi Phương Minh | B23DCKD043 | Thiết kế và phát triển hệ thống | Phân tích yêu cầu nghiệp vụ.<br>Thiết kế kiến trúc và mô hình kho dữ liệu đa chiều.<br>Hoàn thiện bộ sinh dữ liệu, quy trình nạp, làm sạch, chuẩn hóa và biến đổi dữ liệu.<br>Xây dựng Dimension, Fact, Data Mart và KPI.<br>Phát triển website phân tích, OLAP, What-if và triển khai Render. | 25% |
| 2 | Vũ Thị Thùy Dung | B23DCKD018 | Xây dựng và xử lý dữ liệu | Xây dựng kịch bản mô phỏng nghiệp vụ.<br>Thiết kế cấu trúc dữ liệu nguồn và bộ sinh dữ liệu.<br>Tham gia xây dựng quy trình nạp và xử lý dữ liệu. | 25% |
| 3 | Nguyễn Mạnh Hùng | B23DCKD027 | Tích hợp, kiểm thử và tối ưu hệ thống | Thiết lập môi trường cơ sở dữ liệu.<br>Tích hợp và kiểm tra khả năng thực thi pipeline.<br>Kiểm thử chất lượng dữ liệu và đối soát kết quả Fact, Data Mart.<br>Đánh giá hiệu năng truy vấn trước và sau tối ưu.<br>Kiểm tra và bàn giao sản phẩm. | 25% |
| 4 | Vũ Thị Hoài | B23DCKD023 | Trực quan hóa và xây dựng báo cáo | Trình bày các chỉ số và biểu đồ phân tích.<br>Tổng hợp nội dung thiết kế, triển khai và kết quả thực nghiệm.<br>Tổng hợp hình ảnh minh chứng và hoàn thiện báo cáo. | 25% |

Phân công và tỷ lệ đóng góp thống nhất theo Phiếu phân công nhiệm vụ & đánh giá nhóm trong báo cáo học phần. Tỷ lệ đóng góp không phải điểm đánh giá cá nhân.
