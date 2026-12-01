# Hợp đồng Web ↔ Data Mart (T06)

T11 tạo 9 view đúng schema và tên. Không đổi date basis hoặc grain. Cột city của Giao nhận dùng receiver_city_id/name (hoặc receiver_area_city_id/name, backend có alias rõ vai trò). Không dùng city_id chung mơ hồ. Các cột số được đăng ký ngữ nghĩa riêng. Các cột ngày là INT YYYYMMDD, chỉ ngày quan sát. Các nhãn join từ Dimension, không thêm quan hệ ở frontend.

## `mart_delivery.v_shipment_cohort_daily`
- Người dùng: Trưởng phòng giao nhận
- Câu hỏi: Q1–Q2: Khu vực nào nhiều đơn, giao trễ, giao lại? Q3: tổng lưu kho mỗi đơn?
- Ngày: Ngày tạo đơn; kết quả đến cutoff
- Grain: order_date_key, sender_area_key, receiver_area_key, service_key
- Filters bắt buộc: receiver_city_id, sender_area_key, receiver_area_key, service_key
- Cột nghiệp vụ bắt buộc: Không thêm ngoài grain/measure/filter.
- Measure cơ sở: shipment_count, delivered_count, returned_count, closed_shipment_count, sla_eligible_count, on_time_count, late_delivery_count, sla_unknown_count, attempted_shipment_count, retried_shipment_count, delivery_lead_time_minutes, delivery_lead_time_valid_count, total_dwell_minutes, total_dwell_valid_shipment_count
- Nhãn gợi ý (nếu có phải đúng vai trò): receiver_city_name, sender_area_name, sender_area_id, receiver_area_name, receiver_area_id, service_name

| KPI | Công thức / kiểu tổng hợp | Đơn vị |
|---|---|---|
| Số vận đơn (`shipment_count`) | sum: shipment_count | đơn |
| Đã giao (`delivered_count`) | sum: delivered_count | đơn |
| Hoàn hàng (`returned_count`) | sum: returned_count | đơn |
| Giao đúng hạn (`on_time_rate`) | 100 × SUM(on_time_count) / SUM(sla_eligible_count) | % |
| Giao trễ (`late_rate`) | 100 × SUM(late_delivery_count) / SUM(sla_eligible_count) | % |
| Độ phủ SLA (`sla_coverage`) | 100 × SUM(sla_eligible_count) / SUM(delivered_count) | % |
| Giao lại (`retry_rate`) | 100 × SUM(retried_shipment_count) / SUM(attempted_shipment_count) | % |
| Hoàn hàng (`return_rate`) | 100 × SUM(returned_count) / SUM(closed_shipment_count) | % |
| Thời gian giao TB (`lead_time`) | 1 × SUM(delivery_lead_time_minutes) / SUM(delivery_lead_time_valid_count) | phút |
| Tổng lưu kho TB mỗi đơn (`shipment_dwell`) | 1 × SUM(total_dwell_minutes) / SUM(total_dwell_valid_shipment_count) | phút |
| Tỷ trọng dịch vụ (`service_share`) | share: shipment_count | % |

## `mart_delivery.v_delivery_attempt_cohort_daily`
- Người dùng: Trưởng phòng giao nhận
- Câu hỏi: Q2: Vì sao giao thất bại?
- Ngày: Ngày tạo đơn
- Grain: order_date_key, sender_area_key, receiver_area_key, service_key, task_state_key
- Filters bắt buộc: receiver_city_id, sender_area_key, receiver_area_key, service_key
- Cột nghiệp vụ bắt buộc: failure_reason
- Measure cơ sở: delivery_request_count, delivery_attempt_count, success_attempt_count, failed_attempt_count
- Nhãn gợi ý (nếu có phải đúng vai trò): receiver_city_name, sender_area_name, sender_area_id, receiver_area_name, receiver_area_id, service_name

| KPI | Công thức / kiểu tổng hợp | Đơn vị |
|---|---|---|
| Số lần giao (`delivery_attempt_count`) | sum: delivery_attempt_count | lượt |
| Lần giao thất bại (`failed_attempt_count`) | sum: failed_attempt_count | lượt |
| Tỷ lệ giao thất bại (`failure_rate`) | 100 × SUM(failed_attempt_count) / SUM(delivery_attempt_count) | % |
| Cơ cấu lý do thất bại (`failure_reason_share`) | share: failed_attempt_count | % |

