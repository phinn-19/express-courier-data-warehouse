# CẬP NHẬT T09 ĐÃ NGHIỆM THU — 30/11/2026

T09 DONE trong phạm vi Staging; ưu tiên phần này hơn trạng thái lịch sử bên dưới.
T03–T06 giữ nguyên. T10 trở đi TODO, chưa bắt đầu; không tự chuyển giai đoạn.

| Nội dung | Kết quả thực tế |
|---|---|
| dbt | 16 nguồn, 16 Staging và 39 model kỹ thuật; 55/55 model và 58/58 test PASS trên SQL Server |
| Snapshot | `d716c330-a16d-407b-bbbf-235a369a0a8c` — READY; version `b2be0f578039a9b7fab266623d4c101831d41e4f0a0e0dc922a10c1dbc194691` |
| Đọc nhất quán | UUID cố định cho cả lượt, điều kiện snapshot trên mọi nguồn và pre-hook binding; 4 kết nối/16 nguồn không phụ thuộc SESSION_CONTEXT; loại trừ 297 fixture; active switch thử trong transaction rollback PASS |
| Đối soát | 2,272,919 Raw = 2,270,049 giữ + 2,870 trùng loại + 0 cách ly; mỗi dòng đúng một nhóm cuối cùng |
| Chất lượng | VALID 2,265,161; NORMALIZED 3,389; RETAINED_INVALID 1,499; NULL/ERROR/N/A/chưa phát sinh riêng |
| Nghiệp vụ | 100 OUT sai thành NULL/UNKNOWN_PRESENCE, không tự suy còn kho; 47 ready năm 2026 giữ nguyên; 773 chuyến chuyển hỗn hợp; WORKED/OFF/ABSENT; hard capacity khác định mức |
| Phạm vi ảnh hưởng | Cờ theo trường/quan hệ; lỗi nhân viên/ca chỉ Q6 theo ngày tin cậy, khu vực/dịch vụ theo ngày tạo, OUT từ IN đã xác minh; thiếu mốc thì mở rộng scope; không loại cả dòng vì một trường lỗi |
| Audit | TransformRun/TransformPublication, dq_issue, DQIssueHistory, dq_impact, quarantine; chạy lại cùng processing version không đổi count/checksum hoặc thêm khóa ledger |
| Nghiệm thu | 80/80 SQL checks; 15 tình huống; dbt 58/58; snapshot/replay PASS; không cộng các lượt lặp thành test độc lập |
| Đối soát độc lập | 7.299/7.299 mục chèn lỗi được phát hiện sau Transform; 1,040 ô không thể phục hồi giữ NULL + ERROR; 0 thay đổi ngoài giải thích; không dùng clean/journal làm nguồn sửa |
| Dung lượng | Data dùng 3252.688 MiB; data peak quan sát 4338.750 MiB, log peak 192.214 MiB; mẫu danh nghĩa mỗi 2 giây, không phải đỉnh tuyệt đối |
| Bảo toàn | Tất cả trường/metadata Raw so lại CSV; ZIP không đổi hash; catalog/cột/khóa/FK/số dòng legacy không đổi; không commit/push; nhánh feature/v3-1-t07 |
| Bàn giao | T09_STAGING_REPORT.md, T09_EVIDENCE_SUMMARY.json, sql/v3_1/T09_Reconcile.sql và logs/t09 |
| Tiếp theo | T10 TODO; chưa tạo Fact/Dimension/Data Mart/web. Reader downstream phải kiểm tra publication SUCCESS và cùng _run_id ở đủ 16 bảng |

Giữ 8 câu hỏi, 6 Fact, 12 Dimension, 4 Mart và 9 view báo cáo đã duyệt.
Các bảng kỹ thuật T09 không phải Fact/Dimension/Mart bổ sung. Chỉ dùng cờ cho đúng Measure,
không lọc bỏ toàn bộ RETAINED_INVALID hoặc công bố tồn/backlog đầy đủ khi coverage chưa đủ.

---

# CẬP NHẬT T08 ĐÃ NGHIỆM THU — 30/11/2026

T08 DONE với bằng chứng SQL thực tế; ưu tiên phần này hơn các trạng thái T07/lịch sử bên dưới.
T03–T06 giữ nguyên. T09 trở đi chưa bắt đầu; không tự chuyển giai đoạn.

