"""Đối chiếu bản raw với bản sạch và nhật ký lỗi; không phải pipeline làm sạch."""
import csv,hashlib,json
from pathlib import Path
from collections import defaultdict,Counter
ROOT=Path(__file__).resolve().parents[1]
def main():
    clean=ROOT/'data/reference_clean'; raw=ROOT/'data/raw'; docs=ROOT/'docs'; m=json.loads((raw/'manifest.json').read_text(encoding='utf-8')); cm=json.loads((clean/'manifest.json').read_text(encoding='utf-8'))
    errors=defaultdict(dict)
    with (docs/'injected_errors.csv').open(encoding='utf-8-sig') as f:
        for e in csv.DictReader(f):
            n=int(e['source_row_number']); assert n not in errors[e['table_name']]; errors[e['table_name']][n]=e
    results=[]
    for name,meta in m['files'].items():
        stem=Path(name).stem; es=errors[stem]; seen=set(); dup=Counter(); count=0
        with (clean/name).open(encoding='utf-8-sig',newline='') as a,(raw/name).open(encoding='utf-8-sig',newline='') as b:
            aa=csv.reader(a); bb=csv.reader(b); h=next(aa); assert h==next(bb)
            for i,r in enumerate(aa,2):
                q=next(bb); e=es.get(i); count+=1
                if e:
                    seen.add(i); ix=h.index(e['column_name']); assert r[0]==e['source_key'] and r[ix]==e['clean_value']
                    if e['error_type']=='DUPLICATE': dup[tuple(r)]+=1; assert r==q
                    else: r[ix]=e['dirty_value']; assert r==q
                else: assert r==q,(name,i)
            extra=Counter(tuple(r) for r in bb)
            assert extra==dup and seen==set(es) and count==cm['files'][name]['rows'] and count+sum(extra.values())==meta['rows']
        assert hashlib.sha256((raw/name).read_bytes()).hexdigest()==meta['sha256']
        print('PASS',name,'rows',meta['rows'],'injected',len(es)); results.append({'file':name,'status':'PASS','injected':len(es),'rows':meta['rows']})
    assert set(errors).issubset({Path(x).stem for x in m['files']})
    print(f'{len(results)}/{len(results)} PASS'); (docs/'dirty_validation_results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__': main()
