# ExpressCourierDW v3.1 — môi trường T07

Dùng repository hiện có D:\ExpressCourierDW. Thiết kế nghiệp vụ được giữ nguyên:
8 câu hỏi, 6 Fact, 12 Dimension, 4 Mart logic, 9 view; không thêm SCD2/dim_city.
T07 chỉ chuẩn bị môi trường. Không có CSV nào được nạp vào database v3.1,
không có model nghiệp vụ, bảng Fact/Dimension hoặc view Mart nào được triển khai.

## Kết nối và interpreter

- Instance: LAPTOP-FEPL79DG\SQLEXPRESS; DB: ExpressCourierDW_V3_1.
- Windows Authentication, ODBC Driver 18, Encrypt=yes, TrustServerCertificate=yes
  cho chứng chỉ local. Chưa nghiệm thu TCP hoặc truy cập từ xa.
- .venv\Scripts\python.exe: loader/validator dùng pandas và pyodbc.
- .venv-dbt\Scripts\python.exe: dbt, PyYAML và các công cụ T07.
- Không cài hoặc nâng cấp thư viện trong T07. Hai file requirements-v31-*.txt
  ghi các dependency trực tiếp đang dùng; không phải lock đầy đủ mọi dependency.
- config/v3_1/profiles.yml là cấu hình local bị Git ignore; example không chứa
  mật khẩu. Không sửa dbt/profiles.yml hoặc config/dbt_demo/profiles.yml.

Chạy từ thư mục gốc:

~~~powershell
.\.venv-dbt\Scripts\python.exe -B scripts\v31\run_dbt.py debug
.\.venv-dbt\Scripts\python.exe -B scripts\v31\run_dbt.py parse
.\.venv-dbt\Scripts\python.exe -B scripts\v31\run_dbt.py guard
~~~

Wrapper T07 chỉ chấp nhận debug/parse/guard; không nhận build/run/seed/snapshot.
Nó đặt EXPRESS_DW_MODE=v3_1 trong tiến trình con, kiểm tra profile và server/DB
thực tế trước khi gọi dbt, rồi lưu artifact vào logs/t07/<lần chạy>.

## Cô lập trong một dbt project

dbt/dbt_project.yml vẫn là project hiện có. Mặc định legacy giữ các đường dẫn
models/macros/tests/seeds/analyses/snapshots và docs cũ. Chế độ v3_1 chỉ đọc
dbt/v3_1/{models,macros,tests,seeds,analyses,snapshots,functions}. docs-paths dùng
mặc định dbt, kế thừa các source paths đang hoạt động. Không di chuyển,
đổi tên hoặc vô hiệu hóa mã legacy. Các thư mục nghiệp vụ v3.1 hiện chỉ có
.gitkeep; parse T07 phải có 0 model, 0 source, 0 test nghiệp vụ và 0 seed.

Macro v31_write_guard kiểm tra target, server, database, schema và dung lượng;
on-run-start chỉ kích hoạt guard này khi EXPRESS_DW_MODE=v3_1. Python cung cấp
validate_destination, assert_connection và write_guard_sql cho đường v3.1.
T08 trở đi phải dùng guard trước từng batch ghi và không cho dbt quản lý trực
tiếp các bảng dw có khóa vật lý.

Guard bảo vệ đường chạy v3.1. Tài khoản Windows hiện có quyền sysadmin, nên guard
không phải cơ chế phân quyền ngăn một quản trị viên tự chạy SQL khác. Đường chạy
legacy được bảo toàn; không chạy lại pipeline legacy trong T07.

## Khởi tạo và khả năng chạy lại

scripts/v31/create_database.py chỉ tạo DB chưa tồn tại sau khi kiểm tra bằng
chứng backup SQL và dung lượng. Nếu DB/file đã tồn tại, dừng để kiểm tra; không
có DROP, REPLACE hay tự tiếp tục sửa một DB đã tồn tại. DB v3.1 hiện đã tạo,
vì vậy chạy lại phải trả V31_DATABASE_ALREADY_EXISTS và exit code 2.

Database dùng data 128 MiB, log 64 MiB ban đầu trên ổ D; data MAXSIZE=10240 MiB,
log MAXSIZE=4096 MiB, recovery SIMPLE, compatibility 160. Không có bảng/view
người dùng. Có 10 schema: raw, stg, transform, dw, audit, quarantine,
mart_delivery, mart_hub, mart_transfer, mart_staff.

## Backup và bằng chứng

Bản sao đầy đủ repository, manifest hash, Git bundle, bản giải nén kiểm chứng,
bản sao hai ZIP đầu vào và bằng chứng SQL nằm ở:
D:\ExpressCourierDW_Backups\T07_20261130_135350.

Backup SQL mới và các file DB nằm ngoài repository:
D:\ExpressCourierDW_SQL\Backup và D:\ExpressCourierDW_SQL\Data.
Hai DB phục hồi thử mang tiền tố T07_Recovery_ và được giữ read-only.
Không tự xóa các bản này. logs/t07 chứa log/manifest/test chi tiết và bị Git ignore.
Xem T07_ENVIRONMENT_REPORT.md và T07_EVIDENCE_SUMMARY.json để biết kết quả thực tế.

## Dung lượng và giới hạn

SQL Server 2022 Express giới hạn data mỗi DB 10 GB; log không thuộc giới hạn đó.
Guard dừng khi data đã dùng >=9216 MiB hoặc ổ D còn dưới 10 GiB. Đây là kiểm tra
trước thao tác, không dự đoán chắc chắn dung lượng tăng trong một transaction.
T08 phải đo lại từng lớp và phần dung lượng tạm khi reload; không giảm số dòng,
bỏ bảng hoặc thay đổi thiết kế để vừa giới hạn.

Chỉ T07 đã được giao thực hiện. T08–T12 chưa bắt đầu; framework web/Render và kết
nối từ xa chưa thuộc nghiệm thu T07.
