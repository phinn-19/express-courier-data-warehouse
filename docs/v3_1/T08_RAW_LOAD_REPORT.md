# T08 — Nạp Raw ExpressCourierDW v3.1

**Kết quả: DONE — nghiệm thu thực tế trên SQL Server, ngày 30/11/2026 (Asia/Saigon).**
51 kiểm tra nghiệm thu bộ chính thức và 29 kiểm tra fixture cuối PASS.
Đây là nghiệm thu T08; T09 trở đi chưa triển khai.

## 1. Phạm vi và hồ sơ đã đọc

Đã đọc nhật ký/bằng chứng T07, toàn bộ hồ sơ DESIGN_APPROVED, README, manifest,
từ điển dữ liệu và hướng dẫn chất lượng trong bộ dữ liệu v3.1 trước khi triển khai.
Các mô tả kế hoạch trong hồ sơ là tài liệu tham chiếu; phạm vi hành động theo yêu cầu T08 hiện tại.
Giữ nguyên 8 câu hỏi, 6 Fact, 12 Dimension, 4 Data Mart và 9 view báo cáo đã duyệt.
T03–T06 được so sánh từng byte với ZIP duyệt và không đổi.

- Repository: `D:\ExpressCourierDW`; nhánh `feature/v3-1-t07`; HEAD `ea4276e440d91450c276ae4ff42e771493ec3fcb`.
- Instance: `LAPTOP-FEPL79DG\SQLEXPRESS`; database duy nhất được ghi: `ExpressCourierDW_V3_1`.
- Interpreter: `.venv\Scripts\python.exe`; dùng pyodbc/ODBC 18 và Windows Authentication theo T07.
- Nguồn: `C:\Users\Admin\Downloads\ExpressCourierDW_v3_1_data.zip`, chỉ đọc thành viên `ExpressCourierDW_v3_1_data/data/raw/` trong pipeline.
- Không dùng `reference_clean` hoặc `injected_errors.csv` để nạp/sửa/phục hồi Raw; không cài/nâng cấp thư viện.
- Catalog, cột, khóa, FK và số dòng metadata Core/Demo được đối chiếu với trạng thái cuối T07, không đổi.
- Chưa có đối tượng trong stg, transform, dw, quarantine hoặc bốn schema Mart. 16 view `raw.v_current_*` là view truy cập snapshot kỹ thuật, không phải 9 view báo cáo nghiệp vụ.

## 2. Snapshot chính thức cuối cùng

| Thuộc tính | Giá trị thực tế |
|---|---|
| Dataset key | `ExpressCourierDW_v3_1_dirty_source` |
| Dataset version | `b2be0f578039a9b7fab266623d4c101831d41e4f0a0e0dc922a10c1dbc194691` |
| Snapshot hoạt động | `d716c330-a16d-407b-bbbf-235a369a0a8c` |
| Trạng thái | READY; 16/16 file verified; **2.272.919 bản ghi** |
| Batch nạp ban đầu | `10e21230-0846-4de9-8797-a94b0f3164ab` — SUCCESS |
| Batch nạp lại | `552ceccf-5ef4-4093-8ff5-8cad61f6caf0` — REUSED; **0 bản ghi Raw thêm** |
| Manifest byte SHA-256 | `bda83c1d7c270e9d05525e56d4d7f8aeafba88f68adbc8eb2a8818b37ea90d44` |
| SHA-256 ZIP dữ liệu | `943ba6d3714cbedcf7af12056462723fb0db3c5b67ef2e4e950f9be51ef0ae4b` |
| SHA-256 ZIP thiết kế | `da1cf1c37e6c41fc6e4f05b7f82534e1c2bfecd0b218d05f67c93c94225a1124` |

Hai ZIP gốc vẫn khớp hash với bản sao bảo toàn T07. Dataset version là SHA-256 của JSON manifest
chuẩn hóa thứ tự khóa, bao gồm checksum và số dòng 16 file; không phải chỉ nhãn chuỗi v3.1.
Nạp lại đã kiểm tra lại đầy đủ nguồn và SQL, giữ nguyên snapshot, số dòng vật lý và MAX identity từng bảng.

## 3. Cấu trúc Raw và audit

