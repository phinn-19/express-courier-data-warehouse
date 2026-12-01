# ExpressCourierDW v3.1 — T06: Đặc tả Data Mart và hợp đồng dữ liệu website

**Trạng thái:** chốt hợp đồng dữ liệu để triển khai, chưa có SQL view/API thực thi. 4 Mart logic, 9 view chính; 6 Fact/12 Dimension không đổi. T03–T05 trong cùng bộ hồ sơ là căn cứ. Kết nối Render và hợp đồng API chi tiết chốt ở T13–T14.

## 1. Bốn Data Mart logic, chín view báo cáo

| Mart logic | Đối tượng | View | Q |
|---|---|---|---|
| Giao nhận | Trưởng phòng giao nhận | mart_delivery.v_shipment_cohort_daily; v_delivery_attempt_cohort_daily | Q1,Q2; Q3 tổng mỗi đơn |
| Kho | Quản lý kho | mart_hub.v_hub_visit_daily; v_hub_daily | Q3,Q4a,Q4b |
| Trung chuyển | Điều phối trung chuyển | mart_transfer.v_transfer_flow_daily; v_transfer_wait_daily; v_transfer_trip_daily | Q4c |
| Nhân sự và kế hoạch | Quản lý nhân sự/vận hành | mart_staff.v_workload_daily; v_staff_capacity_daily | Q5,Q6 |

Một Mart là nhóm dữ liệu phục vụ quyết định, không đồng nhất với một bảng. 9 view chính xuất phát từ grain/đồng hồ khác nhau, không phải 9 Fact mới. Dùng SQL view trên schema dw ở giai đoạn đầu, chỉ cân nhắc vật hóa khi đo hiệu năng thực tế. View xuất các số đo cơ sở/cộng được hoặc snapshot có ngày rõ; KPI phụ thuộc phạm vi chọn được tính ở truy vấn SQL/API phía server, không tính lại từ raw ở frontend. Các phép tổng hợp kỳ, coverage và điều kiện lọc phải được kiểm thử. Có thể dùng view nội bộ trợ giúp, không làm tăng số Data Mart nghiệp vụ.

## 2. Quy ước dùng chung

- Phạm vi lịch sử: [2024-01-01 00:00, 2026-01-01 00:00); giờ địa phương Việt Nam. API `date_from` bao gồm, `date_to_exclusive` không bao gồm. Ngày vai trò phải được ghi trong metadata; không áp ngày tạo đơn lên số chuyến hoặc tồn kho. `date_key` join dim_date, chỉ ngày thật `is_observed_day=1`. Ngày -1/-2 và 2026 không xuất hiện trong trục thời gian lịch sử; báo coverage ngoài trục riêng. Cutoff của snapshot vòng đời là cuối 2025, không phải trạng thái as-of tại ngày người dùng lọc cohort.
- Khóa địa lý/nhân viên là surrogate, kèm mã/tên từ Dim để trình bày. API filter theo key/mã hợp lệ, tham số hóa SQL. Không có bộ lọc toàn cục tự áp vào tất cả Mart. City lấy từ Dim đúng vai trò. Q1/Q2 theo thành phố của khu vực nhận mặc định (nội thành); kho theo kho hiện tại/nguồn, ghi nhãn. Không coi luồng OD là GPS.
- Tỷ lệ hiển thị % = 100 × SUM tử/SUM mẫu cùng tập; mẫu NULL hoặc 0 → NULL, UI "Không đủ dữ liệu/Không áp dụng", không 0%. Không lấy trung bình tỷ lệ hoặc trung bình của trung bình. Counts thuộc nghiệp vụ không áp dụng =0, không xác định=NULL; cờ coverage 0/1 theo T05. Thời lượng phút, giờ = phút/60; SQL dùng DECIMAL, không integer division; không làm tròn trước tổng hợp.
- Mỗi view có unique grain kiểm thử; tổng hợp từng Fact riêng trước khi kết hợp. Không nối chi tiết Fact-FACT theo shipment_id/trip_id/shift_id nếu làm nhân bản số đo. Liên kết shift_id chỉ để quy nhiệm vụ về ca trước khi aggregate. View đọc dw, không dùng reference_clean. Không dùng CSV raw trực tiếp làm nguồn dashboard.
- Coverage: mỗi endpoint trả `data_as_of`, `date_basis`, `coverage_status` (COMPLETE/PARTIAL/NOT_APPLICABLE), số bản ghi hợp lệ/tổng có thể xác định, số bản ghi không phân kỳ/không xác định và lý do. Các lỗi không thể gán ngày/kho phải báo ở phạm vi rộng nhất có thể liên quan, không giả vờ rằng tập lọc đầy đủ. Nếu KPI cần đầy đủ cân đối (tồn, backlog, shortage) mà chưa đủ dữ liệu, trả NULL và cảnh báo; số phần biết được chỉ được gọi là subtotal. Tỷ lệ trên mẫu hợp lệ như SLA/elapsed có thể công bố kèm mẫu số và coverage, không coi là tỷ lệ toàn bộ.
- Báo cáo kỳ liền mạch: mở đầu = snapshot ngày đầu; đóng = snapshot ngày cuối; không SUM stock/backlog qua ngày. Nhóm nhiều kho phải đủ coverage từng kho/ngày, không bỏ qua kho lỗi rồi gọi tổng thành phố. Week dùng iso_year+iso_week; so đúng cùng tuần, nếu tuần thiếu hoặc năm trước không có tuần tương ứng trả N/A; giữ filter giống nhau. Không coi không có dữ liệu là 0 trừ khi scaffold và nguồn đầy đủ chứng minh không phát sinh.

