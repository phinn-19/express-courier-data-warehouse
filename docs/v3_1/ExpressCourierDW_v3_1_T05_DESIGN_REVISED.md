# ExpressCourierDW v3.1 — T05: Đặc tả mô hình chiều

**Trạng thái:** chốt thiết kế để triển khai; chưa tạo SQL/dbt, chưa có PK/FK thực tế. Giữ 6 Fact, 12 Dimension; 4 Mart logic/9 view theo T06. T03–T04 trong cùng bộ hồ sơ là căn cứ.

## 1. Quy trình → grain → Fact

| Fact | Loại | Mỗi dòng | Khóa nghiệp vụ UNIQUE | Q |
|---|---|---|---|---|
| fact_shipment_lifecycle | Accumulating snapshot | Một vận đơn (kể cả chưa kết thúc) | shipment_id | Q1,Q2,Q3 |
| fact_task | Accumulating snapshot | Một yêu cầu thao tác trên một kiện, từ ready đến kết quả (5 loại) | task_type_key + source_task_id | Q2,Q4c,Q5,Q6; nguồn Q4a/b |
| fact_hub_visit | Accumulating snapshot | Một lượt lưu kho (kể cả mở) | visit_id | Q3; nguồn Q4a/b |
| fact_hub_daily | Periodic snapshot | Một kho trong một ngày lịch | hub_key + date_key | Q4a,Q4b,Q6 |
| fact_courier_trip | Transaction fact | Một chuyến thực hiện | trip_id | Q4c,Q6 |
| fact_employee_shift | Periodic snapshot theo lịch ca | Một ca ghi nhận của một nhân viên, kể cả OFF/ABSENT | shift_id; kiểm thử một bản ghi/người/ngày riêng theo kịch bản v3.1, không đặt UNIQUE cặp này | Q6 |

Chọn 6 Fact thay vì tách 5 Fact nhiệm vụ vì yêu cầu cùng grain một công việc trên một kiện, cùng lifecycle và dùng chung các số đo demand/ready/completion. Các số đo dành riêng cho giao/chuyển phải lọc đúng loại; Measure đếm không áp dụng = 0, thời lượng không áp dụng = NULL. Không gộp chuyến (nhiều kiện), lượt kho hay ca vào grain nhiệm vụ. Có thể tách các view chuyên biệt delivery/transfer từ fact_task nếu cần, không phải tạo Fact vật lý trùng grain. Không bắt buộc 1 Fact = 1 câu hỏi. Các snapshot vòng đời có thể được tái dựng toàn bộ tại mốc chốt trong bài tập, chưa tuyên bố đã có cập nhật incremental.

## 2. Dimension và quy ước khóa

Tất cả PK là INT NOT NULL (date_key là INT YYYYMMDD; các khóa khác surrogate INT ổn định). Cột mã nguồn không phải FK vật lý thay cho surrogate. Hai sentinel -1 Unknown/không xác định và -2 Not Applicable/chưa phát sinh phù hợp ngữ cảnh, không dùng -2 để che dữ liệu lỗi. Timestamp thực tế NULL nếu chưa xảy ra/không hợp lệ, kèm trạng thái chất lượng. ID nguồn VARCHAR đủ dài (ví dụ 64), tiếng Việt NVARCHAR (ví dụ 200), timestamp DATETIME2(0), phút DECIMAL(18,4), đếm/cờ INT (cờ 0/1 khi xác định), tiền BIGINT, kg DECIMAL(12,3), năng lực quy đổi DECIMAL(18,4). Khi tổng hợp khối lượng lớn dùng SUM(CAST(... AS BIGINT/DECIMAL)). Khóa nghiệp vụ của mỗi dimension có UNIQUE (bao gồm tổ hợp mã của dim_task_state); sentinel có mã riêng. Các tên bảng/cột dưới đây là schema đích dự kiến, không tuyên bố đã có trong SQL.

| Dimension | PK | Mã nghiệp vụ/thuộc tính | Nguồn |
|---|---|---|---|
| dim_date | date_key | full_date, day, month, quarter, calendar_year, iso_year, iso_week, week_start, is_full_observed_week, is_observed_day | lịch sinh, 2024–2026 (mở rộng nếu cần); ngày quan sát chỉ 2024–2025 |
| dim_hub | hub_key | hub_id, hub_name, city_id, city_name | hubs+ cities |
| dim_area | area_key | area_id, area_name, city_id, city_name, assigned_hub_id/name | areas+hubs+cities |
| dim_service | service_key | service_id, service_name, sla_hours, pickup_target_hours | services |
| dim_employee | employee_key | employee_id, contract_type, hire_date, home_hub_id, declared_role | employees |
| dim_role | role_key | role_code PICKUP/SORT/DELIVERY/TRANSFER | employees+employee_shifts, danh mục quy ước |
| dim_task_type | task_type_key | task_type_code PICKUP/SORT/DELIVERY/RETURN/TRANSFER | 5 nguồn nhiệm vụ |
| dim_task_state | task_state_key | task_status, delivery_outcome, failure_reason, return_reason, transfer_direction | tổ hợp phân loại đã chuẩn hóa từ nhiệm vụ; Unknown/N/A riêng cho thuộc tính |
| dim_shipment_status | shipment_status_key | status_code DELIVERED/RETURNED/OPEN/UNKNOWN; không suy từ thiếu mốc | tổng hợp trạng thái nguồn |
| dim_visit_type | visit_type_key | visit_type_code, requires_sorting | hub_events; INITIAL/TRANSFER_IN cần sort, RETRY/RETURN_STAGING/RETURN_AT_ORIGIN không |
| dim_trip_type | trip_type_key | trip_type_code PICKUP/DELIVERY/TRANSFER | courier_trips |
| dim_shift_status | shift_status_key | shift_status_code WORKED/OFF/ABSENT/UNKNOWN | employee_shifts |