DDL thực thi: [T08_Raw.sql](../../sql/v3_1/T08_Raw.sql).
Header/capacity/hash/số dòng nguồn: [raw_contract.json](../../config/v3_1/raw_contract.json).
Đủ 16 bảng vật lý trong raw, đúng tên và thứ tự cột nghiệp vụ theo header thực tế.
Tên `*_name` dùng `NVARCHAR(256)`; các cột nghiệp vụ khác dùng `NVARCHAR(64)`.
Tất cả dùng collation `Latin1_General_100_BIN2`, NOT NULL; trường CSV rỗng được lưu đúng `N''`, không đổi thành NULL.
Preflight đo độ dài theo đơn vị UTF-16, chặn giá trị vượt sức chứa thay vì cắt chuỗi.
Khoảng trắng, chữ hoa/thường, dấu Unicode, định dạng thời gian và mã lỗi giữ nguyên.
Giữ nội dung trường sau giải mã CSV; cách quote/BOM ở mức byte được truy vết bằng SHA-256 và ZIP nguồn.

Mỗi bảng có tám cột kỹ thuật:

| Cột | Kiểu / ý nghĩa |
|---|---|
| `_raw_row_id` | BIGINT IDENTITY, PK kỹ thuật riêng; có thể có khoảng nhảy do rollback |
| `_snapshot_id` | UNIQUEIDENTIFIER, liên kết dataset version qua audit.RawSnapshot |
| `_source_file_id` | BIGINT, truy vết file nguồn và hash qua audit.RawFile |
| `_source_record_number` | BIGINT, bản ghi CSV bắt đầu từ 1, không gồm header |
| `_source_row_number` | BIGINT, ordinal + 1 tính header; không phải số dòng vật lý nếu CSV có newline trong field |
| `_batch_id` | UNIQUEIDENTIFIER của lần thật sự ghi dữ liệu; không đổi khi kích hoạt lại snapshot |
| `_row_sha256` | BINARY(32), hash JSON canonical của tuple chuỗi nghiệp vụ |
| `_loaded_at_utc` | DATETIME2(3), thời điểm ghi kỹ thuật UTC |

Chỉ có PK identity và UNIQUE (`_snapshot_id`, `_source_record_number`); đã kiểm tra toàn bộ cột
của unique index đều là cột kỹ thuật. Không có UNIQUE/FK trên mã nghiệp vụ, không dedup, không lọc bản ghi bẩn.

Năm bảng audit:

| Bảng | Nội dung và khóa |
|---|---|
| `audit.RawSnapshot` | UUID snapshot PK; dataset_key/version UNIQUE; batch gốc, manifest SHA, LOADING/READY/FAILED, số dòng kỳ vọng/đã nạp, số file verified và thời gian |
| `audit.RawBatch` | UUID batch PK; dataset, version, snapshot, nguồn, RUNNING/SUCCESS/REUSED/FAILED; rows_read/inserted/attempted, thời gian, loader version, lỗi NVARCHAR(MAX) |
| `audit.RawFile` | BIGINT identity PK; batch + file UNIQUE; snapshot, tên, expected/actual SHA, source bytes, expected/source/loaded/verified rows, header, max UTF-16, content SHA nguồn/SQL, trạng thái, thời gian/lỗi |
| `audit.RawActiveSnapshot` | Dataset key PK; con trỏ snapshot, batch kích hoạt, thời điểm kích hoạt |
| `audit.RawPublication` | Identity PK; dataset, snapshot trước/sau, batch, LOAD/REUSE_CURRENT/REACTIVATE và thời điểm công bố |

Audit có FK kỹ thuật; raw không có FK. Kết nối audit autocommit riêng giữ lỗi sau khi transaction dữ liệu rollback.
Audit file của batch REUSED ghi loaded_rows=0, verified_rows bằng số dòng thực tế; `_batch_id` trên Raw vẫn chỉ về batch nạp ban đầu.

## 4. Transaction, công bố và hợp đồng đọc

