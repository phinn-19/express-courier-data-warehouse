# ExpressCourierDW v3.1 — Đặc tả T03–T04 sau rà soát

**Trạng thái:** chốt thiết kế để triển khai; chưa kiểm chứng bằng SQL/dbt. Giữ CSV v3.1, 6 Fact, 12 Dimension, 4 Mart logic và 9 view chính. Kiến trúc kết nối Render chưa chốt. T03_REQUIREMENTS là bảng yêu cầu nghiệp vụ chính thức.

## 1. Phạm vi và câu hỏi

Doanh nghiệp giả định chuyển phát qua kho tại Hà Nội và TP.HCM, 2024–2025; gom kiện theo chuyến, trung chuyển nội thành, giao lại, hoàn hàng; không liên tỉnh. 16 CSV raw có lỗi là nguồn chính thức; reference_clean và nhật ký chèn lỗi chỉ dùng đối soát ngoài pipeline. Mọi quyết định phân tích dựa trên dữ liệu mô phỏng, không khẳng định kết quả doanh nghiệp thật.

| Mã | Phòng ban | Câu hỏi | Quyết định hỗ trợ |
|---|---|---|---|
| Q1 | Giao nhận | Khu vực gửi, khu vực nhận và luồng giao nhận giữa các khu vực nào có nhu cầu cao nhất? Khối lượng vận đơn thay đổi thế nào so với cùng kỳ? Khách thường chọn dịch vụ nào? | Lập kế hoạch vận hành và phân bổ nguồn lực |
| Q2 | Giao nhận | Khu vực nhận nào có tỷ lệ giao trễ, giao lại và hoàn hàng cao? Lý do thất bại nào phổ biến? | Cải thiện chất lượng giao nhận |
| Q3 | Kho và Trung chuyển | Một kiện hàng nằm kho bao lâu? Thời gian chờ phân loại, phân loại và chờ xuất là bao nhiêu? Giai đoạn nào chiếm tỷ trọng lớn nhất? | Ưu tiên cải thiện công đoạn |
| Q4a | Kho và Trung chuyển | Kho nào thường đạt giới hạn công suất phân loại? Bao nhiêu kiện chưa phân loại xong cuối ngày? | Xem xét điều chỉnh công suất |
| Q4b | Kho và Trung chuyển | Tồn cuối ngày biến động ra sao? Bao nhiêu kiện đã phân loại nhưng chưa xuất? | Rà soát tồn đọng và kế hoạch xuất |
| Q4c | Kho và Trung chuyển | Luồng trung chuyển giữa các kho theo từng chiều nào có khối lượng hàng cao nhất? Hàng chờ bao lâu trước khi được trung chuyển, sức chở chuyến được sử dụng ở mức nào? | Rà soát lịch chuyến, mức gom hàng và năng lực vận chuyển |
| Q5 | Nhân sự và Kế hoạch | Tuần nào có khối lượng công việc cần xử lý cao nhất theo từng vai trò? Khối lượng tăng giảm bao nhiêu so với cùng kỳ năm trước? | Chuẩn bị nhân lực cao điểm |
| Q6 | Nhân sự và Kế hoạch | Năng lực theo giờ làm khả dụng đáp ứng nhu cầu không? Cần bổ sung bao nhiêu giờ công/ca theo định mức của vai trò có định mức? Với trung chuyển, mức sử dụng giờ công ra sao? | Bố trí ca, xem xét điều chuyển/tuyển thời vụ |

Q6 làm rõ phạm vi do thiếu định mức trung chuyển; không thay mục đích quản lý. Q4a/b/c độc lập, không kết luận nhân quả từ tương quan.

## 2. Quy ước chung

