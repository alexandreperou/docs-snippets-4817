import json, time, re, urllib.request, urllib.error, ssl, http.cookiejar

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
ctx = ssl.create_default_context()
CJ = http.cookiejar.CookieJar()
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CJ), urllib.request.HTTPSHandler(context=ctx))

def call(url, headers=None, data=None, timeout=30):
    h = {'User-Agent': UA, 'Accept': '*/*', 'Origin': 'https://key.mux.la', 'Referer': 'https://key.mux.la/'}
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

BASE = 'https://key.mux.la'
USER = 'mike_wilson'
PWD = 'Rk9mT4xWq2Zp7b'

st, b = call(BASE + '/api/user/login', data={'username': USER, 'password': PWD}, timeout=25)
j = json.loads(b)
d = j.get('data') or {}
at = d.get('access_token') or ''
auth = {'Authorization': 'Bearer ' + at, 'New-Api-User': '284'}
print('LOGIN', st, 'at_len', len(at), flush=True)

st, b = call(BASE + '/api/user/self', headers=auth)
try:
    j = json.loads(b)
    dd = j.get('data', {})
    print('SELFKEYS', sorted(dd.keys()), flush=True)
    for k in ['id', 'username', 'quota', 'used_quota', 'request_count', 'group', 'available_credit_quota', 'fixed_credit_quota', 'aff_quota', 'role']:
        print('SELF', k, '=', dd.get(k), flush=True)
except Exception as e:
    print('self parse', e, b[:300], flush=True)

# try reveal variants
variants = [
    ('GET', '/api/token/182/key', None),
    ('POST', '/api/token/182/key', {}),
    ('GET', '/api/token/182/secret', None),
    ('POST', '/api/token/182/reveal', {}),
    ('POST', '/api/token/reveal', {'id': 182}),
    ('GET', '/api/token/182?full=true', None),
    ('GET', '/api/token/?p=1&size=20&full=true', None),
]
for meth, path, data in variants:
    if meth == 'GET':
        st, b = call(BASE + path, headers=auth)
    else:
        st, b = call(BASE + path, headers=auth, data=data if data is not None else {})
    print(meth, path, st, b.decode('utf-8', 'replace').replace('\n', ' ')[:300], flush=True)
    time.sleep(0.3)

# JS main bundle
st, b = call(BASE + '/static/js/index.770a66e7c3.js', timeout=90)
js = b.decode('utf-8', 'replace')
print('JS index', st, len(js), flush=True)
i = js.find('**********')
print('MASK count', js.count('**********'), flush=True)
if i != -1:
    print('MASKCTX', js[max(0, i - 300):i + 300].replace('\n', ' '), flush=True)
idxs = []
pos = 0
while True:
    p = js.find('/token', pos)
    if p == -1:
        break
    idxs.append(p)
    pos = p + 6
print('TOKEN_OCC', len(idxs), flush=True)
seen = set()
for p in idxs:
    seg = js[p:p + 60].split('"')[0].split("'")[0].split('`')[0]
    if seg not in seen:
        seen.add(seg)
        print('TP', seg[:80], flush=True)
    if len(seen) > 60:
        break
for kw in ['reveal', 'showKey', 'visibleKey', 'plain', 'keyMask']:
    p = js.find(kw)
    if p != -1:
        print('KW', kw, js[max(0, p - 120):p + 160].replace('\n', ' '), flush=True)
print('DONE', time.strftime('%FT%TZ', time.gmtime()), flush=True)