| Nội dung | Kết quả thực tế |
|---|---|
| Raw | Đủ 16 bảng, snapshot chính thức 2.272.919 dòng, từng bảng khớp manifest |
| Đích | `LAPTOP-FEPL79DG\SQLEXPRESS` / `ExpressCourierDW_V3_1`; repo `D:\ExpressCourierDW` |
| Snapshot hoạt động | `d716c330-a16d-407b-bbbf-235a369a0a8c` — READY; version `b2be0f578039a9b7fab266623d4c101831d41e4f0a0e0dc922a10c1dbc194691` |
| Batch đầu / nạp lại | `10e21230-0846-4de9-8797-a94b0f3164ab` SUCCESS / `552ceccf-5ef4-4093-8ff5-8cad61f6caf0` REUSED; 0 dòng thêm |
| Nội dung | Hai lượt so sánh toàn bộ trường/metadata với CSV; giữ 2.870 dòng trùng, 200 cân nặng âm, 100 bằng 0, 40 created_at sai, 80 mã dịch vụ sai |
| Nghiệm thu | 51 kiểm tra chính thức + 29 fixture cuối PASS; A→B→A, rollback, hash/header/BOM/width, guard, reader không trộn phiên bản |
| Dung lượng | Data dùng 821.938 MiB, cấp phát 896.000 MiB; log file cấp phát 1984.000 MiB; log dùng cao nhất tại các điểm đo 1901.935 MiB |
| Thời gian | Nạp đầu 426.249 giây; nạp lại/xác minh 221.743 giây |
| Audit | RawSnapshot/RawBatch/RawFile/RawActiveSnapshot/RawPublication; lỗi riêng kết nối nên còn sau rollback |
| Đọc Raw | EXEC audit.OpenRawSnapshot rồi dùng raw.v_current_* trên cùng phiên vật lý; role v31_raw_reader không SELECT bảng raw trực tiếp |
| Fixture | 297 dòng lịch sử nhỏ trong kênh T08_TEST_*; không thuộc snapshot chính thức; không sửa CSV gốc |
| Bảo toàn | Catalog/columns/keys/FKs và số dòng metadata Core/Demo không đổi; giữ toàn bộ file trước T08 ngoài CONTEXT/TASKS; không commit/push |
| Bàn giao | T08_RAW_LOAD_REPORT.md, T08_EVIDENCE_SUMMARY.json; logs/t08/20261130_144158 và audit SQL |
| Tiếp theo | T09 TODO, chưa có stg/transform/dw/Mart object; dung lượng toàn pipeline chưa được đo |

Giữ nguyên 8 câu hỏi, 6 Fact, 12 Dimension, 4 Mart/9 view báo cáo đã duyệt.
16 view Raw kỹ thuật không thay thế hoặc bổ sung view báo cáo nghiệp vụ.
Snapshot history không tự xóa; giới hạn Express 10 GiB chỉ tính data, log có MAXSIZE 4 GiB.

---

# CẬP NHẬT T07 ĐÃ NGHIỆM THU — 30/11/2026

Cập nhật trạng thái môi trường, không thay đổi thiết kế T03–T06.
Lịch sử phía dưới được giữ để truy vết; ưu tiên kết quả mới tại đây.

| Nội dung | Kết quả thực tế |
|---|---|
| T07 | DONE môi trường; 107/107 kiểm tra cuối PASS; xem T07_ENVIRONMENT_REPORT.md và T07_EVIDENCE_SUMMARY.json |
| Repository | D:\ExpressCourierDW; nhánh feature/v3-1-t07 từ ea4276e; không commit/push; giữ công việc trước T07 |
| Backup repo | D:\ExpressCourierDW_Backups\T07_20261130_135350; 26.785 file giải nén khớp hash; bundle verify/fsck thành công |
| Backup SQL | Core/Demo có backup COPY_ONLY/CHECKSUM mới; VERIFYONLY, restore thử, CHECKDB PASS; hai DB phục hồi giữ READ_ONLY |
| Instance | LAPTOP-FEPL79DG\SQLEXPRESS, SQL Server 2022 Express 16.0.1000.6; kết nối local mã hóa; chưa kiểm tra TCP/remote |
| Database mới | ExpressCourierDW_V3_1 trên D; 10 schema, 0 bảng, 0 view; catalog/số dòng metadata Core/Demo không đổi |
| dbt | Target v3_1 riêng; debug/parse/guard PASS; cô lập paths/macro mới trong project cũ; legacy parse giữ 20 model |
| Interpreter | .venv cho loader/validator pandas; .venv-dbt cho dbt/PyYAML; pip check PASS; không cài/nâng cấp thư viện |
| Guard | Chặn Core/Demo/sai server; probe đúng DB rollback; wrapper T07 không nhận build/run/load |
| Dung lượng | Data 128 MiB cấp phát/3 MiB dùng, log 64 MiB cấp phát; data MAXSIZE 10240 MiB; dự toán pipeline chưa là số đo thực tế |
| Thiết kế | Giữ dữ liệu, flow, 8 câu hỏi, 6 Fact, 12 Dim, 4 Mart/9 view; T03–T06 lưu nguyên bản |
| Tiếp theo | T08–T12 chưa bắt đầu; T08 TODO, chỉ làm sau yêu cầu mới |

