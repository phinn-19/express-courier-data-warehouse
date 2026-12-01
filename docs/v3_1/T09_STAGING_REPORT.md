# T09 — Làm sạch và chuẩn hóa Staging ExpressCourierDW v3.1

**Kết quả: DONE trong phạm vi T09 — nghiệm thu SQL Server thực tế ngày 30/11/2026, giờ Việt Nam.**
16 nguồn, 16 model Staging; 39 model kỹ thuật chuẩn hóa/kiểm tra/audit. dbt test 58/58 PASS; nghiệm thu SQL 80/80 PASS; 15/15 kiểm thử tình huống PASS. Chạy lại cùng phiên bản xử lý không nhân bản.

Raw = **2.272.919 = 2,270,049 giữ lại + 2,870 trùng loại + 0 cách ly**. Số giữ lại gồm dòng có cờ lỗi, không có nghĩa dữ liệu hoàn toàn sạch.

## Phạm vi và bảo toàn

Giữ `D:\ExpressCourierDW`, nhánh `feature/v3-1-t07`; chỉ ghi `ExpressCourierDW_V3_1` trên `LAPTOP-FEPL79DG\SQLEXPRESS`. Không commit/push. T03–T06, guard T07, cấu hình và pipeline legacy giữ nguyên từng byte so với baseline. Không tạo Fact, Dimension, Mart hoặc website. 8 câu hỏi, 6 Fact, 12 Dimension, 4 Mart/9 view đã duyệt không đổi.

Đã đọc CONTEXT/TASKS, T03–T06, báo cáo và JSON evidence T07/T08, raw_contract.json, từ điển dữ liệu và hướng dẫn chất lượng trong ZIP. Transform chỉ đọc SQL Raw đã lọc snapshot; không đọc CSV sạch hay nhật ký chèn lỗi. Hai nguồn đối soát chỉ mở trong script đánh giá độc lập sau khi Transform thành công.

## Hợp đồng snapshot và publication

- Snapshot: `d716c330-a16d-407b-bbbf-235a369a0a8c`; dataset version `b2be0f578039a9b7fab266623d4c101831d41e4f0a0e0dc922a10c1dbc194691`.
- Phiên bản xử lý SHA-256: `eed89ef835a5225f66cb80c7081fb0da5085ffe82d1a7baa08465e364983c4e2`; lượt nghiệm thu cuối `b6cee5e9-0403-446f-8fa3-b11c1fdd70a3`.
- Wrapper xác minh một lần active chính thức READY, 16 file COMMITTED/hash/số dòng đúng contract, rồi đóng băng UUID/version bằng dbt vars. Mỗi nguồn dùng `WHERE _snapshot_id = UUID` và READY; mỗi model có pre-hook guard T07 và kiểm tra binding `audit.TransformRun`. Không model nào tự đọc active pointer.
- Bốn kết nối mới đọc 16 nguồn không cần SESSION_CONTEXT: đúng 2.272.919 dòng, loại trừ 297 fixture. Thử UPDATE active pointer sang UUID khác trong transaction, đọc đồng thời vẫn giữ UUID cũ, rồi rollback; không công bố snapshot fixture vào kênh chính thức. Đây là kiểm thử pointer trong transaction, không tuyên bố đã công bố một dataset chính thức mới.
- `audit.TransformRun` lưu UUID/version/processing version, trạng thái/thời gian/log. Sau run và test thành công mới ghi ledger và `audit.TransformPublication`. Khi đọc downstream, phải kiểm tra SUCCESS và `_run_id` của đủ 16 bảng theo `T09_Reconcile.sql`; dbt rebuild từng bảng chưa phải publication nguyên tử cho reader không tuân thủ kiểm tra này.

## Chuẩn hóa, NULL và xử lý cuối cùng

TRIM và chuẩn hóa tab/CR/LF/NBSP; mã và enum viết hoa, tên khu vực viết hoa đầu từng từ theo quy ước địa danh Unicode, các tên còn lại giữ chữ nguồn và dấu. Chuỗi rỗng thành NULL theo ngữ cảnh. Ngày chỉ nhận YYYY-MM-DD hoặc DD/MM/YYYY; timestamp chỉ nhận YYYY-MM-DD HH:MM:SS hoặc DD/MM/YYYY HH:MM:SS bằng TRY_CONVERT style 23/120/103 và kiểm tra hình dạng. Không parse theo locale, không đổi giờ nghiệp vụ Việt Nam sang UTC. Metadata kỹ thuật có hậu tố `_utc`.

