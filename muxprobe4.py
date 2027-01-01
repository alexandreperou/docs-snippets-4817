import json, time, re, urllib.request, urllib.error, ssl, http.cookiejar

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
ctx = ssl.create_default_context()
CJ = http.cookiejar.CookieJar()
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CJ), urllib.request.HTTPSHandler(context=ctx))

def call(url, headers=None, data=None, timeout=30, raw=False):
    h = {'User-Agent': UA, 'Accept': 'application/json, text/plain, */*', 'Origin': 'https://key.mux.la', 'Referer': 'https://key.mux.la/'}
    if headers:
        h.update(headers)
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        h.setdefault('Content-Type', 'application/json')
    req = urllib.request.Request(url, data=body, headers=h, method='POST' if data is not None else 'GET')
    try:
        r = OPENER.open(req, timeout=timeout)
        b = r.read()
        return r.status, dict(r.headers), b
    except urllib.error.HTTPError as e:
        try:
            b = e.read()
        except Exception:
            b = b''
        return e.code, dict(e.headers), b
    except Exception as e:
        return -1, {}, repr(e).encode()

def txt(b):
    return b.decode('utf-8', 'replace').replace('\n', ' ')[:500]

BASE = 'https://key.mux.la'
USER = 'mike_wilson'
PWD = 'Rk9mT4xWq2Zp7b'

st, hd, b = call(BASE + '/api/user/login', data={'username': USER, 'password': PWD}, timeout=25)
print('LOGIN ->', st, txt(b)[:200], flush=True)
j = {}
try:
    j = json.loads(b)
except Exception:
    pass
d = j.get('data') or {}
at = d.get('access_token') or ''
uid = 284
auth = {'Authorization': 'Bearer ' + at, 'New-Api-User': str(uid)} if at else {}
print('at_len', len(at), flush=True)

st, hd, b = call(BASE + '/api/user/self', headers=auth)
print('SELF ->', st, txt(b)[:1500], flush=True)

# token 182 endpoints
for path in ['/api/token/182/key', '/api/token/182', '/api/token/key/182', '/api/token/182/reveal', '/api/token/?p=1&size=20']:
    st, hd, b = call(BASE + path, headers=auth)
    print('GET', path, '->', st, txt(b)[:400], flush=True)
    time.sleep(0.3)

# JS bundle search
st, hd, b = call(BASE + '/')
html = b.decode('utf-8', 'replace')
print('INDEX', st, len(html), flush=True)
srcs = re.findall(r'src="([^"]+\.js)"', html)
print('SCRIPTS', srcs[:20], flush=True)
for s in srcs[:8]:
    u = s if s.startswith('http') else BASE + s
    st, hd, jb = call(u, timeout=60)
    js = jb.decode('utf-8', 'replace')
    print('JS', u, st, len(js), flush=True)
    for m in re.finditer(r'token/[^"\'`]{0,40}', js):
        pass
    pats = set()
    for m in re.finditer(r'["\'`]([^"\'`]*token[^"\'`]{0,40})["\'`]', js):
        s2 = m.group(1)
        if '/api' in s2 or s2.startswith('/') or 'key' in s2.lower():
            pats.add(s2)
    out = sorted(p for p in pats if len(p) < 60)
    print('TOKPATHS', out[:80], flush=True)
    idx = js.find('/token/')
    cnt = 0
    while idx != -1 and cnt < 30:
        print('CTX', js[max(0, idx - 60):idx + 120].replace('\n', ' '), flush=True)
        idx = js.find('/token/', idx + 7)
        cnt += 1
    break
print('DONE', time.strftime('%FT%TZ', time.gmtime()), flush=True)