Chưa nạp CSV, chưa xây Fact/Dimension hoặc Mart. Guard không thay thế phân quyền
đối với sysadmin. Hai profile cũ và mã legacy được bảo toàn.

---

# CẬP NHẬT MỚI NHẤT — chốt thiết kế T03–T06, 30/11/2026

Phần cập nhật này thay thế các mô tả tiến độ/phương án chưa chốt trong hồ sơ gốc bên dưới.

| Nội dung | Quyết định / trạng thái |
|---|---|
| Dự án | Tận dụng D:\ExpressCourierDW, không tạo folder dự án khác; database mới tách v1/v2; chưa xác minh môi trường máy người dùng |
| T03 | 3 phòng ban, 8 câu hỏi; Q4c đã đổi sang khối lượng, thời gian chờ và sức chở |
| T04 | Đặc tả đã hiệu chỉnh, dùng T04_FINAL_SPEC.md |
| T05 | 6 Fact, 12 Dim, Bus Matrix giữ nguyên; quy tắc bổ sung trong T05_DESIGN_REVISED.md; chưa chạy SQL |
| T06 | 4 Data Mart logic (Giao nhận, Kho, Trung chuyển, Nhân sự và Kế hoạch), 9 view chính; hợp đồng T06_MART_CONTRACT.md; chốt thiết kế, chưa chạy |
| Triển khai | dbt staging/projection → SQL Server DDL + script load transaction vào dw có PK/FK thật → Mart → web. Chưa chạy. |
| Q5–Q6 | Kho/vai trò, không lọc khu vực; định mức không phải giới hạn cứng; TRANSFER không tính thiếu giờ do chưa có định mức |
| Kiểm tra nguồn bổ sung | Clean có 47 nhiệm vụ ready năm 2026 (33 giao, 9 hoàn, 5 chuyển); các chuyến không thiếu liên kết kiện, không lặp shipment_id/chuyến, không vượt parcel_limit. Chưa xác nhận sau ETL |
| Bước kế tiếp | T07 giao Codex audit repo, môi trường, Git/backup và kế hoạch triển khai. Không chạy pipeline trước khi audit. |

Tài liệu T03_REQUIREMENTS.md ghi yêu cầu chính thức. Tài liệu dùng tiếp: `ExpressCourierDW_v3_1_T04_FINAL_SPEC.md`, `ExpressCourierDW_v3_1_T05_DESIGN_REVISED.md`, `ExpressCourierDW_v3_1_T06_MART_CONTRACT.md` cùng CONTEXT/TASKS bản cập nhật và ZIP dữ liệu v3.1 gốc. Khi có xung đột, dùng quy tắc mới nhất trong ba đặc tả hoặc hỏi lại người dùng. Không coi tài liệu thiết kế là kết quả SQL đã kiểm thử.

---

# ExpressCourierDW v3.1 — Ngữ cảnh bàn giao dự án

**Mốc bàn giao: 30/11/2026.** Dùng file này cùng `ExpressCourierDW_v3_1_TASKS_UPDATED.md` và `ExpressCourierDW_v3_1_data.zip` khi chuyển sang chat mới. Các phần lịch sử bên dưới chỉ dùng làm bối cảnh, nếu mâu thuẫn thì ưu tiên phần cập nhật trên và đặc tả T03–T06. Chưa phải báo cáo nghiệm thu kho dữ liệu.

## 1. Bảng ngữ cảnh chung