12 Dimension là lựa chọn thiết kế, không yêu cầu cô bắt buộc số lượng. Thành phố và kho phụ trách là thuộc tính phân cấp được chuẩn hóa từ danh mục chung rồi phi chuẩn hóa trong dim_area/dim_hub; không cần dim_city riêng hay FK dây chuyền giữa Dim cho các Q hiện tại. Bộ lọc thành phố dùng city_id đồng nhất từ các Dim có vai trò tương ứng; ca/nhiệm vụ dùng kho thực hiện, vận đơn dùng kho/khu vực gửi-nhận. Không lấy hub phụ trách hiện tại thay cho hub giao dịch. dim_role phản ánh vai trò của nhiệm vụ/ca, không chỉ vai trò hiện tại của employee. dim_task_state là dimension phân loại nhỏ (junk dimension); không sinh tích Descartes mọi tổ hợp, chỉ mã hóa tổ hợp hợp lệ/Unknown/N/A; giữ riêng outcome với failure_reason, direction không phải chiều địa lý. SCD Type 0 cho lịch/danh mục mã cố định, Type 1 cho danh mục tĩnh của kịch bản; chưa có nhu cầu/lịch sử thay đổi để tuyên bố SCD2. Định mức ca và công suất ngày nằm ở Fact, không ghi đè lịch sử bằng thuộc tính hiện hành.

Khóa ổn định: ngày YYYYMMDD; các mã khác dùng mapping persistently assigned (IDENTITY + UNIQUE business key, hoặc bảng mapping persistent); rebuild Fact tra cùng mapping, không ROW_NUMBER mỗi lần khi danh mục có thể thay đổi. Mọi FK Dim NOT NULL; no cascading delete. Các ID shipment_id/trip_id/visit_id/shift_id/stop_id nguồn dùng như degenerate identifier để truy vết, không tự tạo FK Fact→Fact hoặc join trực tiếp các grain để tổng hợp. Kiểm tra liên hệ nguồn trong staging/test. Dim có N/A và Unknown; không tự coi N/A là một nghiệp vụ thật.

### Quy ước dim_date và bộ lọc

Hai dòng -1 Unknown và -2 N/A/chưa phát sinh có full_date, day, month, quarter, calendar_year, iso_year, iso_week, week_start = NULL; is_observed_day=0, is_full_observed_week=0. DDL CHECK cho ngày thật key=YYYYMMDD, ngày đặc biệt chỉ -1/-2 và thuộc tính lịch NULL; UNIQUE filtered index full_date WHERE full_date IS NOT NULL (SQL Server UNIQUE thông thường không cho hai NULL). Các ngày thật 2026 hợp lệ nhưng is_observed_day=0. Lọc theo vai trò ngày và is_observed_day=1 khi lập báo cáo 2024–2025, báo riêng các dòng Unknown và ngoài kỳ, không ánh xạ thành ngày giả. -2 chỉ dùng khi có căn cứ chưa phát sinh/không áp dụng; -1 khi mốc bị lỗi.

## 3. Đặc tả Fact (tách KHÓA / THUỘC TÍNH / MEASURES theo yêu cầu kiểu Northwind)

Ký hiệu `*_date_key` FK→dim_date, `*_hub_key` FK→dim_hub, `*_area_key` FK→dim_area; mọi FK khác tham chiếu dimension cùng tên. `DD` là định danh nghiệp vụ suy biến, không phải Measure. Tất cả Measure có định nghĩa ở T04 revised. Cờ đủ điều kiện tính thời lượng/coverage là NOT NULL 0/1: 1 đủ căn cứ, 0 không áp dụng hoặc thiếu/lỗi; quality_status phân biệt hai lý do. Measure đếm điều kiện: 0 khi xác nhận không thỏa điều kiện (kể cả khác loại), NULL khi điều kiện không xác định; không đổi NULL thành 0. Thời lượng không áp dụng hoặc lỗi NULL, 0 chỉ khi đo được 0 hoặc ca OFF/ABSENT theo quy ước. Các cờ trạng thái nghiệp vụ khác cờ coverage: có thể NULL nếu trạng thái không xác định. Tổng từ SUM bỏ NULL phải gắn coverage; không coi tổng quan sát được là tổng đầy đủ. Tỷ lệ không lưu trên mỗi dòng Fact.

