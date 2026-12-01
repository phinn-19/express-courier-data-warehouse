# Audit ExpressCourierDW v3.1

Ngày 01/12/2026, giờ Việt Nam. Phạm vi: working tree tại repository gốc, không chỉ HEAD. Snapshot và trạng thái Git được lưu trong `evidence/audit/source_metadata.json`; file giữ lại có baseline SHA-256 trong `source_baseline.json`. Không thay đổi hoặc di chuyển file gốc.

## Phương pháp và phân loại

Đã đọc imports/CLI/điểm gọi subprocess, preflight, SQL write guard, macro, contract và đường dẫn trong các module v3.1. Danh sách tệp/size/quyết định đóng gói: `evidence/audit/source_inventory.csv`; imports/CLI/path literal từng module: `python_dependencies.json`. AST là công cụ lập chỉ mục; kết luận entrypoint dựa thêm vào `main`, khối `__main__` và code thực thi.

| Nhóm | Nội dung thực tế | Quyết định |
|---|---|---|
| Production runtime | `web_v31/app.py`, `engine.py`, `registry.json`, `store.py`, `snapshot_v2.py`, `sync.py`, static/vendor, requirements, Dockerfile | Giữ cấu trúc; sync/web là lệnh dài hạn riêng |
| Data generation | 4 script trong archive dữ liệu gốc | Trích nguyên byte vào `data/generator/scripts`; chạy ở output mới |
| Database setup | `create_database.py`, `raw_schema.py`, SQL Raw/Audit/Dimension/Fact | Giữ source; không gọi tạo DB/DDL trong phiên đóng gói |
| ETL/ELT | `raw_loader`, `run_staging`, `run_dimensions`, `run_hub_visit`, `run_remaining_facts`, `run_marts`; dbt T09/T10 | Giữ nguyên, mô tả lifecycle và chặn wrapper ghi DB khi chưa có cô lập |
| Data quality | `staging_contract`, dbt normalize/quality/audit/quarantine, oracle evaluator | Giữ; oracle chỉ đọc hậu kiểm |
| Acceptance testing | `accept_t08/09/10/12`, `verify_t07/08/09_scenarios`, `complete_t10c`, replay | Giữ source cho kiểm toán, không tự chạy acceptance/replay |
| Benchmarking | `benchmark_indexes.py`, candidate DDL trong code và evidence | Giữ source/evidence; không chạy lại, không xóa Index |
| Documentation | `docs/v3_1`, Web contract/report, tài liệu bàn giao mới | Giữ; tài liệu giai đoạn là lịch sử, không phải trạng thái cuối |
| Legacy/experimental | root SQL/loader cũ, models/macros/test legacy, Hub demo, BI, research | Loại khỏi handoff chính; bản gốc giữ nguyên |
| Generated/cache/secrets | toàn bộ logs, venv, target, lineage_preview, .qa, pycache, profile local, .env | Loại; chỉ chọn evidence nghiệm thu cụ thể |

`research/` khảo sát nguồn/trajectory/benchmark cũ không nằm trên dependency thực thi v3.1. `data/` gốc chứa dữ liệu cũ, không phải bộ 16 CSV v3.1. Runtime hiện lấy CSV chính thức từ archive Downloads; handoff cung cấp archive ngay trong `data/` và truyền `--archive` rõ ràng.

## Dependency legacy bắt buộc

`scripts/v31/raw_source.py` dùng `importlib.util.spec_from_file_location` để nạp `scripts/03_Load_Raw_Idempotent_v2.py`, lấy `row_fingerprint` và `sha256_file`. File helper này được giữ **nguyên byte**, không chạy loader cũ. Nếu chỉ copy `scripts/v31/`, import Raw sẽ hỏng. Không có yêu cầu nạp dữ liệu legacy để dùng hai hàm này.

`dbt/dbt_project.yml` và `config/v3_1/dbt_project_t10.template` còn các path/config legacy ở nhánh mặc định. Chúng được giữ nguyên vì runner T10 kiểm hash. Biến `EXPRESS_DW_MODE=v3_1` chọn source tách riêng; không đóng gói model/macro/seed legacy để làm biến thể chính thức. Không xóa stanza cấu hình chỉ để làm README đẹp vì sẽ phá hash nghiệm thu.

Phát hiện 36 file SQL/YAML T10 ở **cấp ngoài** `dbt/v3_1/`, ngoài các path models/tests/macros đang hoạt động. Hai parse manifest không tham chiếu chúng; nhưng `run_staging.processing_version()` rglob toàn cây nên bản working tree gốc có fingerprint `54ae85a672cc0c7ff712c53e78100d1184b20e65f55dbc89eb057e17d5b41a02`, lệch publication T09. Loại đúng 36 bản copy này khỏi handoff khôi phục fingerprint nghiệm thu `eed89ef835a5225f66cb80c7081fb0da5085ffe82d1a7baa08465e364983c4e2`; không sửa bất kỳ model/macro/runner đang hoạt động nào. Danh sách/hash và phép đối chiếu nằm trong `evidence/verification/processing_fingerprint.json`. File gốc vẫn giữ nguyên. Checker mới kiểm fingerprint để ngăn đưa artifact ngoài path trở lại bản nộp.

