# T07 — Nghiệm thu môi trường ExpressCourierDW v3.1

Ngày 30/11/2026, giờ Việt Nam. **T07 DONE trong phạm vi môi trường**, sau khi
backup, phục hồi thử, kết nối, parse và guard có bằng chứng PASS.
T08–T12 chưa bắt đầu: DB v3.1 có **0 bảng, 0 view người dùng**, chưa nạp CSV,
chưa xây Dimension/Fact hoặc Data Mart. Giữ nguyên dữ liệu, nghiệp vụ,
8 câu hỏi, 6 Fact, 12 Dimension, 4 Mart logic và 9 view đã duyệt.

## Bảo toàn repository và Git — đã kiểm tra thực tế

Backup đầy đủ tại `D:\ExpressCourierDW_Backups\T07_20261130_135350`:

- `repository_full.zip`: 1.892.771.476 byte; 26.785 file với tổng nội dung
  1.885.552.148 byte. Bao gồm `.git`, working tree chưa commit, untracked,
  dữ liệu local, venv và artifact.
- Đã giải nén thực tế vào `restore_verified`; **26.785/26.785 file khớp SHA-256**.
  Git status bản phục hồi khớp nguồn; `git fsck --full` exit 0, chỉ có dangling
  tree lịch sử, không có hỏng object. Không prune/xóa object.
- `repository_all_refs.bundle` đã verify; bundle riêng không chứa working tree.
  Hai ZIP đầu vào cũng được sao lưu và đối chiếu hash.
- Baseline `feature/hub-scd2`, HEAD `ea4276e440d91450c276ae4ff42e771493ec3fcb`.
  Chỉ sau khi kiểm chứng backup mới tạo `feature/v3-1-t07`, cùng HEAD.
- Không reset, stash, commit hoặc push. Các thay đổi sẵn có được bảo toàn.
  78 file legacy quan trọng được đối chiếu hash trong nghiệm thu cuối.

Manifest từng file nằm trong `backup_manifest.json`. Backup chứa môi trường và
cấu hình local, được lưu ngoài Git. Hai profile cũ không bị sửa.

## SQL backup và phục hồi thử — đã thực hiện

Instance `LAPTOP-FEPL79DG\SQLEXPRESS`, SQL Server 2022 Express 16.0.1000.6.

| Nguồn | File mới tại D:\ExpressCourierDW_SQL\Backup | Byte | Kiểm chứng |
|---|---|---:|---|
| ExpressCourierDW | ExpressCourierDW_T07_20261130_135350.bak | 822.778.368 | COPY_ONLY/CHECKSUM; VERIFYONLY PASS |
| ExpressCourierDW_Demo | ExpressCourierDW_Demo_T07_20261130_135350.bak | 847.878.656 | COPY_ONLY/CHECKSUM; VERIFYONLY PASS |

Không ghi đè backup cũ. Đã restore với MOVE sang tên DB/file mới trên ổ D:
`T07_Recovery_Core_20261130_135350` và `T07_Recovery_Demo_20261130_135350`.
Cả hai `DBCC CHECKDB` PASS, catalog bảng/cột/PK/FK và số dòng metadata khớp nguồn.
Hai DB thử được giữ ONLINE, READ_ONLY; không xóa. MDF/LDF trong
`D:\ExpressCourierDW_SQL\Data`, tổng cấp phát khoảng 4,41 GiB.

Đã đọc ACL và xác minh SQL Server thấy thư mục D. Tài khoản dịch vụ là
`NT Service\MSSQL$SQLEXPRESS`; việc restore thử ghi MDF/LDF thành công vào đúng
thư mục Data trước khi tạo DB mới chứng minh quyền truy cập thực tế.
Không sửa ACL/tài khoản dịch vụ. Hash backup và câu SQL thực thi được lưu trong
`sql_backup_restore.json` tại thư mục backup.

Catalog và số dòng metadata hai DB nguồn được đối chiếu trước/sau và cuối T07:
không đổi. Đây không phải phép hash từng dòng; không chạy DDL/DML vào DB nguồn.

## Database v3.1 — đã tạo

`ExpressCourierDW_V3_1` ONLINE; recovery SIMPLE; compatibility 160.

| File trong D:\ExpressCourierDW_SQL\Data | Cấp phát | Đã dùng khi chốt | MAXSIZE |
|---|---:|---:|---:|
| ExpressCourierDW_V3_1.mdf | 128 MiB | 3 MiB | 10.240 MiB |
| ExpressCourierDW_V3_1_log.ldf | 64 MiB | khoảng 0,52 MiB | 4.096 MiB |

Đủ 10 schema: `raw`, `stg`, `transform`, `dw`, `audit`, `quarantine`,
`mart_delivery`, `mart_hub`, `mart_transfer`, `mart_staff`.
Không có bảng/view người dùng, kể cả sau các probe DDL đã rollback.

Chạy lại công cụ tạo DB đã bị chặn với `V31_DATABASE_ALREADY_EXISTS`, exit 2,
trước thao tác ghi. Không có DROP/REPLACE. Lần tạo thật và SQL guard được ghi tại
`database_provision.json`; không tạo lại DB để thử.

## Dependencies, dbt và cô lập legacy — đã kiểm tra

- `.venv`: Python 3.12.10, pandas 3.1.1, pyodbc 5.3.0; chọn cho loader/validator.
- `.venv-dbt`: Python 3.12.10, dbt-core 1.12.6, dbt-sqlserver 1.12.2,
  pyodbc 5.4.0, PyYAML 6.0.3; chọn cho dbt/cấu hình. Vẫn không có pandas.