### 3.1 fact_shipment_lifecycle

**Grain:** một vận đơn có định danh hợp lệ. Nguồn `shipments` + kết quả đã tổng hợp về shipment_id từ pickup/delivery/return, hub visit đã ghép đúng visit_id; dùng dữ liệu staging (không dùng reference_clean).

| Khóa | Vai trò |
|---|---|
| shipment_key | PK |
| order_date_key, pickup_date_key, delivered_date_key, returned_date_key, closed_date_key, promised_date_key | FK Date theo vai trò |
| sender_area_key, receiver_area_key | FK Area |
| origin_hub_key, destination_hub_key | FK Hub |
| service_key, shipment_status_key | FK Service, Shipment Status |
| shipment_id | DD, UNIQUE |

Thuộc tính: created_at, promised_delivery_at, picked_at, delivered_at, returned_at, closed_at; quality flags; as_of cutoff. Không có employee_key: một đơn qua nhiều người. Các mốc thực hiện không phát sinh dùng N/A, lỗi dùng Unknown. Promised date có thể ngoài kỳ quan sát.

| Measure | Công thức/đơn vị |
|---|---|
| shipment_count | 1/đơn |
| delivered_count, returned_count, closed_shipment_count | cờ đã xác nhận giao, hoàn, kết thúc; loại trừ giao và hoàn |
| sla_eligible_count, on_time_count, late_delivery_count, sla_unknown_count | cờ đủ mốc SLA, đúng hạn, trễ, không đánh giá được trong nhóm đã giao; on_time+late=eligible |
| attempted_shipment_count, retried_shipment_count | cờ >=1 hoặc >=2 lần có kết quả xác nhận (attempt_no>=2 xác nhận giao lại) |
| delivery_lead_time_minutes, delivery_lead_time_valid_count | delivered_at−created_at, cờ hợp lệ |
| total_dwell_minutes, total_dwell_valid_shipment_count | tổng OUT−IN tất cả lượt của vận đơn đã đóng và có thể đối soát chuỗi lượt đầy đủ; cờ hợp lệ; không dùng tổng phần biết được làm tổng toàn đơn |

Mọi số đếm là đơn, SUM. Thời lượng phút SUM trên mẫu hợp lệ. Q1 theo order_date; Q2 cùng cohort order_date và kết quả tới cutoff; công bố độ bao phủ và kỳ quan sát. Q3 trung bình mỗi vận đơn dùng total_dwell_minutes/valid_shipment_count; phân tích chi tiết từng kho dùng fact_hub_visit, không gán tổng lưu kho toàn đơn vào một kho. Không đưa cước/COD vào Fact hiện tại vì không có câu hỏi tài chính; nguồn vẫn giữ.

### 3.2 fact_task

**Grain:** một yêu cầu thao tác trên một kiện. UNION ALL 5 bảng staging sau chuẩn hóa kiểu và định danh; role DELIVERY gồm DELIVERY và RETURN, không tính RETURN là lần giao cho người nhận. Định danh duy nhất là cặp loại nhiệm vụ + mã nguồn, không dựa shipment_id.

| Khóa | Vai trò |
|---|---|
| task_key | PK |
| task_type_key, task_state_key, role_key | FK Task Type, Task State, Role |
| order_date_key, requested_date_key, ready_date_key, completed_date_key, departed_date_key | FK Date; order để lọc Q2 cùng cohort |
| operational_hub_key, transfer_to_hub_key | FK Hub; operational_hub là hub_id hoặc from_hub_id; đích chỉ TRANSFER |
| sender_area_key, receiver_area_key, service_key | FK lấy theo shipment đã đối soát |
| employee_key | FK từ sort_tasks hoặc từ courier_trips, N/A pending, Unknown nếu đã làm nhưng thiếu mã |
| source_task_id, shipment_id, trip_id, stop_id, visit_id, from_visit_id, to_visit_id, shift_id | DD truy vết; các trường không áp dụng NULL |

Thuộc tính: requested_at, ready_at_effective, completed_at, departed_at, service_start_at/start_at khi có, attempt_no (chỉ DELIVERY), chất lượng từng mốc. task_status và outcome không đánh đồng. Completion = picked_at / end_at / outcome_at / returned_at / arrived_at tương ứng; failed delivery đã thực hiện là completed. Ready SORT tại INITIAL=requested_at; TRANSFER_IN=00:00 ngày tiếp theo (theo generator; xác minh visit_type; pending chưa ready không tính backlog). Other ready như T04: PICKUP requested_at, DELIVERY/RETURN/TRANSFER ready_at. Nếu mất mốc ready hoặc completion do lỗi thì không tự suy pending. Giữ ready/promise 2026 hợp lệ dù không báo cáo hoàn thành sau cutoff.

