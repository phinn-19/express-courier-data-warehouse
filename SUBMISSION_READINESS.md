# Trạng thái bàn giao ExpressCourierDW v3.1

## Cập nhật bàn giao cuối — 01/12/2026

- Thông tin nhóm và phân công đã chốt theo báo cáo V5. README đã có hướng dẫn Restore và chạy Web local.
- SQL Server 2022: backup `ExpressCourierDW_V3_1_Submission_20261201_165438.bak` (khoảng 4,17 GiB) đã phục hồi thành công trên cùng instance, sang `ExpressCourierDW_V3_1_RESTORE_TEST`, trong 75,819 giây (546.497 trang). Đối chiếu 12 Dimension, 6 Fact, 4 Mart/9 View, 1.289.914 dòng Fact, View giao nhận 91.204 dòng; không ghi đè nguồn. Đây là kết quả do nhóm cung cấp, không phải rebuild ETL hoặc kiểm thử trên máy giảng viên.
- Backend tối ưu đọc chunk snapshot trong một truy vấn và lập chỉ mục ngày trong bộ nhớ. Log máy nhóm: 44/44 tests PASS, 1 warning, 8,01 giây. Hai file runtime của bản bàn giao khớp Git blob trên commit `0e9c48e8189998f2b5c90ef98d8d096d3ff68edc` thuộc `feature/v3-1-t07`. Website đã được nhóm mở thử, mất khoảng một phút, có lúc cần Làm mới hai lần để hiển thị đủ dữ liệu. Render Free có cold start sau 15 phút không truy cập. Không cần bật máy nguồn liên tục để đọc snapshot đã lưu.
- Kiểm tra source cuối do nhóm chạy: 60 Python files, 20 dependencies, fingerprint T09 `eed89ef835a5225f66cb80c7081fb0da5085ffe82d1a7baa08465e364983c4e2`, 32/32 CSV hash, 15 badges, 12 execution plans, README links PASS. Các kiểm tra tĩnh không phải SQL rebuild.
- Hình thức nộp chính: `Nhom06.zip` có source và backup trong `backup/`, kèm checksum backup riêng. GitHub source-only là phương án bổ sung; không đưa `.bak` lên Git. Chưa xác nhận upload ZIP, nhánh GitHub bản nộp hay Web chạy trên máy mới. Full ETL rebuild vẫn chưa hỗ trợ an toàn.

Các mục kiểm tra/đóng gói trước đây dưới đây là lịch sử theo từng giai đoạn, không ghi đè trạng thái cập nhật cuối ở trên.

Ngày **01/12/2026**, giờ Việt Nam. **Trạng thái tại lần đóng gói trước: đã chuẩn bị bản source bàn giao sạch; chưa commit/push.** Chưa thể xác nhận hoàn tất mọi điều kiện nộp: bản v3.1 chưa được đưa lên GitHub, và chưa có rebuild SQL end-to-end trên máy/database khác. Đây là các điểm còn thiếu được công bố, không đánh dấu PASS thay cho công việc chưa thực hiện.

## Vị trí và bảo toàn

Root bàn giao: thư mục chứa tài liệu này, `submission/ExpressCourierDW_v3_1/` trong workspace được cấp. ZIP cập nhật: `submission/Nhom06_v3_1_rebuild_assessed.zip`; receipt tương ứng ghi CRC/SHA-256/kích thước và số file. ZIP ổn định lần trước `submission/Nhom06.zip` và receipt gốc được giữ nguyên, không ghi đè. Toàn bộ mã v3.1 lấy từ working tree hiện tại, gồm untracked/uncommitted; không export chỉ từ HEAD.

**360/360 file source ở repository gốc vẫn khớp baseline trước công việc**. Git status gốc giữ nguyên, ngoài việc thêm `submission/`. Đối chiếu tại `evidence/verification/source_preservation.json`. Không sửa/xóa/move source gốc, không staging/commit/push/merge, không chạy database writes, không tác động Index/Render/sync.

## File giữ lại, loại và thay đổi

Danh sách đầy đủ từng file trong package, kích thước và SHA-256: `evidence/audit/package_manifest.csv` (manifest tự loại chính nó để tránh hash vòng). Danh sách nguồn đã xét, giữ/loại, lý do và phân loại: `evidence/audit/source_inventory.csv`. Cây và vai trò: REPOSITORY_STRUCTURE.