- Giờ Việt Nam, kỳ [start,end), thời điểm chốt độc quyền 2026-01-01 00:00. Không sử dụng sự kiện tương lai để ghi nhận hoàn thành tại kỳ trước. Q1/Q2 theo nhóm ngày tạo đơn, kết quả tính tới mốc chốt được công bố; khi so sánh chất lượng cùng kỳ, lưu ý độ dài theo dõi khác nhau, chọn cùng cửa sổ theo dõi nếu cần so công bằng. Sản lượng theo ngày hoàn thành là chỉ tiêu khác.
- Số đếm và tổng thời lượng cộng được trong đúng grain, các tập không trùng. Tổng phút theo kiện không phải giờ lao động; tổng thời gian theo chuyến không nhân số kiện. Tồn đầu/cuối là bán cộng dồn: cộng ngang kho cùng thời điểm, không cộng qua ngày. Tỷ lệ, trung bình, max và tăng trưởng là chỉ tiêu dẫn xuất, tính lại theo phạm vi lọc.
- Thời lượng dùng phút (có thể lưu giây nếu cần chính xác, nhưng nhất quán); giờ = phút/60. Tỷ lệ hiển thị % = 100 × tử/mẫu. Mẫu số 0, NULL hoặc không xác định → NULL/N/A. Measure đếm có điều kiện bằng 0 nếu xác nhận không thuộc loại/không thỏa điều kiện, NULL nếu không xác định được điều kiện. Thời lượng không áp dụng hoặc lỗi là NULL; 0 chỉ khi thực sự đo được 0 (hoặc giờ ca OFF/ABSENT theo quy ước). Cờ đủ điều kiện tính thời lượng luôn NOT NULL 0/1: 1 khi đủ điều kiện, 0 nếu không áp dụng hoặc không đủ dữ liệu; phân biệt lý do qua quality_status. Không dùng SUM bỏ qua NULL để công bố tổng đầy đủ khi thiếu bản ghi ảnh hưởng. Không suy ra hoàn thành/thất bại từ một timestamp lỗi.
- Mỗi phép tính thời lượng kiểm tra hai mốc đúng thứ tự, đúng đối tượng, không ngoài phạm vi sự kiện quan sát; kiểm tra trạng thái phù hợp. Các khóa Unknown không làm mất số đếm có định danh hợp lệ, nhưng không gán vào khu vực/dịch vụ cụ thể. Lưu số lượng không đủ dữ liệu và tỷ lệ bao phủ. Tách trường hợp chưa xảy ra với trường hợp không xác định do lỗi. Không dùng reference_clean để lấp dữ liệu mất. Nếu không thể phân loại chính xác, cách ly/gắn cờ, báo số liệu không đầy đủ.
- Ngày/tuần/tháng không có phát sinh vẫn cần lịch để xác định 0 hợp lệ; phân biệt thiếu dữ liệu. ISO year + ISO week; so cùng số tuần ISO của năm trước, không coi tuần thiếu ngày ở biên là đủ tuần; không so tuần 53 nếu năm trước không có. Giữ nguyên bộ lọc nghiệp vụ trong so sánh.

## 3. Q1 — Nhu cầu giao nhận
Nguồn: shipments (shipment_id, created_at, sender_area_id, receiver_area_id, service_id), areas, services. Grain ứng viên: 1 vận đơn.

| Measure/KPI | Định nghĩa | Đơn vị và tổng hợp |
|---|---|---|
| shipment_count | 1/vận đơn có định danh hợp lệ sau loại trùng | đơn; SUM |
| Sản lượng kỳ trước | SUM shipment_count cùng kỳ năm trước, cùng bộ lọc | đơn; dẫn xuất |
| Chênh lệch | kỳ này − kỳ trước | đơn; dẫn xuất |
| Tăng trưởng | chênh lệch/kỳ trước | %; dẫn xuất, mẫu 0 hoặc thiếu → NULL |
| Cơ cấu dịch vụ | số đơn dịch vụ đang xét/tổng đơn mọi dịch vụ trong cùng phạm vi thời gian, khu vực; giữ nhóm Unknown riêng nếu có | %; dẫn xuất; bỏ lọc dịch vụ ở mẫu số |

Luồng gửi→nhận là cặp khu vực có hướng, không phải tuyến GPS. Đếm theo ngày tạo đơn, không đếm theo lần giao.

## 4. Q2 — Chất lượng giao nhận
Nguồn: shipments (created_at, promised_delivery_at, receiver_area_id), delivery_tasks (attempt_no, task_status, outcome, outcome_at, failure_reason), return_tasks (task_status, returned_at), areas. Tách grain vận đơn và yêu cầu giao. Một lần thất bại đã thực hiện vẫn là một lần có kết quả. Chỉ xác nhận đã hoàn nếu hoàn về người gửi thực sự; chờ chuyển hoàn khác đã hoàn.