## 3. Mart Giao nhận

### 3.1 mart_delivery.v_shipment_cohort_daily

- Grain: order_date_key × sender_area_key × receiver_area_key × service_key. Nguồn fact_shipment_lifecycle; không join các lần giao hoặc lượt kho chi tiết.
- Cột khóa: order_date_key, sender_area_key, receiver_area_key, service_key; nhãn full_date, sender_area_id/name, receiver_area_id/name, city_id/name theo vai trò, service_name.
- Measure đầu ra (SUM từ Fact): shipment_count, delivered_count, returned_count, closed_shipment_count, sla_eligible_count, on_time_count, late_delivery_count, sla_unknown_count, attempted_shipment_count, retried_shipment_count, delivery_lead_time_minutes, delivery_lead_time_valid_count, total_dwell_minutes, total_dwell_valid_shipment_count.
- Query Q1: nhóm theo nơi gửi/nơi nhận/cặp gửi-nhận có hướng, thời gian, dịch vụ. Chênh lệch = hiện tại−cùng kỳ, tăng trưởng = chênh lệch/cùng kỳ. Tỷ trọng dịch vụ mẫu số là tất cả dịch vụ trong phạm vi thời gian/khu vực (bỏ riêng điều kiện service để tính mẫu; ghi nhãn). Không dùng distinct trip cho nhu cầu.
- Query Q2: late/sla_eligible, on_time/sla_eligible, SLA coverage=eligible/delivered, retried/attempted, returned/closed. Thời gian giao trung bình=SUM(lead_time)/SUM(valid_count). Các trạng thái chưa kết thúc hoặc không rõ không được tự gộp vào đã hoàn. Phân tích nhóm đơn tạo trong kỳ, kết quả ghi nhận đến cutoff.
- Q3 bổ sung tổng thời gian lưu kho mỗi vận đơn đã đóng đủ chuỗi = SUM(total_dwell_minutes)/SUM(total_dwell_valid_shipment_count); không lọc theo một kho cụ thể rồi gọi đây là thời gian tại kho đó.
- Bộ lọc: ngày tạo, thành phố, khu vực gửi, khu vực nhận, dịch vụ. Không có bộ lọc nhân viên/chuyến/lý do thất bại cho tỷ lệ vận đơn.

### 3.2 mart_delivery.v_delivery_attempt_cohort_daily