| Nội dung | Quyết định / trạng thái |
|---|---|
| Học phần | Kho dữ liệu (DAE 1408), PTIT, nhóm 06, lớp 01 |
| Đề tài | Xây dựng kho dữ liệu phân tích hoạt động giao nhận chuyển phát nhanh — ExpressCourierDW |
| Người dùng | Thành viên B, nhóm trưởng; học Data Engineering, muốn tự hiểu và bảo vệ từng quyết định thiết kế |
| Mục tiêu | Kho dữ liệu phục vụ quyết định quản lý; không lấy công nghệ, số lượng bảng hoặc số test làm mục tiêu chính |
| Loại doanh nghiệp | Doanh nghiệp giả định chuyển phát qua hệ thống kho, tương tự mô hình chuyển phát tiêu chuẩn; không phải giao trực tiếp theo yêu cầu kiểu GrabExpress |
| Phạm vi | Hà Nội và TP.HCM; 2 kho/thành phố, 12 khu vực tổng cộng; chuyển phát nội thành, có chuyển giữa kho cùng thành phố, không liên tỉnh |
| Lịch sử dữ liệu | 01/01/2024–31/12/2025, giờ Việt Nam không offset; mốc chốt loại trừ 01/01/2026 00:00:00 |
| Vận đơn | Một vận đơn tương ứng một kiện; một chuyến có thể gom nhiều kiện và nhiều điểm dừng |
| Nguồn chính thức | `ExpressCourierDW_v3_1_data.zip`, thư mục `data/raw/` chứa 16 CSV bẩn chủ đích |
| Nguồn đối soát | `data/reference_clean/` và nhật ký lỗi, chỉ dùng kiểm thử ngoài pipeline; không dùng để phục hồi lén dữ liệu bị mất |
| Kho dữ liệu | SQL Server + dbt + Python là hướng đã dùng và dự định giữ; phải khai báo PK/FK vật lý, không chỉ có dbt tests |
| Trực quan hóa | Người dùng chọn website riêng triển khai Render, không Power BI, không Streamlit. FastAPI/React/Recharts chỉ là đề xuất, chưa chốt stack web |
| Kết nối web | Chưa chốt. Ưu tiên khai thác cùng mô hình/chỉ tiêu do DW định nghĩa; Render không tự truy cập được SQL Server localhost. Cần quyết định DB/API có thể truy cập an toàn hoặc snapshot xuất tự động với giới hạn được công bố; xác nhận cô cho phép web thay BI |
| Thư mục làm việc | Đề xuất `D:\ExpressCourierDW_v3_1` hoặc thư mục phiên bản mới tương đương và DB riêng `ExpressCourierDW_V3_1`. Chưa xác minh thư mục trên máy người dùng, chưa tạo DB mới. Không ghi đè v1/v2 |
| Trạng thái | Đã thống nhất hướng nghiệp vụ và sinh lại dữ liệu v3.1; đã chốt thiết kế T03–T06; chưa triển khai SQL/dbt/web v3.1 |
| Cách phối hợp | Hỏi–đáp từng bước, giải thích tiếng Việt và ví dụ cụ thể trước khi code; không tự quyết số lượng Fact/Mart hoặc nhảy thẳng sang triển khai |

## 2. Góp ý giảng viên đã được người dùng thuật lại

| Góp ý / ví dụ của cô | Tiêu chí cần đạt ở v3.1 |
|---|---|
| Bài toán chưa rõ; đầu vào, đầu ra là gì? | Nêu nguồn tác nghiệp, vấn đề quản lý, câu trả lời và quyết định được hỗ trợ; không chỉ ghi đầu ra là dashboard |
| Câu hỏi kiểu “phân bố tác vụ theo khu vực” quá chung | Ít nhất 2 câu hỏi cụ thể, đúng và đa dạng; không cần nhiều cho có. Chốt cùng người dùng trước khi thiết kế |
| Bảng Fact phải định nghĩa rõ Measure; cô lấy mẫu Northwind | Sơ đồ và đặc tả Fact tách PK, FK, mã nghiệp vụ, các Measure; ghi đơn vị, công thức, quy tắc tổng hợp. Người dùng chưa cung cấp đúng hình Northwind cô chiếu, không bịa bố cục/nguồn |
| Trong SQL chưa thể hiện quan hệ khóa; đưa sang BI phải dựng lại | Tạo PK/FK vật lý và kiểm tra chúng tồn tại thực tế trong SQL Server; xây cơ chế giữ ràng buộc khi dbt build lại. Web/BI dùng chung định nghĩa số đo. FK không tự biến cột SQL thành DAX Measure |
| Data Mart phục vụ phòng ban nào? Nhận hàng và phân phối hàng cần gì? | Xác định người dùng và nhu cầu phân tích trước. Không mặc định một phòng ban bắt buộc đúng một Mart, không đặt số Mart trước |
| Thời lượng từng công đoạn nghĩa là gì? | Định nghĩa chính xác mốc bắt đầu/kết thúc, đơn vị, đối tượng được đo; phân biệt chờ, thao tác, chuyến, lưu kho, chuyển kho |
| Nhìn raw và DW, cô nhận xét “chỉ thay đổi cách biểu diễn dữ liệu” | Minh họa đầu vào → phép biến đổi có ý nghĩa → Measure → câu trả lời. Làm sạch chỉ là một phần Transform; tính khoảng thời gian, tồn, chỉ tiêu đúng hạn cũng là biến đổi |
| Có thể tự sinh dữ liệu tham khảo LaDe; Hà Nội/TP.HCM, ít nhất 2 năm | Dữ liệu v3.1 mô phỏng hoàn toàn, không hiệu chỉnh thống kê từ LaDe; đủ hai năm; không nhận là số liệu doanh nghiệp thật |
| Ví dụ tháng 7 năm trước/năm nay, tuần cao điểm, bố trí nhân lực | Nếu chọn câu hỏi này phải định nghĩa tuần/cùng kỳ, đo năng lực theo ca/giờ, không suy ra tuyển chính xác từ đếm người. Tháng/tuần cao điểm là ví dụ, không phải kết quả bắt buộc |
| Báo cáo “cao siêu nhưng khó hiểu”, Anh–Việt lẫn lộn | Viết tiếng Việt dễ hiểu; tên bảng/cột tiếng Anh giữ nguyên. Mọi thuật ngữ phải có ví dụ nghiệp vụ và người dùng tự giải thích được |