1. Guard xác minh server/database thật và giới hạn dung lượng; khóa `sp_getapplock` chặn hai writer đồng thời.
2. Ghi batch audit; kiểm tra manifest, SHA-256, header, BOM UTF-8, giải mã strict, sức chứa và số dòng toàn bộ 16 file.
3. Ghi bằng fast_executemany, mặc định 1.000 dòng/batch, trong **một transaction chung cho 16 bảng**.
4. Đọc lại SQL từng bản ghi theo ordinal; so sánh **tất cả chuỗi và metadata**, row hash và content hash với nguồn.
5. Hash lại 16 file và manifest ngay trước công bố; cập nhật READY, batch/file audit, publication và active pointer cùng COMMIT với dữ liệu.
6. Lỗi rollback toàn bộ dữ liệu; giữ audit FAILED/ROLLED_BACK trên kết nối riêng. Snapshot cũ không bị đổi.

Snapshot đã READY được tái sử dụng sau khi xác minh lại, không nạp trùng. A → B → A kích hoạt lại
UUID A và dữ liệu A thật, ghi lịch sử REACTIVATE; không bỏ qua A rồi giữ B hoạt động.
Không xóa snapshot lịch sử hoặc bảng khi chạy lại.

Reader dùng role `v31_raw_reader`, chỉ SELECT các view kỹ thuật và EXEC `audit.OpenRawSnapshot`.
Đã thử bằng user `v31_raw_reader_probe WITHOUT LOGIN`: truy cập bảng raw trực tiếp bị lỗi 229;
chưa ghim snapshot thì view trả 0 dòng. Mở snapshot đặt SESSION_CONTEXT read_only, giữ cùng UUID
qua mọi bảng trong phiên, ngay cả khi active pointer chuyển B. Phiên mới có thể đọc B.

```sql
USE ExpressCourierDW_V3_1;
EXEC audit.OpenRawSnapshot; -- ghi nhận UUID trả về, giữ cùng kết nối vật lý cho cả đơn vị đọc
SELECT COUNT_BIG(*) FROM raw.v_current_shipments;
SELECT COUNT_BIG(*) FROM raw.v_current_hub_events;
```

Hợp đồng bắt buộc cho downstream sau này: đọc cả đơn vị công việc qua cùng phiên đã ghim;
không dùng bảng vật lý không lọc snapshot, không NOLOCK, không mở phiên mới giữa chừng để tự lấy active mới.
Để lấy phiên bản mới, kết thúc đơn vị đọc và mở kết nối vật lý mới; kiểm thử tắt pyodbc pooling.
T08 chưa xây pipeline downstream. Sysadmin vẫn có thể tự chạy SQL ngoài guard và đọc lịch sử trực tiếp.

## 5. Số dòng và dung lượng từng bảng

Đơn vị dung lượng là MiB (2^20 byte). Dòng active chỉ thuộc snapshot chính thức;
storage là toàn bảng vật lý, gồm lịch sử fixture nhỏ. Index + phụ trội gồm index phụ,
trang quản lý và phần không phải trang dữ liệu hàng, không được coi là kích thước index thuần.

| Bảng raw | Manifest | Active chính thức | Cột nghiệp vụ | Used MiB | Row data MiB | Index + phụ trội MiB |
|---|---:|---:|---:|---:|---:|---:|
| cities | 2 | 2 | 2 | 0.031 | 0.008 | 0.023 |
| hubs | 4 | 4 | 3 | 0.031 | 0.008 | 0.023 |
| areas | 12 | 12 | 4 | 0.031 | 0.008 | 0.023 |
| services | 3 | 3 | 4 | 0.031 | 0.008 | 0.023 |
| employees | 56 | 56 | 5 | 0.047 | 0.016 | 0.031 |
| employee_shifts | 36,257 | 36,257 | 11 | 14.320 | 12.883 | 1.438 |
| hub_daily_capacity | 2,924 | 2,924 | 3 | 0.602 | 0.445 | 0.156 |
| shipments | 183,614 | 183,614 | 13 | 72.375 | 65.234 | 7.141 |
| courier_trips | 119,374 | 119,374 | 10 | 41.273 | 36.648 | 4.625 |
| trip_stops | 243,401 | 243,401 | 9 | 79.539 | 70.172 | 9.367 |
| pickup_tasks | 183,594 | 183,594 | 9 | 72.320 | 65.188 | 7.133 |
| hub_events | 1,002,328 | 1,002,328 | 8 | 304.289 | 265.922 | 38.367 |
| sort_tasks | 238,313 | 238,313 | 10 | 97.812 | 88.547 | 9.266 |
| transfer_tasks | 56,079 | 56,079 | 14 | 28.023 | 25.781 | 2.242 |
| delivery_tasks | 203,177 | 203,177 | 15 | 101.047 | 93.055 | 7.992 |
| return_tasks | 3,781 | 3,781 | 12 | 1.836 | 1.648 | 0.188 |
| **Tổng active** | **2.272.919** | **2.272.919** | | | | |