- Grain: order_date_key × sender_area_key × receiver_area_key × service_key × task_state_key. Nguồn fact_task chỉ DELIVERY, kể cả request chưa thực hiện; dim_task_state cho outcome và failure_reason. Không tính RETURN là lần giao người nhận.
- Cột khóa như grain; task_status, delivery_outcome, failure_reason. Measure: delivery_request_count, delivery_attempt_count, success_attempt_count, failed_attempt_count. Trường trạng thái không xác định phải giữ riêng; thiếu ngày tạo không gán vào ngày giả.
- KPI: SUM(failed)/SUM(attempts); cơ cấu lý do = failed theo lý do/tất cả failed trong cùng phạm vi, kể cả lý do Unknown; mẫu không bị lọc riêng theo lý do. Không JOIN view này vào view 3.1 để SUM các measure vận đơn. Hai biểu đồ dùng hai truy vấn, chia sẻ bộ lọc hợp lệ. Không lọc trạng thái/kết quả rồi tính tỷ lệ thất bại trên tập bị cắt; lý do chỉ dùng làm nhóm hoặc drill-down hiển thị.
- Bộ lọc chung với 3.1: ngày tạo, thành phố, khu vực gửi/nhận, dịch vụ. Không hỗ trợ thời điểm giao thực tế trên view cohort; nếu cần sản lượng giao theo ngày kết quả, query riêng trên Fact, không đổi ngầm date_basis.

## 4. Mart Kho (4.1–4.2) và Mart Trung chuyển (4.3–4.5)

### 4.1 mart_hub.v_hub_visit_daily

- Grain: out_date_key × hub_key × visit_type_key, lượt đã xuất xác nhận, ngày OUT quan sát. Nguồn fact_hub_visit.
- Cột: out_date_key, hub_key, hub_id/name, city_id/name, visit_type_key/code, requires_sorting; closed_visit_count, dwell_minutes, valid_dwell_visit_count, sort_wait_minutes, valid_sort_wait_count, sorting_minutes, valid_sorting_count, outbound_wait_minutes, valid_outbound_wait_count, no_sort_wait_minutes, valid_no_sort_wait_count, full_sort_visit_count.
- Bổ sung bốn tổng có điều kiện chỉ trên full_sort_visit_count=1: full_sort_dwell_minutes, full_sort_wait_minutes, full_sorting_minutes, full_sort_outbound_wait_minutes. Để tỷ trọng mỗi công đoạn = SUM(full_stage)/SUM(full_sort_dwell); 3 tỷ trọng cộng 100% khi mẫu dương, kiểm tra cân bằng trước làm tròn. Trung bình từng công đoạn lấy tổng tương ứng/cờ hợp lệ. No-sort không được đưa 0 vào thời gian phân loại.
- Bộ lọc: ngày xuất kho, thành phố, kho, loại lượt. Nhãn bắt buộc: "Thời gian của các lượt đã xuất kho trong kỳ", không diễn giải là số giờ phân loại thực hiện trong ngày. Không lọc service/employee. Lượt mở theo dõi riêng bằng truy vấn fact_hub_visit state_at_cutoff + elapsed_open_minutes (as_of cutoff), không trộn vào TB đã xuất. Lượt không rõ vị trí báo coverage riêng. Tổng lưu kho theo đơn dùng view 3.1, ngày tạo và population khác.

### 4.2 mart_hub.v_hub_daily