| Measure cơ sở | Grain | Định nghĩa (đơn/lần, SUM các cờ; thời lượng phút, SUM trên mẫu hợp lệ) |
|---|---|---|
| shipment_count | vận đơn | 1/vận đơn |
| delivered_count | vận đơn | 1 nếu có kết quả DELIVERED hợp lệ tại mốc chốt |
| sla_eligible_count | vận đơn | 1 nếu đã giao thành công, thời điểm tạo, hạn cam kết, thời điểm giao hợp lệ, đúng thứ tự |
| on_time_count | vận đơn | 1 nếu đủ điều kiện SLA và giao <= hạn |
| late_delivery_count | vận đơn | 1 nếu đủ điều kiện SLA và giao > hạn |
| sla_unknown_count | vận đơn | delivered_count − sla_eligible_count |
| attempted_shipment_count | vận đơn | 1 nếu có ít nhất một lần giao đã thực hiện có kết quả hợp lệ |
| retried_shipment_count | vận đơn | 1 nếu xác nhận lần giao thứ 2 trở lên đã có kết quả; không tính yêu cầu pending |
| returned_count | vận đơn | 1 nếu xác nhận hoàn thành return_tasks, có căn cứ người gửi đã nhận |
| closed_shipment_count | vận đơn | 1 nếu đã giao hoặc đã hoàn, hai trạng thái loại trừ nhau |
| delivery_lead_time_minutes | vận đơn | giao thành công − tạo đơn, NULL nếu thiếu mốc |
| delivery_lead_time_valid_count | vận đơn | 1 nếu lead time hợp lệ |
| delivery_request_count | yêu cầu giao | 1/yêu cầu hợp lệ, bao gồm pending |
| delivery_attempt_count | yêu cầu giao | 1 nếu COMPLETED và có outcome DELIVERED/FAILED xác định |
| success_attempt_count | yêu cầu giao | 1 nếu lần giao DELIVERED hợp lệ |
| failed_attempt_count | yêu cầu giao | 1 nếu lần giao FAILED hợp lệ |

KPI (SUM tử/SUM mẫu, %): đúng hạn = on_time/sla_eligible; trễ = late/sla_eligible; giao lại = retried/attempted; hoàn = returned/closed; thất bại = failed_attempt/delivery_attempt; tỷ trọng lý do = failed theo lý do/tất cả failed (Unknown reason giữ riêng). Lead time TB = SUM(minutes)/SUM(valid_count). Bao phủ SLA = sla_eligible/delivered. Ví dụ 70 đúng hạn, 20 trễ, 10 không đánh giá được trong 100 đơn giao: trễ 20/90=22,22%, bao phủ 90%. Các cờ trên chỉ đánh dấu phần đã xác nhận, không dùng tổng trừ để tuyên bố tất cả còn lại là pending nếu có trạng thái lỗi. Thống nhất nhóm ngày tạo đơn cho cả tử và mẫu khi phân tích Q2; ngày có kết quả dùng cho phân tích sản lượng riêng. Q2 phân tích chất lượng trong nhóm có thể đánh giá, không phải tỷ lệ mọi đơn phát sinh.

## 5. Q3 — Lượt lưu kho
Nguồn hub_events (visit_id, shipment_id, hub_id, visit_type, event_type, event_at), sort_tasks (visit_id, start_at, end_at, task_status). Grain lượt visit. INITIAL/TRANSFER_IN cần phân loại; RETRY/RETURN_STAGING/RETURN_AT_ORIGIN không phân loại lại. Không ghép OUT của visit khác.

| Measure | Công thức (phút hoặc cờ 0/1; SUM đúng grain) |
|---|---|
| visit_count | 1/lượt nhận diện được |
| closed_visit_count, open_visit_count | cờ đã xuất, đang lưu tại thời điểm chốt có đủ căn cứ; trạng thái không rõ tách riêng |
| dwell_minutes, valid_dwell_visit_count | OUT−IN, và cờ hợp lệ |
| sort_wait_minutes, valid_sort_wait_count | SORT_START−IN, và cờ hợp lệ |
| sorting_minutes, valid_sorting_count | SORT_END−SORT_START, và cờ hợp lệ |
| outbound_wait_minutes, valid_outbound_wait_count | OUT−SORT_END, và cờ hợp lệ |
| no_sort_wait_minutes, valid_no_sort_wait_count | OUT−IN đối với lượt không cần phân loại, và cờ hợp lệ |
| full_sort_visit_count | cờ lượt cần phân loại có đủ cả bốn mốc IN≤START≤END≤OUT |
| elapsed_open_minutes | mốc chốt−IN đối với lượt mở đã xác nhận; báo riêng |