Đây là góp ý được kể lại, không phải rubric chính thức. Việc dùng web, số bảng cụ thể, PK/FK triển khai bằng cách nào là quyết định kỹ thuật cần xác nhận, không gán cho cô những yêu cầu chưa nói.

## 3. Vì sao làm lại?

| Phiên bản | Hạn chế / bài học | Xử lý |
|---|---|---|
| v1 LaDe | Pickup và Delivery độc lập, không chứng minh liên thông vận đơn; chỉ một năm, Hub mô phỏng riêng; Mart chưa rõ đối tượng; CSV bàn giao BI | Lưu làm lịch sử, không ghép vào v3.1 |
| v2 | Đã tốt hơn về phòng ban, 3 Fact, 3 Mart và câu hỏi; nhưng ước tính nhân sự thiếu ngày công, công suất tối đa không được áp như giới hạn cứng, Power BI lấy trung bình các trung bình | Không bê nguyên thiết kế v2; rà lại logic nghiệp vụ |
| v2 (tiếp) | Thiếu nhập lại kho khi giao thất bại; mốc xuất kho và giao chưa rõ; trạng thái hoàn hàng không chứng minh đã trả; định mức 6 ngày so với KPI theo ngày lịch 7 ngày | Ghi đủ các sự kiện, phân biệt trạng thái và đơn vị đo |
| v3 ban đầu | Một kiện/chuyến, không chuyển kho, chưa có dữ liệu bẩn | Đã thay bằng v3.1 |
| v3.1 hiện tại | Có gom chuyến, ca làm, công suất cứng, nhiều lượt kho, giao lại/hoàn, chuyển kho, lỗi nguồn | Dùng làm nền mới; kiểm thử nguồn đã có, chưa nghiệm thu DW |

## 4. Quy trình nghiệp vụ đã thống nhất

| Bước | Nghiệp vụ | Dữ liệu nguồn / quy tắc |
|---|---|---|
| 1. Tạo vận đơn | Khách tạo đơn, chọn dịch vụ, địa điểm gửi/nhận, hạn giao | `shipments`, `services`, `areas`; một `shipment_id` xuyên suốt; 72/36/12 giờ là SLA giả định |
| 2. Gom và lấy hàng | Nhân viên lấy nhiều kiện theo khu vực/cụm điểm; từng kiện có mốc lấy xong | `courier_trips`, `trip_stops`, `pickup_tasks`; tối đa 10 kiện/chuyến; nhập kho gốc khi chuyến kết thúc |
| 3. Nhập kho gốc | Kiện được ghi nhận vào kho | `hub_events` loại IN, `visit_type=INITIAL`, một `visit_id` cho lượt lưu kho |
| 4. Chờ và phân loại | FIFO, phân loại theo giới hạn ngày và giờ ca thực tế | `sort_tasks`, `hub_daily_capacity`, `employee_shifts`; SORT_START/SORT_END; không phân loại vượt giới hạn cứng; hàng chưa phân loại phải chờ |
| 5. Quyết định chuyển kho | Nếu kho gửi và nhận khác nhau trong cùng thành phố, tạo yêu cầu chuyển | `transfer_tasks`, `courier_trips` TRANSFER, tối đa 40 kiện/chuyến. OUT kho nguồn lúc đi, IN kho đích sau dỡ; kho đích phân loại sớm nhất ngày hôm sau theo giả định mô phỏng |
| 6. Chờ giao | Hàng đã phân loại nhưng chưa được bàn giao vẫn nằm trong kho | Không trừ tồn trước OUT thực tế; `delivery_tasks.ready_at` là mốc sẵn sàng |
| 7. Giao hàng theo chuyến | Nhân viên nhận nhiều kiện cùng khu vực, xuất kho lúc bắt đầu chuyến, thực hiện từng điểm dừng | `courier_trips` DELIVERY, `trip_stops`, `delivery_tasks`; tối đa 12 kiện/chuyến; kết quả từng lần, tối đa 3 lần giao |
| 8. Thành công | Người nhận nhận hàng, có kết quả DELIVERED | `outcome_at`, COD thực thu nếu có; một vận đơn giao thành công chỉ một lần |
| 9. Thất bại và giao lại | Hàng trở về kho đích khi chuyến kết thúc, lần giao mới sớm nhất hôm sau | IN mới với `visit_id` mới, `visit_type=RETRY`, lần giao tiếp theo OUT mới; khách hẹn có thể thêm một ngày; không phân loại lại |
| 10. Chờ hoàn | Khách từ chối hoặc thất bại lần 3 | IN tại kho đích, `RETURN_STAGING` nếu cần chuyển về kho gốc; phân biệt chưa hoàn với đã hoàn |
| 11. Chuyển hoàn và hoàn hàng | Nếu khác kho gốc, chuyển ngược hướng RETURN; sau đó nhân viên mang trả người gửi | `transfer_tasks` RETURN; lượt `RETURN_AT_ORIGIN`; `return_tasks.returned_at` là mốc hoàn thực sự; không tính hoàn vào lần giao người nhận |
| 12. Cuối kỳ | Có vận đơn và nhiệm vụ chưa xong | PENDING, mốc thực hiện/chuyến có thể NULL hợp lệ; không sinh sự kiện thực tế năm 2026; hàng có thể lưu kho nhiều ngày |
| Song song: nhân sự | Ca kế hoạch, ca thực tế, nghỉ/vắng mặt theo vai trò PICKUP/SORT/DELIVERY/TRANSFER | `employees`, `employee_shifts`; chuyến và phân loại không chồng giờ của cùng nhân viên, trong ca; dùng giờ khả dụng và định mức phù hợp vai trò |