| Measure | Phạm vi / công thức |
|---|---|
| task_count | 1/yêu cầu, mọi loại; SUM lượt kiện-công việc |
| ready_valid_count, completion_time_valid_count, completed_task_count | cờ xác định mốc ready; cờ mốc hoàn thành hợp lệ; cờ đã thực hiện xác nhận; Q5 chỉ phân kỳ theo mốc hợp lệ |
| delivery_request_count | 1/yêu cầu DELIVERY, 0 loại khác |
| delivery_attempt_count, success_attempt_count, failed_attempt_count | cờ DELIVERY có kết quả, DELIVERED, FAILED; 0 loại khác; kiểm tra success+failed=attempt trên mẫu xác định |
| transfer_request_count, transfer_count | cờ yêu cầu TRANSFER, đã hoàn thành TRANSFER |
| transfer_wait_minutes, valid_wait_count | departed−ready, phút/cờ chỉ TRANSFER; NULL nếu không tính được |
| transfer_minutes, valid_transfer_duration_count | arrived−departed, phút/cờ chỉ TRANSFER |
| transfer_open_wait_minutes | cutoff−ready đối với TRANSFER đã ready và xác nhận chưa khởi hành, riêng với TB lượt đã thực hiện |

Q2 lấy lý do thất bại theo dim_task_state; tử/mẫu cùng order_date cohort, receiver_area/service. Q4c theo operational_hub→transfer_to_hub, FORWARD/RETURN là loại kiện, không phải hướng chuyến; khối lượng completed theo ngày đến, chờ theo ngày đi. Q5 new_ready theo ready_date; tồn tại mốc thời gian xác định từ ready_at/complete_at. `new_ready_task_count`, `opening_backlog_count`, `closing_backlog_count`, `workload_demand_count` là kết quả tổng hợp theo kỳ (T06), không lưu lặp vào mỗi task. Cờ complete không tự biến thành mốc ngày nếu timestamp hỏng. Q6 workload dùng công việc theo vai trò/kho và ngày kết quả; năng suất quy về shift_id và work_date của ca, không dùng task duration thay cho giờ chuyến. Q5–Q6 chỉ lọc kho/vai trò, không thêm operational_area_key; nếu mở rộng sau này, pickup/return dùng khu vực gửi, delivery khu vực nhận, sort N/A, transfer kho nguồn/đích. Không suy năng lực theo khu vực từ ca cấp kho.

### 3.3 fact_hub_visit

**Grain:** một visit_id (không phải mỗi event_id). Nguồn hub_events + sort_tasks trên cùng visit_id; đối soát shipment_id/hub_id/visit_type, chỉ ghép IN/OUT/SORT_START/SORT_END thuộc lượt này.

| Khóa | Vai trò |
|---|---|
| hub_visit_key | PK |
| hub_key, visit_type_key | FK Hub, Visit Type |
| in_date_key, sort_start_date_key, sort_end_date_key, out_date_key | FK Date |
| shipment_id, visit_id, sort_task_id | DD (visit_id UNIQUE) |

Thuộc tính: in_at, sort_start_at, sort_end_at, out_at, state_at_cutoff, quality flags. Nếu IN/OUT không đối soát được, trạng thái UNKNOWN, không mặc định OPEN. Không cần FK courier vì một lượt có nhiều hoạt động khác nhau.

| Measure | Định nghĩa |
|---|---|
| visit_count, closed_visit_count, open_visit_count | cờ lượt, đã xuất, còn lưu xác nhận |
| dwell_minutes, valid_dwell_visit_count | OUT−IN, phút/cờ |
| sort_wait_minutes, valid_sort_wait_count | SORT_START−IN, phút/cờ |
| sorting_minutes, valid_sorting_count | SORT_END−SORT_START, phút/cờ |
| outbound_wait_minutes, valid_outbound_wait_count | OUT−SORT_END, phút/cờ |
| no_sort_wait_minutes, valid_no_sort_wait_count | OUT−IN chỉ lượt không cần sort, phút/cờ |
| full_sort_visit_count | cờ đủ cả 4 mốc theo thứ tự cho lượt cần phân loại |
| elapsed_open_minutes | cutoff−IN chỉ lượt mở xác nhận, phút |

Mỗi TB dùng SUM phút/SUM cờ tương ứng; no-sort không đưa 0 vào TB phân loại. Tỷ trọng 3 công đoạn lọc cùng full_sort_visit_count=1 rồi tính tổng từng khoảng/tổng dwell. Test trên mốc hợp lệ: IN≤SORT_START≤SORT_END≤OUT, dwell = sort_wait + sorting + outbound_wait; kiểm tra với timestamp/giây trước làm tròn phút. No-sort: dwell=no_sort_wait, ba thời lượng sort NULL. Không bắt buộc tổng thời gian trên các tập hợp lệ khác nhau phải bằng nhau. Nhóm theo OUT cho lượt đã hoàn tất; từng công đoạn có thể theo ngày hoàn thành, ghi nhãn. Fact giữ mỗi lượt riêng, cho phép tổng theo shipment sau khi đối soát đầy đủ. Trạng thái còn kho tại từng ngày tính từ timestamp lịch sử, không dùng state_at_cutoff áp ngược.

### 3.4 fact_hub_daily