Mỗi TB = SUM(thời lượng hợp lệ)/SUM(cờ tương ứng). Tỷ trọng 3 công đoạn dùng tổng từng khoảng trên cùng tập full_sort_visit_count chia tổng dwell của chính tập đó. Tổng thời gian lưu kho mỗi vận đơn = SUM từng visit; trung bình mỗi vận đơn đã kết thúc chỉ dùng đơn xác nhận đủ mọi lượt, không chọn đơn có một lượt thiếu rồi cộng phần còn lại như tổng đầy đủ. Không cộng lẫn thời gian đang giao hoặc trung chuyển. Lượt mở không tính vào TB lượt đã xuất. Phân tích theo kho; mốc quy ước cho thời lượng lượt đã hoàn tất là ngày OUT; thời gian từng công đoạn theo ngày kết thúc công đoạn nếu báo riêng, tỷ trọng 3 công đoạn cùng cohort lượt đóng.

## 6. Q4a/Q4b — Kho/ngày
Nguồn: hub_daily_capacity (hub_id, work_date, max_sort_parcels), sort_tasks, hub_events. Grain ứng viên kho/ngày, có thể cùng periodic snapshot nhưng không bắt buộc. Tạo đủ lịch × kho trong phạm vi. Tồn đầu ngày trước start; cuối ngày trước end. Sự kiện đúng 00:00 thuộc ngày mới. Hai cách kiểm tra độc lập: lũy kế IN−OUT và đếm visit có IN trước end chưa OUT trước end.

| Measure | Định nghĩa | Đơn vị/tổng hợp |
|---|---|---|
| sort_capacity_count | giới hạn cứng phân loại xong/ngày | kiện/ngày; SUM theo kho và ngày hợp lệ |
| sort_requested_count | yêu cầu phân loại phát sinh theo requested_at (hàng nhập) | lượt kiện; SUM |
| sorted_count | yêu cầu hoàn thành theo end_at | lượt kiện; SUM |
| unsorted_opening_count, unsorted_eod_count | lượt cần phân loại, còn nằm kho và chưa phân loại xong tại đầu/cuối ngày, gồm cả hàng chưa đến ngày đủ điều kiện | kiện; bán cộng dồn |
| sorting_demand_count | unsorted_opening_count + sort_requested_count, nhu cầu hàng tồn và phát sinh (không nhất thiết làm được ngay) | kiện; không SUM qua ngày |
| capacity_reached_flag | 1 nếu công suất >0, đủ dữ liệu và sorted=capacity; vượt giới hạn là lỗi đối soát | ngày-kho; SUM |
| valid_capacity_day_count | 1 nếu có công suất >0 và số hoàn thành xác định | ngày-kho; SUM |
| inbound_count/outbound_count | số sự kiện IN/OUT hợp lệ sau loại trùng | lượt kiện; SUM |
| opening_inventory_count/closing_inventory_count | tồn đầu/cuối ngày; cuối=đầu+IN−OUT nếu đầy đủ dữ liệu | kiện; bán cộng dồn |
| sorted_waiting_outbound_count | còn kho, lượt cần phân loại đã xong nhưng chưa xuất tại mốc cuối | kiện; bán cộng dồn |
| no_sort_inventory_count | còn kho, lượt không cần phân loại | kiện; bán cộng dồn |
| unknown_inventory_state_count | kiện còn kho nhưng trạng thái phân loại không xác định | kiện; bán cộng dồn |