## `mart_hub.v_hub_visit_daily`
- Người dùng: Quản lý kho
- Câu hỏi: Q3: Kiện nằm kho bao lâu và công đoạn nào chờ lâu nhất?
- Ngày: Ngày xuất kho của lượt đã đóng
- Grain: out_date_key, hub_key, visit_type_key
- Filters bắt buộc: city_id, hub_key, visit_type_key
- Cột nghiệp vụ bắt buộc: Không thêm ngoài grain/measure/filter.
- Measure cơ sở: closed_visit_count, dwell_minutes, valid_dwell_visit_count, sort_wait_minutes, valid_sort_wait_count, sorting_minutes, valid_sorting_count, outbound_wait_minutes, valid_outbound_wait_count, no_sort_wait_minutes, valid_no_sort_wait_count, full_sort_visit_count, full_sort_dwell_minutes, full_sort_wait_minutes, full_sorting_minutes, full_sort_outbound_wait_minutes
- Nhãn gợi ý (nếu có phải đúng vai trò): city_name, hub_name, hub_id, visit_type_code

| KPI | Công thức / kiểu tổng hợp | Đơn vị |
|---|---|---|
| Lượt đã xuất (`closed_visit_count`) | sum: closed_visit_count | lượt |
| Lưu kho TB (`avg_dwell`) | 1 × SUM(dwell_minutes) / SUM(valid_dwell_visit_count) | phút |
| Chờ phân loại TB (`avg_sort_wait`) | 1 × SUM(sort_wait_minutes) / SUM(valid_sort_wait_count) | phút |
| Phân loại TB (`avg_sort`) | 1 × SUM(sorting_minutes) / SUM(valid_sorting_count) | phút |
| Chờ xuất TB (`avg_outbound_wait`) | 1 × SUM(outbound_wait_minutes) / SUM(valid_outbound_wait_count) | phút |
| Chờ xuất không phân loại TB (`avg_no_sort`) | 1 × SUM(no_sort_wait_minutes) / SUM(valid_no_sort_wait_count) | phút |
| Tỷ trọng chờ phân loại (`sort_wait_share`) | 100 × SUM(full_sort_wait_minutes) / SUM(full_sort_dwell_minutes) | % |
| Tỷ trọng phân loại (`sorting_share`) | 100 × SUM(full_sorting_minutes) / SUM(full_sort_dwell_minutes) | % |
| Tỷ trọng chờ xuất (`outbound_share`) | 100 × SUM(full_sort_outbound_wait_minutes) / SUM(full_sort_dwell_minutes) | % |

## `mart_hub.v_hub_daily`
- Người dùng: Quản lý kho
- Câu hỏi: Q4a/b: Kho nào đạt giới hạn? Tồn cuối ngày và hàng chờ xuất biến động ra sao?
- Ngày: Ngày quan sát kho
- Grain: date_key, hub_key
- Filters bắt buộc: city_id, hub_key
- Cột nghiệp vụ bắt buộc: Không thêm ngoài grain/measure/filter.
- Measure cơ sở: sort_capacity_count, sort_requested_count, sorted_count, unsorted_opening_count, unsorted_eod_count, sort_ready_new_count, sort_ready_opening_count, sort_ready_eod_count, capacity_reached_flag, valid_capacity_day_count, inbound_count, outbound_count, opening_inventory_count, closing_inventory_count, sorted_waiting_outbound_count, no_sort_inventory_count, unknown_inventory_state_count, inventory_valid_day_count, sort_balance_valid_day_count, sort_ready_balance_valid_day_count
- Nhãn gợi ý (nếu có phải đúng vai trò): city_name, hub_name, hub_id