Dòng trùng hoàn toàn nhận diện bằng hash toàn bộ trường nghiệp vụ và giữ ordinal đầu. Sau loại trùng, cùng khóa nhưng khác payload thì cách ly tất cả phiên bản; không chọn tùy tiện một dòng. Thiếu khóa định danh chính cũng cách ly. Bộ chính thức không có hai trường hợp này; fixture SQL đã kiểm tra cả xung đột, thiếu khóa và ưu tiên loại trùng. Thiếu mã liên quan nhưng còn định danh nhiệm vụ thì giữ dòng, không tự suy mã từ nguồn khác.

Mỗi dòng Staging thuộc đúng một nhóm VALID, NORMALIZED hoặc RETAINED_INVALID. DUPLICATE và QUARANTINED nằm ngoài Staging. Mỗi trường có `_q_<field>` = VALID / ERROR / NOT_APPLICABLE / NOT_OCCURRED; lỗi liên kết có thể giữ mã để truy vết nhưng `_q_` là ERROR. Trường số/ngày/mã tham chiếu không hợp lệ được NULL khi action=NULL_FIELD. FLAG_ONLY giữ giá trị và gắn lỗi quan hệ. Không đổi âm thành dương, không đảo thời gian, không dùng 0 che thiếu.

T10 không được dùng `_quality_status=VALID` làm bộ lọc chung loại cả dòng: NORMALIZED và phần còn tin cậy của RETAINED_INVALID vẫn có giá trị. Áp cờ từng trường/quan hệ cho đúng Measure. Cân nặng lỗi không loại số đơn Q1/Q2; thiếu người/ca không tự xóa nhiệm vụ có ready/completion hợp lệ khỏi Q5.

Nhóm giữ lại: 2,265,161 VALID; 3,389 NORMALIZED; 1,499 RETAINED_INVALID.

## Quy tắc và số dòng từng bảng

| Bảng / model Staging | Raw | Giữ | Trùng loại | Cách ly | Quy tắc chính |
|---|---:|---:|---:|---:|---|
| `cities` / `stg_cities` | 2 | 2 | 0 | 0 | Mã viết hoa, tên Unicode giữ nguyên dấu; city_id duy nhất. |
| `hubs` / `stg_hubs` | 4 | 4 | 0 | 0 | Mã kho/thành phố chuẩn hóa; kiểm tra city_id. |
| `areas` / `stg_areas` | 12 | 12 | 0 | 0 | Tên địa danh viết hoa đầu từng từ Unicode; kiểm tra city/hub và thành phố của kho phụ trách. |
| `services` / `stg_services` | 3 | 3 | 0 | 0 | Mã chuẩn hóa; SLA/giờ lấy là số nguyên dương; không suy SLA cho mã lạ. |
| `employees` / `stg_employees` | 56 | 56 | 0 | 0 | Vai trò/hợp đồng đúng miền; hire_date ISO hoặc DD/MM; kiểm tra kho. |
| `employee_shifts` / `stg_employee_shifts` | 36,257 | 36,257 | 0 | 0 | WORKED/OFF/ABSENT; NULL kế hoạch/thực tế theo trạng thái; employee/hub/role/ngày ca, thứ tự giờ và ngày vào làm. |
| `hub_daily_capacity` / `stg_hub_daily_capacity` | 2,924 | 2,924 | 0 | 0 | Khóa hub_id + work_date; công suất nguyên dương; chỉ giới hạn phân loại hoàn thành/ngày. |
| `shipments` / `stg_shipments` | 183,614 | 183,434 | 180 | 0 | Khu vực gửi/nhận, kho và thành phố; service Unknown thành NULL + ERROR; cân nặng <=0, ngày hỏng thành NULL, giữ vận đơn. |
| `courier_trips` / `stg_courier_trips` | 119,374 | 119,294 | 80 | 0 | Ca/người/kho/vai trò/thời gian; 10/12/40 kiện theo loại; tải nhiều kiện, kiện trùng và linkage không đầy đủ; không nhân giờ chuyến. |
| `trip_stops` / `stg_trip_stops` | 243,401 | 243,281 | 120 | 0 | AREA/HUB và NULL không áp dụng; thứ tự, thời gian, chuyến và cùng khu vực/kho đích. |
| `pickup_tasks` / `stg_pickup_tasks` | 183,594 | 183,434 | 160 | 0 | Khóa nhiệm vụ, shipment/trip/stop; tạo đơn <= phục vụ <= lấy xong; liên kết cụm gửi; thiếu shipment vẫn giữ yêu cầu có định danh. |
| `hub_events` / `stg_hub_events` | 1,002,328 | 1,000,528 | 1,800 | 0 | event_id và grain visit + event_type; IN/SORT_START/SORT_END/OUT theo cùng lượt; đối chiếu chuyến; OUT sai thành NULL + UNKNOWN_PRESENCE. |
| `sort_tasks` / `stg_sort_tasks` | 238,313 | 238,113 | 200 | 0 | Khóa nhiệm vụ/lượt; INITIAL/TRANSFER_IN; nhập kho <= start <= end, TRANSFER_IN ngày sau; ca và hard capacity; định mức nhân viên không là trần. |
| `transfer_tasks` / `stg_transfer_tasks` | 56,079 | 55,979 | 100 | 0 | FORWARD/RETURN; kho nguồn/đích cùng thành phố, hai visit đúng kiện/kho; requested <= ready <= depart <= arrive; đối chiếu chuyến/OUT/IN. |
| `delivery_tasks` / `stg_delivery_tasks` | 203,177 | 202,977 | 200 | 0 | Lần 1–3, giao lại sau FAILED và ngày sau; COMPLETED khác DELIVERED; PENDING và future-ready hợp lệ; lý do/COD, visit/trip/stop và OUT. |
| `return_tasks` / `stg_return_tasks` | 3,781 | 3,751 | 30 | 0 | Hoàn người gửi có returned_at; REFUSED/MAX_ATTEMPTS; kho gốc, visit/trip/stop và OUT; không tính như lần giao người nhận. |