- Hai `pip check` và import dependency của validator PASS. Không cài thêm hoặc
  nâng cấp thư viện. Requirements mới chỉ ghi dependency trực tiếp đang dùng.
- Target riêng `v3_1`, profile local `config/v3_1/profiles.yml`, schema transform,
  Windows Authentication, Driver 18, encrypt=true, trust_cert=true cho local.
  Profile thật bị Git ignore; example không chứa mật khẩu.
- Vẫn một dbt project hiện có. Wrapper đặt mode trong process con để đọc source
  paths dưới `dbt/v3_1`; không di chuyển hoặc sửa model/macro legacy.
- `dbt debug`: All checks passed, kết nối đúng instance/DB.
- `dbt parse`: 0 model nghiệp vụ, 0 source, 0 seed/test nghiệp vụ; chỉ ba macro
  project: generate_schema_name, v31_write_guard, v31_check_connection.
- Macro kiểm tra kết nối thực tế PASS đúng server/DB.
- Legacy Demo parse giữ nguyên **20 model**, không nạp macro v31_*. Không chạy
  lại pipeline legacy. Artifact mới lưu trong logs/t07, giữ artifact cũ.
- Cấu hình legacy còn trong project có thể báo unused configuration paths ở
  mode v3.1; không có node legacy nào được nạp.

## Guard và nghiệm thu — đã kiểm thử

| Trường hợp | Kết quả |
|---|---|
| Đúng DB/server | CREATE TABLE probe trong transaction rồi rollback, không để lại object |
| Kết nối Core rồi dùng guard v3.1 | THROW 51031 trước DDL; probe không tồn tại |
| Kết nối Demo rồi dùng guard v3.1 | THROW 51031 trước DDL; probe không tồn tại |
| Sai server kỳ vọng | THROW 51031 trước DDL |
| Profile dbt trỏ Core/Demo | Compilation bị chặn, V31_DATABASE_REFUSED, exit 2 |
| Alias server ngoài allowlist | Compilation bị chặn, V31_SERVER_REFUSED, exit 2 |
| Wrapper T07 được yêu cầu build | Từ chối action, exit 2; không build |

Guard Python kiểm tra profile và kết nối thực tế; guard SQL đứng đầu batch mới;
on-run-start bật guard trong mode v3.1. Windows login hiện có sysadmin: guard
bảo vệ đường v3.1, không phải phân quyền ngăn quản trị viên tự chạy SQL khác.
Không đổi quyền hoặc đường chạy legacy.

**107/107 kiểm tra cuối PASS**, tại
`logs/t07/acceptance_20261130_142048_397319/acceptance.json`.
Lần đầu kỳ vọng exit 1 cho lỗi guard compilation nhưng dbt trả 2: đã sửa kỳ vọng
kiểm thử, không nới guard; log FAIL ban đầu vẫn được giữ. Đây là nghiệm thu T07,
không phải kiểm thử nghiệp vụ T12.

## Dung lượng — số đo và dự toán riêng biệt

Đã đọc raw trong ZIP: 236.354.195 byte (225,41 MiB), 2.272.919 dòng.
Payload NVARCHAR ước 428.482.112 byte; cộng overhead hàng/cột và dự phòng trang
10% được 579.980.720 byte (553,11 MiB), chưa gồm metadata nạp/index.
Chưa có bảng raw để đo kích thước SQL thực tế.

| Thành phần | GiB dự toán cho một phiên bản dữ liệu |
|---|---:|
| Raw và metadata gọn | 0,60–1,00 |
| Staging | 0,35–0,75 |
| Transform/projection | 0,40–0,90 |
| DW | 0,35–0,80 |
| Index | 0,35–0,90 |
| Audit/quarantine | 0,05–0,20 |
| Tổng thường trú | 2,10–4,55 |
| Dự phòng bảng tạm/rebuild | thêm 1,00–2,00 |

Mức đỉnh dự kiến 3,10–6,55 GiB theo giả định trên, **không phải benchmark hoặc
cam kết dưới 10 GB**. Metadata chuỗi rộng, giữ nhiều snapshot A/B hoặc vật hóa
projection/index khác có thể làm tăng đáng kể. T08–T12 phải đo lại từng lớp và
mức đỉnh; không giảm dòng, bỏ bảng hoặc đổi thiết kế để ép vừa giới hạn.

Data MAXSIZE=10240 MiB; log có giới hạn riêng. Guard dừng khi data dùng >=9216
MiB hoặc D còn dưới 10 GiB; không dự đoán được toàn bộ tăng trưởng transaction.
Khi chốt: D còn 173,12 GiB; C còn 21,99 GiB.

## Giới hạn và bàn giao

Không còn tiêu chí T07 thiếu bằng chứng. Các giới hạn vẫn được công bố:
chưa kiểm tra TCP/remote; trust_cert dùng local; sysadmin có thể bỏ qua wrapper;
dự toán cần đo sau nạp; backup và DB phục hồi read-only tiếp tục chiếm ổ D.
Không có thao tác dọn/xóa tự động. T08 vẫn TODO, chờ yêu cầu mới.

Xem T07_EVIDENCE_SUMMARY.json cho các đường dẫn, hash và kết quả máy đọc được.
Danh sách file T07 được ghi trong summary; database backup, venv, dữ liệu lớn,
profile thật và log không được đưa vào Git.