| KPI | Công thức / kiểu tổng hợp | Đơn vị |
|---|---|---|
| Nhập kho (`inbound_count`) | sum: inbound_count | kiện |
| Xuất kho (`outbound_count`) | sum: outbound_count | kiện |
| Đã phân loại (`sorted_count`) | sum: sorted_count | kiện |
| Sử dụng công suất (`utilization`) | 100 × SUM(sorted_count) / SUM(sort_capacity_count); valid_capacity_day_count = 1 | % |
| Ngày-kho đạt giới hạn (`capacity_reached_rate`) | 100 × SUM(capacity_reached_flag) / SUM(valid_capacity_day_count); valid_capacity_day_count = 1 | % |
| Tồn cuối kỳ (`closing_inventory`) | last: closing_inventory_count; inventory_valid_day_count = 1 | kiện |
| Tồn đầu kỳ (`opening_inventory`) | first: opening_inventory_count; inventory_valid_day_count = 1 | kiện |
| Tồn cao nhất theo ngày (`max_inventory`) | daily_max: closing_inventory_count; inventory_valid_day_count = 1 | kiện |
| Tồn TB theo ngày (`avg_inventory`) | daily_avg: closing_inventory_count; inventory_valid_day_count = 1 | kiện |
| Chưa phân loại cuối kỳ (`unsorted_eod`) | last: unsorted_eod_count; sort_balance_valid_day_count = 1 | kiện |
| Đã phân loại chờ xuất cuối kỳ (`sorted_waiting`) | last: sorted_waiting_outbound_count; inventory_valid_day_count = 1 | kiện |
| Đáp ứng nhu cầu vật lý (`physical_response`) | boundary_ratio: sorted_count; sort_balance_valid_day_count = 1; opening=unsorted_opening_count; new=sort_requested_count | % |
| Đáp ứng nhu cầu ready (`ready_response`) | boundary_ratio: sorted_count; sort_ready_balance_valid_day_count = 1; opening=sort_ready_opening_count; new=sort_ready_new_count | % |

## `mart_transfer.v_transfer_flow_daily`
- Người dùng: Điều phối trung chuyển
- Câu hỏi: Q4c: Luồng nội thành nào nhiều kiện nhất?
- Ngày: Ngày đến kho
- Grain: completed_date_key, from_hub_key, to_hub_key, transfer_direction
- Filters bắt buộc: city_id, from_hub_key, to_hub_key, transfer_direction
- Cột nghiệp vụ bắt buộc: Không thêm ngoài grain/measure/filter.
- Measure cơ sở: transfer_count, transfer_minutes, valid_transfer_duration_count
- Nhãn gợi ý (nếu có phải đúng vai trò): city_name, from_hub_name, to_hub_name

| KPI | Công thức / kiểu tổng hợp | Đơn vị |
|---|---|---|
| Kiện trung chuyển (`transfer_count`) | sum: transfer_count | kiện |
| Thời gian chuyển TB (kịch bản cố định) (`avg_transfer`) | 1 × SUM(transfer_minutes) / SUM(valid_transfer_duration_count) | phút |

## `mart_transfer.v_transfer_wait_daily`
- Người dùng: Điều phối trung chuyển
- Câu hỏi: Q4c: Kiện chờ từ ready tới khởi hành bao lâu?
- Ngày: Ngày khởi hành kiện
- Grain: departed_date_key, from_hub_key, to_hub_key, transfer_direction
- Filters bắt buộc: city_id, from_hub_key, to_hub_key, transfer_direction
- Cột nghiệp vụ bắt buộc: Không thêm ngoài grain/measure/filter.
- Measure cơ sở: departed_transfer_count, transfer_wait_minutes, valid_wait_count
- Nhãn gợi ý (nếu có phải đúng vai trò): city_name, from_hub_name, to_hub_name

| KPI | Công thức / kiểu tổng hợp | Đơn vị |
|---|---|---|
| Kiện đã khởi hành (`departed_transfer_count`) | sum: departed_transfer_count | kiện |
| Chờ trung chuyển TB (`avg_wait`) | 1 × SUM(transfer_wait_minutes) / SUM(valid_wait_count) | phút |

## `mart_transfer.v_transfer_trip_daily`
- Người dùng: Điều phối trung chuyển
- Câu hỏi: Q4c: Chuyến có tận dụng sức chở không?
- Ngày: Ngày bắt đầu chuyến
- Grain: trip_start_date_key, from_hub_key, to_hub_key
- Filters bắt buộc: city_id, from_hub_key, to_hub_key
- Cột nghiệp vụ bắt buộc: Không thêm ngoài grain/measure/filter.
- Measure cơ sở: transfer_trip_count, trip_duration_minutes, valid_trip_duration_count, loaded_known_trip_count, loaded_known_parcel_count, valid_load_trip_count, valid_loaded_parcel_count, valid_parcel_capacity_count
- Nhãn gợi ý (nếu có phải đúng vai trò): city_name, from_hub_name, to_hub_name

| KPI | Công thức / kiểu tổng hợp | Đơn vị |
|---|---|---|
| Số chuyến trung chuyển (`transfer_trip_count`) | sum: transfer_trip_count | chuyến |
| Kiện TB/chuyến (`avg_loaded`) | 1 × SUM(loaded_known_parcel_count) / SUM(loaded_known_trip_count) | kiện |
| Lấp đầy sức chở (`fill_rate`) | 100 × SUM(valid_loaded_parcel_count) / SUM(valid_parcel_capacity_count) | % |
| Độ phủ sức chở (`load_coverage`) | 100 × SUM(valid_load_trip_count) / SUM(transfer_trip_count) | % |

