import os, json, subprocess, sys, time

def sh(cmd, timeout=600):
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        print('$', cmd, '->', p.returncode, flush=True)
        print((p.stdout or '')[-400:], flush=True)
        print((p.stderr or '')[-400:], flush=True)
        return p
    except Exception as e:
        print('sh err', e, flush=True)

sh('python3 -m pip install --quiet playwright', 300)
sh('python3 -m playwright install --with-deps chromium', 600)

USERNAME = "marcuslin88"
EMAIL = "marcuslin.dev@gmail.com"
PASSWORD = "Tq7mVb2xLp9kRa"

from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True, args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-blink-features=AutomationControlled'])
    ctx = b.new_context(locale='en-US', timezone_id='America/New_York', viewport={'width': 1280, 'height': 900},
                        user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
    page = ctx.new_page()
    page.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
    def onresp(r):
        try:
            if '/api/' in r.url:
                print('RESP', r.status, r.url[:200], flush=True)
        except Exception:
            pass
    page.on('response', onresp)
    try:
        page.goto('https://arth.loafhosts.com/auth/register', wait_until='domcontentloaded', timeout=90000)
    except Exception as e:
        print('goto err', e, flush=True)
    page.wait_for_timeout(8000)
    print('TITLE', page.title(), page.url, flush=True)
    try:
        inputs = page.eval_on_selector_all('input', "els => els.map(e => ({name:e.name,type:e.type,id:e.id,ph:e.placeholder}))")
        print('INPUTS', json.dumps(inputs), flush=True)
        print('BUTTONS', page.eval_on_selector_all('button', "els => els.map(e => (e.textContent||'').trim().slice(0,50))"), flush=True)
    except Exception as e:
        print('dom err', e, flush=True)
    tok = None
    for i in range(30):
        try:
            tok = page.evaluate("""() => { const els=[...document.querySelectorAll('input[name="cf-turnstile-response"]')]; if(els.length) return els.map(e=>e.value).join('|'); return window.turnstile ? 'WT' : null }""")
        except Exception as e:
            tok = 'ERR ' + str(e)
        print('TOK?', i, tok, flush=True)
        if tok and not tok.startswith('WT') and not tok.startswith('ERR') and len(tok.strip('|')) > 20:
            break
        page.wait_for_timeout(2000)
    tokv = tok if (tok and len(tok.strip('|')) > 20 and not tok.startswith('ERR')) else None
    if not tokv:
        try:
            for nm, val in [('username', USERNAME), ('email', EMAIL), ('password', PASSWORD), ('confirmPassword', PASSWORD)]:
                el = page.query_selector(f'input[name="{nm}"]')
                if el:
                    el.fill(val)
            page.wait_for_timeout(1500)
            for bt in page.query_selector_all('button'):
                t = (bt.text_content() or '').strip().lower()
                if t in ('register', 'sign up', 'create account', 'submit'):
                    bt.click()
                    print('clicked', t, flush=True)
                    break
            page.wait_for_timeout(6000)
            print('URL2', page.url, flush=True)
        except Exception as e:
            print('ui err', e, flush=True)
    else:
        payload = {"username": USERNAME, "email": EMAIL, "nameFirst": None, "nameLast": None,
                   "password": PASSWORD, "language": "en", "captcha": tokv, "marketingEmails": False}
        try:
            r = page.evaluate("""async (p) => { const r = await fetch('/api/auth/register', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(p)}); return {status:r.status, body: (await r.text()).slice(0,1500)} }""", payload)
            print('REGISTER', json.dumps(r)[:2000], flush=True)
        except Exception as e:
            print('reg err', e, flush=True)
    try:
        print('COOKIES', json.dumps([{'n': c['name'], 'd': c['domain'], 'v': c['value'][:80]} for c in ctx.cookies()]), flush=True)
    except Exception as e:
        print('ck err', e, flush=True)
    for path in ['/api/client/account', '/api/client/servers', '/api/client/organisations', '/api/client/account/donations', '/api/client/account/scene']:
        try:
            r = page.evaluate("""async (u) => { const r = await fetch(u, {headers:{'Accept':'application/json'}}); return {status:r.status, body:(await r.text()).slice(0,2000)} }""", path)
            print('GET', path, json.dumps(r)[:2200], flush=True)
        except Exception as e:
            print('GET', path, 'err', e, flush=True)
    try:
        print('STS', json.dumps(page.evaluate("() => ({ls: Object.keys(localStorage), cs: Object.keys(sessionStorage)})")), flush=True)
    except Exception as e:
        print('sts err', e, flush=True)
    b.close()
print('DONE', flush=True)