## Audit, quarantine và phạm vi ảnh hưởng

`audit.dq_issue` lưu bảng, snapshot/raw_row_id, file/record number, mã lỗi, trường, chuỗi nguồn nguyên bản, quy tắc, action, xử lý cuối cùng, run/version và checked_at_utc. Unique index chống trùng cùng mã/trường/dòng. `audit.DQIssueHistory` giữ lịch sử bằng PK snapshot + processing version + bảng + raw_row_id + mã + trường; chạy lại cùng phiên bản không thêm khóa cũ. `quarantine.rejected_rows` giữ payload gốc, lineage, lý do qua audit và run/version; hiện 0 dòng là kết quả thực tế, không bỏ qua cơ chế.

`audit.dq_impact` giữ shipment/visit/trip/shift, câu hỏi ảnh hưởng, kho biết được hoặc ALL_POSSIBLE_HUBS. Lỗi nhân viên/ca chỉ ảnh hưởng Q6 trong ngày ca/chuyến/thao tác còn xác minh được; lỗi khu vực/dịch vụ theo ngày tạo đơn. OUT sai có phạm vi từ IN đã xác minh đến cutoff. Khi thiếu mốc tin cậy, mở rộng tới [2024-01-01,2026-01-01); không xóa dây chuyền các dòng liên quan. UNKNOWN_PRESENCE khác với Unknown trạng thái phân loại của một kiện đã xác nhận còn kho.

### Thống kê issue (một dòng có thể có nhiều issue)

| Bảng | Mã | Action | Issue | Dòng ảnh hưởng trong mã |
|---|---|---|---:|---:|
| areas | NORMALIZED | NORMALIZE | 3 | 3 |
| courier_trips | EXACT_DUPLICATE | DROP_DUPLICATE | 80 | 80 |
| courier_trips | MISSING_REQUIRED | NULL_FIELD | 80 | 80 |
| courier_trips | NORMALIZED | NORMALIZE | 270 | 270 |
| courier_trips | TRIP_LOAD_UNKNOWN | FLAG_ONLY | 9 | 9 |
| courier_trips | TRIP_PARCEL_IDENTITY_UNKNOWN | FLAG_ONLY | 60 | 60 |
| courier_trips | TRIP_SHIFT | FLAG_ONLY | 230 | 230 |
| delivery_tasks | EXACT_DUPLICATE | DROP_DUPLICATE | 200 | 200 |
| delivery_tasks | MISSING_REQUIRED | NULL_FIELD | 120 | 120 |
| delivery_tasks | NORMALIZED | NORMALIZE | 440 | 440 |
| delivery_tasks | OUT_PRESENCE_UNKNOWN | FLAG_ONLY | 75 | 75 |
| employee_shifts | MISSING_REQUIRED | NULL_FIELD | 40 | 40 |
| employee_shifts | NORMALIZED | NORMALIZE | 180 | 180 |
| employees | NORMALIZED | NORMALIZE | 5 | 5 |
| hub_events | EXACT_DUPLICATE | DROP_DUPLICATE | 1,800 | 1,800 |
| hub_events | NORMALIZED | NORMALIZE | 900 | 900 |
| hub_events | OUT_DEPARTURE_MISMATCH | NULL_FIELD | 100 | 100 |
| hub_events | OUTSIDE_OBSERVATION | NULL_FIELD | 10 | 10 |
| hub_events | REENTRY_EVIDENCE_UNKNOWN | FLAG_ONLY | 13 | 13 |
| hub_events | VISIT_CHRONOLOGY | NULL_FIELD | 100 | 100 |
| pickup_tasks | EXACT_DUPLICATE | DROP_DUPLICATE | 160 | 160 |
| pickup_tasks | MISSING_REQUIRED | NULL_FIELD | 60 | 60 |
| pickup_tasks | NORMALIZED | NORMALIZE | 400 | 400 |
| return_tasks | EXACT_DUPLICATE | DROP_DUPLICATE | 30 | 30 |
| return_tasks | NORMALIZED | NORMALIZE | 50 | 50 |
| return_tasks | OUT_PRESENCE_UNKNOWN | FLAG_ONLY | 1 | 1 |
| services | NORMALIZED | NORMALIZE | 1 | 1 |
| shipments | EXACT_DUPLICATE | DROP_DUPLICATE | 180 | 180 |
| shipments | INVALID_TYPE | NULL_FIELD | 40 | 40 |
| shipments | MISSING_REQUIRED | NULL_FIELD | 100 | 100 |
| shipments | NORMALIZED | NORMALIZE | 500 | 500 |
| shipments | OUT_OF_DOMAIN | NULL_FIELD | 300 | 300 |
| shipments | UNRESOLVED_REFERENCE | NULL_FIELD | 80 | 80 |
| sort_tasks | EXACT_DUPLICATE | DROP_DUPLICATE | 200 | 200 |
| sort_tasks | MISSING_REQUIRED | NULL_FIELD | 120 | 120 |
| sort_tasks | NORMALIZED | NORMALIZE | 160 | 160 |
| sort_tasks | SORT_SHIFT | FLAG_ONLY | 247 | 247 |
| transfer_tasks | EXACT_DUPLICATE | DROP_DUPLICATE | 100 | 100 |
| transfer_tasks | NORMALIZED | NORMALIZE | 180 | 180 |
| transfer_tasks | OUT_PRESENCE_UNKNOWN | FLAG_ONLY | 24 | 24 |
| trip_stops | EXACT_DUPLICATE | DROP_DUPLICATE | 120 | 120 |
| trip_stops | NORMALIZED | NORMALIZE | 300 | 300 |

