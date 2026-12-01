# T11 — Data Mart v3.1

Nguồn: T06_MART_CONTRACT và web_v31/registry.json bản web patch ban đầu. 4 schema, 9 SQL view thường (không vật hóa), không thay đổi DW. SQL Server 2016 SP1+ hỗ trợ CREATE OR ALTER VIEW. Dùng environment.connect() của project.

## Chạy
Tại D:\ExpressCourierDW:
```powershell
$env:PYTHONUTF8='1'
.\.venv\Scripts\python.exe -B scripts/v31/run_marts.py
```
Runner khóa transform exclusive, raw writer shared, kiểm tra binding publication, FK, tạo schema/view trong transaction, kiểm tra hợp đồng cột, grain, ngày, tổng đối soát Fact, scaffold và một số invariant nghiệp vụ. Rollback nếu lỗi trước commit. Có thể chạy lại cùng lệnh. Không chạy đồng thời với ETL/replay. Web có thể báo nguồn bận trong thời gian chạy. Evidence: logs/t11/<run_id>/T11_EVIDENCE.json. Chỉ PASS_T11_LOCAL_SCOPE sau commit thực tế. Không cập nhật TASKS tự động. Không triển khai T12 hoặc index.

## Ngữ nghĩa
- Delivery: cohort ngày tạo đơn, không nối attempt vào shipment. City theo nơi nhận.
- Hub: lượt CLOSED theo ngày OUT, snapshot daily giữ NULL/cờ coverage từ Fact; full-sort chỉ cùng tập hợp lệ. 
- Transfer: ngày đến, ngày khởi hành và ngày bắt đầu chuyến tách riêng. Mẫu số sức chở cùng tập valid_load_trip_count=1.
- Staff: scaffold theo ngày quan sát × hub thật × role thật. Nhu cầu theo ready_date, hoàn thành theo completed_date. Backlog là tích lũy new trừ completed, giả định không có carry-in trước ngày đầu lịch sử (nếu phát hiện ready trước lịch sử thì cờ nhóm=0). Không gán task có ngày/hub/role không xác định vào ngày giả; đánh dấu phạm vi nhóm có khả năng bị ảnh hưởng một cách bảo thủ trên toàn kỳ, NULL backlog nếu thiếu coverage. Đây có thể làm nhiều nhóm không công bố shortage; không được ép về 0. Capacity từ ca, không join Fact chi tiết; thiếu ca không tự cho 0; định mức chỉ khi đồng nhất và đủ. SORT feasible lấy min theo ngày/kho. TRANSFER không có shortage theo định mức. 
- Kiểm tra bổ sung T12: đối soát đầy đủ từng KPI, coverage ngoài trục và từng nhóm, biên kỳ, ca không đủ linkage, ngày không có ca, cùng kỳ ISO, dữ liệu qua cutoff, API và web. Báo cáo outside_axis của runner là đếm dòng theo điều kiện chỉ tiêu, không phải số lỗi tổng duy nhất; không cộng các dòng coverage khác population.

## Giới hạn
Đã đối chiếu tĩnh tên cột với DDL/registry, chưa chạy trên SQL Server local. Không tuyên bố KPI hay benchmark PASS trước khi có evidence. Web dùng registry gốc, nếu Codex đổi contract cần đối chiếu lại. Số liệu trên web phải đọc từ view; giữ NULL khi không đủ điều kiện. 