**Grain:** hub_key × date_key. Tạo đủ 4 kho × 731 ngày = 2.924 dòng kỳ vọng cho giai đoạn quan sát, không tạo snapshot 2026. Nguồn hub_daily_capacity, stg hub events/visits/sort tasks; tổng hợp riêng đúng grain rồi ghép. Tồn được tính theo mốc [start,end), tồn đầu trước start, cuối trước end.

| Khóa | Vai trò |
|---|---|
| hub_daily_key | PK |
| hub_key, date_key | FK Hub, Date; UNIQUE cặp |

| Measure | Đơn vị / tổng hợp |
|---|---|
| sort_capacity_count, sort_requested_count, sorted_count | lượt kiện/công suất theo ngày; SUM đúng kỳ |
| sort_ready_new_count | nhiệm vụ sort mới đủ điều kiện theo ready_at_effective; SUM |
| sort_ready_opening_count, sort_ready_eod_count | backlog sort đã ready đầu/cuối ngày; bán cộng dồn |
| unsorted_opening_count, unsorted_eod_count | kiện chưa phân loại xong, bán cộng dồn |
| capacity_reached_flag, valid_capacity_day_count | ngày-kho; cờ đạt giới hạn và đủ dữ liệu, SUM; sorted>capacity là vi phạm |
| inbound_count, outbound_count | số lượt IN/OUT, SUM |
| opening_inventory_count, closing_inventory_count | kiện tại mốc đầu/cuối ngày, bán cộng dồn |
| sorted_waiting_outbound_count, no_sort_inventory_count, unknown_inventory_state_count | cơ cấu tồn cuối, bán cộng dồn |
| inventory_valid_day_count, sort_balance_valid_day_count, sort_ready_balance_valid_day_count | cờ đủ căn cứ tính tồn/cân đối phân loại (coverage) |

`sorting_demand_count` = unsorted_opening + sort_requested (nhu cầu vật lý); `sort_ready_demand_count` = sort_ready_opening + sort_ready_new (nhu cầu đã sẵn sàng); dẫn xuất, không SUM qua ngày. Hàng chưa đủ điều kiện vẫn thuộc tồn vật lý nhưng không thuộc backlog ready. Hai tỷ lệ đáp ứng ghi rõ mẫu số; tỷ lệ đáp ứng cả kỳ = sorted trong kỳ/(unsorted đầu kỳ + yêu cầu mới). Công suất sử dụng lấy SUM(sorted)/SUM(capacity) cùng tập valid_capacity_day; Q6 dùng công suất kho/ngày join với ca đã tổng hợp theo kho/ngày, không nhân capacity theo nhân viên. Tồn cuối = đầu+IN−OUT, đối chiếu với đếm visit tại mốc. Tồn cuối phân rã thành 4 nhóm của T04, Unknown chỉ khi biết còn kho mà không rõ loại. Nếu IN/OUT lỗi, xác định tập kho/ngày có khả năng bị ảnh hưởng từ mốc và quan hệ còn tin cậy; nếu không xác định được thì mở rộng phạm vi nghi ngờ, không tùy ý thu hẹp. Unknown trạng thái chỉ khi xác nhận còn kho; không xác nhận vị trí thì inventory_valid_day_count=0 và tổng tồn chính thức NULL, subtotal biết được nếu cần ghi riêng. Tương tự cờ sort_balance_valid_day_count khi chuỗi yêu cầu/hoàn thành hoặc mốc ready thiếu; nếu cần tách coverage vật lý/ready, dùng cờ `sort_ready_balance_valid_day_count`. Max tồn thành phố: SUM theo ngày rồi MAX; TB theo ngày đủ dữ liệu. Không cộng stock qua thời gian.

### 3.5 fact_courier_trip

**Grain:** một chuyến đã thực hiện. Nguồn courier_trips, trip_stops, task linkage đã kiểm tra; đếm stop theo stop_id và kiện theo nhiệm vụ thực sự gán chuyến, aggregate về trip_id trước. Không lưu một dòng cho mỗi kiện trong fact này.

| Khóa | Vai trò |
|---|---|
| trip_key | PK |
| trip_start_date_key, trip_end_date_key, shift_date_key | FK Date |
| base_hub_key, destination_hub_key | FK Hub (đích chỉ TRANSFER) |
| area_key, employee_key, role_key, trip_type_key | FK Area (N/A TRANSFER), Employee, Role, Trip Type; PICKUP/DELIVERY cùng một khu vực với mọi stop loại AREA, kiểm thử sau ETL; nếu không xác định dùng Unknown, không tự chọn một khu vực |
| trip_id, shift_id | DD (trip_id UNIQUE) |

Thuộc tính: start_at/end_at, cờ chất lượng/tập kiện đầy đủ; giờ ca gán từ shift_id nguồn đã xác minh. `trip_type` DELIVERY có thể chở cả kiện giao và hoàn, không phải tất cả thành công.