**Ví dụ kiểm tra tư duy:** Một kiện IN 10h, OUT 14h; giao thất bại, IN lại 18h, OUT hôm sau 8h. Tổng lưu kho = 4 + 14 = 18 giờ, không phải 22 giờ từ IN đầu đến OUT cuối. Một chuyến giao 12 kiện chỉ có một thời lượng chuyến, không nhân thời lượng với 12 để tính giờ lao động.

## 5. Dữ liệu nguồn đã sinh (đối chiếu manifest hiện tại)

| CSV | Mỗi dòng | Khóa nghiệp vụ nguồn | Sạch | Raw |
|---|---|---|---:|---:|
| `cities.csv` | 1 thành phố | `city_id` | 2 | 2 |
| `hubs.csv` | 1 kho | `hub_id` | 4 | 4 |
| `areas.csv` | 1 khu vực | `area_id` | 12 | 12 |
| `services.csv` | 1 dịch vụ | `service_id` | 3 | 3 |
| `employees.csv` | 1 nhân viên | `employee_id` | 56 | 56 |
| `employee_shifts.csv` | 1 nhân viên/ngày | `shift_id` | 36.257 | 36.257 |
| `hub_daily_capacity.csv` | 1 kho/ngày | `hub_id + work_date` | 2.924 | 2.924 |
| `shipments.csv` | 1 vận đơn | `shipment_id` | 183.434 | 183.614 |
| `courier_trips.csv` | 1 chuyến đã thực hiện | `trip_id` | 119.294 | 119.374 |
| `trip_stops.csv` | 1 điểm dừng của chuyến | `stop_id` | 243.281 | 243.401 |
| `pickup_tasks.csv` | 1 yêu cầu lấy kiện | `pickup_task_id` | 183.434 | 183.594 |
| `hub_events.csv` | 1 sự kiện tại kho | `event_id` | 1.000.528 | 1.002.328 |
| `sort_tasks.csv` | 1 yêu cầu phân loại/lượt kho | `sort_task_id` | 238.113 | 238.313 |
| `transfer_tasks.csv` | 1 yêu cầu chuyển kiện giữa kho | `transfer_task_id` | 55.979 | 56.079 |
| `delivery_tasks.csv` | 1 yêu cầu giao/kiện/lần | `delivery_task_id` | 202.977 | 203.177 |
| `return_tasks.csv` | 1 yêu cầu hoàn kiện | `return_task_id` | 3.751 | 3.781 |
| **Tổng** | | | **2.270.049** | **2.272.919** |

### Bằng chứng nguồn và các tham số

| Nội dung | Giá trị |
|---|---|
| Kết quả kiểm thử sạch | 76/76 PASS, `docs/validation_log.txt` và `validation_results.json` |
| Đối chiếu lỗi raw | 16/16 file PASS, `docs/dirty_validation_log.txt`; chỉ kiểm tra việc chèn lỗi, không phải raw đã sạch |
| Trạng thái 183.434 vận đơn | 178.447 giao thành công, 3.742 đã hoàn, 1.245 chưa xong |
| Giao đúng hạn (bản sạch) | 127.998 trong số 178.447 đơn giao thành công; định nghĩa KPI chính thức còn phải chốt |
| Chuyển kho | 55.105 vận đơn cần chuyển kho, 54.812 lượt chuyển đi hoàn thành, 1.141 lượt chuyển hoàn |
| Chuyến | 119.294 chuyến, 84.334 chuyến nhiều kiện |
| Giao lại | 20.708 lần đã thực hiện; 24.497 lần giao thất bại |
| Kho | 939 ngày-kho đạt giới hạn phân loại; tồn cuối ngày lớn nhất 445; 1.112 lượt lưu kho còn mở cuối kỳ |
| Seed | Sinh sạch 20261130, chèn lỗi 20261201 |
| Tham số giả định | Tăng trưởng 16% năm 2025; mùa vụ Tết, tháng 7, sale tháng 9–12; khoảng 30% đơn khác kho; xác suất thành công lần 1/2/3 là 89/79/70% |
| Công suất | 85/88/110/114 kiện phân loại/ngày theo 4 kho; không phải giới hạn nhập, xuất hay sức chứa kho |
| Định mức | 5 kiện/giờ cho lấy/giao, 10 kiện/giờ phân loại; trung chuyển chưa có định mức kiện/giờ, dùng giới hạn chuyến |

