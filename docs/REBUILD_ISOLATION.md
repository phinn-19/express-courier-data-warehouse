# Rebuild trên SQL Server cô lập

## Trạng thái đã xác minh

**BLOCKED — chưa có database kiểm thử và tài khoản giới hạn quyền được xác nhận.** Chủ dự án xác nhận điều này và yêu cầu cung cấp script DBA để tự thiết lập `ExpressCourierDW_V3_1_TEST`. Catalog `master` được kiểm tra bằng SELECT cho thấy TEST chưa tồn tại; tài khoản Windows hiện tại là sysadmin. Không dùng tài khoản này làm runner rebuild. Không có DDL/DML/provisioning/ETL/benchmark nào được thực hiện trong phiên đánh giá.

`evidence/rebuild/ISOLATION_ASSESSMENT.json` chứa kết quả liên quan đã lược bỏ tên các database khác. `constraint_inventory.csv` liệt kê file và dòng của các ràng buộc server, database, ổ D, branch, archive, hash, historical evidence và publication binding.

## Phương án cùng instance, khác database và identity

Có thể dùng cùng instance `LAPTOP-FEPL79DG\SQLEXPRESS` nếu DBA thiết lập database và identity riêng, không cấp quyền truy cập production. Đây là cách ly **quyền truy cập và object**, không cách ly CPU/RAM/disk/I/O. Chạy ETL test có thể cạnh tranh tài nguyên với Web/sync; trước full rebuild cần lịch chạy phù hợp hoặc dùng instance/máy riêng nếu không chấp nhận ảnh hưởng tải. Phiên này không chạy writer nên không phát sinh cạnh tranh ETL.

| Thành phần | Đích đề xuất | Ràng buộc |
|---|---|---|
| Database | `ExpressCourierDW_V3_1_TEST` | Tên allowlist cố định, không phải alias production; tạo mới, không overwrite |
| Login | `ecdw_v31_test` hoặc Windows identity riêng do DBA cung cấp | Không server role; không quyền quản trị server/login/database khác |
| Database user | Map login riêng vào TEST, `db_owner` chỉ tại TEST | Cần DDL để tạo schema/model/constraint; không map vào production/Core/Demo |
| Marker | Extended property `ExpressCourierDW.IsolatedRebuild=v3.1:TEST_ONLY` | Kiểm trên actual connection, không chỉ đọc tên trong JSON |
| Database security | `TRUSTWORTHY OFF`, `DB_CHAINING OFF` | Không dùng quyền owner để vượt ranh giới database |
| Authentication | SQL login riêng nếu instance đã bật mixed mode; hoặc Windows login riêng | Không đổi auth mode/restart SQL service trong nhiệm vụ này |

Không xóa/sửa Index, database hoặc quyền trong `ExpressCourierDW_V3_1`. Nếu login test vẫn có quyền ở production do group/public/guest hoặc quyền sẵn có, **dừng**; dùng identity hoặc instance khác thay vì tự chỉnh production.