| Measure | Đơn vị / công thức |
|---|---|
| trip_count | 1/chuyến |
| transfer_trip_count | 1/chuyến TRANSFER, 0 loại khác |
| trip_duration_minutes, valid_trip_duration_count | end−start, phút/cờ |
| served_parcel_count | PICKUP/DELIVERY: số shipment_id duy nhất có công việc thực sự được phục vụ đã xác nhận (kể cả giao thất bại và hoàn); NULL với TRANSFER hoặc linkage không đầy đủ |
| loaded_parcel_count, parcel_capacity_count | TRANSFER: số kiện xác nhận chở và parcel_limit một lần/chuyến; NULL với PICKUP/DELIVERY; không dùng số kiện phục vụ làm tải tức thời |
| valid_load_trip_count | 1 chỉ với TRANSFER nếu tập kiện được xác định đầy đủ (đúng loại nhiệm vụ, trip_id, đối soát shipment và kho), limit >0 và 0 ≤ loaded ≤ limit; 0 nếu không áp dụng, thiếu liên kết hoặc vượt limit; báo lỗi vượt giới hạn mô phỏng, không mặc định thiếu link là 0 |
| stop_count | số điểm dừng xác định, NULL nếu linkage không đủ |

Q4c số kiện/chuyến chỉ dùng TRANSFER có loaded xác định; fill rate chỉ dùng valid_load_trip_count=1 cho cả loaded và capacity; không nhân sức chở theo số kiện; FORWARD/RETURN thuộc nhiệm vụ chuyển kiện, không phải Dim của chuyến. Không chia các chuyến hỗn hợp ra rồi cộng số chuyến. Q4c tuyến theo base→destination và ngày bắt đầu; Q6 giờ hoạt động theo ca, một chuyến một lần. Thời lượng trung chuyển 55 phút/100 phút chỉ là thông số mô phỏng, không xếp hạng tuyến chậm.

### 3.6 fact_employee_shift

**Grain:** một bản ghi ca nguồn (WORKED/OFF/ABSENT), khóa shift_id. Nguồn employee_shifts; tổng hợp trip duration theo shift_id (PICKUP, DELIVERY, TRANSFER) hoặc sort task duration theo shift_id (SORT), kiểm tra nằm trong ca và không chồng lấn; chỉ gộp sau khi đúng grain ca. OFF và ABSENT giữ dòng.

| Khóa | Vai trò |
|---|---|
| employee_shift_key | PK |
| work_date_key, hub_key, employee_key, role_key, shift_status_key | FK Date, Hub, Employee, Role, Shift Status |
| shift_id | DD, UNIQUE |

Thuộc tính: planned_start_at/end_at, actual_start_at/end_at, standard_tasks_per_hour (định mức tại ca, **tham số không cộng**), quality flags.

| Measure | Đơn vị / công thức |
|---|---|
| shift_count, absent_shift_count, worked_shift_count | ca, cờ SUM |
| planned_work_minutes, available_work_minutes | phút; OFF 0/0, ABSENT kế hoạch/0, WORKED thời lượng hợp lệ, lỗi NULL |
| planned_shift_valid_count, available_shift_valid_count | cờ đủ dữ liệu tính giờ (0 xác nhận cũng hợp lệ) |
| productive_minutes, productive_shift_valid_count | phút hoạt động được ghi nhận, tổng chuyến duy nhất hoặc thao tác sort; cờ đủ dữ liệu; 0 chỉ khi xác nhận không có hoạt động |
| standard_capacity_count, standard_capacity_valid_count | available_work_minutes/60 × rate, kiện quy đổi; rate thiếu/TRANSFER → NULL/cờ không đủ |

Q6 năng suất: tạo tập S các ca WORKED có available_shift_valid_count=1, available_work_minutes>0 và liên kết nhiệm vụ đầy đủ, đối soát role/hub/employee/shift_id; tổng hợp nhiệm vụ hoàn thành xác nhận theo shift_id trước, rồi LEFT JOIN về S (ca không có công việc được xác nhận = 0). Tử = tổng nhiệm vụ của S, mẫu = tổng giờ khả dụng của S; báo số ca và nhiệm vụ không nằm trong mẫu. Không loại ca lỗi khỏi mẫu mà giữ nhiệm vụ của ca đó trong tử. OFF/ABSENT vẫn nằm trong phân tích lịch và năng lực, không đưa ca 0 giờ vào tập năng suất; công việc gắn ca OFF/ABSENT là lỗi. Tỷ lệ thời gian hoạt động dùng giao tập ca có productive và available hợp lệ, không dùng mẫu riêng rẽ. Định mức chỉ là giả định kế hoạch, không phải công suất cứng; năng suất vượt định mức không phải lỗi tự động. Nhu cầu lấy từ fact_task tổng hợp theo role/hub/kỳ. Giờ cần/thiếu/ca bổ sung, min năng lực phân loại và công suất là KPI dẫn xuất ở T06, không lưu vào từng ca. MIN theo từng kho/ngày rồi SUM các ngày; tính thiếu hụt riêng vai trò/kho, không bù trừ hoặc cộng lặp backlog. Chỉ tính giờ thiếu nếu rate và coverage đủ; 8h/ca chuẩn là quy ước; TRANSFER không tính thiếu giờ/ca do không định mức. Thời gian chuyến không cộng lần nữa khi đã dùng productive_minutes trên fact_employee_shift.