Không cộng cột dòng ảnh hưởng giữa các mã để suy số bản ghi lỗi. JSON có `record_summary` đếm distinct raw_row_id theo bảng và bảng phân nhóm cuối cùng.

## Đối soát độc lập và lỗi không thể phục hồi

Đánh giá sau Transform phát hiện 7,299/7,299 mục trong nhật ký lỗi. So sánh streaming toàn bộ trường của Staging với reference_clean: **1,040 ô khác**, đều là NULL có `_q_=ERROR`; **0 thay đổi ngoài giải thích**. Đây là chênh lệch được công bố, không lấy clean_value để sửa kết quả. Không ép KPI hoặc giá trị sau xử lý bằng bản sạch.

Các ô không phục hồi từ nguồn gồm thiếu mã khu vực/nhân viên/vận đơn/chuyến, cân nặng không hợp lệ, mã dịch vụ lạ, created_at hỏng và OUT sai thời gian. Mỗi ô bị lỗi giữ bản gốc trong Raw/audit; thông tin nghiệp vụ khác của dòng vẫn được sử dụng khi có đủ căn cứ.

### Ví dụ trước/sau

| Bảng.trường | Trước | Sau | Cờ / mã |
|---|---|---|---|
| `shipments.weight_kg` | `0` | `NULL` | ERROR / OUT_OF_DOMAIN |
| `shipments.weight_kg` | `-2.05` | `NULL` | ERROR / OUT_OF_DOMAIN |
| `shipments.created_at` | `2025-13-40 25:61:00` | `NULL` | ERROR / INVALID_TYPE |
| `shipments.created_at` | `2025-13-40 25:61:00` | `NULL` | ERROR / INVALID_TYPE |
| `shipments.service_id` | `UNKNOWN_SERVICE` | `NULL` | ERROR / UNRESOLVED_REFERENCE |
| `shipments.service_id` | `UNKNOWN_SERVICE` | `NULL` | ERROR / UNRESOLVED_REFERENCE |
| `hub_events.event_at` | `02/01/2024 08:36:00` | `2024-01-02 08:36:00` | VALID / NORMALIZED |
| `hub_events.event_at` | `02/01/2024 10:04:00` | `2024-01-02 10:04:00` | VALID / NORMALIZED |
| `pickup_tasks.task_status` | `completed` | `COMPLETED` | VALID / NORMALIZED |
| `pickup_tasks.task_status` | `completed` | `COMPLETED` | VALID / NORMALIZED |

## Nghiệp vụ và ảnh hưởng Q1–Q6