Instance-wide `cross db ownership chaining` cũng phải là 0: tùy chọn server bật có thể vượt ý nghĩa cờ DB_CHAINING riêng lẻ. Script DBA và preflight đều từ chối nếu bật/không xác minh được; không đổi cấu hình shared instance để chạy thử. Xem [Microsoft về cross-database chaining](https://learn.microsoft.com/en-us/sql/database-engine/configure-windows/cross-db-ownership-chaining-server-configuration-option). Runner không được cấp ALTER ANY DATABASE để tự bật cờ này.

## Các bước DBA thực hiện thủ công

Hai script là **mã thiết lập chưa chạy**, phải review trước. Mở phiên SSMS mới với quyền quản trị, không có transaction đang mở, bật **Query → SQLCMD Mode**. `:On Error exit` dừng script khi guard lỗi. Mỗi file giữ một outer batch, không có GO tiếp tục sang writer sau guard; nếu quên SQLCMD mode, các directive gây lỗi compile trước DDL/grant. CREATE DATABASE chạy trong inner dynamic batch sau guard, tên TEST cố định.

1. Đối chiếu instance và tên TEST. Chạy [01_create_test_database.sql](../sql/rebuild/01_create_test_database.sql). Script từ chối nếu TEST đã có; tạo bằng vị trí file mặc định của SQL Server, không hardcode ổ D; chỉ thiết lập TEST, compatibility 160 và marker. Nếu fail sau khi tạo, giữ DB để kiểm tra, không tự drop/recreate.
2. Tạo **login mới** qua SSMS → Security → Logins → New Login. Nếu dùng SQL auth, nhập mật khẩu mạnh trong dialog SSMS, bật password policy và không lưu mật khẩu vào script. Không dùng `sa` hoặc Windows admin. Default database đặt TEST, không thêm server roles. Nếu SQL authentication chưa được bật, dùng Windows identity riêng đã có; không bật mixed mode hoặc restart dịch vụ chỉ để hoàn tất bài này.
3. Review/chạy [02_map_test_login.sql](../sql/rebuild/02_map_test_login.sql). Đổi `TestLogin` nếu dùng Windows identity. Script kiểm login không có server role/grant quản trị, deny metadata visibility, map user và cấp db_owner **chỉ TEST**. Không tạo user hoặc thay permission tại production. Kết quả impersonation phải cho sysadmin=0 và HAS_DBACCESS ba DB được bảo vệ=0.
4. Đăng nhập lại bằng **test login thực sự**; không coi `EXECUTE AS` trong phiên sysadmin là bằng chứng duy nhất. Dùng preflight bên dưới để xác minh quyền hiệu lực, marker và đích thật.
5. Chưa chạy Raw/Transform/Dimensions/Facts/Marts. Kể cả preflight PASS, writers trong package vẫn bị chặn cho đến khi port và kiểm chứng đủ ba lớp Python/dbt/SQL.

Không có script cleanup/drop/revoke tự động. Hai script không được gọi từ `setup.ps1`, `run_pipeline.ps1` hoặc All. Khi chuyển máy, DBA cập nhật `ExpectedServer` ở script setup và profile JSON tương ứng; guard so actual `SERVERPROPERTY('ServerName')`, không chấp nhận alias.

## Cấu hình tập trung đã triển khai an toàn

`config/rebuild.example.json` là nguồn cấu hình cho **assessment**, `pipeline/rebuild_profile.py` kiểm cấu hình/đích bằng SELECT. Nó chưa được nối vào ETL writers. Cấu hình tách server identity, database, auth/login, tên biến password, driver/encryption, archive, capacity path và test marker. Path tương đối tính từ root package, không phụ thuộc ổ D hoặc thư mục người dùng. Archive phải đúng SHA-256 canonical.

```powershell
# Tại root package; không có mật khẩu trong JSON
Copy-Item .\config\rebuild.example.json .\config\rebuild.local.json
# Sửa server + expected_server_identity + login/auth cho môi trường của bạn
.\run_pipeline.ps1 -Stage Environment -Execute -RebuildConfig .\config\rebuild.local.json
```

Lệnh trên chỉ kiểm JSON/input/hash/dung lượng local; trạng thái `CONFIG_VALID_NO_DATABASE_CONNECTION` **không phải** kiểm chứng database. Profile local được gitignore và script đóng gói loại bỏ.

Sau khi DBA thiết lập TEST/login:

```powershell
$secret = Read-Host 'Test SQL login password' -AsSecureString
try {
    $env:EXPRESS_DW_TEST_PASSWORD = [System.Net.NetworkCredential]::new('', $secret).Password
    .\run_pipeline.ps1 -Stage Environment -Execute -RebuildConfig .\config\rebuild.local.json -ProbeRebuildTarget
} finally {
    Remove-Item Env:EXPRESS_DW_TEST_PASSWORD -ErrorAction SilentlyContinue
}
```

Với Windows identity riêng, chạy PowerShell bằng identity đó, đặt `authentication=windows` và `login` bằng tên login thực tế; không dùng password environment. Password chỉ sống trong environment tiến trình và connection, không vào command line/config/log. Không dùng connection string override hoặc fallback sang admin.

Preflight từ chối production/system database ngay ở JSON; yêu cầu kết nối mã hóa Driver 18, actual server/DB/login đúng; mọi server role và quyền nguy hiểm phải là 0, protected DB access phải là 0 (NULL cũng bị từ chối), TEST ONLINE/read-write, trustworthy/chaining tắt, marker đúng và có quyền db_owner ở TEST. Nó chỉ thực thi SELECT, không mở transaction ghi, không lấy applock hoặc chạy hook. Khi tất cả đạt, trạng thái là `TARGET_PRECHECK_PASSED_WRITERS_STILL_BLOCKED` và `writers_enabled=false`.

Preflight còn xét grant theo `sys.login_token`, gồm quyền IMPERSONATE trên login cụ thể mà kiểm global permission có thể bỏ sót. Metadata bị từ chối/không đủ quyền quan sát thì kết quả không được coi là xác minh đầy đủ; không tự cấp quyền xem security toàn server cho runner để làm check chạy được. Các class server/endpoint và giới hạn metadata được đối chiếu [sys.server_permissions](https://learn.microsoft.com/en-us/sql/relational-databases/system-catalog-views/sys-server-permissions-transact-sql?view=sql-server-ver16); lệnh dừng batch theo [SQLCMD commands](https://learn.microsoft.com/en-us/sql/tools/sqlcmd/sqlcmd-commands?view=sql-server-ver16).

## Các thay đổi cần làm trước khi thực thi writer

Không thực hiện các thay đổi dưới đây khi chưa có TEST/login xác minh được. Đây là phương án port có kiểm soát, không phải pipeline đã triển khai:

| Ràng buộc hiện tại | Phương án cấu hình/port | Kiểm chứng bắt buộc |
|---|---|---|
| `environment.py` khóa server/DB; `connect` autocommit; ổ D | Adapter rebuild riêng lấy profile; giữ production adapter nguyên byte. Kiểm actual identity/marker/quyền mỗi connection và prefix guard mỗi write batch | Sai server, DB production, alias, sysadmin, marker thiếu đều fail trước DDL/DML |
| `raw_loader.capacity_state` dùng `sys.dm_db_log_space_usage` | Phải thay phần giám sát dung lượng bằng adapter/phương án DBA duyệt có phạm vi TEST, giữ ngưỡng dừng; không bỏ capacity guard | SQL Server 2022 yêu cầu VIEW SERVER PERFORMANCE STATE; không cấp quyền này cho runner chỉ để né blocker |
| `guard.sql` T09/T10 khóa destination | Profile dbt riêng sinh từ cùng JSON; target TEST; guard kiểm `target` và actual DB/server/marker, giữ fail-closed trên mọi model/materialization connection | dbt connection probe và negative guard thực sự trên TEST; không chỉ parse |
| `_sources.yml`, DDL Raw/Audit, DB literal/lock trong runner | Source database lấy `target.database`; write SQL guard dùng đích TEST từ adapter; lock namespace riêng TEST; schema/grain/measure/FK giữ nguyên | Audit toàn bộ rendered SQL không còn tham chiếu production; login không có quyền production |
| Git branch / workspace / dbt executable | Metadata version/hash xác nhận source thay cho tên branch; executable/profile/output lấy config, không dựa vào repo cha hoặc venv cũ | Chạy được từ thư mục có khoảng trắng và máy mới, không dùng Git trạng thái lịch sử để giả PASS |
| Raw archive và oracle Defaults Downloads | Mọi entrypoint dùng cùng canonical archive explicit; reference/oracle chỉ hậu kiểm | 16 Raw CSV đúng manifest; không dùng clean để sửa dữ liệu |
| Hash template/project/macros | Giữ SHA-256 bản đã nghiệm thu để bảo toàn source ổn định; adapter/SQL guard mới có version và hash riêng, không sửa expected hash để bỏ kiểm tra | Business SQL/contract diff có review; metadata host/target thay đổi không che business change |
| T09 summary chứa UUID lịch sử | Sinh run evidence mới từ RawActiveSnapshot và TransformPublication SUCCESS của **TEST**; row_counts từ retained staging TEST | run_id/snapshot_id/dataset_version/processing_version khớp nguồn thật, không copy UUID lịch sử vào publication |
| Dimension/Fact publication | Dùng binding TEST xuyên suốt. Chạy Dimensions khi TEST chưa có Fact/Mart; resume phải xác minh checkpoint hiện tại | Không bật replay mặc định, không thay surrogate mapping khi đã có downstream |
| Validation/indexing | Chạy T09/T10 projection/grain/DQ/physical constraints, T11 reconciliation, T12 theo TEST; indexing là stage riêng opt-in | So 12/6/18/48, 1.289.914 Fact rows và 9 view; không benchmark/index trên production |

Processing version có thể khác khi guard/source metadata được port. Phải ghi version mới và chứng minh business transform/contract không đổi; không làm giả version cũ. Dataset version canonical vẫn phải giữ nguyên. Handoff hiện tại đã khôi phục fingerprint T09 của source ổn định; không sửa fingerprint đó trong nhiệm vụ đánh giá này.

**Blocker quyền giám sát cụ thể:** theo [Microsoft về DMV log space](https://learn.microsoft.com/en-us/sql/relational-databases/system-dynamic-management-objects/sys-dm-db-log-space-usage-transact-sql?view=sql-server-ver16), SQL Server 2022 cần `VIEW SERVER PERFORMANCE STATE`. Login chỉ có db_owner TEST không đủ để dùng nguyên runner hiện tại. Cần DBA duyệt cơ chế giám sát giới hạn TEST (ví dụ module ký certificate có body cố định, sau review riêng), hoặc dùng instance kiểm thử độc lập với mô hình quyền phù hợp. Không triển khai module ký, cấp server permission hoặc bỏ kiểm dung lượng trong phiên này. Điều này cho thấy đổi profile/đích đơn thuần chưa đủ để hoàn thành rebuild an toàn.

## Thứ tự chạy và đối chiếu sau khi port

```mermaid
flowchart LR
  D[DBA tạo TEST + login riêng] --> P[SELECT-only identity/privilege/marker preflight]
  P --> G[Kiểm guard Python + dbt + SQL trên TEST]
  G --> R[Raw canonical]
  R --> T[Transform + DQ tests]
  T --> B[Binding mới trong TEST]
  B --> M[12 Dimensions]
  M --> F[Hub Visit rồi 5 Facts]
  F --> V[9 Mart Views]
  V --> A[Validate + so evidence lịch sử]
```

Ngưỡng nghiệm thu: 12 Dimension, 6 Fact, 18 PK, 48 trusted/enabled FK; từng Fact đúng grain và số dòng 263.751/684.254/119.294/36.257/183.434/2.924; 4 Mart/9 View đúng cột/grain/date/coverage và đối soát KPI. So nội dung business theo natural key, không mặc định surrogate key hoặc UUID phải trùng bản production. Giữ Unknown/NULL, SCD 0/1 và toàn bộ data quality contract. Không tự coi đếm dòng đúng là end-to-end PASS.

**Chưa có kết quả rebuild để đối chiếu**. Các con số trên là baseline từ `evidence/accepted/`, không phải kết quả TEST. Kết quả unit test guard mới dùng fake connection; không thay cho runtime verification. Chỉ sau khi toàn bộ chuỗi thành công mới được mở writers trong All và công bố end-to-end PASS.
