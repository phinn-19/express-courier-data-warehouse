"""Real browser checks against an explicitly started local server; never writes SQL."""
import argparse,json,time,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument('--url',default='http://127.0.0.1:8013');p.add_argument('--real',action='store_true');args=p.parse_args()
out=Path(__file__).resolve().parents[1]/'.qa';out.mkdir(exist_ok=True)
checks=[];errors=[];console=[]
def check(name,condition,detail=None):
    checks.append({'name':name,'passed':bool(condition),'detail':detail})
    if not condition:
        (out/'browser-failed-attempt.json').write_text(json.dumps({'checks':checks,'errors':errors,'console':console},ensure_ascii=False,indent=2),encoding='utf-8')
        raise AssertionError(name+': '+str(detail))
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',headless=True)
    page=browser.new_page(viewport={'width':1680,'height':1050},device_scale_factor=1,accept_downloads=True)
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('console',lambda m:console.append(m.text) if m.type=='error' else None)
    def ready():
        page.wait_for_load_state('networkidle')
        page.wait_for_function("document.querySelector('#page').getAttribute('aria-busy')==='false'",timeout=180000)
        page.wait_for_timeout(150)
    def go(tab):
        page.goto(args.url+'/#'+tab,wait_until='networkidle',timeout=180000);page.wait_for_function("document.querySelector('#title').textContent===pages.find(p=>p[0]===location.hash.slice(1))[1]");ready()
    if args.real:
        deadline=time.monotonic()+240
        while True:
            m=page.request.get(args.url+'/api/metadata',timeout=180000).json()
            if sum(v['available'] for v in m['views'])==9:break
            if time.monotonic()>deadline:raise TimeoutError('9 real views not ready within 240 seconds')
            time.sleep(2)
    for count in ([9] if args.real else [0,4,9]):
        if not args.real:
            page.request.post(args.url+f'/__test/views/{count}')
            page.goto(args.url+'/?readiness='+str(count),wait_until='networkidle');ready()
        for tab in ['overview','delivery','hub','transfer','staff','explorer']:
            go(tab)
            check(f'{count}/9 {tab} readiness',page.evaluate('meta.views.filter(v=>v.available).length')==count)
            check(f'{count}/9 {tab} loads',page.locator('h1').inner_text()!='' and page.locator('#page').inner_text()!='')
            check(f'{count}/9 {tab} JS runtime',not errors,list(errors))
            if tab!='explorer':check(f'{count}/9 {tab} six KPI cards',page.locator('.kpi').count()==6)
            if count==0 and tab!='explorer':check(f'0/9 {tab} no fabricated zero',all(x.strip()=='—' for x in page.locator('.kpi-value').all_text_contents()))
            check(f'{count}/9 {tab} no page overflow',page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
    go('overview')
    page.locator('#collapse').click();check('Sidebar collapses',page.locator('body').evaluate("e=>e.classList.contains('collapsed')"))
    page.locator('#collapse').click()
    page.locator('#connection-details').click();check('Connection metadata dialog',page.locator('#data-dialog').is_visible())
    page.locator('#close-dialog').click()
    if args.real and not (out/'overview-real.png').exists():
        page.evaluate('document.activeElement.blur();window.scrollTo(0,0)');page.wait_for_timeout(300);page.screenshot(path=str(out/'overview-real.png'),full_page=True)
    for width in [1366,1024,768,390]:
        page.set_viewport_size({'width':width,'height':900})
        for tab in ['overview','delivery','hub','transfer','staff','explorer']:
            go(tab);check(f'Responsive {width}px {tab}',page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        if width==390:
            page.locator('#mobile-menu').click();page.wait_for_function("document.querySelector('#sidebar').getBoundingClientRect().x>=-0.5");check('Mobile navigation opens',page.locator('#sidebar').bounding_box()['x']>=-0.5)
            page.locator('#scrim').click(position={'x':370,'y':100});check('Mobile navigation closes',not page.locator('body').evaluate("e=>e.classList.contains('menu-open')"))
    page.set_viewport_size({'width':1680,'height':1050});go('delivery')
    city=page.locator('#page-filters select[data-filter="city"]')
    if city.count() and city.locator('option').count()>1:
        city.select_option(index=1);page.locator('#apply').click();ready()
        check('Dynamic city filter applied',any(v.get('filters') for v in page.evaluate('Object.values(activeQueries)')))
    page.locator('[data-detail="demand"]').click();check('Chart detail table',page.locator('#data-dialog table').count()>0)
    with page.expect_download() as d:page.locator('#data-dialog [data-export]').first.click()
    dl=d.value;dl.save_as(str(out/(('real-' if args.real else '')+'delivery.csv')));check('CSV downloaded',Path(dl.path()).stat().st_size>100)
    page.locator('#close-dialog').click()
    go('staff')
    page.wait_for_function("document.querySelector('#scenario-run').disabled||document.querySelectorAll('#scenario-hub option').length>1",timeout=180000)
    candidate=page.evaluate("scenarioRows.find(r=>r.required_hours!=null&&r.role_code!=='TRANSFER')")
    if candidate:
        page.locator('#scenario-hub').select_option(str(candidate['hub_key']));page.locator('#scenario-role').select_option(str(candidate['role_key']))
    else:
        page.locator('#scenario-hub').select_option(index=1);page.locator('#scenario-role').select_option(index=1)
    page.locator('#scenario-shifts').fill('10')
    with page.expect_response('**/api/what-if'):page.locator('#scenario-run').click()
    page.wait_for_function("document.querySelectorAll('.scenario-result').length===4||document.querySelector('#scenario-results .notice')!==null",timeout=30000)
    check('What-if results or explicit coverage refusal',page.locator('.scenario-result').count()==4 if candidate else 'coverage' in page.locator('#scenario-results').inner_text().lower(),page.locator('#scenario-results').inner_text())
    page.locator('#july').click();ready();check('July comparison period',page.locator('#from').input_value()=='2025-07-01')
    if args.real:
        page.set_viewport_size({'width':390,'height':844});go('staff');page.evaluate('document.activeElement.blur();window.scrollTo(0,0)');page.wait_for_timeout(300);page.screenshot(path=str(out/'staff-mobile-real.png'),full_page=True)
        page.set_viewport_size({'width':1680,'height':1050})
    go('explorer');page.wait_for_selector('#explorer-measures input');page.locator('#explorer-measures input').nth(1).check();page.locator('#explorer-column').select_option('receiver_city_id');
    with page.expect_response('**/api/cube'):page.locator('#explorer-run').click()
    page.wait_for_function("document.querySelector('#explorer-table').textContent.includes('Pivot')");ready()
    check('Explorer multi-measure pivot',page.locator('#explorer-table table').count()==1 and 'Pivot' in page.locator('#explorer-table').inner_text())
    with page.expect_download() as d:page.locator('#explorer-csv').click()
    dl=d.value;dl.save_as(str(out/(('real-' if args.real else '')+'pivot.csv')));check('Pivot CSV downloaded',Path(dl.path()).stat().st_size>100)
    page.locator('#explorer-column').select_option('');page.locator('#explorer-group').select_option('day')
    page.locator('#rollup').click();ready();check('Time roll-up',page.locator('#explorer-group').input_value()=='week')
    for typ in ['line','bar','stacked','area','donut','table']:
        page.locator('#chart-type').select_option(typ);check('Explorer chart '+typ,page.locator('#explorer-chart').inner_html()!='')
    if not args.real:
        go('overview');page.request.post(args.url+'/__test/views/0')
        with page.expect_response('**/api/metadata'):page.locator('#refresh').click()
        page.wait_for_function("meta.views.filter(v=>v.available).length===0");ready();check('Discovery remove views','0/9' in page.locator('#status').inner_text())
        page.request.post(args.url+'/__test/views/9')
        with page.expect_response('**/api/metadata'):page.locator('#refresh').click()
        page.wait_for_function("meta.views.filter(v=>v.available).length===9");ready();check('Discovery new views without reload','9/9' in page.locator('#status').inner_text())
    check('No JavaScript exceptions',not errors,errors)
    browser.close()
report={'source':'SQL Server local' if args.real else 'isolated test fixture','checks':checks,'passed':sum(x['passed'] for x in checks),'total':len(checks),'javascript_errors':errors,'console_errors':console}
file=out/('browser-real.json' if args.real else 'browser-fixture.json');file.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'report':str(file),'passed':report['passed'],'total':report['total'],'javascript_errors':errors,'console_error_count':len(console)},ensure_ascii=False))
