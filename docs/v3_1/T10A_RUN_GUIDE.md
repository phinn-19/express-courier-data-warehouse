# T10a — 12 Dimension (bản triển khai chưa chạy SQL Server)

Phạm vi: T10a, chưa phải T10 DONE. 12 projection dbt trong `transform.p_dim_*`, 24 singular test, 12 bảng Dimension vật lý trong `dw`. Không Fact, không Mart; không sửa Raw/Staging, không đọc reference_clean. T03–T06 giữ nguyên.

## Chạy

1. Giải nén ZIP bổ sung vào D:\ExpressCourierDW, không ghi đè file có sẵn. ZIP chỉ chứa đường dẫn mới. Giữ branch `feature/v3-1-t07`.
2. Tại PowerShell trong thư mục dự án:

```powershell
$env:PYTHONUTF8='1'
.\.venv\Scripts\python.exe -B scripts/v31/run_dimensions.py
```

Không chạy trực tiếp SQL DDL/load; runner thực thi chúng với guard T07, transaction, XACT_ABORT và kiểm tra trước commit. Không chạy T08/T09 đồng thời. Dừng và gửi lỗi nếu FAIL; không tự DROP, RESET, chạy lại T09 hay sửa dữ liệu.

Runner sao lưu `dbt/dbt_project.yml` vào thư mục bằng chứng và chỉ cập nhật nếu hash đúng bản handoff (hoặc đúng bản đã cập nhật). Ba cấu hình path model/macro/test thêm mode `EXPRESS_DW_STAGE=t10`, mặc định v3.1 vẫn là T09, legacy vẫn như cũ. Mode T10 dùng các path tách riêng dưới `dbt/v3_1_t10/`, không thay đổi fingerprint mã T09. `EXPRESS_DW_STAGE` chỉ đặt trong process con của runner. Các macro guard và generate_schema_name là bản sao chính xác của T07; runner kiểm tra hash hai bản trước chạy.

Runner giữ lock T09 (exclusive) và lock RawWriter (shared), kiểm tra snapshot T09 đã publish SUCCESS và đúng binding trong báo cáo T09, số dòng và metadata từng bảng Staging, audit cùng run. Nếu T09 mới đã chạy nhưng evidence chưa cập nhật, runner chủ động dừng. dbt chỉ chạy/test 12 projection dimension, không chạy lại T09. Sau test, DDL/insert/update/verify/replay của Dimension nằm trong một transaction, rollback nếu lỗi. Ghi `audit.DimensionPublication` cùng transaction khi đạt. Không thay đổi task status để tránh tuyên bố T10 DONE khi chưa có Fact. Runner từ chối nếu đã có Fact hoặc Mart; sau T10b cần orchestrator DW hoàn chỉnh.

## Quy ước

- `dim_date`: 2024–2026 đầy đủ (1.096 ngày + 2 sentinel), chỉ 2024–2025 là observed. ISO year/week, Monday week_start, full observed week. PK date_key; UNIQUE filtered full_date.
- 11 dimension khác PK INT IDENTITY, UNIQUE business key, upsert giữ mapping. Mỗi dimension có -1 Unknown và -2 N/A; mã sentinel `UNKNOWN` / `N/A`, thuộc tính không phải khóa để NULL. Với `dim_task_state`, sentinel toàn bộ năm thuộc tính lần lượt UNKNOWN hoặc N/A. Các trạng thái thực tế là tổ hợp quan sát, không sinh tích Descartes. Macro `v31_task_state_value` dùng lại khi xây Fact.
- `dim_visit_type.requires_sorting`: INITIAL, TRANSFER_IN = 1; RETRY, RETURN_STAGING, RETURN_AT_ORIGIN = 0. Sentinel NULL.
- Kiểm tra PK/UQ/CHECK vật lý, số dòng, projection so hai chiều, sentinel và ngày biên ISO. Replay 2 lần nạp trong cùng transaction, so hash toàn bộ row bao gồm surrogate key; chưa thay thế kiểm thử rebuild xuyên lượt ở T10 hoàn chỉnh. Các FK Fact chưa thể kiểm tra vì chưa có Fact.
- Ghi log tại `logs/t10a/<timestamp>_<id>/T10A_EVIDENCE.json`, kèm output.log và run_results của dbt. Nếu FAIL sau khi physical_commit=true, Dim đã commit; cần đọc bằng chứng, không xóa bảng.

## Tình trạng kiểm tra trước bàn giao

Kiểm tra tĩnh Python, Jinja, YAML, tên model/cột theo handoff và các ngày biên ISO bằng Python. Chưa chạy dbt/SQL Server trên máy người dùng. Kết quả nghiệm thu chỉ được xác nhận sau khi chạy runner trên SQL Server thật. Không thay đổi database legacy, dữ liệu nguồn, Git branch, không commit/push.