Giữ toàn bộ source/config mẫu/SQL/dbt/docs v3.1 và Web runtime; giữ `scripts/03_Load_Raw_Idempotent_v2.py` vì RawSource import hai hash helper. Không gọi loader legacy. Giữ dbt dispatcher/template nguyên byte do hợp đồng hash T10, kể cả stanza cấu hình lịch sử; không giữ model legacy.

Loại khỏi handoff: root SQL/loader legacy; `bi/`, `research/`, dữ liệu legacy `data/`; `dbt/models`, `macros`, `tests`, `seeds` legacy; Hub SCD2 Demo và các report/script liên quan; `lineage_preview`; logs đầy đủ, venv, cache/target/.qa; `.git`; profile local, .env và credentials. Các thư mục cache lớn được prune nguyên nhóm, ghi trong `source_metadata.json`. Bản gốc còn nguyên để phục hồi.

Loại thêm **36 file SQL/YAML T10 ở cấp ngoài `dbt/v3_1/`** không thuộc path model/test/macro hoạt động. Đã xác minh hai parse manifest không dùng chúng và loại đúng chúng khôi phục processing fingerprint T09 trùng publication nghiệm thu. Danh sách/hash từng file ở `evidence/verification/processing_fingerprint.json`; đây là thay đổi packaging duy nhất trong cây dbt, không sửa source đang hoạt động.

| Tạo/thay đổi trong bản export | Mục đích |
|---|---|
| README, PROJECT_AUDIT, REPOSITORY_STRUCTURE, PIPELINE_RUNBOOK, SUBMISSION_READINESS | Tài liệu phiên bản cuối và giới hạn |
| setup.ps1, run_pipeline.ps1, .gitignore | Setup riêng, plan/fail-fast/evidence, loại cache/secrets |
| `pipeline/check_submission.py`, `generate_data.py`, `inspect_database.py`, `parse_dbt.ps1`, `package_submission.py` | Điều phối và kiểm tra; không viết lại ETL |
| `data/ExpressCourierDW_v3_1_data.zip`, `ARCHIVE_PROVENANCE.json` | Copy archive canonical từ nguồn ngoài workspace + manifest/hash |
| `data/generator/scripts/*.py` | Trích 4 generator/validator nguyên byte từ archive |
| `evidence/accepted/*`, `evidence/audit/*`, `evidence/verification/*` | Selected acceptance, provenance, file inventory và kiểm tra mới |
| `docs/SUBMISSION_REPORT.md` | Phiếu kỹ thuật có GitHub/demo. Đã đồng bộ thông tin nhóm từ README theo báo cáo V5 |
| `web_v31/tests/test_redesign.py` | Cập nhật mock read_cloud(previous) và assertion transaction/chunk v2 |
| `web_v31/tests/test_snapshot_v2.py` | 6 regression test transport dùng connection giả trong bộ nhớ |

**Tại lần đóng gói trước, chưa thay đổi production Python/SQL/dbt/KPI/grain/measure/FK hoặc Dockerfile.** Trong cây Web, hai đường dẫn test được sửa/thêm từ lần trước; README Web được cập nhật tài liệu Snapshot V2 trong lần bổ sung này. `source_preservation.json` ghi rõ file copy nào khác baseline gốc.

Không đổi đường dẫn runtime sẵn có. Evidence chọn lọc được copy từ logs vào `evidence/accepted`, giữ path cũ bên trong JSON để truy vết. Archive canonical có path mới trong `data/`; wrapper dùng `--archive`. Runner gốc vẫn giữ hạn chế Downloads/ổ D/server/database, đã ghi trong audit và không âm thầm nới guard.

## Kiểm tra thực tế lần đóng gói trước