Q4a: sử dụng công suất = SUM(sorted)/SUM(capacity) cùng tập ngày hợp lệ. Tỷ lệ ngày đạt công suất = SUM(flag)/SUM(valid_capacity_day_count). Tỷ lệ đáp ứng nhu cầu trong một ngày = sorted/sorting_demand; không diễn giải tổng tử chia tổng nhu cầu ngày là tỷ lệ kiện duy nhất của tháng vì tồn bị lặp. Với cả kỳ: số phân loại hoàn thành trong kỳ/(tồn đầu kỳ + yêu cầu mới trong kỳ); ghi rõ nhu cầu vật lý gồm cả hàng chưa đủ điều kiện trong ngày. Nếu cần so năng lực với công việc có thể làm ngay, dùng thời điểm eligible của Q5. Ngày đạt 100% chưa chắc còn tồn; không suy diễn nguyên nhân.
Q4b: tồn cuối = chưa phân loại + đã phân loại chờ xuất + không cần phân loại + không xác định (nhóm Unknown chỉ dùng nếu biết kiện còn kho). Nếu IN/OUT lỗi không thể xác định có còn kho hay không, không đưa vào Unknown trạng thái như thể đã biết tồn; báo thiếu độ bao phủ/cách ly, không công bố tổng chính xác giả. Tồn cuối kỳ = snapshot tại cuối kỳ; max tồn thành phố = MAX theo ngày của SUM tồn các kho cùng ngày, không SUM max riêng; TB thành phố = AVG tổng tồn thành phố từng ngày đủ dữ liệu. Tồn không âm và luồng nhập/xuất phải đối soát.

## 7. Q4c — Trung chuyển (câu hỏi đã chốt, không sinh lại)
Nguồn transfer_tasks (transfer_task_id, shipment_id, direction, from_hub_id, to_hub_id, ready_at, departed_at, arrived_at, trip_id, task_status), courier_trips (trip_id, trip_type, base_hub_id, destination_hub_id, parcel_limit, start_at, end_at). Kiểm tra trực tiếp clean: 55.953 COMPLETED, 26 PENDING, tất cả 55.953 có thời lượng 55 phút; 773 chuyến chứa cả FORWARD/RETURN. Generator đặt end=start+100, arr=start+55.

| Measure | Grain | Định nghĩa và đơn vị |
|---|---|---|
| transfer_request_count | yêu cầu chuyển kiện | 1/yêu cầu, lượt; SUM |
| transfer_count | yêu cầu chuyển kiện | 1 nếu hoàn thành, lượt; SUM |
| transfer_wait_minutes + valid_wait_count | yêu cầu chuyển kiện | departed_at−ready_at nếu đủ mốc, phút/cờ; SUM |
| transfer_minutes + valid_transfer_duration_count | yêu cầu chuyển kiện | arrived_at−departed_at, phút/cờ; SUM |
| transfer_trip_count | chuyến | 1/chuyến thực hiện hợp lệ, chuyến; SUM |
| trip_duration_minutes + valid_trip_duration_count | chuyến | end−start, phút/cờ; SUM |
| loaded_parcel_count, parcel_capacity_count | chuyến TRANSFER | số kiện xác nhận chở và giới hạn chuyến, kiện; SUM theo chuyến; NULL với loại khác |
| served_parcel_count | chuyến PICKUP/DELIVERY | số kiện có công việc thực sự được phục vụ (kể cả giao thất bại/hoàn), đếm shipment_id duy nhất đã đối soát; NULL với TRANSFER hoặc thiếu linkage |

TB thời gian chờ/chuyển = SUM phút/SUM cờ hợp lệ; số kiện/chuyến = SUM loaded/SUM số chuyến có loaded xác định (cùng tập); tỷ lệ lấp đầy = SUM loaded/SUM capacity trên cùng tập chuyến có đủ dữ liệu, giới hạn >0, loaded xác định đầy đủ và 0 ≤ loaded ≤ giới hạn. Lượt chưa khởi hành báo thời gian chờ tới mốc chốt riêng nếu đã ready. Phân tích tuyến có hướng theo kho nguồn→đích; FORWARD/RETURN là loại nghiệp vụ của kiện, không phải chiều địa lý. Một chuyến hỗn hợp có thể chứa cả hai loại; không cộng số chuyến theo loại, không nhân sức chở theo kiện. Báo tỷ lệ lấp đầy theo chuyến/tuyến, không lọc FORWARD/RETURN rồi gọi tỷ lệ đó là lấp đầy toàn chuyến. Thời gian 55 phút chỉ là thông số kịch bản, không xếp hạng tuyến chậm. Với sản lượng chuyển kiện dùng ngày đến kho; thời gian chờ hoàn thành có thể nhóm ngày khởi hành; số chuyến theo ngày bắt đầu. Ghi nhãn mốc thời gian.

