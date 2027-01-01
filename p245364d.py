import json, time, sys
from playwright.sync_api import sync_playwright

BASE = "https://" + "g.hotkey" + ".top"
T0 = time.time()
def log(*a): print("[%4.0fs]" % (time.time()-T0), *a, flush=True)

with sync_playwright() as pw:
    b = pw.chromium.launch(headless=False, args=['--no-sandbox','--disable-blink-features=AutomationControlled'])
    ctx = b.new_context(viewport={'width':1280,'height':900})
    page = ctx.new_page()
    reqs = []
    page.on('request', lambda r: reqs.append(r.post_data) if '/api/login' in r.url else None)
    resp = []
    page.on('response', lambda r: resp.append(r) if '/api/login' in r.url else None)
    try:
        page.goto(BASE + '/', wait_until='domcontentloaded', timeout=60000)
    except Exception as e:
        log('goto err', repr(e))
    log('title', page.title(), 'url', page.url)
    page.wait_for_timeout(8000)
    info = page.evaluate("""() => Array.from(document.querySelectorAll('iframe')).map(f => {const r=f.getBoundingClientRect(); return [f.src, Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)];})""")
    log('iframes', info)
    def tok():
        try:
            return page.evaluate("""() => { const el = document.querySelector('input[name=\"cf-turnstile-response\"]'); return el ? el.value : null; }""")
        except Exception as e:
            return 'err:'+repr(e)
    log('token pre', tok())
    for (src, x, y, w, h) in info:
        if 'challenges.cloudflare.com' in src:
            for (dx, dy) in [(30, h//2), (w//2, h//2)]:
                page.mouse.move(x+dx, y+dy)
                page.wait_for_timeout(300)
                page.mouse.click(x+dx, y+dy)
                page.wait_for_timeout(1500)
        log('after click token', tok())
    page.wait_for_timeout(8000)
    log('token after wait', tok())
    ok = False
    for attempt in range(3):
        try:
            page.locator('input[type="password"]').first.fill('admin123')
            page.locator('input[type="text"], input[autocomplete="username"], input[name="username"]').first.fill('admin')
            page.locator('button[type="submit"]').first.click()
            page.wait_for_timeout(4000)
            if reqs: log('post_data', reqs[-1])
            if resp:
                r = resp[-1]
                body = ''
                try: body = r.text()[:1500]
                except Exception as e: body = repr(e)
                log('resp', r.status, body)
                if r.status == 200: ok = True; break
        except Exception as e:
            log('attempt err', repr(e))
        page.wait_for_timeout(12000)
    if ok:
        log('cookies', json.dumps(ctx.cookies())[:3000])
        js = """async () => { const out={}; for (const p of ['/api/me','/api/session','/api/projects','/api/billing-accounts','/api/accounts','/api/api-tokens','/api/users','/api/domains','/api/settlements','/api/audit-logs']) { try { const r=await fetch(p,{credentials:'include'}); out[p]=[r.status,(await r.text()).slice(0,20000)]; } catch(e){ out[p]=[-1,String(e)]; } } return out; }"""
        d = page.evaluate(js)
        print('===DUMP===', flush=True); print(json.dumps(d), flush=True)
        try:
            j = json.loads(d['/api/projects'][1])
            arr = j.get('data') if isinstance(j, dict) else j
            if isinstance(arr, dict): arr = arr.get('projects') or arr.get('items') or list(arr.values())
            pj = arr[0] if isinstance(arr, list) and arr else None
            log('first project', str(pj)[:300])
            if pj:
                pid = pj.get('project_id') or pj.get('id') if isinstance(pj, dict) else pj
                r = page.evaluate("""async (pid) => { const r = await fetch('/api/service-account-key', {method:'POST', credentials:'include', headers:{'Content-Type':'application/json'}, body: JSON.stringify({project_id: pid})}); return [r.status, (await r.text()).slice(0, 20000)]; }""", pid)
                print('===SAKEY===', flush=True); print(json.dumps(r), flush=True)
                r2 = page.evaluate("""async (pid) => { const r = await fetch('/api/gemini-test', {method:'POST', credentials:'include', headers:{'Content-Type':'application/json'}, body: JSON.stringify({project_id: pid})}); return [r.status, (await r.text()).slice(0, 20000)]; }""", pid)
                print('===GEMTEST===', flush=True); print(json.dumps(r2), flush=True)
        except Exception as e:
            log('post err', repr(e))
    b.close()
log('done')