## 4. Bus Matrix (Dimension dùng chung)

D = nhiều vai trò ngày; A = gửi/nhận; H = nhiều vai trò kho. X = FK dimension.

| Fact | Date | Hub | Area | Service | Employee | Role | Task Type | Task State | Shipment Status | Visit Type | Trip Type | Shift Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Shipment lifecycle | D | H | A | X | — | — | — | — | X | — | — | — |
| Task | D | H | A | X | X | X | X | X | — | — | — | — |
| Hub visit | D | X | — | — | — | — | — | — | — | X | — | — |
| Hub daily | X | X | — | — | — | — | — | — | — | — | — | — |
| Courier trip | D | H | X | — | X | X | — | — | — | — | X | — |
| Employee shift | X | X | — | — | X | X | — | — | — | — | — | X |

Không thêm Dimension vào Fact nếu không phù hợp grain. Ví dụ hub/day không có service_key hoặc employee_key, chuyến có nhiều kiện nhiều dịch vụ không gán một dịch vụ chung. Nếu sau này cần filter service trên tồn kho theo ngày, phải thiết kế grain mới, không dùng trực tiếp fact_hub_daily. Q3 theo kho và theo vận đơn đã được tách. Các Dimension city/hub/area sử dụng mã đồng nhất. Khi so sánh theo ngày, chọn đúng vai trò ngày; FK Date không tự quyết định date filter nào đúng nghiệp vụ.

## 5. Sơ đồ logic (Mermaid)

```mermaid
flowchart LR
  D[dim_date] --> S[fact_shipment_lifecycle]
  D --> T[fact_task]
  D --> V[fact_hub_visit]
  D --> H[fact_hub_daily]
  D --> R[fact_courier_trip]
  D --> C[fact_employee_shift]
  B[dim_hub] --> S & T & V & H & R & C
  A[dim_area] --> S & T & R
  SV[dim_service] --> S & T
  E[dim_employee] --> T & R & C
  RO[dim_role] --> T & R & C
  SS[dim_shipment_status] --> S
  TT[dim_task_type] --> T
  TS[dim_task_state] --> T
  VT[dim_visit_type] --> V
  RT[dim_trip_type] --> R
  CS[dim_shift_status] --> C
```

Các bảng khóa/Measure mục 3 là đặc tả hiển thị Northwind-style; sơ đồ logic trên chỉ chỉ quan hệ, không thay thế sơ đồ chi tiết cột. T16 cần hình từng Fact/nhóm star đọc được, thể hiện PK, FK, DD, MEASURES và đơn vị rõ ràng. Không vẽ FK giữa các Fact.

## 6. Truy vết Q → Fact → KPI

| Q | Fact | Cách dùng |
|---|---|---|
| Q1 | shipment | SUM shipment_count theo cặp khu vực có hướng, order_date, service; YoY cùng filter |
| Q2 | shipment; task DELIVERY | tỷ lệ vận đơn từ shipment; tỷ lệ/lý do theo lần giao từ task; cả hai cohort order_date; aggregate riêng, không join chi tiết |
| Q3 | hub_visit; shipment | lượt kho và công đoạn từ visit; tổng lưu kho một vận đơn và TB theo đơn đủ lượt từ shipment |
| Q4a | hub_daily | capacity/sorted/demand theo ngày/kho; demand kỳ dùng opening + new, không SUM daily demand |
| Q4b | hub_daily | tồn đầu/cuối và cơ cấu, max và TB đúng thời điểm |
| Q4c | task TRANSFER; courier_trip TRANSFER | lượng, chờ theo kiện, chiều địa lý từ task; số chuyến và fill từ trip, không đếm theo FORWARD/RETURN |
| Q5 | task | ready/completion, tồn tại mốc, ISO year/week; mới cho YoY, opening+new cho nhu cầu kỳ |
| Q6 | employee_shift; task; hub_daily; courier_trip | giờ/capacity theo ca, nhu cầu theo task; MIN năng lực sort/công suất mỗi kho/ngày; chuyến cho TRANSFER, không ước lượng thiếu giờ TRANSFER |

Đây là mapping đầy đủ câu hỏi đã chốt, T06 mới xác định grain của Mart và giao diện truy vấn. Không join trực tiếp task (nhiều dòng/đơn) với visit (nhiều dòng/đơn) để SUM. ETL có thể dùng join nguồn đã aggregate đúng grain để dựng Fact, không phải quan hệ phân tích Fact-Fact.

## 7. PK/FK vật lý SQL Server và cách triển khai sau