## 8. Q5 — Khối lượng công việc theo vai trò

| Nguồn | Vai trò | Ready (đủ điều kiện) | Hoàn thành | Kho |
|---|---|---|---|---|
| pickup_tasks | PICKUP | requested_at | picked_at | hub_id |
| sort_tasks | SORT | requested_at với INITIAL; TRANSFER_IN: ngày kế tiếp từ 00:00 theo quy tắc ngày đủ điều kiện (không đồng nghĩa ca bắt đầu lúc 00:00) | end_at | hub_id |
| delivery_tasks | DELIVERY | ready_at | outcome_at | hub_id |
| return_tasks | DELIVERY | ready_at | returned_at | hub_id |
| transfer_tasks | TRANSFER | ready_at | arrived_at | from_hub_id |

SORT không có ready_at riêng; kiểm tra generator: vòng phân loại diễn ra trước trung chuyển, nên TRANSFER_IN không thể được phân loại trong ngày tới kho. Dùng visit_type từ hub_events để suy ra ngày đủ điều kiện; nếu nguồn lỗi không suy ra được thì đánh dấu không rõ. Phân biệt requested_at (phát sinh vật lý) với ready hiệu lực. Công việc đã ready và chưa hoàn thành trước mốc start là tồn đầu; mới ready trong [start,end); hoàn thành trong kỳ với thời điểm hợp lệ; tồn cuối = tồn đầu+mới−hoàn thành (giả định không hủy trong kịch bản). Pending chưa ready không vào tồn ready. Nhiệm vụ hoàn thành nhưng thời điểm bị lỗi không được mặc định pending; báo số không phân kỳ được.

Measure: task_count (1 mỗi khóa ghép loại nghiệp vụ+mã nhiệm vụ), new_ready_task_count, completed_task_count (lượt kiện; SUM), opening_backlog_count, closing_backlog_count (lượt kiện; bán cộng dồn), workload_demand_count = opening+new (không SUM qua kỳ). Tăng trưởng và xếp hạng cao điểm dùng new_ready_task_count, so ISO year/week, cùng role/hub/filter. Lập kế hoạch một tuần dùng opening+new; tỷ lệ đáp ứng = completed/demand cùng kỳ. Giao thất bại có kết quả là công việc hoàn thành, không phải giao thành công. Không cộng khối lượng các vai trò để gọi là số vận đơn; có thể hiển thị tổng nhiệm vụ đa loại với nhãn rõ ràng. Trung chuyển theo kiện và chuyến là hai đơn vị khác nhau.

## 9. Q6 — Năng lực nhân sự
Nguồn employees, employee_shifts (role, hub_id, work_date, shift_status, planned_start_at/end_at, actual_start_at/end_at, standard_tasks_per_hour), courier_trips, sort_tasks, nhu cầu Q5, hub_daily_capacity. Grain ca, chuyến, nhiệm vụ và tổng hợp kho/role/ngày/tuần. WORKED có giờ kế hoạch/thực tế hợp lệ; OFF = 0/0; ABSENT = kế hoạch hợp lệ/0; trạng thái/mốc lỗi = NULL, không tự suy thành nghỉ. Giờ khả dụng là độ dài ca ghi nhận, chưa trừ nghỉ giữa ca nếu nguồn không có thông tin. Định mức giả định: PICKUP 5, DELIVERY 5, SORT 10 kiện/giờ, TRANSFER NULL.

