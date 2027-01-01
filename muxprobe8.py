import json, time, re, urllib.request, urllib.error, ssl, http.cookiejar

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
ctx = ssl.create_default_context()
CJ = http.cookiejar.CookieJar()
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CJ), urllib.request.HTTPSHandler(context=ctx))
BASE = 'https://key.mux.la'

def call(url, headers=None, data=None, timeout=60):
    h = {'User-Agent': UA, 'Accept': '*/*', 'Origin': BASE, 'Referer': BASE + '/'}
    if headers:
        h.update(headers)
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        h.setdefault('Content-Type', 'application/json')
    req = urllib.request.Request(url, data=body, headers=h, method='POST' if data is not None else 'GET')
    try:
        r = OPENER.open(req, timeout=timeout)
        return r.status, r.read()
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.read()
        except Exception:
            return e.code, b''
    except Exception as e:
        return -1, repr(e).encode()

def t(b):
    return b.decode('utf-8', 'replace').replace('\n', ' ')[:400]

st, b = call(BASE + '/api/user/login', data={'username': 'mike_wilson', 'password': 'Rk9mT4xWq2Zp7b'})
j = json.loads(b)
at = (j.get('data') or {}).get('access_token') or ''
auth = {'Authorization': 'Bearer ' + at, 'New-Api-User': '284'}
print('LOGIN', st, len(at), flush=True)

for path, data in [('/api/user/checkin', {}), ('/api/user/checkin', None), ('/api/user/topup', {}), ('/api/user/self/checkin', {})]:
    st, b = call(BASE + path, headers=auth, data=data)
    print(path, 'POST' if data is not None else 'GET', st, t(b), flush=True)
    time.sleep(0.3)

st, b = call(BASE + '/static/js/index.770a66e7c3.js', timeout=90)
js = b.decode('utf-8', 'replace')
print('JS', len(js), flush=True)
paths = sorted(set(re.findall(r'["\'`](/api/[a-zA-Z0-9_\-/{}.:]+)', js)))
print('APIPATHS', len(paths), flush=True)
for p in paths:
    if any(k in p for k in ['user', 'token', 'quota', 'check', 'topup', 'redemp', 'pay', 'order']):
        print('P', p, flush=True)
for kw in ['checkin', 'check_in', 'check-in', 'topup', 'redemption', 'redeem', 'sign_in']:
    for m in list(re.finditer(kw, js, re.I))[:6]:
        p = m.start()
        print('KW', kw, js[max(0, p - 80):p + 100].replace('\n', ' '), flush=True)
print('DONE', time.strftime('%FT%TZ', time.gmtime()), flush=True)