Raw vật lý chứa thêm **297 dòng fixture**, tách bằng dataset_key `T08_TEST_*`
và snapshot UUID riêng. Đây là ba lượt kiểm thử nhỏ (A/B/C, mỗi snapshot 33 dòng),
không phải nhân bản bộ dữ liệu lớn. Không có dòng fixture trong kênh/view chính thức.
Snapshot thử thất bại còn audit nhưng không có bản ghi Raw.

| Chỉ số database | Số đo thực tế |
|---|---:|
| Data đã cấp phát | 896.000 MiB |
| Data đã dùng (Raw + audit + metadata) | 821.938 MiB |
| Giới hạn data Express / ngưỡng dừng guard | 10.240 / 9.216 MiB |
| Log file đã cấp phát (sys.database_files) | 1984.000 MiB |
| Tổng file data + log đã cấp phát | 2880.000 MiB |
| Log dùng tại nghiệm thu | 116.683 MiB |
| Log dùng lớn nhất trong 16 điểm đo cuối mỗi file của lần nạp đầu | 1901.935 MiB |
| Log MAXSIZE / ngưỡng dừng loader | 4.096 / 3.686 MiB |
| Ổ D còn trống tại nghiệm thu | 170.486 GiB |

File data/log vẫn trên D theo T07. Recovery SIMPLE; không SHRINK hay sửa cấu hình database/legacy.
Số đo log sử dụng có thể giảm sau COMMIT do tái sử dụng log; kích thước cấp phát không tự giảm.
`dm_db_log_space_usage` báo tổng log khả dụng 1983.992 MiB,
thấp hơn kích thước file 0,008 MiB; JSON giữ cả hai số đo gốc từ hai nguồn thống kê.
Chưa đo dung lượng Staging/Transformation/DW/index tương lai; chưa có căn cứ nghiệm thu toàn pipeline dưới 10 GiB.

## 6. Thời gian, checksum và đối chiếu nội dung

- Bắt đầu lượt chính thức (UTC): `2026-11-30T07:59:14.460208+00:00`.
- Tổng lượt đầu, gồm preflight + load + verify + công bố: **426.249 giây**.
- Tổng phần insert: 224.547 giây; phần đối chiếu SQL: 114.995 giây.
- Lượt nạp lại và xác minh đầy đủ: **221.743 giây**, 0 dòng ghi thêm.
- Hai lượt đều so sánh tất cả giá trị trường của 2.272.919 bản ghi, không chỉ đếm dòng hoặc so mẫu.
- 16 checksum SQL audit bằng manifest và contract gốc; content SHA nguồn bằng content SHA từ SQL.

