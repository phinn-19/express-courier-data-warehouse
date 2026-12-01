# ExpressCourierDW v3.1 — Kho dữ liệu chuyển phát nhanh

![Python 3.12](docs/images/badges/python.svg) ![SQL Server 2022](docs/images/badges/sql-server.svg) ![dbt](docs/images/badges/dbt.svg) ![FastAPI](docs/images/badges/fastapi.svg) ![Apache ECharts](docs/images/badges/echarts.svg)
![PostgreSQL](docs/images/badges/postgresql.svg) ![Docker](docs/images/badges/docker.svg) ![Render](docs/images/badges/render.svg) ![PowerShell](docs/images/badges/powershell.svg)
![12 bảng chiều](docs/images/badges/dimensions.svg) ![6 bảng sự kiện](docs/images/badges/facts.svg) ![4 Data Mart](docs/images/badges/data-marts.svg) ![9 View](docs/images/badges/sql-views.svg) ![2024–2025](docs/images/badges/data-period.svg)

[Website trực tuyến](https://expresscourier-bi.onrender.com) · [GitHub](https://github.com/phinn-19/express-courier-data-warehouse) · [Hướng dẫn điều phối](PIPELINE_RUNBOOK.md) · [Kiểm tra bàn giao](SUBMISSION_READINESS.md)

## Mục lục

- [Tổng quan](#tổng-quan)
- [Giao diện phân tích](#giao-diện-phân-tích)
- [Kiến trúc hệ thống](#kiến-trúc-hệ-thống)
- [Mô hình dữ liệu đa chiều](#mô-hình-dữ-liệu-đa-chiều)
- [Dữ liệu và công nghệ](#dữ-liệu-và-công-nghệ)
- [Cấu trúc thư mục](#cấu-trúc-thư-mục)
- [Cài đặt và chạy chương trình](#cài-đặt-và-chạy-chương-trình)
- [Sao lưu và phục hồi](#sao-lưu-và-phục-hồi)
- [Điều phối và kiểm thử](#điều-phối-và-kiểm-thử)
- [Chạy website trên máy cá nhân](#chạy-website-trên-máy-cá-nhân)
- [Triển khai trên Render](#triển-khai-trên-render)
- [Kết quả và đánh giá hiệu năng](#kết-quả-và-đánh-giá-hiệu-năng)
- [Khả năng tái lập](#khả-năng-tái-lập)
- [Hạn chế](#hạn-chế)
- [Thành viên và phân công](#thành-viên-và-phân-công)
- [Gói bàn giao](#gói-bàn-giao)

Kho dữ liệu phục vụ phân tích giao nhận, vận hành kho, trung chuyển và năng lực nhân sự của doanh nghiệp giả định tại **Hà Nội và TP.HCM**. Dữ liệu mô phỏng trong **2024–2025**, chốt quan sát tại **01/01/2026 00:00**, giờ Việt Nam. Không có vận chuyển liên tỉnh.

Bài tập lớn môn Kho dữ liệu — Nhóm 06, nhóm lớp 01.

- Mã nguồn: [ExpressCourierDW v3.1](https://github.com/phinn-19/express-courier-data-warehouse/tree/submission/v3-1-final).
- Website: [expresscourier-bi.onrender.com](https://expresscourier-bi.onrender.com/).
- Hướng dẫn thực thi: [PIPELINE_RUNBOOK.md](PIPELINE_RUNBOOK.md).
- Tài liệu kỹ thuật: [PROJECT_AUDIT.md](PROJECT_AUDIT.md), [SUBMISSION_READINESS.md](SUBMISSION_READINESS.md).

## Tổng quan

Hệ thống theo dõi vận đơn qua lấy hàng, nhập kho, chờ/phân loại/xuất kho, trung chuyển, giao lại và hoàn. Kho dữ liệu trả lời nhu cầu theo thời gian, chất lượng giao hàng/SLA, thời gian lưu kho, tải trung chuyển, tồn việc, hiệu suất ca và kịch bản bổ sung năng lực.

Quy trình ETL/ELT nạp nguyên vẹn dữ liệu nguồn vào tầng Raw, kiểm tra mã băm và lưu bản dữ liệu bất biến; chuẩn hóa bằng dbt, kiểm tra chất lượng dữ liệu, xử lý giá trị không xác định và cách ly bản ghi không hợp lệ. Kho dữ liệu gồm 12 bảng chiều (Dimension), 6 bảng sự kiện (Fact) có khóa chính và khóa ngoại vật lý, 4 Data Mart được cung cấp qua 9 View. Hệ thống kiểm tra mức chi tiết, tính nhất quán, độ bao phủ và đối soát dữ liệu. Các chiều sử dụng SCD Type 0/1. Bộ dữ liệu sạch tham chiếu chỉ dùng để kiểm chứng, không dùng để sửa hoặc điền dữ liệu trong ETL.

Website phân tích sử dụng FastAPI, gồm sáu trang: Tổng quan, Giao nhận, Vận hành kho, Trung chuyển, Nhân sự & kế hoạch và Data Explorer (khám phá dữ liệu). Tầng ngữ nghĩa quy định mức chi tiết, bộ lọc, chỉ số và công thức tính; hỗ trợ OLAP (slice/dice, drill-down/roll-up, pivot), xuất CSV và phân tích kịch bản What-if. Website trực tuyến đọc bản dữ liệu đồng bộ (snapshot) từ PostgreSQL; dữ liệu được nén gzip, chia thành các phần và công bố trong một giao dịch. Chương trình đồng bộ đọc dữ liệu từ Data Mart trên máy nguồn.

## Giao diện phân tích

![Giao diện tổng quan ExpressCourierDW v3.1](web_v31/evidence/overview-real.png)

Giao diện tổng quan với dữ liệu mô phỏng tháng 7/2025. Sáu trang phân tích sử dụng chung tầng ngữ nghĩa và quy tắc của Data Mart.

## Kiến trúc hệ thống

### Kiến trúc tổng thể

```mermaid
flowchart LR
  CSV[16 CSV nguồn + danh mục kiểm tra] --> ETL[Nạp bằng Python và biến đổi bằng dbt]
  ETL --> DW[SQL Server: 12 bảng chiều / 6 bảng sự kiện]
  DW --> MART[4 Data Mart / 9 View]
  MART --> SEM[registry.json + engine.py]
  SEM --> LOCAL[Website FastAPI trên máy cá nhân]
  MART --> SYNC[sync.py: đồng bộ độc lập]
  SYNC --> PG[PostgreSQL: snapshot V2 nén gzip]
  PG --> CLOUD[FastAPI trên Render qua Docker]
  LOCAL --> UI[ECharts / OLAP / What-if / CSV]
  CLOUD --> UI
```

### Luồng xử lý ETL/ELT

```mermaid
flowchart TD
  G[Bộ sinh dữ liệu với seed cố định] --> C[16 CSV sạch tham chiếu]
  C --> I[Tạo lỗi theo seed cố định]
  I --> Z[ZIP chính thức: 16 raw CSV + manifest]
  Z --> R[raw_loader.py: raw + audit.RawSnapshot]
  R --> T[run_staging.py: dbt/v3_1 normalize, quality, staging, audit]
  T --> P[audit.TransformPublication T09]
  P --> D[run_dimensions.py: 12 bảng chiều vật lý]
  D --> H[run_hub_visit.py: fact_hub_visit]
  H --> F[run_remaining_facts.py: 5 Fact còn lại]
  F --> M[run_marts.py: 9 View / 4 Mart]
  M --> W[store.read_local + registry.json + engine.py]
  W --> API[FastAPI / OLAP / What-if]
  M --> S[sync.py: đồng bộ trên máy nguồn]
  S --> PG[PostgreSQL: snapshot nén, giao dịch]
  PG --> CW[Web Render: đọc snapshot]
  C -. đối chiếu độc lập sau biến đổi .-> Q[evaluate_t09_oracle.py]
  T -. kết quả đã xây .-> Q
```

Bảng lưu dữ liệu trực tuyến: `public.ecdw_web_snapshot_v2`. Không kết nối trực tiếp các Fact/View khác mức chi tiết. Tỷ lệ và trung bình được tính từ tổng tử và tổng mẫu hợp lệ; tồn kho sử dụng giá trị tại biên kỳ, không cộng tồn qua ngày.

## Mô hình dữ liệu đa chiều

| Fact | Mức chi tiết | Số dòng đã nghiệm thu |
|---|---|---:|
| `fact_shipment_lifecycle` | Một vận đơn, kể cả chưa kết thúc | 183.434 |
| `fact_task` | Một nhiệm vụ, phân biệt loại nhiệm vụ và mã nhiệm vụ nguồn | 684.254 |
| `fact_hub_visit` | Một lượt vận đơn qua kho (`visit_id`) | 263.751 |
| `fact_hub_daily` | Một kho/ngày | 2.924 |
| `fact_courier_trip` | Một chuyến (`trip_id`) | 119.294 |
| `fact_employee_shift` | Một ca ghi nhận (`shift_id`) | 36.257 |

Tổng **1.289.914** là tổng số hàng của **các mức chi tiết khác nhau**, không phải số vận đơn. 12 Dimension: Date, Hub, Area, Service, Employee, Role, Task Type, Task State, Shipment Status, Visit Type, Trip Type, Shift Status. Khóa thay thế sử dụng giá trị quy ước `-1 Unknown`, `-2 N/A` theo hợp đồng.

Ma trận nghiệp vụ (Bus Matrix): D/A/H thể hiện các vai trò của chiều ngày, khu vực và kho; X biểu thị khóa ngoại áp dụng:

| Fact | Date | Hub | Area | Service | Employee | Role | Task Type | Task State | Shipment Status | Visit Type | Trip Type | Shift Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Shipment lifecycle | D | H | A | X | — | — | — | — | X | — | — | — |
| Task | D | H | A | X | X | X | X | X | — | — | — | — |
| Hub visit | D | X | — | — | — | — | — | — | — | X | — | — |
| Hub daily | X | X | — | — | — | — | — | — | — | — | — | — |
| Courier trip | D | H | X | — | X | X | — | — | — | — | X | — |
| Employee shift | X | X | — | — | X | X | — | — | — | — | — | X |

Định nghĩa mức chi tiết, chỉ số, vai trò của chiều ngày và SCD: [T04](docs/v3_1/ExpressCourierDW_v3_1_T04_FINAL_SPEC.md), [T05](docs/v3_1/ExpressCourierDW_v3_1_T05_DESIGN_REVISED.md). KPI và đặc tả 4 Data Mart/9 View: [T06](docs/v3_1/ExpressCourierDW_v3_1_T06_MART_CONTRACT.md), [registry.json](web_v31/registry.json).

### Mô hình hình sao (Star Schema)

![Mô hình hình sao: fact_task và các chiều nhiều vai trò](docs/images/star-schema.svg)

`fact_task` có 14 FK tham chiếu 8 Dimension, gồm các vai trò Date/Hub/Area. Sơ đồ được tạo từ đặc tả mô hình vật lý.

### Mô hình chòm sao (Galaxy Schema)

![Mô hình chòm sao: sáu Fact dùng chung 12 bảng chiều](docs/images/galaxy-schema.svg)

Sáu bảng sự kiện dùng chung các bảng chiều nhất quán; không kết nối các Fact khác mức chi tiết. [Ma trận 48 vai trò khóa ngoại](docs/images/galaxy-matrix.svg) và [nguồn đặc tả](docs/images/SCHEMA_SOURCES.json) cho biết chi tiết. Sinh lại bằng `python pipeline/render_schema.py`.

## Dữ liệu và công nghệ

`data/ExpressCourierDW_v3_1_data.zip` (65.121.121 byte) gồm 16 CSV nguồn, 16 CSV sạch tham chiếu và một CSV nhật ký lỗi. Dữ liệu nguồn có **2.272.919 dòng**, bao gồm lỗi mô phỏng có chủ đích. Bộ sinh dữ liệu và chương trình kiểm tra nằm tại `data/generator/scripts/`. Mã SHA-256 và danh mục dữ liệu: [ARCHIVE_PROVENANCE.json](data/ARCHIVE_PROVENANCE.json).

| Thành phần | Phiên bản sử dụng |
|---|---|
| Python / Windows | Python 3.12.10; Windows, PowerShell 5.1+ cho script |
| SQL Server | 2022 Express 16.0.1000.6, mức tương thích 160 |
| ODBC | Driver 18, xác thực Windows |
| Nạp dữ liệu | pandas 3.1.1, pyodbc 5.3.0 |
| Môi trường dbt | dbt-core 1.12.6, dbt-sqlserver 1.12.2, pyodbc 5.4.0, PyYAML 6.0.3 |
| Website | FastAPI 0.165.0, Uvicorn 0.55.0, psycopg 3.3.9 |
| Docker | Ảnh nền `python:3.12-slim` |
| Giao diện | HTML/CSS/JS; ECharts, Lucide, Be Vietnam Pro được cung cấp cùng mã nguồn; không cần npm khi chạy |

Tệp yêu cầu của bộ nạp và dbt cố định phiên bản thư viện trực tiếp; thư viện website và kiểm thử sử dụng khoảng phiên bản. Chưa cố định toàn bộ thư viện phụ thuộc gián tiếp. Phiên bản PostgreSQL trên Render chưa được xác nhận.

## Cấu trúc thư mục

```text
README.md, PROJECT_AUDIT.md, REPOSITORY_STRUCTURE.md
PIPELINE_RUNBOOK.md, SUBMISSION_READINESS.md
setup.ps1, run_pipeline.ps1
data/           Dữ liệu nén, bộ sinh và thông tin nguồn gốc
config/        Đặc tả, cấu hình mẫu và cấu hình kiểm thử
pipeline/       Điều phối, kiểm tra ngoại tuyến, đóng gói mã nguồn
scripts/v31/    Chương trình Python xử lý dữ liệu
dbt/v3_1/       Chuẩn hóa, chất lượng, Staging, kiểm thử T09
dbt/v3_1_t10/   Mô hình Dimension/Fact và kiểm thử T10
sql/v3_1/       SQL tạo và nạp bảng, 9 View phân tích
web_v31/        FastAPI, tầng ngữ nghĩa, giao diện, đồng bộ, kiểm thử
docs/v3_1/      thiết kế và hướng dẫn theo giai đoạn
evidence/       Minh chứng nghiệm thu và kiểm tra
backup/         Tệp sao lưu (chỉ trong ZIP đầy đủ)
```

Vai trò từng nhóm và danh sách đầy đủ: [REPOSITORY_STRUCTURE.md](REPOSITORY_STRUCTURE.md), `evidence/audit/package_manifest.csv`. Không đóng gói môi trường ảo, bộ nhớ đệm hoặc nhật ký tạm thời.

## Cài đặt và chạy chương trình

### Chọn cách chạy

| Mục đích | Thao tác |
|---|---|
| Xem sản phẩm nhanh | Mở website trực tuyến; chờ dịch vụ khởi động và nạp đủ 9 View |
| Chạy thử trên máy cá nhân | Phục hồi tệp `.bak` trong ZIP, cài môi trường website, chạy FastAPI theo hướng dẫn dưới đây |
| Kiểm tra mã nguồn và dữ liệu | Cài môi trường Python/dbt, chạy các bước kiểm tra ngoại tuyến theo [Điều phối và kiểm thử](#điều-phối-và-kiểm-thử) |

### Cài đặt website trên máy cá nhân

Yêu cầu: Windows, SQL Server 2022 Express hoặc bản SQL Server 2022 tương thích, SQL Server Management Studio (SSMS), Microsoft ODBC Driver 18, Python 3.12, PowerShell 5.1 trở lên. Cần tài khoản Windows có quyền phục hồi cơ sở dữ liệu (hoặc nhờ quản trị viên thực hiện) và đọc các đối tượng DW/Mart/audit. Cần Internet để cài thư viện phụ thuộc; nên có tối thiểu khoảng 20 GB dung lượng trống tại nơi giải nén và lưu cơ sở dữ liệu (bản sao lưu khoảng 4,17 GiB, tệp dữ liệu và nhật ký được cấp phát khoảng 7,56 GiB, chưa tính môi trường Python và file ZIP).

Tải bản `Nhom06.zip` từ thư mục nộp bài của học phần, giải nén vào thư mục mới. Nếu chỉ tải mã nguồn từ GitHub, cần lấy thêm tệp sao lưu từ ZIP đầy đủ. Mở PowerShell tại thư mục chứa `README.md`, `web_v31/` và `setup.ps1`.

```powershell
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\web_v31\requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

Nếu `.venv` đã tồn tại và đã cài đúng thư viện phụ thuộc, không cần tạo lại. Tiếp tục [Sao lưu và phục hồi](#sao-lưu-và-phục-hồi) và [Chạy website trên máy cá nhân](#chạy-website-trên-máy-cá-nhân). Chạy Web trên máy cá nhân không cần Docker, PostgreSQL, tài khoản Render, dbt hoặc đồng bộ trực tuyến.

### Cài đặt đầy đủ môi trường phát triển và kiểm thử (tùy chọn)

Dùng thư mục giải nén mới chưa có `.venv` hoặc `.venv-dbt` (script từ chối ghi đè venv hiện có):

```powershell
Get-Help .\setup.ps1 -Examples
.\setup.ps1                         # chỉ xem kế hoạch
.\setup.ps1 -Install -IncludeTests  # tạo 2 venv riêng, cần Internet
.\run_pipeline.ps1 -Stage Environment -Execute
.\run_pipeline.ps1 -Stage Raw -SourceOnly -Execute
.\run_pipeline.ps1 -Stage Validate -Execute
```

Script cài đặt không tạo cơ sở dữ liệu, không chạy ETL hoặc tự đồng bộ lên Render. Cấu hình mẫu sử dụng xác thực Windows và được sao chép thành `profiles.yml`; không đưa cấu hình kết nối cá nhân lên GitHub. Chưa kiểm thử cài đặt mới trên máy khác; xem [Dữ liệu và công nghệ](#dữ-liệu-và-công-nghệ).

## Sao lưu và phục hồi

### Tệp sao lưu và kết quả phục hồi

- Tệp: `backup/ExpressCourierDW_V3_1_Submission_20261201_165438.bak` trong bản ZIP nộp đầy đủ, dung lượng khoảng 4,17 GiB. Tệp `.bak` không được đưa lên GitHub.
- Bản sao lưu SQL Server 2022 sử dụng `COPY_ONLY, CHECKSUM` và đã được phục hồi thành công vào cơ sở dữ liệu kiểm thử độc lập trên cùng máy, không ghi đè cơ sở dữ liệu nguồn.
- Phục hồi 546.497 trang dữ liệu trong 75,819 giây. Số dòng 6 Fact, cấu trúc kho dữ liệu và số dòng View giao nhận khớp kết quả nghiệm thu. Kết quả này kiểm chứng khả năng phục hồi, không phải tái lập ETL từ đầu.

### Phục hồi bằng SSMS

1. Cài SQL Server 2022, khởi động instance và mở SSMS, kết nối bằng xác thực Windows. Không phục hồi vào SQL Server phiên bản thấp hơn bản nguồn. Ghi lại tên server/instance thực tế để dùng khi chạy Web.
2. Giải nén tệp sao lưu. Đặt tệp ở thư mục mà tài khoản dịch vụ SQL Server có quyền đọc. Có thể sao chép vào thư mục Backup mặc định của instance; xem bằng `SELECT SERVERPROPERTY('InstanceDefaultBackupPath');`.
3. Trong SSMS, nhấn chuột phải **Databases → Restore Database...**. Chọn **Device → ... → Add**, chọn file `.bak` rồi OK.
4. Đặt cơ sở dữ liệu đích là **`ExpressCourierDW_V3_1`** (website kiểm tra đúng tên này). Nếu tên đã tồn tại, dừng và sử dụng phiên bản máy chủ riêng chưa có cơ sở dữ liệu cùng tên; không ghi đè cơ sở dữ liệu hiện hữu.
5. Tab **Files**: chọn **Relocate all files to folder** hoặc chỉnh đường dẫn của cả tệp dữ liệu và nhật ký sang thư mục SQL Server có quyền ghi, đủ dung lượng. Không giữ đường dẫn ổ D từ máy nhóm nếu máy khác không có thư mục đó. Tên logic của tệp dữ liệu: `ExpressCourierDW_V3_1`; tên logic của tệp nhật ký: `ExpressCourierDW_V3_1_log`.
6. Tab **Options**: không chọn **Overwrite the existing database (WITH REPLACE)**; chọn trạng thái phục hồi `RESTORE WITH RECOVERY`. Kiểm tra tên đích và đường dẫn file không trùng database đang sử dụng, sau đó bấm OK. Làm mới mục Databases; cơ sở dữ liệu phải ở trạng thái ONLINE.

Có thể kiểm tra tệp sao lưu trước khi phục hồi bằng SQL sau (sửa đường dẫn theo vị trí thực tế mà SQL Server đọc được):

```sql
USE master;
RESTORE VERIFYONLY
FROM DISK = N'C:\Backup\ExpressCourierDW_V3_1_Submission_20261201_165438.bak'
WITH CHECKSUM;
RESTORE FILELISTONLY
FROM DISK = N'C:\Backup\ExpressCourierDW_V3_1_Submission_20261201_165438.bak';
```

Nếu báo lỗi đường dẫn hoặc từ chối truy cập, kiểm tra quyền của **tài khoản dịch vụ SQL Server**, không phải chỉ quyền của tài khoản mở SSMS. `VERIFYONLY` không thay thế thao tác phục hồi; bản sao lưu đã được phục hồi thử thành công.

### Kiểm tra sau phục hồi

```sql
USE [ExpressCourierDW_V3_1];
SELECT DB_NAME() AS database_name;
SELECT COUNT(*) AS dimension_count FROM sys.tables
WHERE schema_id = SCHEMA_ID('dw') AND name LIKE 'dim[_]%';
SELECT COUNT(*) AS fact_count FROM sys.tables
WHERE schema_id = SCHEMA_ID('dw') AND name LIKE 'fact[_]%';
SELECT SCHEMA_NAME(schema_id) AS mart_name, COUNT(*) AS view_count
FROM sys.views WHERE SCHEMA_NAME(schema_id) LIKE 'mart[_]%' GROUP BY schema_id;
SELECT 'Shipment' AS fact, COUNT_BIG(*) AS total FROM dw.fact_shipment_lifecycle
UNION ALL SELECT 'Task', COUNT_BIG(*) FROM dw.fact_task
UNION ALL SELECT 'Hub Visit', COUNT_BIG(*) FROM dw.fact_hub_visit
UNION ALL SELECT 'Hub Daily', COUNT_BIG(*) FROM dw.fact_hub_daily
UNION ALL SELECT 'Courier Trip', COUNT_BIG(*) FROM dw.fact_courier_trip
UNION ALL SELECT 'Employee Shift', COUNT_BIG(*) FROM dw.fact_employee_shift;
SELECT COUNT_BIG(*) AS delivery_mart_rows FROM mart_delivery.v_shipment_cohort_daily;
```

| Kiểm tra | Kết quả phục hồi |
|---|---:|
| Bảng chiều / bảng sự kiện | 12 / 6 |
| View theo giao nhận / kho / trung chuyển / nhân sự | 2 / 2 / 3 / 2 |
| Tổng View | 9 |
| Vận đơn / nhiệm vụ | 183.434 / 684.254 |
| Lượt qua kho / kho theo ngày | 263.751 / 2.924 |
| Chuyến vận chuyển / ca nhân viên | 119.294 / 36.257 |
| Tổng dòng 6 Fact (khác mức chi tiết) | 1.289.914 |
| `mart_delivery.v_shipment_cohort_daily` | 91.204 |

Nếu kết quả khớp, tiếp tục mục [Chạy website trên máy cá nhân](#chạy-website-trên-máy-cá-nhân). Có thể dùng `DBCC CHECKDB (N'ExpressCourierDW_V3_1') WITH PHYSICAL_ONLY, NO_INFOMSGS;` để kiểm tra bổ sung; chưa công bố kết quả DBCC đầy đủ riêng trong tài liệu này. Khả năng phục hồi đã được kiểm chứng trên máy nhóm; chưa kiểm thử website trên một máy khác.

## Điều phối và kiểm thử

```powershell
.\run_pipeline.ps1 -Stage All -Plan
.\run_pipeline.ps1 -Stage GenerateData -Execute  # kết quả mới trong evidence/runs
.\pipeline\parse_dbt.ps1 -Stage t09
.\pipeline\parse_dbt.ps1 -Stage t10
.\.venv\Scripts\python.exe -B -m pytest .\web_v31\tests -q
```

Script `run_pipeline.ps1` điều phối theo thứ tự: nạp Raw → biến đổi và kiểm tra chất lượng → xây dựng bảng chiều → bảng lượt qua kho → 5 bảng sự kiện còn lại → Data Mart → kiểm thử → kiểm tra chỉ mục. Các bước ghi cơ sở dữ liệu chỉ lập kế hoạch trong bản bàn giao do chưa có môi trường tái lập cô lập được xác minh. `All` không thực hiện đo hiệu năng, chạy lại dữ liệu, đồng bộ trực tuyến hoặc khởi động website. `Index -Execute` kiểm tra minh chứng; `-DatabaseChecks` kiểm tra danh mục SQL bằng SELECT, không tạo hoặc xóa chỉ mục.

| Bước | Chương trình | Đầu vào → đầu ra | Phạm vi thực thi |
|---|---|---|---|
| Environment | `check_submission.py`; tùy chọn `rebuild_profile.py` | Thư viện, cấu hình → báo cáo | Ngoại tuyến; chỉ đọc SELECT |
| GenerateData | `generate_data.py` → 4 script gốc | Seed → CSV sạch/nguồn và kết quả kiểm tra | Tạo dữ liệu và đối chiếu 32 mã băm |
| Raw | `raw_loader.py` | 16 CSV nguồn → bản dữ liệu | Chạy `-SourceOnly`; chưa cho phép nạp SQL |
| Transform | `run_staging.py` | Bản dữ liệu Raw → Staging, kiểm tra chất lượng và công bố | Lập kế hoạch; chưa kiểm thử trên TEST |
| Dimensions | `run_dimensions.py` | Dữ liệu T09 đã xác nhận → 12 bảng chiều | Lập kế hoạch; cần trạng thái khởi tạo phù hợp |
| Facts | `run_hub_visit.py` → `run_remaining_facts.py` | Bảng chiều và dữ liệu liên kết → 6 Fact | Lập kế hoạch; giữ mức chi tiết, chỉ số vật lý và FK |
| Marts | `run_marts.py` | 6 Fact cùng phiên bản dữ liệu → 9 View | Lập kế hoạch; không thay đổi cơ sở dữ liệu chính |
| Validate | `check_submission.py` | Mã nguồn, dữ liệu, minh chứng → kết quả kiểm tra | Ngoại tuyến; không thay thế kiểm thử SQL |
| Index | `check_submission.py --indexes` | Minh chứng → kiểm tra mã băm | Không tạo/xóa chỉ mục hoặc đo hiệu năng |
| All | `run_pipeline.ps1 -Stage All -Plan` | Thứ tự công đoạn → kế hoạch | Không đồng bộ/khởi động website; chưa cho phép ghi SQL |

Đường dẫn, đầu vào, đầu ra, điều kiện thành công và lệnh chi tiết trong [PIPELINE_RUNBOOK.md](PIPELINE_RUNBOOK.md).

## Chạy website trên máy cá nhân

Sau khi cài thư viện và phục hồi cơ sở dữ liệu với đúng tên `ExpressCourierDW_V3_1`, mở PowerShell ở thư mục gốc của bản bàn giao. Thay `localhost\SQLEXPRESS` bằng tên server/instance đã kết nối thành công trong SSMS (ví dụ `localhost` nếu instance mặc định).

```powershell
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
Remove-Item Env:SQLSERVER_CONNECTION_STRING -ErrorAction SilentlyContinue
$env:SQLSERVER_SERVER = 'localhost\SQLEXPRESS'
$env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe -B -m uvicorn app:app --app-dir .\web_v31 --host 127.0.0.1 --port 8000
```

Mở [http://127.0.0.1:8000](http://127.0.0.1:8000) và [API kiểm tra trạng thái](http://127.0.0.1:8000/api/health). Đợi nạp bộ nhớ đệm, kiểm tra `status: ready`, `available: 9`, `expected: 9`, `connection_error: false`. Nếu `loading: true`, chờ và làm mới. Để dừng Web, nhấn Ctrl+C trong PowerShell.

Kiểm tra nhanh: chọn tháng 7/2025, toàn bộ khu vực và dịch vụ, Giao nhận → chỉ số Đã giao. Kết quả tham chiếu là 9.704 đơn đã giao; số vận đơn 9.893. Trong Data Explorer, chọn chiều Ngày hoặc Tuần ISO để nhìn chuỗi thời gian, hoặc biểu đồ cột (Bar) khi chỉ có một nhóm. Biểu đồ đường (Line) với chiều Năm trong một tháng chỉ có một điểm. Thử Pivot, Roll-up/Drill-down, CSV và What-if theo các trang liên quan.

Nếu chưa có dữ liệu, kiểm tra máy chủ đang chạy, đúng tên cơ sở dữ liệu, ODBC Driver 18, quyền xác thực Windows đối với DW/Mart/audit, và thông tin liên kết dữ liệu giữa các tầng. Nếu `DATABASE_URL` hoặc `SQLSERVER_CONNECTION_STRING` còn được đặt, ứng dụng có thể kết nối sai nguồn. Không xóa cơ sở dữ liệu hoặc chạy các chương trình ghi ETL để xử lý lỗi website. Kiểm thử đơn vị và API sử dụng dữ liệu kiểm thử nội bộ, không cần cơ sở dữ liệu. Không dùng `tests/serve_fixture.py` để vận hành chính thức.

Biến môi trường: `DATABASE_URL` dùng cho PostgreSQL trực tuyến; `SQLSERVER_SERVER`/`SQLSERVER_CONNECTION_STRING` dùng để kết nối SQL Server trên máy cá nhân; `DASHBOARD_REFRESH_SECONDS` mặc định 60 giây (chu kỳ làm mới), `DATA_STALE_SECONDS` mặc định 900 giây (ngưỡng cảnh báo dữ liệu cũ). `.env.example` là cấu hình tham khảo, ứng dụng không tự nạp `.env`. Khi chạy trên máy cá nhân không cần mật khẩu PostgreSQL.

## Triển khai trên Render

Website được đóng gói bằng Docker, sử dụng thư mục gốc `web_v31`, tệp `./Dockerfile` và lắng nghe tại `0.0.0.0:${PORT:-10000}`. Biến `DATABASE_URL` trên Render chứa địa chỉ kết nối nội bộ PostgreSQL; không lưu địa chỉ kết nối có mật khẩu trong mã nguồn. Đường dẫn `/api/health` cung cấp trạng thái sẵn sàng và thời điểm đồng bộ dữ liệu.

Chương trình `sync.py` chạy trên máy chứa SQL Server khi cần cập nhật dữ liệu trực tuyến. Không khởi động thêm tiến trình nếu đồng bộ đang chạy:

```powershell
$secureUrl = Read-Host 'Render External PostgreSQL URL' -AsSecureString
$env:DATABASE_URL = [System.Net.NetworkCredential]::new('', $secureUrl).Password
.\.venv\Scripts\python.exe -B .\web_v31\sync.py --watch 300
```

Bảng `ecdw_web_snapshot_v2` lưu dữ liệu nén gzip theo từng phần tối đa 2.000 dòng, kèm danh mục và mã kiểm tra. Quá trình công bố sử dụng khóa PostgreSQL (advisory lock) và một giao dịch; quá trình đọc sử dụng mức cô lập repeatable-read. Khi đồng bộ thất bại, bản dữ liệu hợp lệ trước đó được giữ lại. SQL Server không cần mở kết nối ra Internet. Chi tiết: [tài liệu website](web_v31/README.md).

### Lưu ý khi sử dụng website trực tuyến

- Render Free tự động chuyển sang trạng thái ngủ sau 15 phút không có truy cập. Lần truy cập tiếp theo có thể mất khoảng một phút hoặc lâu hơn để khởi động và nạp dữ liệu.
- Trong lúc nạp bộ nhớ đệm, giao diện có thể tạm báo chưa đủ 9 View hoặc chưa có dữ liệu. Chờ hệ thống khởi tạo rồi nhấn **Làm mới**; có thể cần làm mới thêm một lần. Nếu vẫn chưa hiển thị, kiểm tra [API trạng thái](https://expresscourier-bi.onrender.com/api/health): `status: ready`, `available: 9`, `expected: 9`, `connection_error: false`.
- Dữ liệu lịch sử 2024–2025 đã chốt được lưu trên PostgreSQL; không cần bật máy nguồn liên tục. Website sử dụng bản đồng bộ hợp lệ cuối cùng. Ngưỡng cảnh báo dữ liệu cũ trên bản trình diễn được đặt 2.592.000 giây (30 ngày); thời điểm đồng bộ vẫn được hiển thị. Chu kỳ làm mới giao diện không làm thay đổi thời gian khởi động dịch vụ.
- PostgreSQL Free có thời hạn sử dụng 30 ngày. Nếu dịch vụ trực tuyến không khả dụng, phục hồi tệp sao lưu và chạy website trên máy cá nhân theo hướng dẫn. Tham khảo [giới hạn dịch vụ Render](https://render.com/docs/free).

## Kết quả và đánh giá hiệu năng

Kết quả nghiệm thu kho dữ liệu trên môi trường của nhóm:

| Kết quả | Minh chứng |
|---|---|
| 12 Dimension, 6 Fact, 18 khóa chính, 48 khóa ngoại được kích hoạt và xác thực; tổng Fact 1.289.914 | `evidence/accepted/T10C_EVIDENCE.json` → `after` |
| `PASS_T10C_LOCAL_SCOPE` | `T10C_COMPLETE_EVIDENCE.json` |
| 4 Mart logic, 9 View; `PASS_T11_LOCAL_SCOPE` | `T11_EVIDENCE.json` |
| `PASS_T12_SQL_SCOPE` | `T12_EVIDENCE.json` |
| 6 chỉ mục được sử dụng; `PASS_INDEX_BENCHMARK_KEPT` | `INDEX_EVIDENCE.json` |

Nguồn minh chứng và mã băm: [ORIGINS.json](evidence/accepted/ORIGINS.json). Sáu truy vấn cho kết quả giống nhau trước và sau khi bổ sung chỉ mục; thời gian trung vị giảm 16,32–92,02% tùy truy vấn. Đây là phép đo SQL, không phải thời gian tải website.

Website đạt **44/44 kiểm thử đơn vị và API**. Quá trình đọc dữ liệu trực tuyến lấy các phần snapshot bằng một truy vấn; bộ máy phân tích sử dụng chỉ mục ngày trong bộ nhớ. Kết quả kiểm thử chi tiết: [SUBMISSION_READINESS.md](SUBMISSION_READINESS.md) và `evidence/verification/`.

### Đánh giá hiệu năng trước và sau khi tạo chỉ mục

Thời gian trung vị đo tại máy khách khi truy vấn Data Mart với bộ nhớ đệm đã được nạp; cả 6 truy vấn có mã kiểm tra kết quả giống nhau. Số lần đo và thông tin chẩn đoán được lưu trong `INDEX_EVIDENCE.json`.

| Truy vấn | Trước (ms) | Sau (ms) | Giảm thời gian | Lượt đọc trước | Lượt đọc sau | Kế hoạch thực thi |
|---|---:|---:|---:|---:|---:|---|
| Q1_july_yoy | 138.185 | 62.083 | 55.07% | 5041 | 260 | [trước](evidence/index_plans/before_Q1_july_yoy.sqlplan) / [sau](evidence/index_plans/after_Q1_july_yoy.sqlplan) |
| Q2_delivery_attempts | 231.986 | 32.462 | 86.01% | 38784 | 197 | [trước](evidence/index_plans/before_Q2_delivery_attempts.sqlplan) / [sau](evidence/index_plans/after_Q2_delivery_attempts.sqlplan) |
| Q3_hub_stages | 74.519 | 19.014 | 74.48% | 8759 | 286 | [trước](evidence/index_plans/before_Q3_hub_stages.sqlplan) / [sau](evidence/index_plans/after_Q3_hub_stages.sqlplan) |
| Q4_transfer_load | 37.809 | 3.016 | 92.02% | 2637 | 103 | [trước](evidence/index_plans/before_Q4_transfer_load.sqlplan) / [sau](evidence/index_plans/after_Q4_transfer_load.sqlplan) |
| Q5_peak_week | 322.946 | 29.858 | 90.75% | 77354 | 240 | [trước](evidence/index_plans/before_Q5_peak_week.sqlplan) / [sau](evidence/index_plans/after_Q5_peak_week.sqlplan) |
| Q6_staff_capacity | 4864.727 | 4070.708 | 16.32% | 724620 | 651025 | [trước](evidence/index_plans/before_Q6_staff_capacity.sqlplan) / [sau](evidence/index_plans/after_Q6_staff_capacity.sqlplan) |

[12 kế hoạch thực thi](evidence/index_plans/) trước và sau khi tạo chỉ mục được lưu cùng [thông tin nguồn gốc và mã băm](evidence/index_plans/PROVENANCE.json). Thời gian CPU và thực thi trong kế hoạch chẩn đoán không đồng nhất với thời gian trung vị tại máy khách.

## Khả năng tái lập

Bộ sinh dữ liệu tái lập được 32/32 CSV với SHA-256 trùng khớp. Kiểm tra mã nguồn, phân tích cấu hình dbt và kiểm thử website có thể thực hiện độc lập với SQL Server. Bản sao lưu đã được phục hồi thành công và đối chiếu kết quả với kho dữ liệu gốc.

Việc xây dựng lại toàn bộ ETL trên máy khác chưa được kiểm chứng. Các chương trình ghi cơ sở dữ liệu phụ thuộc vào cấu hình máy chủ, phiên bản xử lý, mã băm và liên kết dữ liệu giữa các tầng; vì vậy các bước ghi chỉ được lập kế hoạch trong bản bàn giao. Phương án tái lập cô lập sử dụng [cấu hình mẫu](config/rebuild.example.json), [hướng dẫn thiết lập](docs/REBUILD_ISOLATION.md) và các script trong `sql/rebuild/` chưa thực thi. Cơ chế kiểm tra dung lượng nhật ký giao dịch cần được xem xét cùng quyền của tài khoản kiểm thử. Phục hồi cơ sở dữ liệu là phương án chạy thử được hướng dẫn, không thay thế việc tái lập ETL từ đầu.

## Hạn chế

- Dữ liệu và định mức nhân sự mang tính mô phỏng; cần bổ sung dữ liệu vận hành thực tế để nâng cao độ tin cậy.
- Chỉ số thiếu dữ liệu hoặc có độ bao phủ hạn chế phải được diễn giải đúng phạm vi; không thay giá trị NULL bằng 0. Không cộng tỷ lệ, trung bình của trung bình hoặc cộng tồn kho qua nhiều ngày.
- What-if đánh giá kịch bản năng lực trên nhu cầu lịch sử, không phải dự báo hoặc lập lịch nhân viên thực tế. Vai trò trung chuyển (TRANSFER) chưa có định mức.
- Chưa kiểm chứng toàn bộ ETL và website trên máy khác; sử dụng bản sao lưu để phục hồi kho dữ liệu.
- Website trực tuyến có độ trễ khởi động và có thể cần làm mới khi nạp dữ liệu; giới hạn tài nguyên và thời hạn dịch vụ Render Free có thể ảnh hưởng khả năng truy cập.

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

## Gói bàn giao

- `Nhom06.zip`: mã nguồn, script, dữ liệu, tài liệu, minh chứng và tệp sao lưu cơ sở dữ liệu trong thư mục `backup/`.
- [Mã nguồn trên GitHub](https://github.com/phinn-19/express-courier-data-warehouse/tree/submission/v3-1-final): mã nguồn và tài liệu, không chứa tệp sao lưu dung lượng lớn.
- [Website trực tuyến](https://expresscourier-bi.onrender.com/): giao diện khai thác và phân tích kho dữ liệu.

Tệp sao lưu và mã nguồn trong gói đầy đủ được kiểm tra tính toàn vẹn. Không đóng gói môi trường ảo, bộ nhớ đệm, mật khẩu, thông tin kết nối bí mật hoặc tệp MDF/LDF.