| Kiểm tra | Kết quả thực tế | Evidence/phạm vi |
|---|---|---|
| Python syntax | PASS, 57 file | Compile trong memory, không sinh pycache |
| Python import | PASS, 11 module v3.1 + runtime Web qua pytest | `python_imports.json`; không gọi main/connect |
| Required dependencies/hash contracts | PASS, 20 path bắt buộc + project/template/macro hash | `validate_output.txt`; legacy hash helper đã giữ |
| T09 processing fingerprint | PASS, trùng version publication nghiệm thu | `processing_fingerprint.json`; bản gốc có 36 artifact ngoài active paths, chỉ loại bản export |
| dbt parse T09 | PASS: 55 model, 58 test, 16 source, 0 node legacy | `dbt_t09_parse.json/.txt`; không build/connect |
| dbt parse T10 | PASS: 18 model, 43 test, 11 source, 0 node legacy | `dbt_t10_parse.json/.txt`; có unused-config warnings do giữ project hash |
| PowerShell syntax/help/plan | PASS syntax; setup plan và 10 stage plan | `powershell_syntax.txt`, `setup_plan.txt`, `orchestration.json` |
| Orchestration | PASS 27 subprocess cases | 10 plan, setup plan, 12 writer refusals, missing input fail, native child failure/full stderr log, Raw check, Index evidence; writer có 0 child steps |
| Raw source check | PASS: 16 CSV / 2.272.919 raw rows | `raw_source.txt`; chạy CLI gốc `--check`, không SQL |
| Generator gốc chạy đủ | PASS: 76/76 clean checks, 16/16 dirty checks | `clean_validation.json`, `dirty_validation.json` |
| Tái lập canonical | PASS: 32/32 CSV SHA-256 khớp | `generation_comparison.json`; output tạm không vào package |
| Canonical archive | PASS CRC, 32 CSV hash, 4 script gốc khớp byte | `validate_output.txt`; archive SHA-256 `943ba6d3714cbedcf7af12056462723fb0db3c5b67ef2e4e950f9be51ef0ae4b` |
| Web unit/API/transport | PASS **42/42**, 1 deprecation warning | `web-unit-final.xml`; fixture/connection giả, không cloud/SQL thật |
| Web lần đầu trước sửa test | **34 pass, 2 fail** | `web-unit-initial.xml`; test còn kỳ vọng interface snapshot cũ, đã giữ lịch sử lỗi |
| JavaScript syntax | PASS app.js, charts.js | `javascript_syntax.json`; `node --check` |
| Docker/Render compatibility tĩnh | Dockerfile production giữ nguyên; app/requirements/static có đủ, bind PORT, .dockerignore loại tests/evidence | Không đổi Root Directory `web_v31` hoặc deployment |
| Docker build/run mới | **CHƯA CHẠY** | Docker CLI có, daemon/API bị từ chối quyền; không lấy docker-smoke cũ làm PASS mới |
| Secret scan | Không có high-confidence match | Pattern scan source/config/tài liệu và archive text; không phải bảo đảm phát hiện mọi secret |
| File size | Không có file >=100 MiB; canonical ZIP 65.121.121 byte, khoảng 62,10 MiB | Cảnh báo >50 MiB; dùng Git CLI hoặc ZIP bàn giao, không browser upload file này |
| DB regression / ETL / live Index | **KHÔNG CHẠY** | Chưa có môi trường kiểm thử cô lập được xác nhận; bảo vệ DB chính/sync |
| Render/cloud parity/demo live | **CHƯA XÁC MINH** | URL đã được chủ dự án cung cấp; network/web reader không truy cập được; không deploy/sync |
| GitHub read access | Public page mở được | Main vẫn mô tả phiên bản cũ; v3.1 chưa push |
| Setup cài mới qua Internet | **CHƯA CHẠY** | Đã kiểm syntax và plan; kiểm thử dùng venv/deps hiện có, không cài vào môi trường đang chạy |
| Bảo toàn source | PASS 360 file, Git status gốc không đổi ngoài submission | `source_preservation.json` |

Toàn bộ đường dẫn evidence trong bảng ở `evidence/verification/` trừ khi ghi khác. Dependency test tận dụng `web_v31/.qa/deps` có sẵn ở máy gốc, không đóng gói thư viện cài sẵn; phiên bản được ghi trong `environment.json`. Pytest 9.2.0, httpx 0.29.0; warning Starlette/httpx vẫn còn, không chặn test. Hướng dẫn máy mới dùng `setup.ps1 -Install -IncludeTests`.

