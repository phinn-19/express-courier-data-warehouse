"""Render documentation SVGs from accepted physical key contracts (stdlib only)."""
from collections import defaultdict
from html import escape
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/images'

def load(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
def text(x,y,s,size=22,color='#142d45',weight=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}">{escape(str(s))}</text>'
def rect(x,y,w,h,fill='#ffffff',stroke='#cad8e1',radius=12):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}"/>'
def svg(w,h,title,body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}"><title>{escape(title)}</title><g font-family="Segoe UI,Arial,sans-serif">'+rect(0,0,w,h,'#f5f8fa','#f5f8fa',0)+body+'</g></svg>\n'

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    dims=load('config/v3_1/t10a_contract.json')['dimensions']
    specs=load('scripts/v31/t10_remaining_contract.json')
    visit=load('scripts/v31/t10b1_contract.json')
    facts={'fact_hub_visit':visit,**specs}
    links={}
    for name,spec in facts.items():
        d=defaultdict(list)
        for col,target in spec['foreign_keys'].items():d[target if target.startswith('dim_') else 'dim_'+target].append(col)
        links[name]=dict(d)
    assert sum(len(s['foreign_keys']) for s in facts.values())==48
    # A real role-playing star: fact_task's 14 FK columns reference 8 dimensions.
    groups=links['fact_task'];order=list(groups);body=text(60,70,'Star schema · Task operations',36,weight=700)
    body+=text(60,113,'1 fact · 8 referenced dimensions · 14 physical foreign keys',23,color='#526779')
    positions={n:(60 if i<4 else 1250,175+(i%4)*220) for i,n in enumerate(order)}
    for name,(x,y) in positions.items():
        startx=800 if x<800 else 1130;endx=x+400 if x<800 else x
        body+=f'<path d="M {startx} 590 C {(startx+endx)/2} 590 {(startx+endx)/2} {y+75} {endx} {y+75}" fill="none" stroke="#739ba8" stroke-width="2"/>'
    body+=rect(690,400,450,380,'#0d4657','#0d4657')
    body+=text(720,448,'dw.fact_task',28,'#ffffff',700)
    for i,s in enumerate(['PK task_key','Grain: task_type_key + source_task_id','task_count / completed_task_count','ready_at_effective / completed_at','order / ready / requested date roles','operational / transfer-to hub roles','sender / receiver area roles']):body+=text(720,493+i*36,s,18,'#dcebf0')
    for name,(x,y) in positions.items():
        body+=rect(x,y,400,185)
        body+=text(x+20,y+35,'dw.'+name,23,weight=700)+text(x+20,y+67,'PK '+dims[name]['pk'],18,color='#526779')
        for j,key in enumerate(groups[name]):body+=text(x+20,y+96+j*18,key,16,color='#315c6a')
    body+=text(60,1100,'Source: t10_remaining_contract.json + t10a_contract.json. No Fact-to-Fact joins.',19,color='#526779')
    (OUT/'star-schema.svg').write_text(svg(1710,1140,'ExpressCourierDW v3.1 Task Star Schema',body),encoding='utf-8')
    # Galaxy shown as a schema incidence matrix: each number is the exact count
    # of physical FK roles for that conformed dimension, not a Cartesian join.
    names=list(dims);f_names=['fact_shipment_lifecycle','fact_task','fact_hub_visit','fact_hub_daily','fact_courier_trip','fact_employee_shift']
    width=2210;height=1010;body=text(60,70,'Galaxy schema · Conformed dimensions',36,weight=700)
    body+=text(60,114,'6 facts · 12 dimensions · 18 primary keys · 48 physical foreign keys',24,color='#526779')
    body+=text(60,151,'Each filled cell is a relationship; the number counts distinct FK roles. Facts retain their own grain.',20,color='#526779')
    left=470;cw=137;top=370;rh=85
    for i,name in enumerate(names):
        x=left+i*cw
        body+=f'<text transform="translate({x+35},{top-20}) rotate(-42)" font-size="20" fill="#142d45">{escape(name)}</text>'
    for row,name in enumerate(f_names):
        y=top+row*rh;count=len(facts[name]['foreign_keys'])
        body+=rect(48,y-7,2050,rh-5,'#ffffff' if row%2==0 else '#edf3f6','#edf3f6',5)
        body+=text(66,y+27,name,22,weight=600)+text(66,y+55,f'{count} physical FK',17,color='#526779')
        for col,dim in enumerate(names):
            x=left+col*cw;roles=len(links[name].get(dim,[]))
            if roles:
                body+=rect(x+15,y+3,66,54,'#0d6576','#0d6576',8)+text(x+40,y+40,roles,26,'#ffffff',700)
            else:body+=text(x+40,y+40,'—',22,'#a0b1bd')
    body+=text(60,940,'Role-playing keys: Date, Hub and Area may have several FK roles. No additional dimensions or measures were invented.',21,color='#526779')
    body+=text(60,978,'Source: physical dimension/fact contracts; SCD Type 0/1. This relationship matrix is the six-star galaxy model.',19,color='#526779')
    (OUT/'galaxy-matrix.svg').write_text(svg(width,height,'ExpressCourierDW v3.1 Galaxy Schema relationship matrix',body),encoding='utf-8')
    # Conventional galaxy view: six separate stars share conformed dimensions.
    colors=['#166a86','#4f6ba1','#177b70','#9b6528','#7b5895','#526a41']
    body=text(60,70,'Galaxy schema · Six fact tables, shared dimensions',36,weight=700)
    body+=text(60,115,'12 dimensions · 6 fact grains · 48 physical FK roles, consolidated into shared-dimension links',23,color='#526779')
    dp={n:(50+(i%6)*355,180 if i<6 else 1280) for i,n in enumerate(names)}
    fp={n:(530+(i%2)*740,445+(i//2)*275) for i,n in enumerate(f_names)}
    for i,name in enumerate(f_names):
        x,y=fp[name]
        for dim,roles in links[name].items():
            dx,dy=dp[dim];fy=y if dy<y else y+200;de=dy+145 if dy<y else dy
            body+=f'<path d="M {x+240} {fy} C {x+240} {(fy+de)/2} {dx+160} {(fy+de)/2} {dx+160} {de}" fill="none" stroke="{colors[i]}" stroke-width="2.3" opacity="0.48"/>'
    for dim,(x,y) in dp.items():
        body+=rect(x,y,325,145)
        body+=text(x+18,y+38,dim,23,weight=700)+text(x+18,y+75,'PK '+dims[dim]['pk'],19,color='#526779')
        count=sum(dim in groups for groups in links.values())
        body+=text(x+18,y+112,f'Shared by {count} fact table'+('s' if count!=1 else ''),18,color='#526779')
    counts=load('evidence/accepted/T10C_EVIDENCE.json')['after']['facts']
    for i,name in enumerate(f_names):
        x,y=fp[name];body+=rect(x,y,480,200,'#ffffff',colors[i])
        body+=rect(x,y,9,200,colors[i],colors[i],3)
        body+=text(x+27,y+43,name,25,colors[i],700)
        body+=text(x+27,y+83,f"{counts[name]['rows']:,} accepted rows",22,color='#526779')
        body+=text(x+27,y+122,f"{len(facts[name]['foreign_keys'])} FK roles → {len(links[name])} dimensions",21,color='#526779')
        grains={'fact_shipment_lifecycle':'one shipment','fact_task':'task type + source task ID','fact_hub_visit':'one warehouse visit','fact_hub_daily':'hub + calendar date','fact_courier_trip':'one courier trip','fact_employee_shift':'one recorded shift'}
        body+=text(x+27,y+162,'Grain: '+grains[name],20,color='#526779')
    body+=text(60,1490,'Lines are FK relationships, not instructions to join facts together. Role-playing Date/Hub/Area keys share the same dimension.',21,color='#526779')
    body+=text(60,1530,'SCD Type 0/1 · Physical contract-derived · Exact FK counts are detailed in galaxy-matrix.svg and SCHEMA_SOURCES.json.',20,color='#526779')
    (OUT/'galaxy-schema.svg').write_text(svg(2210,1570,'ExpressCourierDW v3.1 six-star Galaxy Schema',body),encoding='utf-8')
    (OUT/'SCHEMA_SOURCES.json').write_text(json.dumps(dict(source_contracts=['config/v3_1/t10a_contract.json','scripts/v31/t10b1_contract.json','scripts/v31/t10_remaining_contract.json'],fact_dimension_roles=links,foreign_keys=48,dimensions=12,facts=6),indent=2)+'\n',encoding='utf-8')
    print('Rendered star-schema.svg and galaxy-schema.svg from physical contracts')

if __name__=='__main__':main()
