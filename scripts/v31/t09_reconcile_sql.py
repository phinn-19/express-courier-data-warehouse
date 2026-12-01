"""Emit the read-only reconciliation query for reviewers and future T10 operators."""
from environment import ROOT
from raw_source import TABLES

def main():
    sql='''-- Read only. Uses the published Transform run, never the active Raw pointer.
IF DB_NAME()<>N'ExpressCourierDW_V3_1' THROW 51031,N'V31_DATABASE_REFUSED',1;
DECLARE @run_id UNIQUEIDENTIFIER,@snapshot_id UNIQUEIDENTIFIER;
SELECT @run_id=p.run_id,@snapshot_id=p.snapshot_id FROM audit.TransformPublication p
JOIN audit.TransformRun r ON r.run_id=p.run_id AND r.status='SUCCESS' WHERE p.channel='T09';
IF @run_id IS NULL THROW 51039,N'T09_SUCCESSFUL_PUBLICATION_REQUIRED',1;
IF EXISTS(SELECT 1 FROM audit.TransformRun WHERE status='RUNNING') THROW 51039,N'T09_TRANSFORM_IN_PROGRESS',1;
IF EXISTS(SELECT 1 FROM audit.dq_issue WHERE run_id<>@run_id) OR EXISTS(SELECT 1 FROM audit.dq_impact WHERE run_id<>@run_id)
 OR EXISTS(SELECT 1 FROM quarantine.rejected_rows WHERE run_id<>@run_id) THROW 51039,N'T09_AUDIT_NOT_PUBLISHED_RUN',1;
'''
    for t in TABLES:
        sql+=f"IF EXISTS(SELECT 1 FROM stg.stg_{t} WHERE _run_id<>@run_id OR _snapshot_id<>@snapshot_id) THROW 51039,N'T09_STAGING_NOT_PUBLISHED_RUN',1;\n"
    queries=[]
    for t in TABLES:
        queries.append(f'''SELECT N'{t}' source_table,r.n raw_rows,k.n retained_rows,d.n duplicates_removed,q.n quarantined_rows,
r.n-k.n-d.n-q.n reconciliation_difference
FROM (SELECT COUNT_BIG(*) n FROM raw.[{t}] WHERE _snapshot_id=@snapshot_id) r
CROSS JOIN (SELECT COUNT_BIG(*) n FROM stg.stg_{t}) k
CROSS JOIN (SELECT COUNT_BIG(*) n FROM transform.nrm_{t} WHERE _base_disposition='DUPLICATE') d
CROSS JOIN (SELECT COUNT_BIG(*) n FROM quarantine.rejected_rows WHERE source_table=N'{t}' AND _snapshot_id=@snapshot_id) q''')
    sql+='\nUNION ALL\n'.join(queries)+';\n'
    sql+='''SELECT source_table,error_code,action,COUNT_BIG(*) issue_count,COUNT(DISTINCT _raw_row_id) affected_records
FROM audit.dq_issue WHERE _snapshot_id=@snapshot_id GROUP BY source_table,error_code,action ORDER BY source_table,error_code;
SELECT * FROM audit.TransformRun WHERE run_id=@run_id;
-- An UNKNOWN_PRESENCE row must never be interpreted as a confirmed open warehouse visit.
SELECT source_table,error_code,scope_hub_id,geographic_scope,impact_state,COUNT_BIG(*) impact_rows
FROM audit.dq_impact GROUP BY source_table,error_code,scope_hub_id,geographic_scope,impact_state;
'''
    (ROOT/'sql/v3_1/T09_Reconcile.sql').write_text(sql,encoding='utf-8')
    print('Wrote read-only T09_Reconcile.sql')

if __name__=='__main__':main()
