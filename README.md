# ExpressCourierDW v3.1 — Kho dữ liệu chuyển phát nhanh

![Python 3.12](docs/images/badges/python.svg) ![SQL Server 2022](docs/images/badges/sql-server.svg) ![dbt](docs/images/badges/dbt.svg) ![FastAPI](docs/images/badges/fastapi.svg) ![Apache ECharts](docs/images/badges/echarts.svg)
![PostgreSQL](docs/images/badges/postgresql.svg) ![Docker](docs/images/badges/docker.svg) ![Render](docs/images/badges/render.svg) ![PowerShell](docs/images/badges/powershell.svg)
![12 Dimensions](docs/images/badges/dimensions.svg) ![6 Facts](docs/images/badges/facts.svg) ![4 Data Marts](docs/images/badges/data-marts.svg) ![9 SQL Views](docs/images/badges/sql-views.svg) ![2024–2025](docs/images/badges/data-period.svg)

[Live Demo](https://expresscourier-bi.onrender.com) · [GitHub](https://github.com/phinn-19/express-courier-data-warehouse) · [Runbook](PIPELINE_RUNBOOK.md) · [Submission Readiness](SUBMISSION_READINESS.md)

**Trạng thái bàn giao — 01/12/2026:** DW đã nghiệm thu trên môi trường gốc; backup đã Restore thử thành công, đối chiếu đủ 12 Dimension, 6 Fact, 4 Data Mart/9 View và số dòng 6 Fact. Backend sau tối ưu đạt **44/44 unit/API tests**. Chưa nghiệm thu full ETL rebuild trên máy khác.

**Dành cho giảng viên:** mở [Live Demo](https://expresscourier-bi.onrender.com/) (xem lưu ý khởi động ở [Render and Snapshot V2](#render-and-snapshot-v2)), hoặc thực hiện [Quick Start](#quick-start) → [Backup and Restore](#backup-and-restore) → [Local Web BI](#local-web-bi) để chạy trên máy cá nhân. Không cần đăng nhập tài khoản Render hoặc chạy lại ETL để xem DW đã phục hồi.

## Contents

- [Overview](#overview)
- [Dashboard](#dashboard)
- [Architecture](#architecture)
- [Dimensional Model](#dimensional-model)
- [Data and Technology](#data-and-technology)
- [Repository Structure](#repository-structure)
- [Quick Start](#quick-start)
- [Backup and Restore](#backup-and-restore)
- [Pipeline and Validation](#pipeline-and-validation)
- [Local Web BI](#local-web-bi)
- [Render and Snapshot V2](#render-and-snapshot-v2)
- [Results and Benchmark](#results-and-benchmark)
- [Reproducibility](#reproducibility)
- [Limitations](#limitations)
- [Team](#team)
- [Submission Package](#submission-package)

Hệ thống Data Warehouse phục vụ phân tích giao nhận, vận hành kho, trung chuyển và năng lực nhân sự của doanh nghiệp giả định tại **Hà Nội và TP.HCM**. Dữ liệu mô phỏng trong **2024–2025**, chốt quan sát tại **01/01/2026 00:00**, giờ Việt Nam. Không có vận chuyển liên tỉnh.

Bản bàn giao v3.1 thuộc bài tập lớn môn Kho dữ liệu, Nhóm 06, nhóm lớp 01. Nội dung và trạng thái ở README này được cập nhật theo kết quả nghiệm thu 30/11/2026 và các kiểm tra bổ sung 01/12/2026; tài liệu audit theo giai đoạn có thể phản ánh trạng thái cũ hơn.

- Repository: [phinn-19/express-courier-data-warehouse](https://github.com/phinn-19/express-courier-data-warehouse). Bản nộp sạch dự kiến ở nhánh `submission/v3-1-final`; nhánh `feature/v3-1-t07` phục vụ Render. Dùng ZIP nộp chính thức nếu nhánh bàn giao chưa được xuất bản.
- Website demo: [expresscourier-bi.onrender.com](https://expresscourier-bi.onrender.com/). Nhóm đã truy cập lại sau tối ưu backend; còn thời gian khởi động/nạp dữ liệu như mô tả bên dưới.
- Hướng dẫn thực thi: [PIPELINE_RUNBOOK.md](PIPELINE_RUNBOOK.md).
- Audit theo giai đoạn: [PROJECT_AUDIT.md](PROJECT_AUDIT.md), [SUBMISSION_READINESS.md](SUBMISSION_READINESS.md). Các kết quả mới trong README này không thay thế evidence lịch sử.

## Overview

Hệ thống theo dõi vận đơn qua lấy hàng, nhập kho, chờ/phân loại/xuất kho, trung chuyển, giao lại và hoàn. Kho dữ liệu trả lời nhu cầu theo thời gian, chất lượng giao hàng/SLA, thời gian lưu kho, tải trung chuyển, tồn việc, hiệu suất ca và kịch bản bổ sung năng lực.

Đường xử lý gồm nạp Raw lossless có checksum và snapshot bất biến; chuẩn hóa bằng dbt; phân loại DQ/Unknown/NULL và quarantine; xây 12 Dimension, 6 Fact có PK/FK vật lý; công bố 4 Data Mart logic qua 9 View; kiểm thử grain, binding, coverage và đối soát. SCD sử dụng **Type 0/1**. Không sử dụng reference clean để sửa hoặc điền dữ liệu trong ETL.

Web BI FastAPI có sáu trang: Tổng quan, Giao nhận, Vận hành kho, Trung chuyển, Nhân sự & kế hoạch, Data Explorer. Semantic Layer đăng ký grain, filter, measure và công thức; hỗ trợ OLAP slice/dice, drill-down/roll-up, pivot, xuất CSV và What-if. Cloud đọc snapshot PostgreSQL nén gzip, chia chunk và xuất bản trong transaction; máy local đồng bộ từ Data Mart bằng lệnh riêng.

## Dashboard

![Dashboard tổng quan ExpressCourierDW v3.1](web_v31/evidence/overview-real.png)

Ảnh nghiệm thu local ngày 30/11/2026, dữ liệu mô phỏng tháng 7/2025; không phải xác nhận trạng thái Live Demo hiện tại. Sáu trang BI dùng chung Semantic Layer và hợp đồng Mart.

## Architecture

### System architecture

```mermaid
flowchart LR
  CSV[16 dirty CSV + manifest] --> ETL[Python loader + dbt transformations]
  ETL --> DW[SQL Server: 12 Dimensions / 6 Facts]
  DW --> MART[4 Data Marts / 9 SQL Views]
  MART --> SEM[registry.json + engine.py]
  SEM --> LOCAL[FastAPI Web BI local]
  MART --> SYNC[sync.py: separate local process]
  SYNC --> PG[PostgreSQL Snapshot V2: gzip chunks + manifest]
  PG --> CLOUD[FastAPI Docker on Render]
  LOCAL --> UI[ECharts / OLAP / What-if / CSV]
  CLOUD --> UI
```

### ETL/ELT dependencies

```mermaid
flowchart TD
  G[Generator gốc + seed 20261130] --> C[16 reference clean CSV: chỉ kiểm chứng]
  C --> I[Inject dirty: seed 20261201]
  I --> Z[ZIP chính thức: 16 raw CSV + manifest]
  Z --> R[raw_loader.py: raw + audit.RawSnapshot]
  R --> T[run_staging.py: dbt/v3_1 normalize, quality, staging, audit]
  T --> P[audit.TransformPublication T09]
  P --> D[run_dimensions.py: 12 projection + Dimension vật lý]
  D --> H[run_hub_visit.py: fact_hub_visit]
  H --> F[run_remaining_facts.py: 5 Fact còn lại]
  F --> M[run_marts.py: 9 View / 4 Mart]
  M --> W[store.read_local + registry.json + engine.py]
  W --> API[FastAPI / OLAP / What-if]
  M --> S[sync.py: lệnh riêng trên máy local]
  S --> PG[PostgreSQL snapshot v2: gzip + chunk + transaction]
  PG --> CW[Web Render: đọc snapshot]
  C -. oracle độc lập sau Transform .-> Q[evaluate_t09_oracle.py]
  T -. kết quả đã xây .-> Q
```

Tên bảng cloud thực tế: `public.ecdw_web_snapshot_v2`. Không join trực tiếp các Fact/View khác grain. Tỷ lệ và trung bình được tính từ tổng tử và tổng mẫu hợp lệ; tồn kho dùng snapshot biên kỳ, không cộng tồn qua ngày.

## Dimensional Model

| Fact | Grain | Số dòng đã nghiệm thu |
|---|---|---:|
| `fact_shipment_lifecycle` | Một vận đơn, kể cả chưa kết thúc | 183.434 |
| `fact_task` | Một nhiệm vụ, phân biệt task type và source task ID | 684.254 |
| `fact_hub_visit` | Một lượt vận đơn qua kho (`visit_id`) | 263.751 |
| `fact_hub_daily` | Một kho/ngày | 2.924 |
| `fact_courier_trip` | Một chuyến (`trip_id`) | 119.294 |
| `fact_employee_shift` | Một ca ghi nhận (`shift_id`) | 36.257 |

Tổng **1.289.914** là tổng số hàng của **các grain khác nhau**, không phải số vận đơn. 12 Dimension: Date, Hub, Area, Service, Employee, Role, Task Type, Task State, Shipment Status, Visit Type, Trip Type, Shift Status. Khóa surrogate có sentinel `-1 Unknown`, `-2 N/A` theo hợp đồng.

Bus Matrix trích từ T05; D/A/H thể hiện nhiều vai trò của Date/Area/Hub, X là FK áp dụng:

| Fact | Date | Hub | Area | Service | Employee | Role | Task Type | Task State | Shipment Status | Visit Type | Trip Type | Shift Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Shipment lifecycle | D | H | A | X | — | — | — | — | X | — | — | — |
| Task | D | H | A | X | X | X | X | X | — | — | — | — |
| Hub visit | D | X | — | — | — | — | — | — | — | X | — | — |
| Hub daily | X | X | — | — | — | — | — | — | — | — | — | — |
| Courier trip | D | H | X | — | X | X | — | — | — | — | X | — |
| Employee shift | X | X | — | — | X | X | — | — | — | — | — | X |

Định nghĩa grain, measures, vai trò ngày và SCD: [T04](docs/v3_1/ExpressCourierDW_v3_1_T04_FINAL_SPEC.md), [T05](docs/v3_1/ExpressCourierDW_v3_1_T05_DESIGN_REVISED.md). KPI và hợp đồng 4 Mart/9 View: [T06](docs/v3_1/ExpressCourierDW_v3_1_T06_MART_CONTRACT.md), [registry.json](web_v31/registry.json).

### Star Schema

![Star Schema: fact_task và role-playing dimensions](docs/images/star-schema.svg)

`fact_task` có 14 FK tham chiếu 8 Dimension, gồm các vai trò Date/Hub/Area. Diagram sinh từ contract, không thêm Measure hoặc quan hệ mới.

### Galaxy Schema

![Galaxy Schema: sáu Fact dùng chung 12 Dimension](docs/images/galaxy-schema.svg)

Sáu grain dùng chung Dimension nhất quán; không join Fact khác grain. [Ma trận 48 FK role](docs/images/galaxy-matrix.svg) và [nguồn contract](docs/images/SCHEMA_SOURCES.json) cho biết chi tiết. Sinh lại bằng `python pipeline/render_schema.py`.

## Data and Technology

`data/ExpressCourierDW_v3_1_data.zip` là archive chính thức 65.121.121 byte: 16 raw CSV, 16 reference CSV và một CSV nhật ký lỗi phục vụ kiểm chứng. Raw có **2.272.919 dòng** theo contract, có lỗi chủ đích. Các CSV không bị sao chép ra nhiều nơi trong bản nộp. Generator/validator gốc được trích nguyên byte tại `data/generator/scripts/`. SHA-256 và manifest: [ARCHIVE_PROVENANCE.json](data/ARCHIVE_PROVENANCE.json).

| Thành phần | Phiên bản xác minh trên máy gốc |
|---|---|
| Python / Windows | Python 3.12.10; Windows, PowerShell 5.1+ cho script |
| SQL Server | 2022 Express 16.0.1000.6, compatibility 160 — evidence T07 lịch sử |
| ODBC | Driver 18, Windows Authentication; kiểm tra hiện tại nằm trong evidence |
| Loader | pandas 3.1.1, pyodbc 5.3.0 |
| dbt env riêng | dbt-core 1.12.6, dbt-sqlserver 1.12.2, pyodbc 5.4.0, PyYAML 6.0.3 |
| Web trên máy gốc | FastAPI 0.165.0, Uvicorn 0.55.0, psycopg 3.3.9 |
| Docker | Base image `python:3.12-slim`; Dockerfile gốc giữ nguyên |
| Frontend | HTML/CSS/JS; ECharts, Lucide, Be Vietnam Pro có vendor/license trong source; không cần npm khi chạy |

Requirements loader/dbt pin phiên bản; requirements web/test dùng khoảng phiên bản gốc. Đây chưa phải lockfile toàn bộ dependency bắc cầu. Phiên bản PostgreSQL trên Render chưa được xác nhận trong phiên đóng gói.

## Repository Structure

```text
README.md, PROJECT_AUDIT.md, REPOSITORY_STRUCTURE.md
PIPELINE_RUNBOOK.md, SUBMISSION_READINESS.md
setup.ps1, run_pipeline.ps1
data/           ZIP chính thức; generator gốc; provenance
config/        v3_1 contracts/profile mẫu; rebuild.example.json, không chứa secret
pipeline/       kiểm tra offline, sinh dữ liệu cô lập, parse dbt, inspect SELECT-only, đóng ZIP source
scripts/v31/    runner và module Python đã nghiệm thu
dbt/v3_1/       normalize, quality, staging, audit, tests T09
dbt/v3_1_t10/   projection Dimension/Fact và tests T10
sql/v3_1/       Raw/Audit, Dimension/Fact DDL-load, 9 Mart View
web_v31/        FastAPI, semantic registry, static, sync, Dockerfile, tests
docs/v3_1/      thiết kế và hướng dẫn theo giai đoạn
evidence/       acceptance chọn lọc, audit, verification lần đóng gói
backup/         file .bak phục vụ Restore (chỉ trong ZIP nộp đầy đủ)
```

Vai trò từng nhóm và danh sách đầy đủ: [REPOSITORY_STRUCTURE.md](REPOSITORY_STRUCTURE.md), `evidence/audit/package_manifest.csv`. Không có venv, cache, toàn bộ logs hoặc dữ liệu legacy trong bản nộp.

## Quick Start

### Chọn cách chạy

| Mục đích | Thao tác |
|---|---|
| Xem sản phẩm nhanh | Mở Live Demo; chờ dịch vụ khởi động và nạp đủ 9 View |
| Chạy thử trên máy cá nhân | Restore file `.bak` trong ZIP, cài môi trường Web, chạy FastAPI theo hướng dẫn dưới đây |
| Kiểm tra source và dữ liệu | Cài môi trường loader/dbt, chạy các stage offline và tests theo [Pipeline and Validation](#pipeline-and-validation) |

### Cài đặt để chạy Web local

Yêu cầu: Windows, SQL Server 2022 Express hoặc edition SQL Server 2022 tương thích, SQL Server Management Studio (SSMS), Microsoft ODBC Driver 18, Python 3.12, PowerShell 5.1 trở lên. Cần tài khoản Windows có quyền Restore database (hoặc nhờ DBA thực hiện) và đọc các đối tượng DW/Mart/audit. Cần Internet để cài dependencies; nên có tối thiểu khoảng 20 GB dung lượng trống tại nơi giải nén và lưu database (backup khoảng 4,17 GiB, data/log cấp phát khoảng 7,56 GiB, chưa tính môi trường Python và file ZIP).

Tải bản `Nhom06.zip` từ thư mục nộp bài của học phần, giải nén vào thư mục mới. Nếu chỉ clone source GitHub, cần lấy thêm file backup từ ZIP nộp. Mở PowerShell tại thư mục chứa `README.md`, `web_v31/` và `setup.ps1`.

```powershell
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\web_v31\requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

Nếu `.venv` đã tồn tại và đã cài đúng dependencies, không cần tạo lại. Tiếp tục [Backup and Restore](#backup-and-restore) và [Local Web BI](#local-web-bi). Chạy Web trên máy cá nhân không cần Docker, PostgreSQL, tài khoản Render, dbt hoặc đồng bộ cloud.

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

Script setup không tạo database, không chạy ETL, không tự đồng bộ cloud. Profile ví dụ dùng Windows Authentication, được copy sang `profiles.yml` local khi setup; không commit profile thật. Fresh install trên máy khác chưa được kiểm thử thực tế; xem phiên bản môi trường gốc ở [Data and Technology](#data-and-technology).

## Backup and Restore

### File phục hồi và phạm vi nghiệm thu

- File: `backup/ExpressCourierDW_V3_1_Submission_20261201_165438.bak` trong bản ZIP nộp đầy đủ, dung lượng khoảng 4,17 GiB. File `.bak` không được đưa lên GitHub.
- Backup SQL Server 2022 được tạo bằng `COPY_ONLY, CHECKSUM`; đã Restore thành công ngày 01/12/2026 trên cùng instance SQL Server của nhóm, sang database riêng `ExpressCourierDW_V3_1_RESTORE_TEST`, không ghi đè database nguồn.
- Restore xử lý 546.497 trang trong 75,819 giây trên máy nhóm. Số dòng 6 Fact, cấu trúc Dimension/Fact/Mart và số dòng View giao nhận đã được đối chiếu với kết quả nghiệm thu. Đây không phải thời gian cam kết trên máy khác hoặc kiểm chứng full ETL rebuild.

### Phục hồi bằng SSMS

1. Cài SQL Server 2022, khởi động instance và mở SSMS, kết nối bằng Windows Authentication. Không phục hồi vào SQL Server phiên bản thấp hơn bản nguồn. Ghi lại tên server/instance thực tế để dùng khi chạy Web.
2. Giải nén file backup. Đặt file ở thư mục mà tài khoản dịch vụ SQL Server có quyền đọc. Có thể copy vào thư mục Backup mặc định của instance; xem bằng `SELECT SERVERPROPERTY('InstanceDefaultBackupPath');`.
3. Trong SSMS, nhấn chuột phải **Databases → Restore Database...**. Chọn **Device → ... → Add**, chọn file `.bak` rồi OK.
4. Đặt database đích là **`ExpressCourierDW_V3_1`** (Web kiểm tra đúng tên này). Nếu tên database đã tồn tại, dừng và dùng instance riêng chưa có database cùng tên; không overwrite database hiện hữu.
5. Tab **Files**: chọn **Relocate all files to folder** hoặc chỉnh đường dẫn của cả data và log sang thư mục SQL Server có quyền ghi, đủ dung lượng. Không giữ đường dẫn ổ D từ máy nhóm nếu máy khác không có thư mục đó. Logical data name: `ExpressCourierDW_V3_1`; logical log name: `ExpressCourierDW_V3_1_log`.
6. Tab **Options**: không chọn **Overwrite the existing database (WITH REPLACE)**; chọn recovery state `RESTORE WITH RECOVERY`. Kiểm tra tên đích và đường dẫn file không trùng database đang sử dụng, sau đó bấm OK. Refresh Databases; database phải ở trạng thái ONLINE.

Có thể kiểm tra file backup trước khi Restore bằng SQL sau (sửa đường dẫn theo vị trí thực tế mà SQL Server đọc được):

```sql
USE master;
RESTORE VERIFYONLY
FROM DISK = N'C:\Backup\ExpressCourierDW_V3_1_Submission_20261201_165438.bak'
WITH CHECKSUM;
RESTORE FILELISTONLY
FROM DISK = N'C:\Backup\ExpressCourierDW_V3_1_Submission_20261201_165438.bak';
```

Nếu báo lỗi file path/access denied, kiểm tra quyền của **tài khoản dịch vụ SQL Server**, không phải chỉ quyền của tài khoản mở SSMS. `VERIFYONLY` không thay thế Restore thật; bản backup này đã được nhóm Restore thử.

### Kiểm tra sau Restore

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

| Kiểm tra | Kết quả thực tế khi Restore thử ngày 01/12/2026 |
|---|---:|
| Dimension / Fact | 12 / 6 |
| View theo Mart delivery / hub / transfer / staff | 2 / 2 / 3 / 2 |
| Tổng View | 9 |
| Shipment / Task | 183.434 / 684.254 |
| Hub Visit / Hub Daily | 263.751 / 2.924 |
| Courier Trip / Employee Shift | 119.294 / 36.257 |
| Tổng dòng 6 Fact (khác grain) | 1.289.914 |
| `mart_delivery.v_shipment_cohort_daily` | 91.204 |

Nếu kết quả khớp, tiếp tục mục [Local Web BI](#local-web-bi). Có thể dùng `DBCC CHECKDB (N'ExpressCourierDW_V3_1') WITH PHYSICAL_ONLY, NO_INFOMSGS;` để kiểm tra bổ sung; chưa công bố kết quả DBCC đầy đủ riêng trong tài liệu này. Nhóm đã Restore trên máy gốc, chưa kiểm thử end-to-end Web trên máy giảng viên.

## Pipeline and Validation

```powershell
.\run_pipeline.ps1 -Stage All -Plan
.\run_pipeline.ps1 -Stage GenerateData -Execute  # output mới trong evidence/runs
.\pipeline\parse_dbt.ps1 -Stage t09
.\pipeline\parse_dbt.ps1 -Stage t10
.\.venv\Scripts\python.exe -B -m pytest .\web_v31\tests -q
```

Thứ tự nghiệp vụ: Raw → Transform/DQ → Dimensions → Hub Visit → 5 Facts → Marts → Validate → Index. Các stage thay đổi database chỉ xuất kế hoạch; execution bị chặn trước child process vì chưa chứng minh được môi trường cô lập. `All` không chạy benchmark, replay, cloud sync hoặc web server. `Index -Execute` kiểm chứng evidence; `-DatabaseChecks` bổ sung kiểm tra catalog bằng SELECT, không tạo/xóa Index. Xem bảng stage và lệnh chi tiết trong runbook.

| Stage | Entrypoint | Input → output | Hành vi bản bàn giao |
|---|---|---|---|
| Environment | `check_submission.py`; tùy chọn `rebuild_profile.py` | Dependencies/profile → report | Offline; probe chỉ SELECT, writers vẫn chặn |
| GenerateData | `generate_data.py` → 4 script gốc | Seed → clean/dirty CSV, validation | Output mới, so 32 checksum canonical |
| Raw | `raw_loader.py` | 16 raw CSV → snapshot | Chạy `-SourceOnly`; load SQL bị chặn |
| Transform | `run_staging.py` | RawSnapshot → Staging/DQ/publication | Plan; chưa port/test trên TEST |
| Dimensions | `run_dimensions.py` | T09 binding → 12 Dimension | Plan; yêu cầu lifecycle ban đầu |
| Facts | `run_hub_visit.py` → `run_remaining_facts.py` | Dimensions/binding → 6 Fact | Plan; giữ grain/physical measure/FK |
| Marts | `run_marts.py` | 6 Fact cùng binding → 9 View | Plan; không thay production |
| Validate | `check_submission.py` | Source/data/evidence → checks | Offline; không thay SQL re-acceptance |
| Index | `check_submission.py --indexes` | Accepted evidence → kiểm hash | Không tạo/xóa Index hoặc benchmark |
| All | `run_pipeline.ps1 -Stage All -Plan` | Graph stage → kế hoạch | Không sync/web; execution ghi DB bị chặn |

Path, input/output, CLI, điều kiện thành công và lệnh đầy đủ trong [PIPELINE_RUNBOOK.md](PIPELINE_RUNBOOK.md).

## Local Web BI

Sau khi cài dependencies và Restore database với đúng tên `ExpressCourierDW_V3_1`, mở PowerShell ở root bản bàn giao. Thay `localhost\SQLEXPRESS` bằng tên server/instance đã kết nối thành công trong SSMS (ví dụ `localhost` nếu default instance).

```powershell
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
Remove-Item Env:SQLSERVER_CONNECTION_STRING -ErrorAction SilentlyContinue
$env:SQLSERVER_SERVER = 'localhost\SQLEXPRESS'
$env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe -B -m uvicorn app:app --app-dir .\web_v31 --host 127.0.0.1 --port 8000
```

Mở [http://127.0.0.1:8000](http://127.0.0.1:8000) và [API health local](http://127.0.0.1:8000/api/health). Đợi cache nạp xong, kiểm tra `status: ready`, `available: 9`, `expected: 9`, `connection_error: false`. Nếu `loading: true`, chờ và làm mới. Để dừng Web, nhấn Ctrl+C trong PowerShell.

Kiểm tra nhanh: chọn tháng 7/2025, toàn bộ khu vực và dịch vụ, Giao nhận → measure Đã giao. Kết quả tham chiếu là 9.704 đơn đã giao; số vận đơn 9.893. Trong Data Explorer, chọn Dimension Ngày hoặc Tuần ISO để nhìn chuỗi thời gian, hoặc Bar khi chỉ có một nhóm (Line với Dimension Năm trong một tháng chỉ có một điểm). Thử Pivot, Roll-up/Drill-down, CSV và What-if theo các trang liên quan.

Nếu chưa có dữ liệu, kiểm tra instance đang chạy, đúng tên database, ODBC Driver 18, quyền Windows Authentication đối với DW/Mart/audit, và thông tin binding. Nếu `DATABASE_URL` hoặc `SQLSERVER_CONNECTION_STRING` còn được đặt, ứng dụng có thể kết nối sai nguồn. Không xóa database, không chạy ETL writer để chữa lỗi Web. Unit/API tests dùng fixture nội bộ và không cần database. Không dùng `tests/serve_fixture.py` làm production.

Biến môi trường: `DATABASE_URL` chọn cloud khi có giá trị; `SQLSERVER_SERVER`/`SQLSERVER_CONNECTION_STRING` dành local; `DASHBOARD_REFRESH_SECONDS` mặc định 60 (chu kỳ refresh giao diện), `DATA_STALE_SECONDS` mặc định 900 (ngưỡng cảnh báo độ cũ tính bằng giây). `.env.example` chỉ tham khảo, ứng dụng không tự nạp `.env`. Web local không cần khai báo mật khẩu PostgreSQL.

## Render and Snapshot V2

Giữ Root Directory `web_v31`, Dockerfile `./Dockerfile`; CMD bind `0.0.0.0` và `${PORT:-10000}`. `DATABASE_URL` trên Render là Internal PostgreSQL URL. Không đưa URL vào source hay build arguments. Health check `/` kiểm tra web phục vụ; `/api/health` cung cấp readiness/freshness, HTTP 200 không tự chứng minh dữ liệu đủ.

Máy cạnh SQL Server chạy lệnh riêng sau khi được xác nhận môi trường cloud đích; không khởi động thêm nếu sync hiện tại đang chạy:

```powershell
$secureUrl = Read-Host 'Render External PostgreSQL URL' -AsSecureString
$env:DATABASE_URL = [System.Net.NetworkCredential]::new('', $secureUrl).Password
.\.venv\Scripts\python.exe -B .\web_v31\sync.py --watch 300
```

Snapshot `ecdw_web_snapshot_v2` chứa các chunk gzip, manifest và digest; writer dùng PostgreSQL advisory lock và một transaction. Cloud dùng repeatable-read khi đọc, giữ snapshot trước khi nguồn lỗi. Không mở SQL Server ra Internet. Máy local tắt thì cloud sử dụng snapshot thành công cuối; thời điểm đồng bộ vẫn được hiển thị. [README Web BI](web_v31/README.md) đã đồng bộ Snapshot V2: 2.000 hàng/chunk, gzip bytea, manifest, heartbeat reuse và fallback đọc V1.

### Lưu ý khi truy cập Live Demo

- Render Free chuyển dịch vụ sang trạng thái ngủ sau **15 phút không có lưu lượng đến**. Lượt truy cập tiếp theo cần khởi động lại dịch vụ (cold start) và đọc/giải nén snapshot từ PostgreSQL. Theo [tài liệu Render](https://render.com/docs/free), riêng quá trình đánh thức thường mất khoảng một phút.
- Kết quả quan sát của nhóm ngày 01/12/2026 sau tối ưu: lượt truy cập đầu khoảng **1 phút**, trước đó từng mất khoảng 2–3 phút. Thời gian phụ thuộc tải, mạng và cache, không phải benchmark cloud được kiểm soát hay cam kết SLA.
- Trong lúc khởi tạo, UI có thể báo chưa đủ 9 View hoặc chưa có dữ liệu. Chờ dịch vụ và cache sẵn sàng, sau đó bấm **Làm mới**. Nhóm đã gặp trường hợp cần làm mới hai lần mới hiển thị dữ liệu đầy đủ. Không kết luận dữ liệu mất chỉ từ thông báo tạm thời; nếu vẫn không có dữ liệu, mở [API Health](https://expresscourier-bi.onrender.com/api/health), kiểm tra `status`, `available`, `expected`, `loading`, `connection_error`, `synced_at`. Nếu không đạt `ready` / `9` / `9` hoặc cloud không truy cập được, sử dụng phương án Restore và chạy local ở trên.
- Snapshot lưu trên PostgreSQL, dữ liệu lịch sử 2024–2025 đã chốt nên **không cần máy tính của nhóm bật liên tục**. Khi tắt máy nguồn, cloud dùng lần đồng bộ thành công cuối; không có dữ liệu mới từ SQL Server cho đến khi đồng bộ lại. Ngưỡng `DATA_STALE_SECONDS` được điều chỉnh từ 900 lên 2.592.000 giây (30 ngày) cho bản demo; không phải gia hạn dữ liệu hoặc tắt refresh. Thời điểm đồng bộ và cutoff vẫn được công bố; lỗi kết nối vẫn có thể làm hệ thống báo stale.
- `DASHBOARD_REFRESH_SECONDS` điều khiển chu kỳ refresh UI (mặc định 60 giây; có thể đặt 3600 cho demo nếu cần). Không thay đổi thời gian cold start hoặc bảo đảm loại bỏ mọi trạng thái loading. Chỉ đồng bộ lại khi cần cập nhật snapshot, không yêu cầu giảng viên chạy `sync.py`.
- PostgreSQL Free có thời hạn 30 ngày kể từ lúc tạo. Sau hết hạn, cloud có thể không truy cập được; xem [Render Free limits](https://render.com/docs/free) và dùng bản backup để chạy local. Không phải lỗi của dữ liệu DW.

### Tối ưu backend ngày 01/12/2026

| Hạng mục | Thay đổi |
|---|---|
| `web_v31/snapshot_v2.py` | Gom tải chunk snapshot trong một truy vấn thay vì từng chunk; giữ kiểm tra manifest/digest và tính nhất quán snapshot |
| `web_v31/engine.py` | Chỉ mục ngày trong bộ nhớ để giảm quét dữ liệu khi lọc theo khoảng thời gian |
| Kiểm thử | 44/44 PASS, 1 warning, 8,01 giây theo log pytest trên máy nhóm; hai regression tests bổ sung cho tối ưu mới |

Giữ nguyên grain, KPI, OLAP, What-if và dữ liệu SQL. Kết quả benchmark SQL Index ngày 30/11 vẫn là kết quả lịch sử riêng, không phải số đo tốc độ tải Render. Chưa xác định chính xác thời gian từng pha khởi động cloud; vấn đề thông báo chờ dữ liệu và phải làm mới vẫn được ghi nhận như trên.

## Results and Benchmark

Các số liệu sau là kết quả **lịch sử ngày 30/11/2026**, được kiểm tra lại nội dung và SHA-256 từ file evidence, không phải tuyên bố vừa chạy lại SQL:

| Kết quả | Evidence trong bản bàn giao |
|---|---|
| 12 Dimension, 6 Fact, 18 PK, 48 FK enabled/trusted; tổng Fact 1.289.914 | `evidence/accepted/T10C_EVIDENCE.json` → `after` |
| `PASS_T10C_LOCAL_SCOPE` | `T10C_COMPLETE_EVIDENCE.json` |
| 4 Mart logic, 9 View; `PASS_T11_LOCAL_SCOPE` | `T11_EVIDENCE.json` |
| `PASS_T12_SQL_SCOPE` | `T12_EVIDENCE.json` |
| 6 Index giữ lại; `PASS_INDEX_BENCHMARK_KEPT` | `INDEX_EVIDENCE.json` |

Đường dẫn evidence gốc và hash: [ORIGINS.json](evidence/accepted/ORIGINS.json). Benchmark ghi nhận cùng kết quả trước/sau cho 6 truy vấn; mức cải thiện median client khoảng 16,32–92,02%, phụ thuộc truy vấn/cache/máy. Đây là SQL Mart benchmark, không phải tốc độ Web/Render hoặc cam kết hiệu năng.

Kết quả kiểm tra mới, cả lần lỗi ban đầu và lần cuối, nằm trong [SUBMISSION_READINESS.md](SUBMISSION_READINESS.md) và `evidence/verification/`. Không dùng ảnh hoặc report cũ để thay thế kiểm thử mới.

### Benchmark trước/sau Indexing

Median client elapsed theo SQL Mart query, warm cache; số lần đo và diagnostic riêng nằm trong `INDEX_EVIDENCE.json`. Cả 6 truy vấn giữ nguyên result checksum. Đây là số đo trên máy nghiệm thu, không phải latency Web/Render.

| Query | Trước (ms) | Sau (ms) | Giảm thời gian | Reads trước | Reads sau | Execution Plan |
|---|---:|---:|---:|---:|---:|---|
| Q1_july_yoy | 138.185 | 62.083 | 55.07% | 5041 | 260 | [trước](evidence/index_plans/before_Q1_july_yoy.sqlplan) / [sau](evidence/index_plans/after_Q1_july_yoy.sqlplan) |
| Q2_delivery_attempts | 231.986 | 32.462 | 86.01% | 38784 | 197 | [trước](evidence/index_plans/before_Q2_delivery_attempts.sqlplan) / [sau](evidence/index_plans/after_Q2_delivery_attempts.sqlplan) |
| Q3_hub_stages | 74.519 | 19.014 | 74.48% | 8759 | 286 | [trước](evidence/index_plans/before_Q3_hub_stages.sqlplan) / [sau](evidence/index_plans/after_Q3_hub_stages.sqlplan) |
| Q4_transfer_load | 37.809 | 3.016 | 92.02% | 2637 | 103 | [trước](evidence/index_plans/before_Q4_transfer_load.sqlplan) / [sau](evidence/index_plans/after_Q4_transfer_load.sqlplan) |
| Q5_peak_week | 322.946 | 29.858 | 90.75% | 77354 | 240 | [trước](evidence/index_plans/before_Q5_peak_week.sqlplan) / [sau](evidence/index_plans/after_Q5_peak_week.sqlplan) |
| Q6_staff_capacity | 4864.727 | 4070.708 | 16.32% | 724620 | 651025 | [trước](evidence/index_plans/before_Q6_staff_capacity.sqlplan) / [sau](evidence/index_plans/after_Q6_staff_capacity.sqlplan) |

[12 execution plans](evidence/index_plans/) được copy nguyên byte từ lần `PASS_INDEX_BENCHMARK_KEPT`; [provenance/hash và rà soát thông tin nội bộ](evidence/index_plans/PROVENANCE.json) đi kèm. Giữ logical database/schema/index names để đọc plan; không phát hiện host/login/path/credential cần che. Không chạy lại benchmark hoặc thay Index trong lần bàn giao này. Actual execution-plan CPU/elapsed là diagnostic execution riêng, không nhầm với median client trong bảng.

## Reproducibility

Có thể tái lập dataset canonical (32/32 CSV khớp SHA-256), test Web và parse dbt offline. **Backup/Restore đã thành công** trên database riêng `ExpressCourierDW_V3_1_RESTORE_TEST` cùng instance ngày 01/12/2026. Đây là phục hồi DW đã xây dựng, không phải tái lập ETL từ đầu. Chưa có rebuild SQL end-to-end trên máy/database khác. Database Restore test không thay thế môi trường `ExpressCourierDW_V3_1_TEST` cùng tài khoản giới hạn quyền dành cho ETL writer. Các guard nguồn vẫn giữ nguyên; không dùng account sysadmin để thử ETL.

Phương án cùng instance: database **`ExpressCourierDW_V3_1_TEST`**, login riêng chỉ có quyền db_owner tại TEST, `TRUSTWORTHY OFF`, `DB_CHAINING OFF`, marker và không có quyền truy cập ba database ExpressCourierDW đang có. DBA review/chạy [script tạo TEST](sql/rebuild/01_create_test_database.sql) và [script map login](sql/rebuild/02_map_test_login.sql); hai script **chưa thực thi**, không tự gọi từ pipeline. Cách ly quyền không cách ly tài nguyên; phải kiểm soát lịch chạy/I/O trước full rebuild.

Cấu hình tập trung [rebuild.example.json](config/rebuild.example.json) và preflight SELECT-only được cung cấp; không nới guard của source ổn định. [Hướng dẫn DBA và phương án port Python/dbt/SQL](docs/REBUILD_ISOLATION.md) nêu hardcode/hash/historical binding phải giải quyết và baseline đối chiếu. Sau provisioning, preflight vẫn không bật writers: cần kiểm guard thật ở cả ba lớp và hoàn tất port có kiểm soát trước khi chạy Raw → Transform → Dimensions → Facts → Marts → Validate.

Một blocker quyền đã xác định: runner dùng DMV log space yêu cầu quyền xem performance toàn server trên SQL Server 2022; login chỉ có quyền TEST chưa đủ. Phải có phương án giám sát phạm vi TEST được DBA duyệt, không cấp rộng quyền hoặc bỏ capacity guard để chạy cho qua.

```powershell
Copy-Item .\config\rebuild.example.json .\config\rebuild.local.json
.\run_pipeline.ps1 -Stage Environment -Execute -RebuildConfig .\config\rebuild.local.json
# Chỉ kiểm profile/input; thêm -ProbeRebuildTarget sau khi DBA đã tạo TEST/login.
```

## Limitations

Bản demo online còn độ trễ cold start và đôi khi cần làm mới khi khởi tạo; khả năng chạy Web trên máy mới sau Restore chưa được kiểm chứng thực tế. Các writer của pipeline vẫn bị chặn trong bản bàn giao để bảo vệ nguồn; hướng dẫn phục hồi thay cho rebuild SQL end-to-end. Dữ liệu và định mức đều là giả định mô phỏng. Unknown/NULL và coverage chưa đủ phải được công bố cùng KPI. What-if là kịch bản trên nhu cầu lịch sử, **không phải dự báo hoặc lập lịch nhân viên thực tế**; số ca không phải số người tuyển. Vai trò TRANSFER chưa có định mức nên không suy thiếu giờ/ca. Không cộng tỷ lệ, trung bình của trung bình hoặc cộng tồn nhiều ngày.

## Team

**Nhóm 06 – Nhóm lớp 01**

Giảng viên hướng dẫn: TS. Nguyễn Thị Thu Hiên.

| STT | Họ và tên | MSSV | Vai trò chính | Công việc được phân công | Tỷ lệ đóng góp |
|---:|---|---|---|---|---:|
| 1 | Bùi Phương Minh | B23DCKD043 | Thiết kế và phát triển hệ thống | Phân tích yêu cầu nghiệp vụ.<br>Thiết kế kiến trúc và mô hình kho dữ liệu đa chiều.<br>Hoàn thiện bộ sinh dữ liệu, quy trình nạp, làm sạch, chuẩn hóa và biến đổi dữ liệu.<br>Xây dựng Dimension, Fact, Data Mart và KPI.<br>Phát triển website phân tích, OLAP, What-if và triển khai Render. | 25% |
| 2 | Vũ Thị Thùy Dung | B23DCKD018 | Xây dựng và xử lý dữ liệu | Xây dựng kịch bản mô phỏng nghiệp vụ.<br>Thiết kế cấu trúc dữ liệu nguồn và bộ sinh dữ liệu.<br>Tham gia xây dựng quy trình nạp và xử lý dữ liệu. | 25% |
| 3 | Nguyễn Mạnh Hùng | B23DCKD027 | Tích hợp, kiểm thử và tối ưu hệ thống | Thiết lập môi trường cơ sở dữ liệu.<br>Tích hợp và kiểm tra khả năng thực thi pipeline.<br>Kiểm thử chất lượng dữ liệu và đối soát kết quả Fact, Data Mart.<br>Đánh giá hiệu năng truy vấn trước và sau tối ưu.<br>Kiểm tra và bàn giao sản phẩm. | 25% |
| 4 | Vũ Thị Hoài | B23DCKD023 | Trực quan hóa và xây dựng báo cáo | Trình bày các chỉ số và biểu đồ phân tích.<br>Tổng hợp nội dung thiết kế, triển khai và kết quả thực nghiệm.<br>Tổng hợp hình ảnh minh chứng và hoàn thiện báo cáo. | 25% |

Phân công và tỷ lệ đóng góp thống nhất theo Phiếu phân công nhiệm vụ & đánh giá nhóm trong báo cáo học phần. Tỷ lệ đóng góp không phải điểm đánh giá cá nhân.

## Submission Package

Hình thức nộp: **`Nhom06.zip`** gồm một thư mục chung chứa toàn bộ source v3.1, script, dữ liệu mẫu/canonical, tài liệu, minh chứng và file backup trong `backup/`. GitHub là đường dẫn bổ sung để đọc source/README nhanh, không chứa file `.bak` lớn. Bản ZIP chính thức cần được kiểm tra giải nén/CRC và quyền truy cập trước khi gửi. Không đưa venv, log/cache tạm, mật khẩu, URL kết nối có secret hoặc file MDF/LDF vào bản nộp.

Lưu ý cho người đóng gói: script `pipeline/package_submission.py` bản source đã kiểm tra trước đây loại file `.bak`; vì vậy cần kiểm tra bản ZIP cuối thực sự có file backup, sử dụng công cụ hỗ trợ ZIP64 nếu cần. Không coi ZIP source-only là bản nộp kèm backup.

Hạn nộp theo thông báo học phần: hết ngày **01/12/2026**; không chỉnh sửa hoặc push code mới sau hạn khi chưa có thông báo cho phép.