| File | SHA-256 byte nguồn đã xác minh | Insert giây | Verify giây |
|---|---|---:|---:|
| cities.csv | `f18cde86e866a0324a05d785152757416fc94cc49f743720ef3293641dda5d49` | 0.013 | 0.005 |
| hubs.csv | `77f8103e7a992d3b4ad56ec14150b4c3cbb0cd29f8437c4163b24dadcf62b11f` | 0.047 | 0.010 |
| areas.csv | `fd5ea6f9f88124167a30dd7c4b1bb592f71a772d7b94e453dfbc43e797c99db8` | 0.017 | 0.009 |
| services.csv | `6752ac857342e1e813b4387542a0037e86715cc5ef66d2b3295c036698f791fe` | 0.012 | 0.007 |
| employees.csv | `ca742d82cc7a860d6ebf15cc5726461e08e0b3b843c971261a0e8fec42726fac` | 0.020 | 0.010 |
| employee_shifts.csv | `0fbdc76ead65ce5e4b20f1a82e9b409c61f13fa31781f0734f8208ea12712eaf` | 3.779 | 1.849 |
| hub_daily_capacity.csv | `561e4b07aacbf19fae184a01ad14aa72eeddddc037e83c8d3620e3c18019fefe` | 0.244 | 0.079 |
| shipments.csv | `b7186fd64c28769a5a5874acafad567f1b5c469c4f435c38484e28744e59f259` | 22.349 | 9.978 |
| courier_trips.csv | `62f97781947b40143e326b521f950f329abb24962e8c9b9003ef3aec2dcaaeb6` | 10.506 | 5.594 |
| trip_stops.csv | `821f25d48d9004268fafe9c57937b6d3a687f8e52d23b834109f8d99a6c33e5d` | 22.395 | 14.266 |
| pickup_tasks.csv | `c285f2d35251814074e0b41760120edb08ff26d80ee9d19294d397cb7e03a00e` | 18.502 | 9.287 |
| hub_events.csv | `1601930042486c0f29a310b6467f0db77703acc6ee9364d0e443087e8df2c800` | 92.053 | 43.669 |
| sort_tasks.csv | `03d7a5eeb8333c5076062961d72435aef43f51109dbfaa9874835f05528e328f` | 23.181 | 13.936 |
| transfer_tasks.csv | `d7980d36b8bdd97434a7f2bd5431a0d45e8ea36613d884dff030c03bd41f5288` | 6.505 | 3.370 |
| delivery_tasks.csv | `bcaf296b4654c57b9abfa44d690d15ad51e1d63063830fd438b7cfd20b2209fb` | 24.571 | 12.739 |
| return_tasks.csv | `da07ecde09c7cd37d5d41e8b8ee38665d353cffc2e24c6308380e9449eef1b68` | 0.353 | 0.186 |

Bằng chứng dữ liệu bẩn từ SQL, không tra oracle:

- 2,870 dòng trùng toàn bộ trường nghiệp vụ vẫn còn, nhóm theo row SHA đã kiểm tra lại từ SQL.
- Cân nặng âm: 200; cân nặng bằng 0: 100.
- `shipments.created_at` không parse được cả ISO lẫn DD/MM: 40.
- Mã dịch vụ không tồn tại dù chỉ chuẩn hóa trong truy vấn kiểm thử: 80.
- Mẫu khoảng trắng, chữ thường, thời gian DD/MM và trường rỗng được đọc từ SQL, lưu nguyên giá trị trong JSON evidence.
- Fixture còn kiểm tra dấu tiếng Việt, emoji ngoài BMP, dấu quote/comma và CR/LF nhúng trong field.

Các phép TRIM/UPPER/TRY_CONVERT trong truy vấn nghiệm thu chỉ để tìm bằng chứng;
không UPDATE, không làm sạch hoặc tạo bảng staging. Mẫu và số dòng theo từng nhóm nằm trong JSON bàn giao.

## 7. Kiểm thử thực tế và nhật ký lỗi

51/51 kiểm tra bộ chính thức PASS; 29/29 fixture cuối PASS.
Lượt fixture cuối chạy sau khi snapshot chính thức đã hoạt động và giữ nguyên UUID chính thức.
Lượt fixture trước cũng PASS (28 kiểm tra ban đầu; thêm thử nguồn đổi muộn thành 29, rồi chạy lại 29 sau công bố).
Không cộng các lần chạy lặp thành số kiểm tra độc lập.

Lượt nghiệm thu chính thức đầu dừng ở kiểm tra mẫu chữ thường vì truy vấn chỉ tìm
`hub_events.event_type`; dữ liệu thực tế có mẫu trong `pickup_tasks.task_status`.
Đã sửa phạm vi truy vấn nghiệm thu, giữ nguyên loader/dữ liệu và chạy lại toàn bộ truy vấn SQL.
Lượt nạp lại trước đó đã REUSED thành công; bằng chứng trước/sau về số dòng/MAX identity
được giữ trong `official_acceptance_first_attempt.json` và được tham chiếu khi nghiệm thu cuối.
Không nạp lại lần thứ ba để chữa một truy vấn mẫu. Đây là lỗi của truy vấn kiểm thử, không phải lỗi mất chữ thường trong Raw.