- Grain: date_key × hub_key; nguồn fact_hub_daily join dim_date/dim_hub. Giữ đủ 2.924 dòng kỳ vọng khi dữ liệu đầy đủ (4×731), kể cả ngày không phát sinh.
- Cột: date_key, full_date, hub_key, hub_id/name, city_id/name; sort_capacity_count, sort_requested_count, sorted_count, unsorted_opening_count, unsorted_eod_count, sort_ready_new_count, sort_ready_opening_count, sort_ready_eod_count, capacity_reached_flag, valid_capacity_day_count, inbound_count, outbound_count, opening_inventory_count, closing_inventory_count, sorted_waiting_outbound_count, no_sort_inventory_count, unknown_inventory_state_count, inventory_valid_day_count, sort_balance_valid_day_count, sort_ready_balance_valid_day_count.
- Q4a: utilization=SUM(sorted)/SUM(capacity) trên cùng valid_capacity_day; tỷ lệ đạt giới hạn=SUM(flag)/SUM(valid_capacity_day); nếu vượt cứng kiểm thử lỗi. Đáp ứng nhu cầu vật lý kỳ=SUM(sorted)/(unsorted_opening ngày đầu+SUM(sort_requested)), đáp ứng nhu cầu ready kỳ=SUM(sorted)/(sort_ready_opening ngày đầu+SUM(sort_ready_new)). Hai mẫu khác nhau, không cộng demand theo ngày. Nếu thiếu coverage tương ứng, không công bố tỷ lệ đáp ứng đầy đủ. Không khẳng định công suất cao gây tồn.
- Q4b: tồn ngày, cơ cấu tồn tại cuối ngày, inbound/outbound theo kỳ, tồn đầu/cuối kỳ theo biên. Max toàn thành phố = MAX theo ngày của tổng các kho ngày đó. TB toàn thành phố = AVG các tổng tồn ngày đủ coverage, báo số ngày đủ dữ liệu. Tồn unknown-state chỉ khi biết còn kho; nếu unknown-presence thì tổng chính thức NULL cho ngày/kho ảnh hưởng. Không ép 3 nhóm thành tổng khi có nhóm unknown-state.
- Bộ lọc: ngày quan sát, thành phố, kho. Không hỗ trợ dịch vụ, khu vực gửi/nhận, nhân viên. Không gọi công suất phân loại là sức chứa kho.

### 4.3 mart_transfer.v_transfer_flow_daily

- Grain: completed_date_key × operational_hub_key × transfer_to_hub_key × transfer_direction (FORWARD/RETURN/UNKNOWN). Chỉ task TRANSFER hoàn thành xác nhận, date_basis=ngày đến kho. Nguồn fact_task + dim_task_state.
- Cột: completed_date_key, from_hub_key, to_hub_key, from/to hub name, city_id/name, transfer_direction, transfer_count, transfer_minutes, valid_transfer_duration_count. Tổng thời gian chuyển hiện cố định 55 phút/lượt hợp lệ; không xếp hạng tốc độ tuyến.
- KPI: khối lượng theo chiều địa lý, theo loại kiện, TB vận chuyển mô tả (nếu cần). Bộ lọc ngày đến, thành phố, kho nguồn, kho đích, FORWARD/RETURN. Không xuất sức chở và không đếm chuyến từ đây.

### 4.4 mart_transfer.v_transfer_wait_daily

- Grain: departed_date_key × operational_hub_key × transfer_to_hub_key × transfer_direction. Task TRANSFER đã khởi hành, thời gian chờ ready→departed. Nguồn fact_task.
- Cột: departed_date_key, from_hub_key, to_hub_key, nhãn kho/thành phố, transfer_direction, departed_transfer_count (đếm xác nhận đã khởi hành và có ngày hợp lệ), transfer_wait_minutes, valid_wait_count. KPI TB chờ=SUM(wait)/SUM(valid_wait). Các lượt đã ready còn chờ tới cutoff: query riêng fact_task (transfer_open_wait_minutes), không trộn vào TB đã khởi hành.
- Bộ lọc: ngày khởi hành, thành phố, kho nguồn/đích, FORWARD/RETURN. Trên cùng màn hình Q4c ghi rõ ngày flow=arrived, wait=departed; khác nhau ở biên kỳ, không giả vờ cùng population.

### 4.5 mart_transfer.v_transfer_trip_daily

- Grain: trip_start_date_key × base_hub_key × destination_hub_key; fact_courier_trip chỉ TRANSFER. Mỗi trip_id đóng góp một lần.
- Cột: trip_start_date_key, from_hub_key, to_hub_key, nhãn kho/thành phố; transfer_trip_count, trip_duration_minutes, valid_trip_duration_count; loaded_known_trip_count (count có loaded xác định), loaded_known_parcel_count (SUM loaded trên tập đó), valid_load_trip_count, valid_loaded_parcel_count, valid_parcel_capacity_count (hai SUM chỉ trên valid_load_trip_count=1).
- KPI: số chuyến; kiện TB/chuyến=loaded_known_parcel_count/loaded_known_trip_count; fill rate=valid_loaded_parcel_count/valid_parcel_capacity_count; coverage=valid_load_trip_count/transfer_trip_count. Không lấy SUM capacity trên tất cả chuyến làm mẫu nếu tử loại chuyến lỗi. Một chuyến chứa cả kiện đi/hoàn vẫn một chuyến, giới hạn một lần. Q4c không lọc FORWARD/RETURN cho KPI chuyến, có thể chỉ lọc trên hai view kiện.
- Bộ lọc ngày bắt đầu chuyến, thành phố, kho nguồn/đích. Không filter dịch vụ/khu vực giao nhận/loại kiện. Q4c trang chung có khoảng ngày và kho chung; áp filter direction chỉ cho biểu đồ kiện, UI ghi rõ.