- Q1: giữ số đơn có định danh; 100 khu vực nhận thiếu và mã dịch vụ lạ thuộc Unknown, không gán tùy tiện. 40 ngày tạo hỏng không phân kỳ được.
- Q2: COMPLETED vẫn có thể FAILED; giữ outcome, pending và lý do riêng. SLA/lead time phải dùng mốc hợp lệ, không coi nhóm lỗi là pending hoặc đã hoàn.
- Q3/Q4b: phát hiện đủ 100 OUT sai, chuyển event_at thành NULL; không coi thiếu OUT hợp lệ là hàng chắc chắn còn kho. Tổng dwell toàn vận đơn và tồn đầy đủ cần coverage từ dq_impact. Nhiều visit, RETRY và các nhánh hoàn được giữ riêng.
- Q4a: kiểm tra công suất phân loại cứng độc lập với định mức nhân viên. Requested khác effective-ready; TRANSFER_IN sớm nhất ngày sau nhập. Chưa xây tồn/Measure Fact.
- Q4c: giữ 773 chuyến có cả FORWARD/RETURN. Thiếu trip/shipment linkage làm tải không xác định; không lấy phần đếm được làm đầy đủ và không nhân sức chở theo kiện.
- Q5: giữ đủ 47 ready năm 2026 (33 DELIVERY, 9 RETURN, 5 TRANSFER); không dùng chúng làm ready/backlog tại cutoff 2025. Completion lỗi không tự suy thành chưa hoàn thành.
- Q6: giữ WORKED/OFF/ABSENT. Thiếu nhân viên và quan hệ ca lỗi được gắn cờ; không loại mất giờ/nhiệm vụ của các KPI khác. Fixture chạy chính predicate production: 30 nhiệm vụ/ca thiếu mốc giờ đều bị gắn không đủ điều kiện; 30 thao tác tuần tự vượt định mức kế hoạch không bị coi là lỗi; hoạt động gắn OFF bị gắn lỗi. Phép tính tử/mẫu KPI sẽ được triển khai ở T10, không tuyên bố đã có Fact/KPI.

## dbt thực tế, thời gian và dung lượng

Bản nghiệm thu cuối: `D:\ExpressCourierDW\logs\t09\20261130_092321_b6cee5e9`. 55/55 model chạy thành công và 58/58 dbt test PASS. Hai lượt cùng processing version có nội dung/count/quality checksum giống nhau, số khóa ledger không tăng. Chi tiết và thời gian từng lượt trong JSON.

| Run UUID (rút gọn) | Trạng thái | dbt run (giây) | dbt test (giây) | Tổng (giây) |
|---|---|---:|---:|---:|
| `b54852e3` | FAILED | 24.154 | — | 24.206 |
| `4371ddbc` | FAILED | 555.422 | 38.132 | 593.759 |
| `2e91efe6` | SUCCESS | 558.008 | 34.107 | 592.486 |
| `cf11b210` | SUCCESS | 559.503 | 42.4 | 602.81 |
| `8b6f85b0` | SUCCESS | — | — | 28.205 |
| `eccb6a26` | SUCCESS | 503.426 | 38.091 | 542.539 |
| `b6cee5e9` | SUCCESS | 482.925 | 40.113 | 523.624 |

| Chỉ số | MiB |
|---|---:|
| Data dùng cuối | 3252.688 |
| Data cấp phát cuối | 4352.000 |
| Log dùng cuối | 4.765 |
| File log cấp phát | 1984.000 |
| Log cấp phát khả dụng | 1983.992 |
| Data dùng cao nhất quan sát | 4338.750 |
| Log dùng cao nhất quan sát | 192.214 |

Lấy mẫu danh nghĩa mỗi 2 giây; đây là mức lớn nhất đã quan sát, không phải cam kết đỉnh tức thời. Không shrink, không đổi giới hạn DB. Dung lượng toàn pipeline DW/Mart tương lai chưa được đo.

Các lần chưa đạt được giữ nguyên: lần đầu lỗi cột SQL nhập nhằng; lần tiếp theo Transform chạy được nhưng một test dùng alias từ khóa RULE. Đã sửa generator/test, chạy lại đủ bộ và không che log thất bại. Cảnh báo dbt unused legacy configuration không đưa model legacy vào target v3_1.

Đánh giá độc lập ban đầu cũng phát hiện một tên khu vực chưa chuẩn hóa và cách chấm trùng dùng ordinal dòng gốc thay vì bản sao. Đã sửa quy tắc Unicode tổng quát và cách đối chiếu hash; không lấy clean_value để cập nhật Staging. JSON đánh giá latest ban đầu đã bị ghi lại bởi lần sau; `initial_oracle_observation.json` ghi rõ quan sát từ console của phiên, không phải bản sao byte của JSON cũ. Các lần đánh giá từ đây có file UTC riêng để giữ lịch sử.

Một lượt xác minh Raw đầy đủ dừng vì script nghiệm thu chưa truyền content_sha gốc cho helper T08. Đã khởi tạo từ hash nguồn đã xác minh trong audit.RawFile và chạy lại đủ 16 bảng. Bản lần đầu và nguyên nhân được giữ tại `acceptance_raw_helper_first_attempt.json`; không thay đổi Transform hoặc phục hồi Raw trong bước sửa verifier.