| Kiểm tra fixture cuối | Kết quả |
|---|---|
| fixture_A_33_rows | PASS |
| official_channel_untouched_by_fixture | PASS |
| 16_raw_tables_and_16_read_views | PASS |
| no_raw_foreign_keys | PASS |
| fixture_idempotent_same_snapshot_no_insert | PASS |
| unpinned_reader_fails_closed | PASS |
| reader_pinned_to_A | PASS |
| reader_cannot_read_unfiltered_history | PASS |
| B_has_new_checksum_and_snapshot | PASS |
| B_is_active | PASS |
| reader_never_mixes_versions_across_16_queries | PASS |
| new_reader_binds_B | PASS |
| A_B_A_reactivates_original_A | PASS |
| A_rows_not_duplicated | PASS |
| publication_history_A_A_B_A | PASS |
| bad_header_audited_and_active_A_preserved | PASS |
| bad_checksum_audited_and_active_A_preserved | PASS |
| no_bom_audited_and_active_A_preserved | PASS |
| too_wide_audited_and_active_A_preserved | PASS |
| mid_load_error_persisted_after_rollback | PASS |
| all_16_tables_rolled_back_and_active_unchanged | PASS |
| rolled_back_file_audit_survives | PASS |
| retry_failed_version_reuses_empty_snapshot | PASS |
| late_source_mutation_rolls_back_all_verified_files | PASS |
| second_writer_refused | PASS |
| guard_blocks_ExpressCourierDW | PASS |
| guard_blocks_ExpressCourierDW_Demo | PASS |
| fixture_final_active_A | PASS |
| T09_T11_schemas_still_empty | PASS |

Các lỗi chủ động: HEADER_MISMATCH, CHECKSUM_MISMATCH, UTF8_BOM_REQUIRED,
VALUE_TOO_LONG_NO_TRUNCATION, INJECTED_MID_LOAD_FAILURE và SOURCE_CHANGED_BEFORE_PUBLICATION.
Thử lỗi giữa chừng sau 6 dòng: transaction rollback cả 16 bảng, rows_inserted=0,
rows_attempted=6, lỗi/batch/file audit vẫn tồn tại. Thử nguồn đổi muộn sau khi đối chiếu 16 file
cũng rollback toàn bộ 33 dòng fixture, giữ A hoạt động. Retry phiên bản thất bại thành công với cùng snapshot UUID rỗng.
Guard Python chặn lệnh ghi trên kết nối Core/Demo trước khi gửi DDL; guard SQL độc lập THROW 51031 trên cả hai DB.
Không tạo bảng probe trong database legacy.

Bằng chứng chi tiết cục bộ (được Git ignore):

- `logs/t08/20261130_144158/baseline.json` và `source_checkpoint.zip`: baseline working files trước T08.
- `logs/t08/20261130_144158/fixture_tests_published/fixture_acceptance.json`: 29 kiểm tra và replay A/B/A.
- `logs/t08/20261130_144158/official_acceptance.json`: kiểm tra chính thức, catalog legacy, kích thước, dữ liệu mẫu.
- `logs/t08/batches/10e21230-0846-4de9-8797-a94b0f3164ab/result.json`: nạp đầu và các điểm đo dung lượng.
- `logs/t08/batches/552ceccf-5ef4-4093-8ff5-8cad61f6caf0/result.json`: nạp lại.
- Các batch thử lỗi có result.json riêng và bản ghi audit trong SQL; không giấu hoặc xóa log thất bại chủ động.
- [T08_EVIDENCE_SUMMARY.json](T08_EVIDENCE_SUMMARY.json): bản tổng hợp mang theo repository.

## 8. Cách chạy lại

Chạy trong PowerShell tại `D:\ExpressCourierDW`; giữ instance/database hardcode đã xác minh trong guard T07.