## `mart_staff.v_workload_daily`
- Người dùng: Quản lý nhân sự / kế hoạch
- Câu hỏi: Q5: Tuần nào cao điểm theo vai trò? So với cùng kỳ năm trước?
- Ngày: Ngày ready / hoàn thành / snapshot backlog
- Grain: date_key, hub_key, role_key
- Filters bắt buộc: city_id, hub_key, role_key
- Cột nghiệp vụ bắt buộc: role_code
- Measure cơ sở: new_ready_task_count, completed_task_count, opening_backlog_count, closing_backlog_count, workload_balance_valid_flag
- Nhãn gợi ý (nếu có phải đúng vai trò): city_name, hub_name, hub_id, role_code

| KPI | Công thức / kiểu tổng hợp | Đơn vị |
|---|---|---|
| Nhiệm vụ mới ready (`new_ready_task_count`) | sum: new_ready_task_count | lượt |
| Nhiệm vụ hoàn thành (`completed_task_count`) | sum: completed_task_count | lượt |
| Tồn nhiệm vụ đầu kỳ (`opening_backlog`) | first: opening_backlog_count; workload_balance_valid_flag = 1 | lượt |
| Tồn nhiệm vụ cuối kỳ (`closing_backlog`) | last: closing_backlog_count; workload_balance_valid_flag = 1 | lượt |
| Nhu cầu cần xử lý (`demand`) | demand: new_ready_task_count; workload_balance_valid_flag = 1; opening=opening_backlog_count; new=new_ready_task_count | lượt |
| Đáp ứng nhu cầu (`completion_rate`) | boundary_ratio: completed_task_count; workload_balance_valid_flag = 1; opening=opening_backlog_count; new=new_ready_task_count | % |

## `mart_staff.v_staff_capacity_daily`
- Người dùng: Quản lý nhân sự / kế hoạch
- Câu hỏi: Q6: Giờ công đáp ứng nhu cầu không? Cần bố trí thêm bao nhiêu ca quy đổi?
- Ngày: Ngày ca; nhu cầu theo kỳ ready
- Grain: work_date_key, hub_key, role_key
- Filters bắt buộc: city_id, hub_key, role_key
- Cột nghiệp vụ bắt buộc: role_code
- Measure cơ sở: shift_count, worked_shift_count, absent_shift_count, planned_work_minutes, available_work_minutes, planned_shift_valid_count, available_shift_valid_count, productive_minutes, productive_shift_valid_count, standard_capacity_count, standard_capacity_valid_count, standard_tasks_per_hour, productivity_eligible_shift_count, productivity_task_count, productivity_available_minutes, excluded_shift_count, excluded_task_count, activity_eligible_shift_count, activity_productive_minutes, activity_available_minutes, sort_capacity_count, feasible_sort_capacity_count, capacity_coverage_valid_flag, transfer_trip_count, transfer_parcel_count, valid_load_trip_count, valid_loaded_parcel_count, valid_parcel_capacity_count
- Nhãn gợi ý (nếu có phải đúng vai trò): city_name, hub_name, hub_id, role_code

| KPI | Công thức / kiểu tổng hợp | Đơn vị |
|---|---|---|
| Số ca (`shift_count`) | sum: shift_count | ca |
| Giờ công khả dụng (phần xác định) (`available_hours`) | sum: available_work_minutes | giờ |
| Năng suất thực tế (`productivity`) | 60 × SUM(productivity_task_count) / SUM(productivity_available_minutes) | tác vụ/giờ |
| Tỷ lệ thời gian hoạt động (`activity_share`) | 100 × SUM(activity_productive_minutes) / SUM(activity_available_minutes) | % |
| Tỷ lệ ca vắng (`absent_rate`) | 100 × SUM(absent_shift_count) / SUM(shift_count) | % |
| Năng lực định mức (phần xác định) (`standard_capacity`) | sum: standard_capacity_count | tác vụ |
| Năng lực phân loại khả thi (phần xác định) (`feasible_sort_capacity`) | sum: feasible_sort_capacity_count | kiện |
| Lấp đầy sức chở theo ca (`transfer_fill_rate`) | 100 × SUM(valid_loaded_parcel_count) / SUM(valid_parcel_capacity_count) | % |
| Nhiệm vụ bị loại khỏi mẫu (`excluded_task_count`) | sum: excluded_task_count | lượt |