## 5. Mart Nhân sự và Kế hoạch

### 5.1 mart_staff.v_workload_daily

- Grain: date_key × operational_hub_key × role_key (4 vai trò). Scaffold đủ ngày/kho/vai trò hợp lệ trong phạm vi; không coi thiếu dữ liệu là ngày 0. Dùng fact_task với ready_at_effective, completed_at; không dùng trạng thái hiện tại để áp ngược. RETURN và DELIVERY cùng role DELIVERY, nhưng mỗi nhiệm vụ một lần.
- Cột: date_key, iso_year, iso_week, is_full_observed_week, hub_key, city_id/name, role_key/code; new_ready_task_count, completed_task_count, opening_backlog_count, closing_backlog_count, workload_balance_valid_flag. Có thể cung cấp requested_task_count theo requested_date để đối chiếu, không gọi nó là ready. Backlog chỉ task đã ready chưa hoàn thành, future-ready 2026 không tính vào 2025. Nhiệm vụ hoàn thành với ngày lỗi không tự thành backlog; coverage phải xác định phạm vi bị ảnh hưởng.
- Công thức kỳ: new=SUM(new), completed=SUM(completed), opening=lấy snapshot tại ngày đầu, closing=lấy snapshot tại ngày cuối, demand=opening+new, kiểm tra closing=demand−completed khi đủ dữ liệu và không hủy. Không SUM backlog/demand từng ngày. Tỷ lệ xử lý completed/demand; cao điểm và YoY theo new_ready, cùng ISO year/week và bộ lọc, đánh dấu tuần thiếu. Nếu kỳ so sánh không có dữ liệu hoặc 0, growth NULL.
- Bộ lọc ngày, thành phố, kho, vai trò. Không lọc khu vực/service/nhân viên: năng lực không có phân bổ giờ theo các thuộc tính đó. Không tự điều chuyển nhân sự giữa nhóm. Không cộng nhiệm vụ thành số vận đơn.

### 5.2 mart_staff.v_staff_capacity_daily