```powershell
$env:PYTHONUTF8='1'
# Chỉ kiểm tra nguồn, không ghi SQL:
.\.venv\Scripts\python.exe -B scripts\v31\raw_loader.py --check
# Nạp hoặc xác minh/tái kích hoạt snapshot đã có:
.\.venv\Scripts\python.exe -B scripts\v31\raw_loader.py
# Nguồn được chuyển vị trí: vẫn phải là ZIP có đúng prefix hoặc thư mục kết thúc data/raw:
.\.venv\Scripts\python.exe -B scripts\v31\raw_loader.py --archive 'C:\Users\Admin\Downloads\ExpressCourierDW_v3_1_data.zip'
# Kiểm thử fixture mới, không sửa CSV chính thức; thư mục kết quả phải chưa tồn tại:
$fixtureOutput='logs/t08/fixture_'+(Get-Date -Format 'yyyyMMdd_HHmmss')
.\.venv\Scripts\python.exe -B scripts\v31\verify_t08.py --fixtures $fixtureOutput
# Nghiệm thu lại bộ chính thức; mặc định sẽ chạy một lượt REUSED mới:
.\.venv\Scripts\python.exe -B scripts\v31\accept_t08.py --run-dir logs\t08\20261130_144158 --first-batch 10e21230-0846-4de9-8797-a94b0f3164ab
```

`--batch-size` hợp lệ 1–5.000, mặc định 1.000. Không có tham số chuyển target sang legacy;
fault injection và kênh fixture không được mở trên CLI loader chính thức.
Audit SQL là nguồn truy vết lâu dài; JSON mỗi batch nằm ngoài Git. Các thao tác SQL cần quyền kết nối cục bộ của môi trường hiện tại.

## 9. File tạo/sửa, bảo toàn baseline

File mới:

- `config/v3_1/raw_contract.json`
- `scripts/v31/raw_source.py`
- `scripts/v31/raw_schema.py`
- `scripts/v31/raw_loader.py`
- `scripts/v31/verify_t08.py`
- `scripts/v31/accept_t08.py`
- `sql/v3_1/T08_Raw.sql`
- `docs/v3_1/T08_RAW_LOAD_REPORT.md`
- `docs/v3_1/T08_EVIDENCE_SUMMARY.json`

File sửa:

- `docs/v3_1/ExpressCourierDW_v3_1_CONTEXT_UPDATED.md`
- `docs/v3_1/ExpressCourierDW_v3_1_TASKS_UPDATED.md`

Thư mục `logs/t08/` tạo bằng chứng/fixture/checkpoint/helper cục bộ và bị Git ignore.
Đối chiếu hash 146 file baseline thuộc danh sách Git (tracked và untracked không bị ignore):
144 file giữ nguyên; chỉ hai file CONTEXT/TASKS thay đổi đúng phạm vi; không file bị mất.
Danh sách mới khớp đúng chín file đã liệt kê. Xem `logs/t08/20261130_144158/final_file_verification.json`.
Không xóa/reset/stash hoặc sửa file công việc cũ, T07 guard, loader legacy, profiles, dbt project hay T03–T06.
Chỉ tận dụng hai hàm `sha256_file` và `row_fingerprint` từ `scripts/03_Load_Raw_Idempotent_v2.py`;
không dùng hợp đồng LaDe hoặc chức năng load/kết nối của script đó. Không commit hoặc push.

## 10. Giới hạn và bàn giao

Không còn tiêu chí T08 thiếu bằng chứng tại thời điểm nghiệm thu. Các giới hạn vận hành:

- Snapshot lịch sử/fixture được giữ để truy vết; chưa có chính sách xóa, không tự thu hồi dung lượng.
- Reader phải tuân thủ hợp đồng ghim một phiên cho cả đơn vị đọc; bảng vật lý chứa nhiều snapshot.
  Lượt nạp lớn tương lai có thể làm reader chờ khóa; T08 bảo đảm tính nhất quán, chưa cam kết không chờ.
- Tài khoản máy hiện là sysadmin; role thử chứng minh phân quyền reader nhưng chưa tạo login ứng dụng triển khai.
- Kích thước trường vượt contract bị từ chối toàn batch; không tự ALTER hoặc cắt giá trị.
- Dung lượng đo là Raw hiện tại; không suy diễn DW/Mart tương lai chắc chắn vừa SQL Express.
- Log peak là giá trị lớn nhất trong các điểm đo cuối file, không phải lấy mẫu liên tục.

T09 là bước phụ thuộc tiếp theo, vẫn TODO và chỉ thực hiện khi có yêu cầu mới.
Không xây Fact/Dimension/Data Mart hoặc thay đổi thiết kế trong T08.