- Raw giữ chuỗi, không áp PK/FK gây mất lỗi nguồn. Staging chuẩn hóa, loại trùng xác nhận, cách ly bản ghi không có định danh hoặc mâu thuẫn; Unknown/N/A theo hợp đồng T04.
- Chốt phương án triển khai: dbt materialize staging/intermediate và các projection Fact/Dim trong schema transform, không dbt drop/recreate bảng `dw`. SQL Server DDL idempotent tạo bảng vật lý dw; script load riêng dùng transaction, XACT_ABORT ON, upsert Dim theo business key và mapping ổn định (sentinel -1/-2), load Fact qua mapping Dim. Tạo và xác minh PK/UNIQUE/FK NOT NULL, CHECK phù hợp. Không drop Dim đang được tham chiếu; full rebuild Fact trong transaction (DELETE fact rồi INSERT từ projection đã kiểm tra; không truncate bảng tham chiếu), giữ Dim/mapping ổn định; rollback nếu lỗi. Không dùng NOCHECK hay bỏ FK để qua lỗi. Mart đọc từ dw sau commit; pipeline chạy tuần tự, nếu lỗi không publish kết quả mới. Không ghi đè database v1/v2.
- dbt relationship/unique/not_null tests vẫn dùng cho staging/projection và nghiệm thu, không thay thế constraint vật lý. Chưa chạy phương án trong SQL Server, Codex phải kiểm tra môi trường và thử chạy lặp lại.
- Nghiệm thu: truy vấn sys.key_constraints, sys.foreign_keys và sys.foreign_key_columns xác nhận đủ PK, UNIQUE, FK đúng cột, FK enabled/trusted (`is_disabled=0`, `is_not_trusted=0`); chạy lại pipeline rồi kiểm tra lại, thử chèn FK sai trong transaction rollback. Test nghiệp vụ đúng grain và KPI là yêu cầu bổ sung, không được bỏ chỉ vì có constraint.
- Chưa xác minh adapter/phiên bản hay viết code ở T05; chọn materialization staging/projection phù hợp adapter, không custom materialization DW. Không giao Codex tự quyết định lại nghiệp vụ. Sau T06, giao Codex prompt triển khai theo tài liệu.

## 8. Điều kiện nghiệm thu và giới hạn

1. Mỗi Q có Fact và Measure đáp ứng; số đo có đơn vị và tập hợp lệ T04; không thêm bảng theo số lượng định trước.
2. Test sạch vs raw sau xử lý: không dùng reference_clean làm input; chênh lệch do lỗi không phục hồi được phải báo; các con số dưới đây chỉ kỳ vọng clean: shipment 183.434; task 684.254 (=183.434 pickup +238.113 sort +55.979 transfer +202.977 delivery +3.751 return); trip 119.294; shift 36.257; hub/day 2.924; visit 263.751 (đếm distinct visit_id trên sự kiện IN của reference_clean. bằng distinct toàn bộ events).
3. Test Q1 số đơn không nhân do giao lại. Q2 eligible=on_time+late; delivery completed gồm thất bại; returned chỉ xác nhận hoàn. Q3 no-sort NULL, nhiều lượt không tính thời gian vận chuyển; aggregate total_dwell chỉ đơn đủ chuỗi. Q4a sorted≤capacity, Q4b tồn không âm và cơ cấu đối soát theo thời điểm. Q4c 773 chuyến hỗn hợp không double count; thời gian chuyển cố định đã đổi câu hỏi. Q5 phân biệt ready, completion, ISO year/week, backlog không đếm lặp. Q6 OFF/ABSENT đúng, productive không nhân kiện, không lấy min sau tổng tuần, không tính shortage TRANSFER.
4. Test hồi quy bổ sung: clean có 33 DELIVERY, 9 RETURN, 5 TRANSFER ready năm 2026 (đã kiểm tra trực tiếp); tất cả giữ trong Fact nhưng không vào ready/backlog 2025. Clean 119.294 chuyến: kiểm tra trực tiếp không thiếu liên kết, không lặp shipment_id trong trip và không vượt parcel_limit; Raw cần kiểm tra lại độc lập. Test ca lỗi giờ có 30 task không vào tử năng suất; ca hợp lệ 0 task vẫn vào mẫu; test vượt định mức nhưng không vượt công suất cứng không tự động fail; test sentinel ngày không lọt biểu đồ và hai dòng NULL cùng tồn tại. Test cân bằng thời lượng visit, phân biệt sort requested/ready và backlog, UNKNOWN vị trí khác UNKNOWN trạng thái.
5. Phải xác định scope ảnh hưởng của lỗi timestamp/linkage, không dùng 0 che thiếu. Chưa chứng minh tất cả KPI sau làm sạch; chưa chạy SQL/dbt/website. Không có dữ liệu trực tiếp của doanh nghiệp thật, chưa có dự báo, không định mức trung chuyển.
6. T05 chốt thiết kế 6 Fact/12 Dim; T06 chốt 4 Mart/9 view. T07–T17 chưa triển khai. Kiểm tra clean trực tiếp: 108.345 chuyến PICKUP/DELIVERY, không thiếu area, không có stop khác area chuyến hoặc chuyến nhiều area; 36.257 bản ghi ca không trùng shift_id hoặc cặp employee_id/work_date. Sau ETL kiểm thử lại; không áp UNIQUE cặp nhân viên/ngày.
