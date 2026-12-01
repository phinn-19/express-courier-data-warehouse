"""Write the requested T09 handoff only from completed SQL/dbt acceptance evidence."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from environment import ROOT,SERVER,DATABASE
from t09_support import EVIDENCE,dump,file_state

RULES={
'cities':'Mã viết hoa, tên Unicode giữ nguyên dấu; city_id duy nhất.',
'hubs':'Mã kho/thành phố chuẩn hóa; kiểm tra city_id.',
'areas':'Tên địa danh viết hoa đầu từng từ Unicode; kiểm tra city/hub và thành phố của kho phụ trách.',
'services':'Mã chuẩn hóa; SLA/giờ lấy là số nguyên dương; không suy SLA cho mã lạ.',
'employees':'Vai trò/hợp đồng đúng miền; hire_date ISO hoặc DD/MM; kiểm tra kho.',
'employee_shifts':'WORKED/OFF/ABSENT; NULL kế hoạch/thực tế theo trạng thái; employee/hub/role/ngày ca, thứ tự giờ và ngày vào làm.',
'hub_daily_capacity':'Khóa hub_id + work_date; công suất nguyên dương; chỉ giới hạn phân loại hoàn thành/ngày.',
'shipments':'Khu vực gửi/nhận, kho và thành phố; service Unknown thành NULL + ERROR; cân nặng <=0, ngày hỏng thành NULL, giữ vận đơn.',
'courier_trips':'Ca/người/kho/vai trò/thời gian; 10/12/40 kiện theo loại; tải nhiều kiện, kiện trùng và linkage không đầy đủ; không nhân giờ chuyến.',
'trip_stops':'AREA/HUB và NULL không áp dụng; thứ tự, thời gian, chuyến và cùng khu vực/kho đích.',
'pickup_tasks':'Khóa nhiệm vụ, shipment/trip/stop; tạo đơn <= phục vụ <= lấy xong; liên kết cụm gửi; thiếu shipment vẫn giữ yêu cầu có định danh.',
'hub_events':'event_id và grain visit + event_type; IN/SORT_START/SORT_END/OUT theo cùng lượt; đối chiếu chuyến; OUT sai thành NULL + UNKNOWN_PRESENCE.',
'sort_tasks':'Khóa nhiệm vụ/lượt; INITIAL/TRANSFER_IN; nhập kho <= start <= end, TRANSFER_IN ngày sau; ca và hard capacity; định mức nhân viên không là trần.',
'transfer_tasks':'FORWARD/RETURN; kho nguồn/đích cùng thành phố, hai visit đúng kiện/kho; requested <= ready <= depart <= arrive; đối chiếu chuyến/OUT/IN.',
'delivery_tasks':'Lần 1–3, giao lại sau FAILED và ngày sau; COMPLETED khác DELIVERED; PENDING và future-ready hợp lệ; lý do/COD, visit/trip/stop và OUT.',
'return_tasks':'Hoàn người gửi có returned_at; REFUSED/MAX_ATTEMPTS; kho gốc, visit/trip/stop và OUT; không tính như lần giao người nhận.',
}

def load(name):return json.loads((EVIDENCE/name).read_text(encoding='utf-8'))

def finalize():
    a=load('acceptance.json');o=load('oracle_evaluation.json');s=load('snapshot_contract.json');f=load('scenario_acceptance.json');r=load('replay.json')
    static=load('static_verification.json');compile_probe=load('impact_compile_probe.json')
    reconcile=load('reconciliation_query.json')
    if any(v['status']!='PASS' for v in (a,o,s,f,r,static,compile_probe,reconcile)) or not a.get('full_raw_verification'):
        raise RuntimeError('T09_COMPLETE_ACCEPTANCE_REQUIRED')
    if any(x['unexpected_changes'] for x in o['independent_reference_comparison'].values()):raise RuntimeError('UNEXPLAINED_REFERENCE_DIFFERENCE')
    build_path=Path(a['build']);build=json.loads((build_path/'run.json').read_text(encoding='utf-8'))
    snapshots={x['snapshot_id'] for x in (a['binding'],build,s)}
    if len(snapshots)!=1:raise RuntimeError('EVIDENCE_SNAPSHOT_MISMATCH')
    baseline=load('baseline.json');current=file_state()
    new=sorted(set(current)-set(baseline['files']))
    new=sorted(set(new)|{'scripts/v31/t09_support.py','docs/v3_1/T09_STAGING_REPORT.md','docs/v3_1/T09_EVIDENCE_SUMMARY.json'})
    changed=['docs/v3_1/ExpressCourierDW_v3_1_CONTEXT_UPDATED.md','docs/v3_1/ExpressCourierDW_v3_1_TASKS_UPDATED.md']
    attempts=[];samples=[]
    for p in sorted(EVIDENCE.glob('*/run.json')):
        d=json.loads(p.read_text(encoding='utf-8'))
        attempts.append({'evidence':str(p.parent),'run_id':d['run_id'],'status':d['status'],'processing_version':d['processing_version'],
         'elapsed_seconds':d.get('elapsed_seconds'),'actions':[{'action':v['action'],'exit_code':v['exit_code'],'elapsed_seconds':v['elapsed_seconds'],
         'passed_resources':sum(z['status'] in ('success','pass') for z in v.get('results',[]))} for v in d['dbt']]})
        samples.extend(v for action in d['dbt'] for v in action.get('capacity_samples',[]))
    peak={k:max(float(x[k]) for x in samples) for k in ('data_used_mib','data_allocated_mib','log_used_mib','log_allocated_mib')}
    counts=a['counts'];retained=sum(x['retained'] for x in counts.values());dups=sum(x['duplicates_removed'] for x in counts.values());quarantine=sum(x['quarantined'] for x in counts.values())
    quality={k:sum(x['quality'].get(k,0) for x in counts.values()) for k in ('VALID','NORMALIZED','RETAINED_INVALID')}
    tests=[v for x in build['dbt'] if x['action']=='test' for v in x['results'] if v['unique_id'].startswith('test.')]
    reference=o['independent_reference_comparison']
    total_differences=sum(x['differing_cells'] for x in reference.values())
    timing_rows=['| Run UUID (rút gọn) | Trạng thái | dbt run (giây) | dbt test (giây) | Tổng (giây) |','|---|---|---:|---:|---:|']
    for attempt in attempts:
        durations={v['action']:v['elapsed_seconds'] for v in attempt['actions']}
        timing_rows.append(f'| `{attempt["run_id"][:8]}` | {attempt["status"]} | {durations.get("run","—")} | {durations.get("test","—")} | {attempt["elapsed_seconds"]} |')
    summary={'task':'T09','status':'DONE','date_local':'2026-11-30','timezone':'Asia/Saigon','server':SERVER,'database':DATABASE,
      'branch':'feature/v3-1-t07','binding':a['binding'],'design_unchanged':'8 questions / 6 Facts / 12 Dimensions / 4 Marts / 9 reporting views; none of T10+ built',
      'source_count':16,'staging_model_count':16,'technical_model_count':len(a['models'])-16,'models':a['models'],
      'row_totals':{'raw':sum(x['raw'] for x in counts.values()),'retained':retained,'duplicates_removed':dups,'quarantined':quarantine,'retained_quality':quality},
      'row_counts':counts,'rules_by_table':RULES,'issue_summary':a['issue_summary'],'record_summary':a['record_summary'],'samples':a['samples'],
      'future_ready_2026':a['future_ready_2026'],'visit_types':a['visit_types'],'shift_states':a['shift_states'],
      'dbt_tests':{'passed':sum(x['status']=='pass' for x in tests),'total':len(tests),'path':str(build_path/'test')},
      'SQL_acceptance':{'status':a['status'],'passed':sum(x['status']=='PASS' for x in a['checks']),'total':len(a['checks']),'checks':a['checks']},
      'snapshot_contract':s,'scenario_checks':f,'replay':r,'post_transform_oracle_evaluation':o,
      'static_verification':static,'impact_compile_probe':compile_probe,'archive_sha256':a['archive_sha256'],'head':a['head'],
      'standalone_reconciliation_results':reconcile,
      'initial_oracle_evaluation_observation':load('initial_oracle_observation.json'),
      'raw_verification_setup_first_attempt':{'status':'FAIL','evidence':'logs/t09/acceptance_raw_helper_first_attempt.json','reason':'Verifier FileInfo.content_sha was initially unset; initialized from the original T08 verified source_content_sha256 and reran full acceptance. No Transform/Raw repair was performed.'},
      'irrecoverable_cells_compared_to_clean':total_differences,'unexpected_reference_changes':sum(x['unexpected_changes'] for x in reference.values()),
      'raw_full_verification':a['full_raw_verification'],'capacity_final':a['capacity'],'storage_by_schema':a['storage_by_schema'],
      'capacity_peak_observed':peak,'capacity_sampling':'nominal 2 seconds; highest observed samples, not an absolute instantaneous peak',
      'attempts':attempts,'files_created':new,'files_modified':changed,
      'evidence_root':str(EVIDENCE),'reconciliation_sql':'sql/v3_1/T09_Reconcile.sql',
      'limitations':['Phạm vi ảnh hưởng dùng ngày ca/cohort và IN còn tin cậy; thiếu mốc thì mở rộng cả kỳ, không rõ kho thì mở rộng các kho có thể liên quan. T10 phải áp cờ đúng Measure và không coi mất OUT là OPEN.',
        'dbt rebuild Staging từng bảng. Reader phải yêu cầu publication SUCCESS và cùng _run_id ở đủ 16 bảng; không đọc kết quả dở dang hoặc đã thất bại.',
        'Raw được so toàn bộ trường/metadata với CSV sau Transform. Bảo toàn legacy được kiểm tra bằng catalog/cột/khóa/FK/số dòng; chưa hash toàn bộ nội dung từng dòng legacy.',
        'Ledger giữ khóa issue theo snapshot/processing version; bảng dbt hiện hành thay thế lượt trước. Không có dọn lịch sử tự động.',
        'Sysadmin có thể tự bỏ qua guard ứng dụng; giữ nguyên Windows Authentication cục bộ có mã hóa từ T07.',
        'Chỉ đo Raw/Staging/bảng kỹ thuật. Fact/Dimension/Mart/web và nghiệm thu KPI toàn pipeline thuộc T10 trở đi, chưa triển khai.']}
    dump(ROOT/'docs/v3_1/T09_EVIDENCE_SUMMARY.json',summary)
    md=['# T09 — Làm sạch và chuẩn hóa Staging ExpressCourierDW v3.1','',
      '**Kết quả: DONE trong phạm vi T09 — nghiệm thu SQL Server thực tế ngày 30/11/2026, giờ Việt Nam.**',
      f'16 nguồn, 16 model Staging; {len(a["models"])-16} model kỹ thuật chuẩn hóa/kiểm tra/audit. dbt test {len(tests)}/{len(tests)} PASS; nghiệm thu SQL {len(a["checks"])}/{len(a["checks"])} PASS; {len(f["checks"])}/{len(f["checks"])} kiểm thử tình huống PASS. Chạy lại cùng phiên bản xử lý không nhân bản.',
      '',f'Raw = **2.272.919 = {retained:,} giữ lại + {dups:,} trùng loại + {quarantine:,} cách ly**. Số giữ lại gồm dòng có cờ lỗi, không có nghĩa dữ liệu hoàn toàn sạch.',
      '', '## Phạm vi và bảo toàn','',
      f'Giữ `D:\\ExpressCourierDW`, nhánh `feature/v3-1-t07`; chỉ ghi `{DATABASE}` trên `{SERVER}`. Không commit/push. T03–T06, guard T07, cấu hình và pipeline legacy giữ nguyên từng byte so với baseline. Không tạo Fact, Dimension, Mart hoặc website. 8 câu hỏi, 6 Fact, 12 Dimension, 4 Mart/9 view đã duyệt không đổi.',
      '', 'Đã đọc CONTEXT/TASKS, T03–T06, báo cáo và JSON evidence T07/T08, raw_contract.json, từ điển dữ liệu và hướng dẫn chất lượng trong ZIP. Transform chỉ đọc SQL Raw đã lọc snapshot; không đọc CSV sạch hay nhật ký chèn lỗi. Hai nguồn đối soát chỉ mở trong script đánh giá độc lập sau khi Transform thành công.',
      '', '## Hợp đồng snapshot và publication','',
      f'- Snapshot: `{build["snapshot_id"]}`; dataset version `{build["dataset_version"]}`.',
      f'- Phiên bản xử lý SHA-256: `{build["processing_version"]}`; lượt nghiệm thu cuối `{build["run_id"]}`.',
      '- Wrapper xác minh một lần active chính thức READY, 16 file COMMITTED/hash/số dòng đúng contract, rồi đóng băng UUID/version bằng dbt vars. Mỗi nguồn dùng `WHERE _snapshot_id = UUID` và READY; mỗi model có pre-hook guard T07 và kiểm tra binding `audit.TransformRun`. Không model nào tự đọc active pointer.',
      '- Bốn kết nối mới đọc 16 nguồn không cần SESSION_CONTEXT: đúng 2.272.919 dòng, loại trừ 297 fixture. Thử UPDATE active pointer sang UUID khác trong transaction, đọc đồng thời vẫn giữ UUID cũ, rồi rollback; không công bố snapshot fixture vào kênh chính thức. Đây là kiểm thử pointer trong transaction, không tuyên bố đã công bố một dataset chính thức mới.',
      '- `audit.TransformRun` lưu UUID/version/processing version, trạng thái/thời gian/log. Sau run và test thành công mới ghi ledger và `audit.TransformPublication`. Khi đọc downstream, phải kiểm tra SUCCESS và `_run_id` của đủ 16 bảng theo `T09_Reconcile.sql`; dbt rebuild từng bảng chưa phải publication nguyên tử cho reader không tuân thủ kiểm tra này.',
      '', '## Chuẩn hóa, NULL và xử lý cuối cùng','',
      'TRIM và chuẩn hóa tab/CR/LF/NBSP; mã và enum viết hoa, tên khu vực viết hoa đầu từng từ theo quy ước địa danh Unicode, các tên còn lại giữ chữ nguồn và dấu. Chuỗi rỗng thành NULL theo ngữ cảnh. Ngày chỉ nhận YYYY-MM-DD hoặc DD/MM/YYYY; timestamp chỉ nhận YYYY-MM-DD HH:MM:SS hoặc DD/MM/YYYY HH:MM:SS bằng TRY_CONVERT style 23/120/103 và kiểm tra hình dạng. Không parse theo locale, không đổi giờ nghiệp vụ Việt Nam sang UTC. Metadata kỹ thuật có hậu tố `_utc`.',
      '', 'Dòng trùng hoàn toàn nhận diện bằng hash toàn bộ trường nghiệp vụ và giữ ordinal đầu. Sau loại trùng, cùng khóa nhưng khác payload thì cách ly tất cả phiên bản; không chọn tùy tiện một dòng. Thiếu khóa định danh chính cũng cách ly. Bộ chính thức không có hai trường hợp này; fixture SQL đã kiểm tra cả xung đột, thiếu khóa và ưu tiên loại trùng. Thiếu mã liên quan nhưng còn định danh nhiệm vụ thì giữ dòng, không tự suy mã từ nguồn khác.',
      '', 'Mỗi dòng Staging thuộc đúng một nhóm VALID, NORMALIZED hoặc RETAINED_INVALID. DUPLICATE và QUARANTINED nằm ngoài Staging. Mỗi trường có `_q_<field>` = VALID / ERROR / NOT_APPLICABLE / NOT_OCCURRED; lỗi liên kết có thể giữ mã để truy vết nhưng `_q_` là ERROR. Trường số/ngày/mã tham chiếu không hợp lệ được NULL khi action=NULL_FIELD. FLAG_ONLY giữ giá trị và gắn lỗi quan hệ. Không đổi âm thành dương, không đảo thời gian, không dùng 0 che thiếu.',
      '', 'T10 không được dùng `_quality_status=VALID` làm bộ lọc chung loại cả dòng: NORMALIZED và phần còn tin cậy của RETAINED_INVALID vẫn có giá trị. Áp cờ từng trường/quan hệ cho đúng Measure. Cân nặng lỗi không loại số đơn Q1/Q2; thiếu người/ca không tự xóa nhiệm vụ có ready/completion hợp lệ khỏi Q5.',
      '',f'Nhóm giữ lại: {quality["VALID"]:,} VALID; {quality["NORMALIZED"]:,} NORMALIZED; {quality["RETAINED_INVALID"]:,} RETAINED_INVALID.',
      '', '## Quy tắc và số dòng từng bảng','',
      '| Bảng / model Staging | Raw | Giữ | Trùng loại | Cách ly | Quy tắc chính |','|---|---:|---:|---:|---:|---|']
    for t,x in counts.items():md.append(f'| `{t}` / `stg_{t}` | {x["raw"]:,} | {x["retained"]:,} | {x["duplicates_removed"]:,} | {x["quarantined"]:,} | {RULES[t]} |')
    md+=['','## Audit, quarantine và phạm vi ảnh hưởng','',
      '`audit.dq_issue` lưu bảng, snapshot/raw_row_id, file/record number, mã lỗi, trường, chuỗi nguồn nguyên bản, quy tắc, action, xử lý cuối cùng, run/version và checked_at_utc. Unique index chống trùng cùng mã/trường/dòng. `audit.DQIssueHistory` giữ lịch sử bằng PK snapshot + processing version + bảng + raw_row_id + mã + trường; chạy lại cùng phiên bản không thêm khóa cũ. `quarantine.rejected_rows` giữ payload gốc, lineage, lý do qua audit và run/version; hiện 0 dòng là kết quả thực tế, không bỏ qua cơ chế.',
      '', '`audit.dq_impact` giữ shipment/visit/trip/shift, câu hỏi ảnh hưởng, kho biết được hoặc ALL_POSSIBLE_HUBS. Lỗi nhân viên/ca chỉ ảnh hưởng Q6 trong ngày ca/chuyến/thao tác còn xác minh được; lỗi khu vực/dịch vụ theo ngày tạo đơn. OUT sai có phạm vi từ IN đã xác minh đến cutoff. Khi thiếu mốc tin cậy, mở rộng tới [2024-01-01,2026-01-01); không xóa dây chuyền các dòng liên quan. UNKNOWN_PRESENCE khác với Unknown trạng thái phân loại của một kiện đã xác nhận còn kho.',
      '', '### Thống kê issue (một dòng có thể có nhiều issue)','',
      '| Bảng | Mã | Action | Issue | Dòng ảnh hưởng trong mã |','|---|---|---|---:|---:|']
    for i in a['issue_summary']:md.append(f'| {i["source_table"]} | {i["error_code"]} | {i["action"]} | {i["issue_count"]:,} | {i["affected_records"]:,} |')
    md+=['','Không cộng cột dòng ảnh hưởng giữa các mã để suy số bản ghi lỗi. JSON có `record_summary` đếm distinct raw_row_id theo bảng và bảng phân nhóm cuối cùng.',
      '', '## Đối soát độc lập và lỗi không thể phục hồi','',
      f'Đánh giá sau Transform phát hiện {o["total_injected_entries"]:,}/{o["total_injected_entries"]:,} mục trong nhật ký lỗi. So sánh streaming toàn bộ trường của Staging với reference_clean: **{total_differences:,} ô khác**, đều là NULL có `_q_=ERROR`; **0 thay đổi ngoài giải thích**. Đây là chênh lệch được công bố, không lấy clean_value để sửa kết quả. Không ép KPI hoặc giá trị sau xử lý bằng bản sạch.',
      '', 'Các ô không phục hồi từ nguồn gồm thiếu mã khu vực/nhân viên/vận đơn/chuyến, cân nặng không hợp lệ, mã dịch vụ lạ, created_at hỏng và OUT sai thời gian. Mỗi ô bị lỗi giữ bản gốc trong Raw/audit; thông tin nghiệp vụ khác của dòng vẫn được sử dụng khi có đủ căn cứ.',
      '', '### Ví dụ trước/sau','', '| Bảng.trường | Trước | Sau | Cờ / mã |','|---|---|---|---|']
    for label,examples in a['samples'].items():
        for e in examples[:2]:
            bef=str(e['before_value']).replace('|','\\|');aft=str(e['after_value']) if e['after_value'] is not None else 'NULL'
            md.append(f'| `{label}` | `{bef}` | `{aft}` | {e["field_status"]} / {e["error_code"]} |')
    md+=['','## Nghiệp vụ và ảnh hưởng Q1–Q6','',
      '- Q1: giữ số đơn có định danh; 100 khu vực nhận thiếu và mã dịch vụ lạ thuộc Unknown, không gán tùy tiện. 40 ngày tạo hỏng không phân kỳ được.',
      '- Q2: COMPLETED vẫn có thể FAILED; giữ outcome, pending và lý do riêng. SLA/lead time phải dùng mốc hợp lệ, không coi nhóm lỗi là pending hoặc đã hoàn.',
      '- Q3/Q4b: phát hiện đủ 100 OUT sai, chuyển event_at thành NULL; không coi thiếu OUT hợp lệ là hàng chắc chắn còn kho. Tổng dwell toàn vận đơn và tồn đầy đủ cần coverage từ dq_impact. Nhiều visit, RETRY và các nhánh hoàn được giữ riêng.',
      '- Q4a: kiểm tra công suất phân loại cứng độc lập với định mức nhân viên. Requested khác effective-ready; TRANSFER_IN sớm nhất ngày sau nhập. Chưa xây tồn/Measure Fact.',
      '- Q4c: giữ 773 chuyến có cả FORWARD/RETURN. Thiếu trip/shipment linkage làm tải không xác định; không lấy phần đếm được làm đầy đủ và không nhân sức chở theo kiện.',
      '- Q5: giữ đủ 47 ready năm 2026 (33 DELIVERY, 9 RETURN, 5 TRANSFER); không dùng chúng làm ready/backlog tại cutoff 2025. Completion lỗi không tự suy thành chưa hoàn thành.',
      '- Q6: giữ WORKED/OFF/ABSENT. Thiếu nhân viên và quan hệ ca lỗi được gắn cờ; không loại mất giờ/nhiệm vụ của các KPI khác. Fixture chạy chính predicate production: 30 nhiệm vụ/ca thiếu mốc giờ đều bị gắn không đủ điều kiện; 30 thao tác tuần tự vượt định mức kế hoạch không bị coi là lỗi; hoạt động gắn OFF bị gắn lỗi. Phép tính tử/mẫu KPI sẽ được triển khai ở T10, không tuyên bố đã có Fact/KPI.',
      '', '## dbt thực tế, thời gian và dung lượng','',
      f'Bản nghiệm thu cuối: `{build_path}`. {len(a["models"])}/{len(a["models"])} model chạy thành công và {len(tests)}/{len(tests)} dbt test PASS. Hai lượt cùng processing version có nội dung/count/quality checksum giống nhau, số khóa ledger không tăng. Chi tiết và thời gian từng lượt trong JSON.',
      '',*timing_rows,
      '', '| Chỉ số | MiB |','|---|---:|',
      f'| Data dùng cuối | {a["capacity"]["data_used_mib"]:.3f} |',f'| Data cấp phát cuối | {a["capacity"]["data_allocated_mib"]:.3f} |',
      f'| Log dùng cuối | {a["capacity"]["log_used_mib"]:.3f} |',f'| File log cấp phát | {a["capacity"]["log_file_allocated_mib"]:.3f} |',f'| Log cấp phát khả dụng | {a["capacity"]["log_allocated_mib"]:.3f} |',
      f'| Data dùng cao nhất quan sát | {peak["data_used_mib"]:.3f} |',f'| Log dùng cao nhất quan sát | {peak["log_used_mib"]:.3f} |',
      '', 'Lấy mẫu danh nghĩa mỗi 2 giây; đây là mức lớn nhất đã quan sát, không phải cam kết đỉnh tức thời. Không shrink, không đổi giới hạn DB. Dung lượng toàn pipeline DW/Mart tương lai chưa được đo.',
      '', 'Các lần chưa đạt được giữ nguyên: lần đầu lỗi cột SQL nhập nhằng; lần tiếp theo Transform chạy được nhưng một test dùng alias từ khóa RULE. Đã sửa generator/test, chạy lại đủ bộ và không che log thất bại. Cảnh báo dbt unused legacy configuration không đưa model legacy vào target v3_1.',
      '', 'Đánh giá độc lập ban đầu cũng phát hiện một tên khu vực chưa chuẩn hóa và cách chấm trùng dùng ordinal dòng gốc thay vì bản sao. Đã sửa quy tắc Unicode tổng quát và cách đối chiếu hash; không lấy clean_value để cập nhật Staging. JSON đánh giá latest ban đầu đã bị ghi lại bởi lần sau; `initial_oracle_observation.json` ghi rõ quan sát từ console của phiên, không phải bản sao byte của JSON cũ. Các lần đánh giá từ đây có file UTC riêng để giữ lịch sử.',
      '', 'Một lượt xác minh Raw đầy đủ dừng vì script nghiệm thu chưa truyền content_sha gốc cho helper T08. Đã khởi tạo từ hash nguồn đã xác minh trong audit.RawFile và chạy lại đủ 16 bảng. Bản lần đầu và nguyên nhân được giữ tại `acceptance_raw_helper_first_attempt.json`; không thay đổi Transform hoặc phục hồi Raw trong bước sửa verifier.',
      '', '## Model kỹ thuật và file thay đổi','',
      'Ngoài 16 `stg_*` ở bảng trên, các model sau phục vụ riêng T09; không phải Fact/Dimension/Mart:','']
    md += ['- `'+n['schema']+'.'+n['name']+'`' for n in a['models'] if n['schema']!='stg']
    md+=['','File mới:','']+['- `'+x+'`' for x in new]
    md+=['','File cập nhật:','']+['- `'+x+'`' for x in changed]
    md+=['','Log, manifest, run_results, checkpoint và kết quả kiểm thử chi tiết nằm trong `logs/t09/` đã được Git ignore. JSON summary mang theo kết quả máy đọc được. Hash file trong JSON và baseline được kiểm tra riêng; không sửa các công việc có sẵn.',
      '', '## Chạy lại và truy vấn nghiệm thu','',
      '```powershell',"$env:PYTHONUTF8='1'",'.\\.venv-dbt\\Scripts\\python.exe -B scripts/v31/run_staging.py',
      '.\\.venv\\Scripts\\python.exe -B scripts/v31/accept_t09.py --verify-raw',
      '.\\.venv\\Scripts\\python.exe -B scripts/v31/verify_t09_scenarios.py',
      '# Chỉ sau khi Transform thành công:',
      '.\\.venv\\Scripts\\python.exe -B scripts/v31/evaluate_t09_oracle.py --compare-reference','```','',
      'Dùng `sql/v3_1/T09_Reconcile.sql` để kiểm tra publication và đối soát đủ 16 bảng. Mẫu nguyên tắc:','',
      '```sql','SELECT source_table,error_code,COUNT_BIG(*) issue_count,',
      '       COUNT(DISTINCT _raw_row_id) affected_records','FROM audit.dq_issue GROUP BY source_table,error_code;',
      '-- Raw đếm với UUID của TransformRun, không lấy active độc lập từng bảng.',
      '-- Raw = retained + duplicate + quarantined; kiểm tra _run_id của đủ 16 bảng.','```','',
      '## Giới hạn và bàn giao','']+['- '+x for x in summary['limitations']]
    md+=['','T09 DONE không có nghĩa đã phục hồi mọi ô mất dữ liệu hoặc đã nghiệm thu KPI DW. T10 vẫn TODO, chưa bắt đầu.']
    (ROOT/'docs/v3_1/T09_STAGING_REPORT.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
    # Source code hashes exclude the two generated handoff documents to avoid self-reference.
    summary['code_sha256']={x:hashlib.sha256((ROOT/x).read_bytes()).hexdigest() for x in new if (ROOT/x).exists() and x not in ('docs/v3_1/T09_EVIDENCE_SUMMARY.json','docs/v3_1/T09_STAGING_REPORT.md')}
    dump(ROOT/'docs/v3_1/T09_EVIDENCE_SUMMARY.json',summary)
    print('T09 handoff written from PASS evidence:',len(tests),'dbt tests;',len(a['checks']),'SQL checks')

if __name__=='__main__':finalize()
