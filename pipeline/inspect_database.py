"""Explicit SELECT-only catalog verification; no locks, writes, ETL or cloud sync."""
import argparse
import json
from pathlib import Path
import pyodbc

def safe_value(value):
    if not value or any(c in value for c in ';{}\r\n'):
        raise ValueError('Invalid connection option')
    return '{'+value+'}'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--server',required=True);p.add_argument('--database',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    idx=json.loads((root/'evidence/accepted/INDEX_EVIDENCE.json').read_text(encoding='utf-8'))
    cs='DRIVER={ODBC Driver 18 for SQL Server};SERVER='+safe_value(a.server)+';DATABASE='+safe_value(a.database)+';Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;APP=ExpressCourierSubmissionReadOnly;'
    with pyodbc.connect(cs,autocommit=True,timeout=10) as c:
        c.timeout=30
        cur=c.cursor()
        actual=cur.execute("SELECT CONVERT(nvarchar(128),SERVERPROPERTY('ServerName')),DB_NAME()").fetchone()
        if actual[1]!=a.database:raise RuntimeError('Unexpected destination database')
        pk=cur.execute("SELECT COUNT(*) FROM sys.key_constraints WHERE schema_id=SCHEMA_ID('dw') AND type='PK'").fetchval()
        fk=cur.execute("SELECT COUNT(*) FROM sys.foreign_keys WHERE schema_id=SCHEMA_ID('dw') AND is_disabled=0 AND is_not_trusted=0").fetchval()
        dim=cur.execute("SELECT COUNT(*) FROM sys.tables WHERE schema_id=SCHEMA_ID('dw') AND name LIKE 'dim[_]%'").fetchval()
        fact=cur.execute("SELECT COUNT(*) FROM sys.tables WHERE schema_id=SCHEMA_ID('dw') AND name LIKE 'fact[_]%'").fetchval()
        views=[r[0] for r in cur.execute("SELECT SCHEMA_NAME(schema_id)+'.'+name FROM sys.views WHERE SCHEMA_NAME(schema_id) IN ('mart_delivery','mart_hub','mart_transfer','mart_staff') ORDER BY 1")]
        indexes=[dict(table=r[0],name=r[1],disabled=bool(r[2])) for r in cur.execute("SELECT t.name,i.name,i.is_disabled FROM sys.indexes i JOIN sys.tables t ON t.object_id=i.object_id WHERE t.schema_id=SCHEMA_ID('dw') AND i.index_id>0 ORDER BY t.name,i.name")]
        report=dict(server=actual[0],database=actual[1],dimensions=dim,facts=fact,pk=pk,trusted_fk=fk,views=views,indexes=indexes,
                    accepted_index_reference=idx['retained_indexes'],scope='Catalog SELECTs only, not data/KPI regression')
    names={(r['table'],r['name']) for r in indexes if not r['disabled']}
    retained=idx['retained_indexes']
    expected={(r['table'],r['name']) for r in retained}
    report['missing_accepted_indexes']=[dict(table=t,name=n) for t,n in sorted(expected-names)]
    report['status']='PASS' if (dim,fact,pk,fk,len(views))==(12,6,18,48,9) and not report['missing_accepted_indexes'] else 'FAIL'
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
    if report['status']!='PASS':raise SystemExit(1)

if __name__=='__main__':main()