Các kết quả trên lấy từ log/manifest của bản đã sinh; chưa chạy lại SQL hoặc kiểm chứng toàn bộ bằng pipeline. Mùa vụ, kết quả giao và tốc độ xử lý được mô phỏng; không coi là khám phá thống kê doanh nghiệp thật.

### Dữ liệu bẩn và nguyên tắc xử lý

| Lỗi | Số lỗi | Hướng xử lý đề xuất |
|---|---:|---|
| DUPLICATE | 2.870 | Loại dòng trùng đã xác nhận, kiểm tra xung đột khóa |
| ALT_TIMESTAMP | 2.020 | Parse ISO hoặc DD/MM/YYYY HH:MM:SS |
| WHITESPACE | 806 | TRIM |
| MISSING | 520 | Phân biệt NULL hợp lệ của PENDING; suy ra nếu quan hệ tin cậy duy nhất, nếu không Unknown/NULL/cách ly |
| CASE_VARIANT | 463 | Chuẩn hóa mã/trạng thái, không bỏ dấu tùy tiện |
| NEGATIVE_WEIGHT | 200 | NULL + cờ lỗi, không loại cả đơn nếu vẫn định danh được |
| ZERO_WEIGHT | 100 | Tương tự |
| ALT_DATE | 100 | Parse DD/MM/YYYY rõ ràng |
| BAD_CHRONOLOGY | 100 | Kiểm tra OUT/IN và chuyến; cách ly hoặc phục hồi từ nguồn tin cậy có căn cứ, không tự đảo mốc |
| UNKNOWN_KEY | 80 | Mã dịch vụ lạ → Unknown; không tự bịa SLA |
| BAD_TIMESTAMP | 40 | NULL/cách ly theo ảnh hưởng đến định danh và Measure |
| **Tổng** | **7.299** | 2.870 dòng trùng thêm vào + 4.429 lỗi thay đổi giá trị |

Raw nạp nguyên dạng chuỗi, không đặt PK/FK cứng khiến dữ liệu bẩn bị loại ngay. Staging làm sạch, phân biệt trường lỗi với NULL hợp lệ, lưu lý do. `reference_clean` và `docs/injected_errors.csv` chỉ phục vụ đối soát ngoài pipeline; không dùng như nguồn sửa dữ liệu. Mẫu số KPI chỉ gồm trường hợp đủ điều kiện, không đổi NULL thành 0 bừa bãi. Đối soát số dòng: raw = dòng chấp nhận + dòng trùng loại + dòng cách ly, thống nhất đơn vị đếm.

## 6. Những số đo ứng viên cần thảo luận (CHƯA chốt thiết kế Fact)

| Nghiệp vụ | Số đo có thể tính | Điều cần tránh |
|---|---|---|
| Lấy hàng | Số yêu cầu/đã lấy; chờ lấy = picked_at − created_at; thao tác = picked_at − service_start_at | Không đồng nhất thời gian chờ với giờ lao động |
| Chuyến/điểm dừng | Số chuyến duy nhất, số kiện/chuyến, thời lượng end_at − start_at, tỷ lệ lấp đầy | Không đếm chuyến theo mỗi kiện; không cộng lặp thời lượng |
| Kho | Lưu kho mỗi visit = OUT − IN; chờ phân loại, thời gian phân loại, chờ xuất; tồn lũy kế IN − OUT; phân loại xong/công suất | Tồn là số tại thời điểm, không cộng tồn qua ngày; lượt mở tính riêng; không lấy OUT cuối trừ IN đầu; công suất phân loại không phải giới hạn xuất kho |
| Trung chuyển | Số kiện chuyển, số chuyến chuyển, thời gian arrived_at − departed_at, chờ chuyển | Phân biệt chiều FORWARD và RETURN, đừng tính thời gian đi xe vào lưu kho |
| Giao hàng | Số lần giao, số đơn giao thành công, đúng hạn, thành công lần đầu, nguyên nhân thất bại | Phân biệt yêu cầu PENDING, lần có kết quả và vận đơn duy nhất; chốt mẫu số đúng hạn |
| Hoàn hàng | Số đơn chờ hoàn, đã hoàn, thời gian hoàn | Không coi FAILED hoặc REFUSED là đã trả người gửi |
| Nhân sự | Giờ ca thực tế, năng lực khả dụng theo vai trò, khối lượng sẵn sàng và hoàn thành, tồn nhiệm vụ, số giờ chuyến | Không dùng COUNT(DISTINCT người có việc) làm năng lực; không suy tuyển chính xác từ giả định; phân biệt nhu cầu và lượng đã xử lý |
| Tổng hợp | Tổng tử số / tổng mẫu số hợp lệ; so sánh cùng kỳ 2024–2025 | Không AVG các giá trị AVG, không cộng tỷ lệ hoặc giá trị tiền lặp giữa Fact |

