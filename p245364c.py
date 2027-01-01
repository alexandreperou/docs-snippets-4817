import json, time, sys, urllib.request
from playwright.sync_api import sync_playwright

BASE = "https://" + "g.hotkey" + ".top"
T0 = time.time()
def log(*a): print("[%4.0fs]" % (time.time()-T0), *a, flush=True)

def dump(page):
    js = """async () => {
      const out = {};
      const paths = ['/api/me','/api/session','/api/projects','/api/billing-accounts','/api/accounts','/api/api-tokens','/api/users','/api/domains','/api/settlements','/api/audit-logs','/api/proxies','/api/managers','/api/principals','/api/suppliers','/api/announcements','/api/upload-settings','/api/webhook-settings'];
      for (const p of paths) {
        try { const r = await fetch(p, {credentials:'include'}); const t = await r.text(); out[p] = [r.status, t.slice(0, 20000)]; } catch(e) { out[p] = [-1, String(e)]; }
      }
      return out;
    }"""
    try:
        return page.evaluate(js)
    except Exception as e:
        return {"err": repr(e)}

with sync_playwright() as pw:
    try:
        b = pw.chromium.launch(headless=False, args=['--no-sandbox','--disable-blink-features=AutomationControlled'])
    except Exception as e:
        log('headful launch failed', repr(e)); b = pw.chromium.launch(headless=True, args=['--no-sandbox'])
    ctx = b.new_context(viewport={'width':1280,'height':900})
    page = ctx.new_page()
    reqs = []
    page.on('request', lambda r: reqs.append((r.method, r.url, r.post_data)) if '/api/login' in r.url else None)
    resp = []
    page.on('response', lambda r: resp.append(r) if '/api/login' in r.url else None)
    try:
        page.goto(BASE + '/', wait_until='domcontentloaded', timeout=60000)
    except Exception as e:
        log('goto err', repr(e))
    log('title', page.title(), 'url', page.url)
    page.wait_for_timeout(8000)
    fr = page.frames
    log('frames', [f.url[:80] for f in fr])
    ok = False
    for attempt in range(4):
        try:
            ins = page.locator('input:visible')
            n = ins.count()
            log('attempt', attempt, 'visible inputs', n)
            pw_input = page.locator('input[type="password"]').first
            txt_input = page.locator('input[type="text"], input[autocomplete="username"], input[name="username"]').first
            pw_input.fill('admin123')
            txt_input.fill('admin')
            btn = page.locator('button[type="submit"]').first
            btn.click()
            page.wait_for_timeout(4000)
            if reqs:
                log('login post_data', reqs[-1][2])
            if resp:
                r = resp[-1]
                body = ''
                try: body = r.text()[:2000]
                except Exception as e: body = repr(e)
                log('login resp', r.status, body)
                if r.status == 200:
                    ok = True; break
        except Exception as e:
            log('attempt err', repr(e))
        page.wait_for_timeout(12000)
    if ok:
        log('cookies', json.dumps(ctx.cookies())[:4000])
        d = dump(page)
        print('===DUMP===', flush=True)
        print(json.dumps(d), flush=True)
        try:
            pj = None
            for p in ['/api/projects']:
                try:
                    st, t = d[p][0], d[p][1]
                    j = json.loads(t)
                    log('projects parsed', type(j), str(j)[:500])
                    arr = j.get('data') if isinstance(j, dict) else j
                    if isinstance(arr, dict): arr = arr.get('projects') or arr.get('items') or list(arr.values())
                    if isinstance(arr, list) and arr:
                        pj = arr[0]
                except Exception as e: log('parse err', repr(e))
            if pj:
                pid = pj.get('project_id') or pj.get('id') or pj.get('projectId') if isinstance(pj, dict) else pj
                log('first project', str(pj)[:300], 'pid', pid)
                r = page.evaluate("""async (pid) => { const r = await fetch('/api/service-account-key', {method:'POST', credentials:'include', headers:{'Content-Type':'application/json'}, body: JSON.stringify({project_id: pid})}); return [r.status, (await r.text()).slice(0, 20000)]; }""", pid)
                print('===SAKEY===', flush=True); print(json.dumps(r), flush=True)
                r2 = page.evaluate("""async (pid) => { const r = await fetch('/api/gemini-test', {method:'POST', credentials:'include', headers:{'Content-Type':'application/json'}, body: JSON.stringify({project_id: pid})}); return [r.status, (await r.text()).slice(0, 20000)]; }""", pid)
                print('===GEMTEST===', flush=True); print(json.dumps(r2), flush=True)
        except Exception as e:
            log('post err', repr(e))
    b.close()
log('done')
