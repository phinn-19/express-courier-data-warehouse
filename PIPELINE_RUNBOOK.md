# Runbook pipeline v3.1

Chạy tại root **bản bàn giao**, không tại repository đang phát triển. Mặc định `run_pipeline.ps1` chỉ lập kế hoạch. Mọi invocation tạo `pipeline.json` ghi thời điểm bắt đầu/kết thúc ISO có timezone, thời lượng, exit code, các step và evidence path. Child process thất bại thì dừng; All execution bị chặn trước bước đầu, không để Raw/Transform chạy rồi mới thất bại ở Dimensions.

Nếu Windows chặn script, có thể gọi riêng tiến trình đã kiểm tra:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_pipeline.ps1 -Stage All -Plan
```

Không sửa ExecutionPolicy toàn máy. `Get-Help .\run_pipeline.ps1 -Full` và `Get-Help .\setup.ps1 -Examples` cung cấp tham số/ví dụ.

## Bảng stage

Các lệnh dưới đây là lệnh **wrapper bàn giao**. Cột entrypoint ghi chính xác implementation được audit, không suy từ tên stage. `-Execute` chỉ thực thi phần đã mô tả an toàn.

| Stage | Entrypoint | Input | Output | Công nghệ | Điều kiện thành công | Lệnh |
|---|---|---|---|---|---|---|
| Environment | `pipeline/check_submission.py --environment` | Python/dependency local | Version/import/ODBC driver report | Python | Python 3.12; import dependency được; driver được báo riêng | `.\run_pipeline.ps1 -Stage Environment -Execute` |
| GenerateData | `pipeline/generate_data.py` → 4 script gốc | Seed 20261130/20261201, archive đối chiếu | Dataset mới + 2 validation report + checksum comparison | Python/pandas | 76 clean checks; 16 dirty checks; 32 CSV khớp canonical | `.\run_pipeline.ps1 -Stage GenerateData -Execute` |
| Raw | `scripts/v31/raw_loader.py --archive PATH --batch-size 1000` | 16 dirty CSV + manifest | Raw snapshot/audit khi nạp; report khi check | Python/pyodbc/SQL Server | checksum/header/số dòng hợp lệ; nạp cần READY 16 files | `.\run_pipeline.ps1 -Stage Raw -SourceOnly -Execute` chỉ check; bỏ SourceOnly để xem kế hoạch nạp |
| Transform | `scripts/v31/run_staging.py` | RawSnapshot READY + profile; 16 source | Staging, DQ/audit, quarantine, TransformPublication | dbt/SQL Server | dbt run/test exit 0; publication SUCCESS; immutable binding | `.\run_pipeline.ps1 -Stage Transform -Plan` |
| Dimensions | `scripts/v31/run_dimensions.py` | T09 publication + summary binding + hash contract | 12 projection/Dimension, 24 projection tests, publication | dbt/Python/SQL Server | Chưa có Fact/Mart; branch đúng; PK/UQ/sentinel/content/replay checks | `.\run_pipeline.ps1 -Stage Dimensions -Plan` |
| Facts | `run_hub_visit.py` rồi `run_remaining_facts.py` | Dimension/binding và contract đã duyệt | 6 Fact vật lý + projection/publication | dbt/Python/SQL Server | grain/measures/PK/FK/trusted/content đúng từng Fact | `.\run_pipeline.ps1 -Stage Facts -Plan` |
| Marts | `scripts/v31/run_marts.py` | 6 Fact cùng binding, 48 trusted FK | 9 View / 4 Mart logic | Python/SQL | Column/grain/date/reconciliation/coverage checks trước commit | `.\run_pipeline.ps1 -Stage Marts -Plan` |
| Validate | `pipeline/check_submission.py` | Source, canonical ZIP, selected evidence | Syntax/paths/hash/secret-size report | Python | Tất cả assert offline đạt; không đồng nghĩa SQL re-acceptance | `.\run_pipeline.ps1 -Stage Validate -Execute` |
| Index | `pipeline/check_submission.py --indexes` | INDEX_EVIDENCE đã giữ lại | Xác minh provenance/catalog lịch sử; tùy chọn catalog hiện tại | Python, SELECT tùy chọn | Hash/status đúng; khi inspect: đủ 6 accepted index enabled | `.\run_pipeline.ps1 -Stage Index -Execute` |
| All | Plan theo thứ tự bảng | Tất cả prerequisites | Kế hoạch, không cloud/web/benchmark/replay | PowerShell | Plan exit 0; Execute từ chối trước child process | `.\run_pipeline.ps1 -Stage All -Plan` |

Mọi đường dẫn wrapper dựa vào thư mục script. Có thể truyền `-Python PATH`, `-Archive PATH`, `-EvidenceRoot PATH`; không hardcode workspace gốc. Không dùng `Invoke-Expression`, không ghép shell command từ input; arguments được truyền thành mảng.

## Tại sao không chạy database writers qua wrapper?

Runner được nghiệm thu theo **lifecycle ban đầu**, không phải full-refresh an toàn trên database hoàn chỉnh. Dimensions từ chối Fact/Mart đã tồn tại; Transform mới thay binding upstream làm Fact cũ không còn đồng bộ. Python, dbt source/guard và một số SQL dùng tên server/database cố định. Chỉ thêm `-Server/-Database` ở PowerShell rồi chạy child sẽ vẫn chạm đích gốc.

Wrapper yêu cầu `-Database NAME -ConfirmDatabaseChange NAME` để biểu thị xác nhận rõ ràng, nhưng **vẫn từ chối** execution cho Raw load, Transform, Dimensions, Facts, Marts và All vì chưa có môi trường cô lập được kiểm chứng. Xác nhận không được coi là cách bỏ guard. Có thể kiểm tra nhánh từ chối mà không mở connection:

```powershell
.\run_pipeline.ps1 -Stage All -Execute
# Exit 1: DATABASE_CHANGE_CONFIRMATION_REQUIRED, chưa gọi child/SQL.
.\run_pipeline.ps1 -Stage All -Execute -Database 'ExpressCourierDW_SubmissionTest' -ConfirmDatabaseChange 'ExpressCourierDW_SubmissionTest'
# Exit 1: DATABASE_WRITER_BLOCKED, chưa gọi child/SQL.
```

Điều kiện trước khi một maintainer được phép bổ sung rebuild: DB kiểm thử riêng được tạo/khôi phục theo quy trình đã duyệt, đích Python/dbt/source/SQL/lock đồng nhất; cập nhật contracts/hash/version một cách có kiểm soát; xử lý archive path, branch và publication/evidence phụ thuộc lịch sử; chạy nghiệm thu đầy đủ trên DB cô lập trước khi cho phép writer. Không sửa nhanh guard hoặc rename DB production để né điều kiện. Các công việc này là giới hạn được audit, nằm ngoài việc tổ chức thư mục.

## Assessment rebuild và DBA setup

Chưa có TEST/login được xác minh; không thực thi các database writer. Chủ dự án yêu cầu phương án `ExpressCourierDW_V3_1_TEST` trên cùng instance với identity chỉ có quyền TEST. DBA review/chạy thủ công `sql/rebuild/01_create_test_database.sql` và `02_map_test_login.sql` theo [REBUILD_ISOLATION](docs/REBUILD_ISOLATION.md); pipeline không gọi provisioning. Không dùng account sysadmin hiện tại, không sửa permission/Index/database production hoặc restart SQL/sync.

```powershell
Copy-Item .\config\rebuild.example.json .\config\rebuild.local.json
.\run_pipeline.ps1 -Stage Environment -Execute -RebuildConfig .\config\rebuild.local.json
# Chỉ sau provisioning và cung cấp password qua environment an toàn:
.\run_pipeline.ps1 -Stage Environment -Execute -RebuildConfig .\config\rebuild.local.json -ProbeRebuildTarget
```

Không có `--probe` thì chỉ check config/archive/free space. Có probe thì chỉ SELECT đích TEST thật. Mọi kết quả assessment đều có `writers_enabled=false`; không dùng preflight PASS thay cho dbt/SQL writer verification. `-RebuildConfig` chỉ hỗ trợ Environment, không đổi destination của runner gốc. Profile local bị loại khỏi Git/ZIP.

Validate quét tập file sẽ bàn giao và ghi danh sách cấu hình local bị bỏ qua (`profiles.yml`, `.env`, `rebuild.local.json`); không đọc/in secret của chúng. Nhờ vậy setup/profile local không tự làm Validate thất bại. Packager cũng loại các file này và kiểm ZIP cuối không chứa chúng.

Ngoài việc port server/database/path/branch/hash/binding, phải giải quyết DMV log-space của runner đòi quyền server performance trên SQL Server 2022; không cấp rộng quyền cho test login hoặc xóa capacity guard để chạy được. Kế hoạch adapter/phương án giám sát có phạm vi TEST và negative guard nằm trong tài liệu rebuild. Chưa có full rebuild để đối chiếu; baseline vẫn là evidence lịch sử.

## Sinh dữ liệu và kiểm tra nguồn

```powershell
.\run_pipeline.ps1 -Stage GenerateData -Execute
.\run_pipeline.ps1 -Stage Raw -SourceOnly -Execute
```

Generator chạy vào `evidence/runs/<run>/generated/` mới, copy 4 script gốc vào layout tương đương archive; từ chối output đã tồn tại. Thứ tự: generate clean → validate clean → inject dirty → validate dirty → so SHA-256 của 32 CSV với canonical. Không ghi đè dữ liệu gốc; dữ liệu sinh lại không được tự nạp production. Generator dùng thư viện chuẩn; validator clean cần pandas. Chạy full generation mất vài phút và sinh khoảng 450 MiB dữ liệu tạm, không đưa output này vào ZIP nộp.

Raw `--check` được đọc trực tiếp từ CLI loader, chỉ `RawSource.inspect()`; không mở SQL. Loader yêu cầu đúng prefix archive `ExpressCourierDW_v3_1_data/data/raw/`; không lấy reference clean làm nguồn nạp.

## Parse dbt an toàn

```powershell
.\pipeline\parse_dbt.ps1 -Stage t09
.\pipeline\parse_dbt.ps1 -Stage t10
```

Script gọi `dbt parse` trực tiếp với profile **ví dụ** trong output mới, `EXPRESS_DW_MODE=v3_1`, stage đúng, vars binding hợp lệ, telemetry và partial parse tắt. `parse` không thực thi hook/SQL. Không dùng `run_staging.py --parse-only` vì code đó vẫn ghi audit. Không dùng wrapper T07 `run_dbt.py` vì kỳ vọng 0 model nghiệp vụ không còn đúng. Không dùng `dbt run/build/test/compile` để thay cho parse offline.

## Kiểm thử và catalog

```powershell
.\run_pipeline.ps1 -Stage Validate -Execute
.\.venv\Scripts\python.exe -B -m pytest .\web_v31\tests -q
node --check .\web_v31\static\app.js
node --check .\web_v31\static\charts.js
.\run_pipeline.ps1 -Stage Index -Execute -DatabaseChecks -Server '.\SQLEXPRESS' -Database 'ExpressCourierDW_SubmissionTest'
```

Node chỉ phục vụ syntax check, không phải dependency chạy website. `-DatabaseChecks` chỉ hợp lệ với Validate/Index và yêu cầu server/database cụ thể. Inspector dùng Windows Authentication, chỉ các câu SELECT catalog, timeout 30 giây; không tự tạo DB, Index, lock ứng dụng hoặc sync cloud. Đích thiếu object sẽ FAIL. Kiểm tra catalog không thay thế đối soát dữ liệu/KPI. Trong phiên đóng gói chỉ kiểm offline; không lấy metadata DB hiện tại để tuyên bố regression PASS.

`accept_t12.py` là acceptance đọc SQL đã có (shared lock, không DDL), nhưng wrapper không tự chạy vì chi phí tải đọc và đích gốc khóa cứng. `accept_t10.py --replay-facts`, `complete_t10c.py`, `verify_t08.py`, `replay_t09.py` có mutation/replay/scratch; không gọi trên database chính. `benchmark_indexes.py` mặc định cũng thử CREATE INDEX; không coi bỏ `--keep` là read-only.

## Web, cloud và xử lý lỗi

Lệnh chạy Web và sync riêng nằm trong README; không trộn vào ETL batch. Không tự dừng/khởi động lại tiến trình hiện tại. Không đổi Render trong nhiệm vụ này. Dữ liệu bí mật đi qua environment, không truyền URL thật trong CLI/lưu log.

Khi fail: đọc `pipeline.json` và log của step, giữ evidence, sửa nguyên nhân trong bản cô lập; không drop/reset/recreate DB, không xóa Index hoặc chạy replay để “sửa trạng thái”. Bước sau không chạy nếu bước trước fail. Không tự đánh dấu lại PASS khi chưa thực hiện kiểm tra tương ứng.

## Đóng gói

```powershell
.\.venv\Scripts\python.exe -B .\pipeline\package_submission.py --output ..\Nhom06_v3_1_rebuild_assessed.zip
```

Output và receipt phải nằm ngoài root package và chưa tồn tại. Script loại runtime/cache/local config, tự tái tạo `package_manifest.csv` từ file được chọn, giữ dữ liệu canonical, test, source và selected evidence; sau ghi kiểm CRC, SHA-256 từng file ZIP theo manifest và không có cấu hình local. Receipt JSON ngoài ZIP ghi hash/kích thước ZIP và kết quả kiểm tra. Không đóng gói venv hoặc `evidence/runs/`, không ghi đè ZIP/receipt cũ.