Đã chốt 3 phòng ban, 8 câu hỏi, 6 Fact, 12 Dimension, 4 Mart; tham chiếu T03–T06. 6 câu hỏi và 3 Fact của v2 chỉ là tham khảo, không phải đặc tả v3.1.

## 7. Ràng buộc thiết kế và giới hạn

- Thiết kế từ câu hỏi → nghiệp vụ → grain → Dimension → Fact/Measure → Mart; sơ đồ Northwind-style tách nhóm khóa/số đo, nhưng không bịa hình mẫu cô chưa cung cấp. Mỗi Fact có định nghĩa PK duy nhất và FK vật lý phù hợp; không buộc Fact nào cũng cần khóa thay thế riêng nếu PK tự nhiên/tổ hợp phù hợp grain. dbt tests không thay thế ràng buộc SQL Server. Chọn materialization/DDL và chiến lược rebuild bảo toàn quan hệ, kiểm tra qua catalog SQL Server. Tránh join Fact khác grain trực tiếp gây nhân dòng.
- SCD nếu có nhu cầu nghiệp vụ lịch sử thật trong dữ liệu, không thêm chỉ để làm phức tạp. Chốt cách tạo surrogate key ổn định, không mặc định ROW_NUMBER ổn định khi danh mục đổi.
- Mô phỏng không có liên tỉnh, GPS/tối ưu tuyến, địa chỉ thật, trọng tải kg, hủy đơn, thất lạc, khiếu nại, hoàn thất bại; chuyến về trong ngày; hàng chuyển kho đích xử lý sớm nhất hôm sau; vai trò nhân viên cố định; một số chuyến chỉ một kiện khi không có kiện khác sẵn sàng.
- Hỏa tốc vẫn qua kho; không trộn với giao trực tiếp theo yêu cầu. Cước/COD khai báo không mặc định doanh thu thực thu. Không tính COD/cước nhiều lần khi đi qua nhiều Fact.
- Bản sạch là chuẩn kiểm thử mô phỏng, không phải sự thật thị trường. 76/76 và 16/16 là log kiểm thử nguồn, không phải dbt/SQL/website đã hoàn thành.

## 8. Hồ sơ và cách tiếp tục ở chat mới

| Tài liệu | Dùng để làm gì |
|---|---|
| `ExpressCourierDW_v3_1_CONTEXT_UPDATED.md` | Ngữ cảnh, góp ý, quy trình và quyết định đã chốt (file này) |
| `ExpressCourierDW_v3_1_TASKS_UPDATED.md` | Backlog, thứ tự phụ thuộc, tiêu chí nghiệm thu và nhật ký tiến độ |
| `ExpressCourierDW_v3_1_data.zip` | 16 CSV raw + 16 CSV reference_clean + manifest + script + tài liệu |
| `README.md`, `docs/data_dictionary.md` trong ZIP | Quy tắc mô phỏng, từng trường dữ liệu, khóa nguồn, giới hạn |
| `docs/data_quality_guide.md`, `docs/injected_errors.csv` | Danh mục lỗi và bằng chứng để kiểm thử làm sạch |
| `docs/validation_results.json`, `docs/dirty_profile.json` | Số liệu đã ghi nhận từ các lần kiểm thử nguồn |
| Báo cáo và code v1/v2 | Chỉ dùng đối chiếu lịch sử, không coi schema/số liệu cũ là v3.1 |

**Prompt tiếp nối:**

> Đọc 6 tài liệu trong hồ sơ thiết kế đã chốt và ZIP dữ liệu v3.1. Bắt đầu T07 audit read-only tại D:\ExpressCourierDW. Giữ nguyên flow nghiệp vụ, 8 câu hỏi, 6 Fact, 12 Dimension, 4 Mart/9 view; không sửa dữ liệu nguồn hoặc DB cũ. Chưa tuyên bố SQL/dbt/website đã chạy. Nêu phần tái sử dụng, rủi ro, môi trường, backup và kế hoạch trước khi triển khai. Cập nhật tiến độ bằng bằng chứng thực tế.