- Grain: work_date_key × hub_key × role_key. Aggregate ca từ fact_employee_shift trước; nhiệm vụ hoàn thành quy về shift_id đã đối soát, aggregate riêng về shift_id trước khi gắn vào ca; không join chi tiết task với trip. Aggregate workload view 5.1 và hub_daily về grain tương ứng trước khi ghép theo ngày/kho/vai trò; hub capacity chỉ có giá trị trên SORT, không nhân sang các vai trò. Nguồn chuyến khi cần bổ sung KPI TRANSFER, theo shift_date_key và base hub/role; không cộng duration chuyến lần nữa vào productive_minutes.
- Cột khóa: work_date_key, iso_year, iso_week, hub_key, city_id/name, role_key/code. Cột ca: shift_count, worked_shift_count, absent_shift_count, planned_work_minutes, available_work_minutes, planned_shift_valid_count, available_shift_valid_count, productive_minutes, productive_shift_valid_count, standard_capacity_count, standard_capacity_valid_count, standard_tasks_per_hour (tham số; chỉ khi cùng định mức, không SUM).
- Cặp số đo năng suất cùng tập: productivity_eligible_shift_count, productivity_task_count, productivity_available_minutes (ca WORKED có giờ dương và linkage đầy đủ); excluded_shift_count, excluded_task_count (trong phạm vi xác định được); activity_eligible_shift_count, activity_productive_minutes, activity_available_minutes (cùng tập ca có productive và available hợp lệ). Ca không có việc vẫn vào tập năng suất nếu xác nhận đủ link. Ca lỗi giờ có 30 task không đưa 30 vào tử. Ca OFF/ABSENT có 0 giờ không đưa vào năng suất; vẫn tính kế hoạch. Năng suất = 60×SUM(productivity_task_count)/SUM(productivity_available_minutes); activity share=SUM(activity_productive_minutes)/SUM(activity_available_minutes).
- Cột giới hạn: sort_capacity_count (chỉ SORT), feasible_sort_capacity_count = MIN(standard_capacity_count, sort_capacity_count) từng kho/ngày trên dữ liệu đủ, NULL nếu thiếu; capacity_coverage_valid_flag. Các trường thuộc TRANSFER: transfer_trip_count, transfer_parcel_count, valid_load_trip_count, valid_loaded_parcel_count, valid_parcel_capacity_count (theo ca/chuyến xác định, không theo arrival date của kiện). Không có standard_capacity/shortage TRANSFER. Chỉ số khối lượng trung chuyển theo ca có thể khác Q4c theo ngày đến, ghi nhãn.
- Khi query Q6 cho một kỳ, tính demand=opening+new từ view workload tại kỳ, không SUM daily demand; available_hours=SUM(available_work_minutes)/60, standard_capacity=SUM(standard_capacity_count) nếu đủ ca/rate; requirement_hours=demand/rate (cùng một rate hợp lệ trong nhóm), shortage_hours=MAX(0, requirement−available), additional_shifts=CEILING(shortage/8) theo giả định ca 8h. Nếu nhóm thiếu coverage hoặc rate không đồng nhất thì trả NULL, không tự lấy rate trung bình. Đối với SORT, feasible_capacity=SUM(feasible_sort_capacity_count theo từng ngày/kho), feasible_gap=MAX(0,demand−feasible_capacity); standard_gap và feasible_gap khác nhau. Thiếu giờ theo định mức không đồng nghĩa số giờ tăng ca khả thi nếu kho đã chạm giới hạn; không khẳng định tuyển số người chính xác. Không bù trừ dư/thiếu giữa các kho/vai trò; nếu roll-up thì tính gap từng kho/vai trò/kỳ trước, không cộng gap của ngày có backlog lặp; ca quy đổi là ước tính. Định mức là kế hoạch, không kiểm tra vượt định mức là lỗi; công suất kho cứng vẫn là test. Chỉ tiêu khả thi là ước lượng tổng kỳ, chưa mô phỏng chính xác thời điểm việc đến và ca sẵn sàng.
- Bộ lọc ngày ca, thành phố, kho, vai trò. Không lọc khu vực/service; nếu drill-down nhân viên thì chỉ các chỉ tiêu giờ/hoạt động/năng suất cùng tập ca, không phân bổ nhu cầu kho hay shortage cho từng người. T06 chưa yêu cầu drill-down nhân viên.

## 6. Hợp đồng API và dashboard (chưa chốt framework)

| Màn hình / endpoint logic | Dữ liệu | Mốc ngày | Bộ lọc |
|---|---|---|---|
| delivery/demand | 3.1 | order_date | city, sender, receiver, service |
| delivery/quality | 3.1,3.2, query riêng | order_date | city, sender, receiver, service |
| hub/dwell | 4.1 | out_date | city, hub, visit_type |
| hub/inventory-capacity | 4.2 | ngày kho | city, hub |
| transfer/operations | 4.3–4.5 | arrive / depart / trip_start ghi rõ từng series | city, from_hub, to_hub; direction chỉ biểu đồ kiện |
| staff/workload | 5.1 | ready/completion và snapshot | city, hub, role |
| staff/capacity | 5.1,5.2 | kỳ nhu cầu và ngày ca | city, hub, role |

Mỗi response có rows hoặc series, units, filter_applied, date_basis, period, data_as_of, coverage; KPI NULL kèm lý do. Bộ lọc không hỗ trợ phải bị từ chối/ẩn, không im lặng bỏ qua. Frontend chỉ vẽ và định dạng, không đọc raw, không tự tính KPI khác SQL. Tổ chức 4 mục dashboard theo Mart với 7 nhóm phân tích (Kho có truy vấn bổ sung Q3 tổng theo vận đơn từ view 3.1, nhãn ngày tạo và bộ lọc riêng), không bắt buộc một endpoint = một route vật lý; framework chưa chốt.

