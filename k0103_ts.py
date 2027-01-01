import json, time, sys
from playwright.sync_api import sync_playwright

BASE = "https://k.hotkey.top"
START = time.time()
def log(*a):
    print(*a, flush=True)

def main():
    try:
        cands = json.load(open("k0103_pairs.json"))
    except Exception:
        cands = [["admin", "123456"]]
    log("K0103v2 TURNSTILE START ts=%s cands=%d" % (time.strftime("%FT%TZ", time.gmtime()), len(cands)))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=False,
            args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-blink-features=AutomationControlled", "--lang=zh-CN"])
        ctx = browser.new_context(locale="zh-CN", timezone_id="Asia/Shanghai", viewport={"width": 1366, "height": 900})
        ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined}); window.chrome=window.chrome||{runtime:{}};")
        page = ctx.new_page()
        page.on("console", lambda m: log("CONSOLE", m.type, (m.text or "")[:160]))
        try:
            page.goto(BASE + "/", wait_until="domcontentloaded", timeout=90000)
            log("GOTO_OK", page.url, (page.title() or "")[:80])
        except Exception as e:
            log("GOTO_ERR", repr(e)[:200])
        # wait for SPA render
        for i in range(20):
            try:
                n = page.locator("input").count()
                txt = page.locator("body").inner_text(timeout=500)[:100].replace("\n", " ")
            except Exception:
                n = -1; txt = ""
            log("RENDERWAIT", i, "inputs=%d" % n, txt[:80])
            if n > 0:
                break
            time.sleep(1.5)
        # dump widget-related dom
        try:
            info = page.evaluate("""() => {
                const q = (s) => Array.from(document.querySelectorAll(s)).map(e => ({id: e.id, cls: e.className, vis: !!(e.offsetWidth||e.offsetHeight)}));
                const ts = [];
                document.querySelectorAll('div').forEach(d => { if ((d.className||'').toString().toLowerCase().includes('turnstile') || (d.id||'').toLowerCase().includes('turnstile') || (d.className||'').toString().toLowerCase().includes('cf-')) ts.push({cls: d.className, id: d.id, w: d.offsetWidth, h: d.offsetHeight, html: (d.outerHTML||'').slice(0,200)}); });
                return {inputs: q('input'), ts: ts.slice(0,10), scripts: Array.from(document.scripts).map(s=>s.src).filter(s=>s).slice(0,10), nCont: !!document.getElementById('tsx')};
            }""")
            log("DOMINFO", json.dumps(info)[:1500])
        except Exception as e:
            log("DOMINFO_ERR", repr(e)[:200])
        def frames_dump(tag):
            try:
                for f in page.frames:
                    u = f.url or ""
                    if "challenges.cloudflare.com" in u or "turnstile" in u:
                        html = ""
                        try:
                            html = f.content()[:400].replace("\n", " ")
                        except Exception:
                            pass
                        try:
                            txt = f.locator("body").inner_text(timeout=600)[:100].replace("\n", " ")
                        except Exception:
                            pass
                        log("FRAME", tag, u[:100], "|", html[:250])
            except Exception as e:
                log("FRAMEDUMP_ERR", repr(e)[:120])
        def get_tok():
            try:
                v = page.evaluate("""() => { const e = document.querySelector('input[name=\"cf-turnstile-response\"]'); if (e && e.value) return e.value; return window.__t || ''; }""")
                return v or ""
            except Exception:
                return ""
        t0 = time.time()
        clicked = 0
        last = -99
        while time.time() - t0 < 150:
            tok = get_tok()
            if tok:
                break
            el = time.time() - t0
            if el - last >= 12:
                last = el
                log("WAIT", "%.0f" % el, "tok=0")
                frames_dump("t%.0f" % el)
            if el > 8 and clicked < 3:
                try:
                    box = page.evaluate("""() => { const c = document.querySelector('.turnstile-box') || document.getElementById('tsx'); if (!c) return null; c.scrollIntoView({block:'center'}); const r = c.getBoundingClientRect(); return {x: r.x, y: r.y, w: r.width, h: r.height}; }""")
                    if box and box.get("w", 0) > 0:
                        x = box["x"] + min(30, box["w"] / 2)
                        y = box["y"] + box["h"] / 2
                        page.mouse.move(x - 100, y - 30, steps=8)
                        page.mouse.move(x, y, steps=4)
                        page.mouse.click(x, y)
                        clicked += 1
                        log("CLICK_WIDGET", clicked, json.dumps(box), round(el))
                except Exception as e:
                    log("CLICKERR", repr(e)[:160])
            time.sleep(0.5)
        tok = get_tok()
        log("TOKEN1 len=%d t=%.0f %s" % (len(tok), time.time() - t0, tok[:24]))
        frames_dump("end")
        try:
            page.screenshot(path="k0103_shot.png")
        except Exception:
            pass
        if tok:
            try:
                res = page.evaluate("""async ([u, p, t]) => {
                    try {
                        const r = await fetch('/api/auth/login', {method: 'POST', headers: {'Content-Type': 'application/json'},
                            body: JSON.stringify({username: u, password: p, turnstile_token: t})});
                        const b = await r.text();
                        return {s: r.status, b: b.slice(0, 2000)};
                    } catch (e) { return {s: -1, b: String(e)}; }
                }""", [cands[0][0], cands[0][1], tok])
            except Exception as e:
                res = {"s": -2, "b": repr(e)[:200]}
            log("LOGIN0", cands[0][0], cands[0][1], "tok_len=%d" % len(tok), "->", res.get("s"), (res.get("b") or "")[:500])
        log("DONE elapsed=%.0f" % (time.time() - START))
        browser.close()

try:
    main()
except Exception as e:
    log("FATAL", repr(e)[:400])
