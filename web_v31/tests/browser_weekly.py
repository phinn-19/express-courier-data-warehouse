"""Focused weekly YoY and Vietnamese metadata browser verification, read-only."""
import json,time
from pathlib import Path
from playwright.sync_api import sync_playwright
checks=[];errors=[];root=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',headless=True)
    page=browser.new_page(viewport={'width':1680,'height':1050});page.on('pageerror',lambda e:errors.append(str(e)))
    deadline=time.monotonic()+240
    while True:
        metadata=page.request.get('http://127.0.0.1:8014/api/metadata').json()
        if sum(v['available'] for v in metadata['views'])==9:break
        if time.monotonic()>deadline:raise TimeoutError('Real views not ready')
        time.sleep(2)
    labels={m['label']:m['unit'] for v in metadata['views'] for m in v['metrics'].values()}
    checks.append({'name':'Vietnamese labels and units','passed':all(labels.get(k)==v for k,v in {'Lần giao thành công':'lượt','Số ngày-kho chạm giới hạn':'ngày-kho','Số ca làm việc':'ca','Số ca vắng mặt':'ca'}.items())})
    page.goto('http://127.0.0.1:8014/?final=weekly#staff',wait_until='networkidle',timeout=180000)
    page.wait_for_function("document.querySelector('#page').getAttribute('aria-busy')==='false'",timeout=180000)
    series=page.evaluate("echarts.getInstanceByDom(document.querySelector('#chart-peak')).getOption().series")
    checks.append({'name':'Weekly YoY chart uses current and prior ISO week','passed':len(series)==2 and series[1]['name']=='Cùng tuần ISO năm trước'})
    page.locator('[data-detail="peak"]').click()
    checks.append({'name':'Weekly table exposes previous ISO and growth','passed':'YoY tuần (%)' in page.locator('#data-dialog').inner_text() and 'Cùng tuần ISO năm trước' in page.locator('#data-dialog').inner_text()})
    page.locator('#close-dialog').click();page.set_viewport_size({'width':390,'height':844});page.evaluate('document.activeElement.blur();window.scrollTo(0,0)');page.wait_for_timeout(300)
    page.screenshot(path=str(root/'evidence/staff-mobile-real.png'),full_page=True)
    checks.append({'name':'Weekly JavaScript runtime','passed':not errors,'detail':errors})
    browser.close()
result={'checks':checks,'passed':sum(c['passed'] for c in checks),'total':len(checks)}
(root/'evidence/browser-weekly.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False));assert all(c['passed'] for c in checks)