## Entrypoint đã kiểm chứng từ code

| Entrypoint | CLI thực tế | Dependency và tác động |
|---|---|---|
| `create_database.py` | `--backup-evidence PATH [--execute]` | Kết nối master; kiểm backup/restore lịch sử; chỉ tạo DB chưa tồn tại; ổ D và server khóa cứng. Không dùng trong handoff runner |
| `raw_loader.py` | `--archive PATH --batch-size N [--check]` | RawSource → legacy hash helper + raw contract; không `--check` sẽ tạo/nạp snapshot/audit; `--check` chỉ kiểm CSV, không mở SQL |
| `run_staging.py` | `[--parse-only]` | Dùng interpreter dbt; profile local, RawSnapshot READY, audit SQL, immutable binding, dbt run/test. **Ngay cả parse-only vẫn kết nối và ghi audit** |
| `run_dimensions.py` | Không có CLI | 12 dbt projection/test rồi physical load; yêu cầu branch; hash template; T09 summary khớp publication; từ chối Fact/Mart đã có |
| `run_hub_visit.py` | Không có CLI | Sau Dimensions; hash/project/binding/branch; tạo/nạp Fact Hub Visit theo transaction |
| `run_remaining_facts.py` | Không có CLI | Sau Hub Visit; thứ tự contract: Task → Courier Trip → Employee Shift → Shipment Lifecycle → Hub Daily; checkpoint/binding phải khớp |
| `run_marts.py` | Không có CLI | 6 Fact cùng publication/binding; 48 trusted FK; publish 9 View atomic rồi đối soát |
| `accept_t12.py` | Không có CLI | Kiểm SQL read-only và shared applock, xuất evidence local; không rebuild nhưng có tải đọc, không chạy trong phiên này |
| `benchmark_indexes.py` | `--repeats 3..10 [--keep]` | Tạo Index trong transaction; `--keep` commit. Cả mặc định cũng thử DDL; không gọi từ All/Index wrapper |
| `web_v31/sync.py` | `[--watch SECONDS]` | Đọc local strict, gzip chunks, ghi PostgreSQL; DATABASE_URL bắt buộc. Chạy riêng, không gọi trong All |
| Web | `uvicorn app:app --app-dir web_v31` | FastAPI và static, SQL read-only hoặc cloud snapshot theo DATABASE_URL |

`run_dbt.py parse/debug/guard` là wrapper T07 lịch sử: kiểm profile + kết nối SQL và kỳ vọng 0 business node ở T07. Không phù hợp parse dự án T09 hiện tại. Handoff cung cấp `pipeline/parse_dbt.ps1`, gọi **dbt parse trực tiếp**, env/vars đúng stage, output mới, không chạy hook hoặc connect.

Các `generate_staging*.py` sinh **mã model/tests**, không phải generator dữ liệu giao dịch; chúng ghi đè source dbt. Không gọi trong pipeline thường. `finalize_t09.py`, `update_t09_context.py`, `t09_reconcile_sql.py` là tiện ích cập nhật tài liệu/SQL theo giai đoạn, không phải bước runtime bắt buộc. `t09_snapshot.py` có bài kiểm hợp đồng nhiều connection; không chạy như một lệnh nạp thông thường.

## Cấu hình và giới hạn portability

Python `environment.py`, macro `guard.sql`, dbt `_sources.yml`, tên DB trong runner và application lock gắn với server/database gốc. `environment.assert_connection`/`capacity_state` kiểm dung lượng ổ D. `create_database` có MDF/LDF path ổ D. Một số acceptance cần backup ZIP/fixtures/logs ngoài repo; T09 hỗ trợ audit còn dùng Git/baseline legacy.

`DEFAULT_ARCHIVE` gốc là Downloads; loader hỗ trợ `--archive`, nhưng oracle evaluation/acceptance vẫn dùng mặc định đó. Không sửa các guard/hash/version đã nghiệm thu trong nhiệm vụ đóng gói. Wrapper mới không hardcode đường dẫn workspace; lấy root từ `$PSScriptRoot`/`__file__`. Đổi server/database chỉ được hỗ trợ cho **inspector SELECT-only**; đổi server web được hỗ trợ nhưng DB phải cùng tên. Rebuild ETL trên máy/DB khác là điều kiện còn thiếu, không phải tính năng đã kiểm chứng.

Biến môi trường dbt: `EXPRESS_DW_MODE=v3_1`; T10 thêm `EXPRESS_DW_STAGE=t10`; `DBT_TARGET_PATH`, `DBT_LOG_PATH`, `DBT_PARTIAL_PARSE=false`, `DBT_SEND_ANONYMOUS_USAGE_STATS=false`, `PYTHONUTF8`. Các biến `t09_*`/`t10_*` trong `--vars` chứa UUID và version SHA-256, không phải thông tin đăng nhập.