Size limits được đối chiếu [GitHub Docs](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github). Render Free có cold start và PostgreSQL Free có thời hạn, theo [Render Docs](https://render.com/docs/free); chưa biết ngày hết hạn DB cụ thể của tài khoản.

## Bổ sung đánh giá rebuild và tài liệu

Chủ dự án xác nhận chưa có SQL Server test độc lập; đề nghị TEST riêng cùng instance và login chỉ có quyền TEST. Đã kiểm catalog master bằng SELECT: TEST chưa có, Windows identity hiện tại là sysadmin. Không có provisioning/DDL/DML/ETL/indexing hoặc thay quyền production trong phiên. `evidence/rebuild/ISOLATION_ASSESSMENT.json` lược bỏ tên database không liên quan.

Các đầu ra mới:

- `config/rebuild.example.json`, `pipeline/rebuild_profile.py`: config tập trung và preflight SELECT-only. Profile local bị ignore và loại khỏi ZIP.
- `sql/rebuild/01_create_test_database.sql`, `02_map_test_login.sql`: script DBA thủ công có guard đích và SQLCMD stop-on-error; **chưa chạy**, không tự nối vào pipeline.
- `docs/REBUILD_ISOLATION.md`: hướng dẫn login/DB test, xác minh quyền, kế hoạch port đồng bộ Python/dbt/SQL, hash/version mới và binding mới từ TEST.
- `pipeline/tests/test_rebuild_profile.py`: **10/10 unit tests** bằng fake connection, không thay runtime test. Từ chối production/system DB, sai server/login, admin/server grant/protected access, thiếu marker, trustworthy/chaining và capacity không đạt.
- `run_pipeline.ps1`: Environment hỗ trợ `-RebuildConfig` và `-ProbeRebuildTarget`; writers vẫn bị chặn, không có switch bỏ guard.
- `check_submission.py` kiểm link/image/badge/plan/benchmark và quét secret trong tập file sẽ bàn giao; cấu hình local hợp lệ được bỏ qua có báo cáo. `package_submission.py` tự tái tạo manifest, so SHA-256 từng file ZIP và tạo receipt, từ chối ghi đè output cũ.
- `evidence/rebuild/constraint_inventory.csv`: file/dòng hardcode và lifecycle dependency; `evidence/rebuild/FOLLOWUP_VERIFICATION.json` ghi kiểm tra bổ sung thực tế.
- `web_v31/README.md`: Snapshot V2 gzip bytea/chunk/manifest, transaction/advisory lock, repeatable-read, cache/heartbeat và fallback đọc V1. Không sửa runtime Web.
- `evidence/index_plans/`: **12 sqlplan** trước/sau của 6 query từ benchmark kept, hash/provenance và rà soát thông tin nội bộ; không chạy lại SQL.
- `docs/images/`: 15 badge SVG **tải thật từ Shields.io**, Star/Galaxy/ma trận FK sinh từ physical contract; ảnh dashboard dùng đường dẫn tương đối tới ảnh nghiệm thu sẵn có. Không placeholder, không badge CI/CD hoặc công nghệ chưa triển khai.
- README root: mục lục, Live Demo, 2 Mermaid architecture/ETL, hình schema/dashboard, cây thư mục, quick start, bảng stage/benchmark, team và giới hạn tái lập.

Web regression chạy lại **42/42 PASS**, 1 warning Starlette/httpx; dữ liệu mô phỏng/connection giả, không cloud/SQL live. Validation của config/preflight không báo pipeline end-to-end PASS. SQL provisioning chỉ được kiểm tra tĩnh nội dung/đích, chưa chạy hoặc nghiệm thu SQL Server.

Kiểm tra bổ sung: syntax **60 Python file**, PowerShell syntax PASS; **26 subprocess cases** điều phối (12 writer refusals đều không gọi child), **3 smoke cases** profile/secret thiếu/writer vẫn bị chặn; **18 image links local**, 15 badge Shields.io và 12 sqlplan khớp hash; mục lục/file links và bảng benchmark khớp evidence. Star/Galaxy đã render bằng Chrome và kiểm tra trực quan. **263 runtime/contract files** đối chiếu với ZIP ổn định không đổi. `FOLLOWUP_VERIFICATION.json`, `delivery_validation.json`, `orchestration_followup.json`, `profile_smoke.json` và `stable_runtime_preservation.json` lưu kết quả; manifest cuối sẽ bao gồm mọi thay đổi.

Danh sách đầy đủ đường dẫn thêm/sửa so với ZIP ổn định: `evidence/rebuild/CHANGES_FROM_STABLE.json`; SHA-256 hiện tại của từng file nằm trong `evidence/audit/package_manifest.csv`.

**Blocker cụ thể sau đánh giá:** chưa có TEST/login xác minh; chưa port và kiểm guard thật ở ba lớp; historical summary/branch/binding không dùng được như runtime binding TEST; DMV log-space của runner yêu cầu `VIEW SERVER PERFORMANCE STATE` trên SQL Server 2022, vượt phạm vi login chỉ có TEST. Không cấp rộng quyền, bỏ capacity guard hoặc sửa expected hash để né blocker. DBA cần duyệt monitoring phạm vi TEST hoặc chọn instance kiểm thử riêng; shared instance vẫn chia sẻ CPU/RAM/I/O nên chưa đảm bảo không cạnh tranh Web/sync.

Không có rebuild mới để đối chiếu Fact/KPI. Các số liệu baseline dưới đây vẫn là evidence lịch sử. Giữ nguyên ZIP ổn định trước và source/runtime đã nghiệm thu; chờ đủ môi trường trước khi triển khai writer adapter.

## Số liệu nghiệm thu lịch sử đã đối chiếu

`evidence/accepted/ORIGINS.json` ghi path gốc và SHA-256 của 6 JSON chọn lọc. Đã kiểm nội dung: 12 Dimension, 6 Fact, 18 PK, 48 enabled/trusted FK, tổng **1.289.914** hàng Fact, 4 Mart, 9 View. Có đủ `PASS_T10C_LOCAL_SCOPE`, `PASS_T11_LOCAL_SCOPE`, `PASS_T12_SQL_SCOPE`, `PASS_INDEX_BENCHMARK_KEPT`. Đây là phạm vi local/SQL lịch sử, không phải nghiệm thu lại trên DB/cloud trong phiên này. Không cộng các grain để gọi là số vận đơn.

## Vấn đề chưa giải quyết

1. Họ tên, MSSV và phân công của bốn thành viên đã được bổ sung vào README.md theo báo cáo V5 của Nhóm 06. Thông tin nhóm đã được đồng bộ trong `docs/SUBMISSION_REPORT.md`. Cần tái tạo manifest/ZIP sau cập nhật tài liệu trước khi nộp.
2. Bản source sạch v3.1 nằm trong export; nhánh Render đã push backend tối ưu, nhưng nhánh bản nộp sạch chưa được xác nhận. GitHub public main vẫn là bản cũ. Cần nộp ZIP hoặc xuất bản branch bản nộp đã duyệt trước hạn.
3. Các runner SQL lifecycle bị khóa server/database/branch/hash/evidence và Dimensions từ chối Fact/Mart có sẵn. Không thể quảng cáo All chạy từ máy mới. Wrapper ghi DB bị chặn; điều kiện port/rebuild an toàn được mô tả trong runbook. Có thể tái lập bộ dữ liệu, parse dbt và test Web độc lập ngay.
4. Chưa kiểm chứng Docker image mới, PostgreSQL live hoặc parity đầy đủ. Nhóm đã mở thử demo Render theo ghi chú cập nhật cuối; chưa kiểm thử Web trên máy mới.
5. Requirements Web/test còn dùng range, Docker base tag chưa pin digest; fresh install/build có thể khác môi trường đo. Không đổi cấu hình production để giải quyết trong nhiệm vụ đóng gói.
6. README/report theo giai đoạn có câu trạng thái cũ. README root và evidence chọn lọc là chỉ dẫn trạng thái cuối; không xóa tài liệu lịch sử để che chênh lệch.

## Checklist yêu cầu giảng viên

- [x] Source v3.1, SQL, dbt, config mẫu, dữ liệu canonical/generator và tài liệu liên quan trong package.
- [x] README root nêu bài toán, chức năng, kiến trúc, Bus Matrix, công nghệ/phiên bản, cấu trúc, cài/chạy/kiểm thử/Web/cloud và giới hạn.
- [x] Bảng stage, Mermaid dependency thật, dry-run/help/evidence/fail-fast, không cloud sync trong All.
- [x] Mô tả và bảo vệ database production; công bố stage không đủ điều kiện an toàn.
- [x] Link GitHub và demo có trong README và `docs/SUBMISSION_REPORT.md`.
- [x] Repository public đọc được khi kiểm tra; chưa thay quyền truy cập.
- [x] Họ tên/MSSV và phân công chính thức trong README.md và `docs/SUBMISSION_REPORT.md`.
- [ ] Đưa đúng bản v3.1 lên branch/link nộp sau khi được xác nhận, hoặc nộp ZIP.
- [ ] Ghép nội dung kỹ thuật vào báo cáo học phần theo mẫu cuối và kiểm tra người chấm truy cập đúng bản.
- [ ] Rebuild database tùy ý trên máy mới: chưa được hỗ trợ an toàn, đã công bố giới hạn.
- [x] Có script tạo ZIP source-only, không đóng gói secrets/cache/logs đầy đủ.
- [x] Backup và Restore thử, đối chiếu số dòng 6 Fact và cấu trúc DW.
- [ ] Kiểm tra ZIP chính thức kèm backup và nộp Drive.

## Lệnh commit/push đề xuất — chưa thực thi

Chỉ thực hiện sau khi chủ dự án đã duyệt **đúng bản export**. Dùng repository riêng, tránh staging toàn bộ working tree gốc. Các lệnh dưới đây tạo lịch sử riêng cho nhánh bàn giao, không merge hoặc ghi đè lịch sử nhánh phát triển. Không dùng `git add .`, force-push, reset hoặc clean.

```powershell
# Tại root ExpressCourierDW_v3_1 của bản bàn giao
git init -b submission/v3-1-final
git rev-parse --show-toplevel   # phải chính là root export này
git remote add origin https://github.com/phinn-19/express-courier-data-warehouse.git
git add -- README.md PROJECT_AUDIT.md REPOSITORY_STRUCTURE.md PIPELINE_RUNBOOK.md SUBMISSION_READINESS.md setup.ps1 run_pipeline.ps1 .gitignore requirements-v31-loader.txt requirements-v31-dbt.txt
git add -- pipeline data config scripts dbt sql web_v31 docs evidence
git diff --cached --stat
git diff --cached --check
# Kiểm lại file list/secrets và xác nhận của chủ dự án trước commit/push
git commit -m "Prepare ExpressCourierDW v3.1 submission"
git push -u origin submission/v3-1-final
```

Nếu branch remote cùng tên đã tồn tại, dừng và chọn tên bàn giao khác; không force-push. Không đổi branch auto-deploy Render. `git init` nhánh mới sẽ không làm các guard lịch sử theo branch hoạt động; các writer vẫn bị chặn đúng như audit. Link bản nộp khi xuất bản sẽ là `/tree/submission/v3-1-final`; chỉ đưa link đó vào báo cáo sau push thành công thực tế.

## ZIP dự phòng

```powershell
# Tại root bản bàn giao sau setup, output chưa tồn tại
.\.venv\Scripts\python.exe -B .\pipeline\package_submission.py --output ..\Nhom06_v3_1_rebuild_assessed.zip
```

Trong phiên đóng gói dùng Python có sẵn qua path rõ ràng, không yêu cầu copy venv. Script tạo ZIP bên ngoài package, từ chối ghi đè ZIP/receipt cũ, loại runtime/cache/profile local và `evidence/runs`, giữ nguyên layout `web_v31/Dockerfile`. Nó tái tạo manifest từ tập file được chọn, kiểm CRC và SHA-256 từng file trong ZIP theo manifest rồi tạo receipt ngoài ZIP chứa hash/kích thước/kết quả. ZIP ổn định trước được giữ nguyên.

Hạn nộp: hết ngày **01/12/2026 giờ Việt Nam**. Không chỉnh sửa hoặc push sau hạn nếu chưa được phép; không tự lên lịch tác vụ hậu hạn.