| Measure/KPI | Định nghĩa |
|---|---|
| planned_work_minutes, available_work_minutes | độ dài ca theo trạng thái; phút; SUM theo ca |
| planned_shift_valid_count, available_shift_valid_count | cờ có đủ thông tin tính giờ, kể cả 0 xác nhận; SUM |
| absent_shift_count, worked_shift_count | cờ ca tương ứng; SUM |
| productive_minutes | PICKUP/DELIVERY/TRANSFER: tổng duration mỗi trip duy nhất; SORT: tổng thời gian thao tác không chồng lấn; phút; SUM theo ca, xác minh không vượt giờ ca |
| standard_capacity_count | SUM(available_minutes/60 × rate) theo ca có rate hợp lệ; kiện quy đổi; không làm tròn từng ca; thiếu rate → NULL |
| Năng suất thực tế | số nhiệm vụ hoàn thành được quy đúng shift_id hợp lệ / giờ khả dụng của chính tập ca đó (xem T05 v2); kiện/giờ |
| Tỷ lệ thời gian hoạt động ghi nhận | SUM productive/SUM available trên cùng tập ca đủ dữ liệu; %; không gọi là tỷ lệ làm việc thực tế toàn bộ nếu thiếu hoạt động khác |
| Giờ công cần theo định mức | demand/rate, giờ; áp dụng trong nhóm có một định mức xác định |
| Giờ công thiếu | MAX(0, giờ cần − giờ khả dụng) theo kho/role/kỳ; giờ quy đổi |
| Ca bổ sung quy đổi | CEILING(giờ thiếu/8) với giả định ca chuẩn 8h, không phải số người cần tuyển |
| Năng lực khả thi phân loại | MIN(năng lực nhân sự theo định mức của kho/ngày, giới hạn phân loại kho/ngày); kiện quy đổi; tổng kỳ = SUM các ngày, không MIN hai tổng kỳ |
| Thiếu năng lực phân loại | MAX(0, nhu cầu − năng lực khả thi); ghi rõ kỳ, không SUM thiếu hàng ngày có tồn lặp |

Không bù trừ dư/thiếu giữa vai trò hoặc kho nếu chưa có chính sách điều chuyển. Không cộng thiếu giờ qua nhiều kỳ nếu cùng nhiệm vụ tồn bị tính lặp. Với tuần tính demand một lần, cộng khả năng của ngày trong tuần; đây là ước lượng tổng kỳ, không bảo đảm công việc đến đúng lúc có ca hoặc đủ xe/chuyến. So sánh năng lực lý thuyết với khả thi; ví dụ nhu cầu 150, 15h ×10=150, giới hạn kho 100: thiếu năng lực 50 kiện, không thiếu giờ theo định mức; thêm người riêng lẻ không giải quyết giới hạn. Nêu rõ công suất và nhân sự không tự chứng minh nguyên nhân. Giờ khả dụng thực tế dùng phân tích lịch sử; dự báo phải có lịch kế hoạch tương lai và giả định riêng (chưa dự báo). TRANSFER: báo giờ công, giờ chuyến, số chuyến, số kiện, tồn ready và mức lấp đầy, chưa ước lượng giờ thiếu/ca tuyển vì không có định mức. Nếu thiếu ca/thời lượng/định mức quan trọng, gắn cờ nhóm không đủ dữ liệu, không đưa con số thiếu chính xác giả.

## 10. Bổ sung hợp đồng T04/T05

- Q4a: nhu cầu vật lý = tồn chưa sort đầu kỳ + yêu cầu mới theo requested_at; nhu cầu sẵn sàng = backlog ready đầu kỳ + newly ready theo ready_at_effective. Hai tập khác nhau. Tách tỷ lệ đáp ứng vật lý và tỷ lệ đáp ứng ready, không cộng backlog nhiều ngày.
- Q5: cutoff là 2026-01-01 00:00, khoảng quan sát [2024-01-01, cutoff). 33 DELIVERY, 9 RETURN, 5 TRANSFER clean ready năm 2026: giữ yêu cầu, không tính ready hay backlog tại cutoff; regression test trên clean riêng.
- Q6: định mức là tham số kế hoạch, không phải ngưỡng kiểm thử tối đa. Năng suất thực tế cao hơn định mức không tự động là lỗi. Kiểm tra giới hạn cứng kho và thời lượng ca/chuyến độc lập. Chỉ tính năng suất với ca WORKED có giờ dương hợp lệ, linkage nhiệm vụ đầy đủ, cùng shift_id; giữ ca hợp lệ không phát sinh công việc (0). Báo coverage, ca lỗi và nhiệm vụ bị loại; không bù trừ giữa kho/vai trò.
- Q5–Q6 chốt phân tích theo kho/vai trò (không phân tích năng lực theo khu vực, do ca không có phân bổ giờ theo khu vực). Q1–Q2 vẫn phân tích khu vực như cũ.

## 11. Điều kiện bàn giao T04

Đặc tả đã chốt để triển khai, không phải kết quả kiểm thử SQL. T05 và T06 trong cùng bộ hồ sơ là thiết kế đích; T07 audit trước khi sửa dự án. Các test hồi quy và đối soát nguồn vẫn bắt buộc.