## Model kỹ thuật và file thay đổi

Ngoài 16 `stg_*` ở bảng trên, các model sau phục vụ riêng T09; không phải Fact/Dimension/Mart:

- `audit.dq_impact`
- `audit.dq_issue`
- `quarantine.rejected_rows`
- `transform.nrm_areas`
- `transform.nrm_cities`
- `transform.nrm_courier_trips`
- `transform.nrm_delivery_tasks`
- `transform.nrm_employees`
- `transform.nrm_employee_shifts`
- `transform.nrm_hubs`
- `transform.nrm_hub_daily_capacity`
- `transform.nrm_hub_events`
- `transform.nrm_pickup_tasks`
- `transform.nrm_return_tasks`
- `transform.nrm_services`
- `transform.nrm_shipments`
- `transform.nrm_sort_tasks`
- `transform.nrm_transfer_tasks`
- `transform.nrm_trip_stops`
- `transform.dq_activity_context`
- `transform.dq_areas`
- `transform.dq_business`
- `transform.dq_cities`
- `transform.dq_courier_trips`
- `transform.dq_delivery_tasks`
- `transform.dq_employees`
- `transform.dq_employee_shifts`
- `transform.dq_hubs`
- `transform.dq_hub_daily_capacity`
- `transform.dq_hub_events`
- `transform.dq_pickup_tasks`
- `transform.dq_return_tasks`
- `transform.dq_services`
- `transform.dq_shipments`
- `transform.dq_sort_tasks`
- `transform.dq_task_links`
- `transform.dq_transfer_tasks`
- `transform.dq_trip_stops`
- `transform.dq_visit_context`

File mới:

- `dbt/v3_1/macros/snapshot.sql`
- `dbt/v3_1/models/_sources.yml`
- `dbt/v3_1/models/audit/dq_impact.sql`
- `dbt/v3_1/models/audit/dq_issue.sql`
- `dbt/v3_1/models/audit/rejected_rows.sql`
- `dbt/v3_1/models/normalize/nrm_areas.sql`
- `dbt/v3_1/models/normalize/nrm_cities.sql`
- `dbt/v3_1/models/normalize/nrm_courier_trips.sql`
- `dbt/v3_1/models/normalize/nrm_delivery_tasks.sql`
- `dbt/v3_1/models/normalize/nrm_employee_shifts.sql`
- `dbt/v3_1/models/normalize/nrm_employees.sql`
- `dbt/v3_1/models/normalize/nrm_hub_daily_capacity.sql`
- `dbt/v3_1/models/normalize/nrm_hub_events.sql`
- `dbt/v3_1/models/normalize/nrm_hubs.sql`
- `dbt/v3_1/models/normalize/nrm_pickup_tasks.sql`
- `dbt/v3_1/models/normalize/nrm_return_tasks.sql`
- `dbt/v3_1/models/normalize/nrm_services.sql`
- `dbt/v3_1/models/normalize/nrm_shipments.sql`
- `dbt/v3_1/models/normalize/nrm_sort_tasks.sql`
- `dbt/v3_1/models/normalize/nrm_transfer_tasks.sql`
- `dbt/v3_1/models/normalize/nrm_trip_stops.sql`
- `dbt/v3_1/models/quality/dq_activity_context.sql`
- `dbt/v3_1/models/quality/dq_areas.sql`
- `dbt/v3_1/models/quality/dq_business.sql`
- `dbt/v3_1/models/quality/dq_cities.sql`
- `dbt/v3_1/models/quality/dq_courier_trips.sql`
- `dbt/v3_1/models/quality/dq_delivery_tasks.sql`
- `dbt/v3_1/models/quality/dq_employee_shifts.sql`
- `dbt/v3_1/models/quality/dq_employees.sql`
- `dbt/v3_1/models/quality/dq_hub_daily_capacity.sql`
- `dbt/v3_1/models/quality/dq_hub_events.sql`
- `dbt/v3_1/models/quality/dq_hubs.sql`
- `dbt/v3_1/models/quality/dq_pickup_tasks.sql`
- `dbt/v3_1/models/quality/dq_return_tasks.sql`
- `dbt/v3_1/models/quality/dq_services.sql`
- `dbt/v3_1/models/quality/dq_shipments.sql`
- `dbt/v3_1/models/quality/dq_sort_tasks.sql`
- `dbt/v3_1/models/quality/dq_task_links.sql`
- `dbt/v3_1/models/quality/dq_transfer_tasks.sql`
- `dbt/v3_1/models/quality/dq_trip_stops.sql`
- `dbt/v3_1/models/quality/dq_visit_context.sql`
- `dbt/v3_1/models/staging/stg_areas.sql`
- `dbt/v3_1/models/staging/stg_cities.sql`
- `dbt/v3_1/models/staging/stg_courier_trips.sql`
- `dbt/v3_1/models/staging/stg_delivery_tasks.sql`
- `dbt/v3_1/models/staging/stg_employee_shifts.sql`
- `dbt/v3_1/models/staging/stg_employees.sql`
- `dbt/v3_1/models/staging/stg_hub_daily_capacity.sql`
- `dbt/v3_1/models/staging/stg_hub_events.sql`
- `dbt/v3_1/models/staging/stg_hubs.sql`
- `dbt/v3_1/models/staging/stg_pickup_tasks.sql`
- `dbt/v3_1/models/staging/stg_return_tasks.sql`
- `dbt/v3_1/models/staging/stg_services.sql`
- `dbt/v3_1/models/staging/stg_shipments.sql`
- `dbt/v3_1/models/staging/stg_sort_tasks.sql`
- `dbt/v3_1/models/staging/stg_transfer_tasks.sql`
- `dbt/v3_1/models/staging/stg_trip_stops.sql`
- `dbt/v3_1/tests/t09_area_name_unicode.sql`
- `dbt/v3_1/tests/t09_audit_unique.sql`
- `dbt/v3_1/tests/t09_conflict_fixture.sql`
- `dbt/v3_1/tests/t09_disposition_unique.sql`
- `dbt/v3_1/tests/t09_explicit_date_formats.sql`
- `dbt/v3_1/tests/t09_future_ready.sql`
- `dbt/v3_1/tests/t09_grain_areas.sql`
- `dbt/v3_1/tests/t09_grain_cities.sql`
- `dbt/v3_1/tests/t09_grain_courier_trips.sql`
- `dbt/v3_1/tests/t09_grain_delivery_tasks.sql`
- `dbt/v3_1/tests/t09_grain_employee_shifts.sql`
- `dbt/v3_1/tests/t09_grain_employees.sql`
- `dbt/v3_1/tests/t09_grain_hub_daily_capacity.sql`
- `dbt/v3_1/tests/t09_grain_hub_events.sql`
- `dbt/v3_1/tests/t09_grain_hubs.sql`
- `dbt/v3_1/tests/t09_grain_pickup_tasks.sql`
- `dbt/v3_1/tests/t09_grain_return_tasks.sql`
- `dbt/v3_1/tests/t09_grain_services.sql`
- `dbt/v3_1/tests/t09_grain_shipments.sql`
- `dbt/v3_1/tests/t09_grain_sort_tasks.sql`
- `dbt/v3_1/tests/t09_grain_transfer_tasks.sql`
- `dbt/v3_1/tests/t09_grain_trip_stops.sql`
- `dbt/v3_1/tests/t09_impact_scope.sql`
- `dbt/v3_1/tests/t09_null_semantics.sql`
- `dbt/v3_1/tests/t09_reconcile_areas.sql`
- `dbt/v3_1/tests/t09_reconcile_cities.sql`
- `dbt/v3_1/tests/t09_reconcile_courier_trips.sql`
- `dbt/v3_1/tests/t09_reconcile_delivery_tasks.sql`
- `dbt/v3_1/tests/t09_reconcile_employee_shifts.sql`
- `dbt/v3_1/tests/t09_reconcile_employees.sql`
- `dbt/v3_1/tests/t09_reconcile_hub_daily_capacity.sql`
- `dbt/v3_1/tests/t09_reconcile_hub_events.sql`
- `dbt/v3_1/tests/t09_reconcile_hubs.sql`
- `dbt/v3_1/tests/t09_reconcile_pickup_tasks.sql`
- `dbt/v3_1/tests/t09_reconcile_return_tasks.sql`
- `dbt/v3_1/tests/t09_reconcile_services.sql`
- `dbt/v3_1/tests/t09_reconcile_shipments.sql`
- `dbt/v3_1/tests/t09_reconcile_sort_tasks.sql`
- `dbt/v3_1/tests/t09_reconcile_transfer_tasks.sql`
- `dbt/v3_1/tests/t09_reconcile_trip_stops.sql`
- `dbt/v3_1/tests/t09_safe_fields.sql`
- `dbt/v3_1/tests/t09_snapshot_areas.sql`
- `dbt/v3_1/tests/t09_snapshot_cities.sql`
- `dbt/v3_1/tests/t09_snapshot_courier_trips.sql`
- `dbt/v3_1/tests/t09_snapshot_delivery_tasks.sql`
- `dbt/v3_1/tests/t09_snapshot_employee_shifts.sql`
- `dbt/v3_1/tests/t09_snapshot_employees.sql`
- `dbt/v3_1/tests/t09_snapshot_hub_daily_capacity.sql`
- `dbt/v3_1/tests/t09_snapshot_hub_events.sql`
- `dbt/v3_1/tests/t09_snapshot_hubs.sql`
- `dbt/v3_1/tests/t09_snapshot_pickup_tasks.sql`
- `dbt/v3_1/tests/t09_snapshot_return_tasks.sql`
- `dbt/v3_1/tests/t09_snapshot_services.sql`
- `dbt/v3_1/tests/t09_snapshot_shipments.sql`
- `dbt/v3_1/tests/t09_snapshot_sort_tasks.sql`
- `dbt/v3_1/tests/t09_snapshot_transfer_tasks.sql`
- `dbt/v3_1/tests/t09_snapshot_trip_stops.sql`
- `dbt/v3_1/tests/t09_types.sql`
- `docs/v3_1/T09_EVIDENCE_SUMMARY.json`
- `docs/v3_1/T09_STAGING_REPORT.md`
- `scripts/v31/accept_t09.py`
- `scripts/v31/evaluate_t09_oracle.py`
- `scripts/v31/finalize_t09.py`
- `scripts/v31/generate_staging.py`
- `scripts/v31/generate_staging_business.py`
- `scripts/v31/generate_staging_impact.py`
- `scripts/v31/generate_staging_tests.py`
- `scripts/v31/replay_t09.py`
- `scripts/v31/run_staging.py`
- `scripts/v31/staging_contract.py`
- `scripts/v31/t09_reconcile_sql.py`
- `scripts/v31/t09_snapshot.py`
- `scripts/v31/t09_support.py`
- `scripts/v31/update_t09_context.py`
- `scripts/v31/verify_t09_scenarios.py`
- `sql/v3_1/T09_Audit.sql`
- `sql/v3_1/T09_Reconcile.sql`