## 7. Kiểm thử bắt buộc cho T11–T12 và T15

| Kiểm thử | Kỳ vọng |
|---|---|
| Grain view | UNIQUE đúng cặp/tổ hợp khai báo, không tăng dòng do JOIN |
| Q1 | tổng theo area pair = tổng vận đơn đủ khu vực; Unknown báo riêng; YoY mẫu 0/thiếu → NULL |
| Q2 | eligible=on_time+late; 70 đúng,20 trễ,10 thiếu → 22.22%, coverage 90%; attempt thành công + thất bại = attempts xác định |
| Q3 | full-sort dwell = tổng ba công đoạn, cùng tập; lượt no-sort duration không tham gia TB sort; nhiều visit không tính đường đi |
| Q4a | 100/100 công suất =100%, 100/150 nhu cầu=66.67%; physical vs ready khác khi TRANSFER_IN chưa tới ngày được sort |
| Q4b | tổng stock tại cùng ngày; city max không SUM max kho; unknown-presence làm stock không xác định, không ép 0 |
| Q4c | clean 773 mixed trips không đếm lặp; 119.294 chuyến toàn nguồn có linkage, không duplicate parcel và không vượt limit (đối soát clean đã chạy riêng); Raw sau ETL cần test lại; giới hạn và loaded cùng tập |
| Q5 | 33 DELIVERY+9 RETURN+5 TRANSFER ready 2026 không tính nhu cầu 2025; các tuần 1000/1200 new và 200 carry → new 2200, không 2400; ISO year/week chính xác |
| Q6 | 30 tasks ca lỗi không vào tử nếu giờ ca bị loại; OFF/ABSENT đúng; SORT min từng ngày/kho; rate không phải trần; TRANSFER shortage NULL; không bù trừ nhóm |
| Filter/API | tồn kho không filter service, sức chở không filter FORWARD/RETURN, role capacity không filter khu vực; date_basis rõ; special dates không lên trục |
| Tái chạy | PK/FK enabled/trusted, unique grain; view đọc dw mới sau commit; chạy lại không nhân bản; kết quả API đối soát SQL với cùng filter |

Các con số ví dụ trên là test case hoặc baseline clean, không phải kết quả KPI chính thức. Chưa có số liệu sau ETL.

## 8. Bàn giao triển khai

- API chi tiết (JSON, kiểu dữ liệu, NULL, lỗi filter, phân trang và giới hạn) được chốt T13–T14, trước khi viết frontend/backend tích hợp. 9 view chính không cản trở truy vấn SQL bổ sung cho Q3 tổng thời gian mỗi vận đơn hoặc lượt mở tại cutoff; các truy vấn này thuộc hợp đồng nghiệm thu, không được bỏ vì không có view riêng.

- T04–T06 đã chốt thiết kế. Codex bắt đầu audit read-only T07; chỉ thay đổi dự án sau khi kiểm tra hiện trạng và thống nhất kế hoạch triển khai. Người triển khai phải đọc T04_FINAL_SPEC, T05_DESIGN_REVISED, T06_MART_CONTRACT, CONTEXT và TASKS; bản mới ưu tiên quy tắc hiệu chỉnh, nếu xung đột còn sót phải nêu ra và hỏi, không tự ý quyết định.
- T07: kiểm tra repo hiện tại, Git branch/backup, môi trường Python/dbt/SQL Server, cấu hình database mới, xác minh quyền và schema. Không sửa folder SQL data bằng tay. T08–T12 mới triển khai Raw→staging→transform→DDL/load DW→Mart→test. Giao Codex theo đợt, không chạy mù hết. Render/DB kết nối chưa quyết định; T13 xử lý sau khi xác minh nguồn SQL thực tế, không mở SQL Server máy cá nhân trực tiếp ra Internet.
- T06 là đặc tả, không tuyên bố 9 view đã tồn tại, không có PK/FK thực tế hoặc website chạy. Không mở rộng phạm vi vận chuyển liên tỉnh, không thêm dim_city/SCD2 hoặc định mức trung chuyển giả.
