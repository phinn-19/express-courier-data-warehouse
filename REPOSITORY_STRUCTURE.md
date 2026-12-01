# Cấu trúc bản bàn giao

Root này là bản export sạch từ working tree, chưa có `.git`. Toàn bộ file gốc được giữ nguyên ở repository làm việc. File không bị đổi tên/di chuyển trong source; danh sách package cuối nằm tại `evidence/audit/package_manifest.csv` (đường dẫn, kích thước, SHA-256).

| Đường dẫn | Vai trò |
|---|---|
| `README.md` | Giới thiệu, công nghệ, mô hình, quick start, demo, giới hạn |
| `PROJECT_AUDIT.md` | Dependency thật, CLI, rủi ro lifecycle và portability |
| `PIPELINE_RUNBOOK.md` | Stage/input/output/lệnh/điều kiện, quy trình an toàn |
| `SUBMISSION_READINESS.md` | Kết quả kiểm tra mới, checklist, thiếu sót, commit/ZIP |
| `setup.ps1` | Mặc định plan; cài hai venv mới khi `-Install` |
| `run_pipeline.ps1` | Plan tất cả stage; chạy offline/read-only có evidence, fail-fast |
| `data/ExpressCourierDW_v3_1_data.zip` | Nguồn canonical; CSV vẫn nén, không sao chép dataset trùng |
| `data/ARCHIVE_PROVENANCE.json` | Hash archive, manifest raw/reference |
| `data/generator/scripts/` | 4 script gốc; generator, inject, 2 validator |
| `config/v3_1/` | Raw/Dimension contract, dbt template và profile mẫu |
| `pipeline/` | Công cụ bàn giao mới, không viết lại ETL |
| `scripts/v31/` | ETL, validation, acceptance, code generation, benchmark đã có |
| `scripts/03_Load_Raw_Idempotent_v2.py` | Dependency hash helper bắt buộc; không dùng entrypoint legacy |
| `dbt/dbt_project.yml` | Dispatcher theo env và hash contract T10, giữ nguyên |
| `dbt/v3_1/models/{normalize,quality,staging,audit}` | T09: kiểm và chuẩn hóa raw, công bố staging/DQ/quarantine |
| `dbt/v3_1/tests`, `macros` | Kiểm kiểu/grain/disposition/coverage, write guard |
| `dbt/v3_1_t10/models/{dimensions,facts}` | Projection cho 12 Dimension/6 Fact |
| `dbt/v3_1_t10/tests`, `macros` | Kiểm projection, FK/grain/measures và guard |
| `sql/v3_1/` | SQL Raw/Audit, DDL/load Dimension và Fact |
| `sql/v3_1/t11/` | 9 `CREATE OR ALTER VIEW` cho 4 Mart |
| `web_v31/` | Giữ nguyên vị trí Docker/Render, production runtime nguyên byte |
| `web_v31/tests/` | Unit/API/transport tests; test fixture không vào Docker |
| `docs/v3_1/` | T03–T06 chuẩn thiết kế; reports T07–T09; run guides lịch sử |
| `docs/SUBMISSION_REPORT.md` | Phiếu bàn giao có link GitHub/demo và thông tin còn thiếu |
| `evidence/accepted/` | 6 JSON nghiệm thu chọn lọc + ORIGINS/hash |
| `evidence/audit/` | Source inventory, imports/CLI, baseline/hash, file manifest |
| `evidence/verification/` | Kết quả mới, XML test, tóm tắt parse/generation/checks |
| `evidence/runs/` | Output mới khi chạy pipeline; gitignored, không vào ZIP |

Trong `pipeline/`: `check_submission.py` kiểm tĩnh/data/evidence không kết nối DB; `generate_data.py` điều phối generator gốc trong output mới; `inspect_database.py` SELECT-only với server/database rõ ràng; `parse_dbt.ps1` parse offline T09/T10; `package_submission.py` tạo ZIP và kiểm CRC, từ chối ghi đè output.

Bổ sung đánh giá rebuild, không di chuyển source: `config/rebuild.example.json`, `pipeline/rebuild_profile.py` và `pipeline/tests/` kiểm isolation; `sql/rebuild/` chứa 2 script DBA chưa chạy; `docs/REBUILD_ISOLATION.md` nêu điều kiện/migration plan. `pipeline/render_schema.py` tạo Star/Galaxy SVG từ contract; `docs/images/badges/` chứa badge Shields.io tải thật. `evidence/index_plans/` chứa 12 execution plan nghiệm thu nguyên byte và provenance; `evidence/rebuild/` chứa constraint inventory và assessment/test kết quả mới. Profile `config/rebuild.local.json` bị loại khỏi Git/ZIP.

## Loại khỏi bản nộp

Không đóng gói các root SQL/Python legacy, `bi/`, `research/`, `data/` legacy, dbt models/macros/tests/seeds legacy, Hub SCD2 Demo, Power BI, logs đầy đủ, lineage preview, venv, caches/target/dbt_packages, `.qa`, `.git`, profile local hoặc secrets. `evidence/audit/source_inventory.csv` liệt kê từng file được xét với `retained=False`, lý do và phân loại; directory cache lớn được prune nguyên nhóm, danh sách nhóm trong `source_metadata.json`.

Các đoạn config legacy trong dbt dispatcher/template vẫn giữ để không phá hash nghiệm thu; **không có model legacy** trong package. Hash helper là ngoại lệ dependency đã xác minh, được đánh dấu rõ trong audit.

36 file T10 nằm ngoài các subdirectory hoạt động ở cấp ngoài `dbt/v3_1/` được loại khỏi bản export. Việc này phục hồi fingerprint T09 đúng evidence, không đổi source đang được dbt nạp. Danh sách/hash: `evidence/verification/processing_fingerprint.json`. Không xóa file tương ứng ở repository gốc.

## Các đường dẫn mới

Không đổi các đường dẫn `scripts/v31`, `config/v3_1`, `dbt/v3_1`, `dbt/v3_1_t10`, `sql/v3_1`, `docs/v3_1` và `web_v31`. Bản ZIP dữ liệu từ ngoài workspace được copy vào `data/`; wrapper truyền `--archive` thay vì dựa vào Downloads. Evidence được **copy**, không move, từ logs chọn lọc vào `evidence/accepted`; JSON lịch sử vẫn có các path gốc làm provenance, không phải dependency runtime.

Các tài liệu/code mới ở root và `pipeline/` chỉ thuộc bản export. Vì Git vẫn có thể tìm `.git` của thư mục cha khi chạy ở đây, tuyệt đối không chạy runner lịch sử dựa trên việc “đang ở thư mục export”; guard của wrapper là lớp bảo vệ thực thi. Nếu tạo repo bàn giao mới, dùng `git init` ngay tại root export theo hướng dẫn readiness và kiểm tra `git rev-parse --show-toplevel` trước staging.