File cập nhật:

- `docs/v3_1/ExpressCourierDW_v3_1_CONTEXT_UPDATED.md`
- `docs/v3_1/ExpressCourierDW_v3_1_TASKS_UPDATED.md`

Log, manifest, run_results, checkpoint và kết quả kiểm thử chi tiết nằm trong `logs/t09/` đã được Git ignore. JSON summary mang theo kết quả máy đọc được. Hash file trong JSON và baseline được kiểm tra riêng; không sửa các công việc có sẵn.

## Chạy lại và truy vấn nghiệm thu

```powershell
$env:PYTHONUTF8='1'
.\.venv-dbt\Scripts\python.exe -B scripts/v31/run_staging.py
.\.venv\Scripts\python.exe -B scripts/v31/accept_t09.py --verify-raw
.\.venv\Scripts\python.exe -B scripts/v31/verify_t09_scenarios.py
# Chỉ sau khi Transform thành công:
.\.venv\Scripts\python.exe -B scripts/v31/evaluate_t09_oracle.py --compare-reference
```

Dùng `sql/v3_1/T09_Reconcile.sql` để kiểm tra publication và đối soát đủ 16 bảng. Mẫu nguyên tắc:

```sql
SELECT source_table,error_code,COUNT_BIG(*) issue_count,
       COUNT(DISTINCT _raw_row_id) affected_records
FROM audit.dq_issue GROUP BY source_table,error_code;
-- Raw đếm với UUID của TransformRun, không lấy active độc lập từng bảng.
-- Raw = retained + duplicate + quarantined; kiểm tra _run_id của đủ 16 bảng.
```

## Giới hạn và bàn giao

- Phạm vi ảnh hưởng dùng ngày ca/cohort và IN còn tin cậy; thiếu mốc thì mở rộng cả kỳ, không rõ kho thì mở rộng các kho có thể liên quan. T10 phải áp cờ đúng Measure và không coi mất OUT là OPEN.
- dbt rebuild Staging từng bảng. Reader phải yêu cầu publication SUCCESS và cùng _run_id ở đủ 16 bảng; không đọc kết quả dở dang hoặc đã thất bại.
- Raw được so toàn bộ trường/metadata với CSV sau Transform. Bảo toàn legacy được kiểm tra bằng catalog/cột/khóa/FK/số dòng; chưa hash toàn bộ nội dung từng dòng legacy.
- Ledger giữ khóa issue theo snapshot/processing version; bảng dbt hiện hành thay thế lượt trước. Không có dọn lịch sử tự động.
- Sysadmin có thể tự bỏ qua guard ứng dụng; giữ nguyên Windows Authentication cục bộ có mã hóa từ T07.
- Chỉ đo Raw/Staging/bảng kỹ thuật. Fact/Dimension/Mart/web và nghiệm thu KPI toàn pipeline thuộc T10 trở đi, chưa triển khai.

T09 DONE không có nghĩa đã phục hồi mọi ô mất dữ liệu hoặc đã nghiệm thu KPI DW. T10 vẫn TODO, chưa bắt đầu.