Biến Web: `DATABASE_URL`, `SQLSERVER_SERVER`, `SQLSERVER_CONNECTION_STRING`, `DASHBOARD_REFRESH_SECONDS`, `DATA_STALE_SECONDS`; Render cung cấp `PORT`. Không tự đọc `.env`. Không in connection string hoặc các biến môi trường bí mật ra evidence.

## Dữ liệu/generator chính thức

Generator có thật trong `ExpressCourierDW_v3_1_data.zip`, không nằm trong `data/` gốc. `generate_data.py --out --seed` sinh clean (seed 20261130); `validate_data.py --clean --report` kiểm clean; `inject_dirty_data.py --clean --raw --docs --seed` chèn lỗi (seed 20261201); `validate_dirty_data.py` không có CLI và dùng root tương đối. Wrapper copy bốn script vào **thư mục mới** để validator cuối tìm đúng layout, không ghi đè archive hoặc dataset chính thức.

Archive giữ nguyên 16 raw/16 reference và journal; chỉ raw được đưa vào loader. Manifest canonical có checksum, row count, timezone/cutoff. Kiểm full regeneration và checksum được báo theo kết quả thực tế trong readiness, không suy từ việc generator chạy xong.

## Evidence và an toàn

Evidence chọn lọc có provenance/hash trong `evidence/accepted/ORIGINS.json`; chứa cả replay phase và complete phase để không nhầm `FACT_REPLAY_PASS_T10C_PENDING` với complete PASS. Các FAIL ban đầu vẫn ở repo gốc; audit không xóa lịch sử. Tài liệu T10/T11 cũ còn câu “chưa chạy”; phải đọc cùng evidence cuối và README mới.

Phiên đóng gói không drop/recreate DB, không chạy DDL/DML/benchmark/replay, không động đến sync hiện có. Không commit, push, merge, cấp quyền hoặc deploy Render. Handoff được tách trong `submission/` vì đây là writable root được cấp, không tạo worktree hay sửa Git index của repo đang phát triển.

## Đánh giá rebuild bổ sung ngày 01/12/2026

Catalog master được đọc bằng Windows authentication có mã hóa, không DDL/DML. TEST chưa tồn tại; identity hiện tại là sysadmin. Chủ dự án xác nhận chưa có môi trường độc lập và chỉ yêu cầu script DBA/hướng dẫn trước khi có đủ điều kiện. Kết quả đã lược bỏ database không liên quan: `evidence/rebuild/ISOLATION_ASSESSMENT.json`.

Audit toàn cây runtime/contracts ghi trong `evidence/rebuild/constraint_inventory.csv`: riêng scope `accepted_runtime` có 77 dòng server literal, 100 dòng database literal, 5 dòng ổ D, 9 dòng branch, 14 dòng archive/default path, 12 dòng hash contract, 18 dòng historical evidence và 54 dòng publication/binding. Đây là số match tĩnh theo nhóm, không phải số lỗi độc lập. CSV còn tách scope Web runtime, assessment/config mới và script DBA thủ công để phân biệt runtime hardcode với ví dụ/guard có chủ đích. Đã rà actual preflight Python, dbt source/guard và SQL Raw/Audit; sửa một lớp hoặc chỉ đổi profile không đủ.

Blocker bổ sung: `raw_loader.capacity_state()` đọc `sys.dm_db_log_space_usage`, SQL Server 2022 đòi `VIEW SERVER PERFORMANCE STATE`. Quyền đó vượt phạm vi login chỉ có TEST; không cấp rộng quyền hoặc bỏ guard dung lượng. Các acceptance legacy còn `USE` Core/Demo và phụ thuộc baseline lịch sử; không tái dùng nguyên acceptance đó làm validation TEST. Run ID/publication phải sinh mới từ TEST, không copy UUID nghiệm thu.

Đã thêm config tập trung và preflight SELECT-only ở `pipeline/rebuild_profile.py`; fail-closed trên actual server/DB/login, protected access, server roles/permissions/token grants, marker, DB state và capacity. Unit tests dùng fake connection, không chứng minh runtime TEST. `run_pipeline.ps1` chỉ nối profile vào Environment assessment; writer vẫn bị chặn. Hai script `sql/rebuild/` chỉ để DBA review/chạy thủ công, chưa thực thi. Thiết kế port và điều kiện mở writer từng lớp nằm trong `docs/REBUILD_ISOLATION.md`.

Web README đã đồng bộ Snapshot V2, không đổi Web runtime. Bổ sung 12 sqlplan nguyên byte của lần benchmark kept, provenance/hash và rà soát nội bộ trong `evidence/index_plans/PROVENANCE.json`. Không phát hiện host/login/Windows path/credential trong plans; giữ logical DB/schema/index/engine build và filter giả lập để phục vụ đọc plan. Badge Shields.io được tải thật và lưu local; Star/Galaxy lấy từ contract vật lý, ảnh dashboard là ảnh nghiệm thu sẵn có.
