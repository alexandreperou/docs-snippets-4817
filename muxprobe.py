import json, socket, time, urllib.request, urllib.error, ssl, http.cookiejar

ctx = ssl.create_default_context()
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
CJ = http.cookiejar.CookieJar()
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CJ),
                                     urllib.request.HTTPSHandler(context=ctx))

def call(url, headers=None, data=None, method=None, timeout=20):
    h = {'User-Agent': UA, 'Accept': '*/*'}
    if headers:
        h.update(headers)
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        h.setdefault('Content-Type', 'application/json')
    req = urllib.request.Request(url, data=body, headers=h, method=method or ('POST' if body else 'GET'))
    try:
        r = OPENER.open(req, timeout=timeout)
        return r.status, dict(r.headers), r.read()[:6000]
    except urllib.error.HTTPError as e:
        try:
            b = e.read()[:6000]
        except Exception:
            b = b''
        return e.code, dict(e.headers), b
    except Exception as e:
        return -1, {}, repr(e).encode()

def txt(b):
    return b.decode('utf-8', 'replace').replace('\n', ' ')[:400]

print('=== 1. DNS ===', flush=True)
HOSTS = ['mux.la', 'www.mux.la', 'gemini.mux.la', 'claude.mux.la', 'c.mux.la', 'vision.mux.la',
         'use1.mux.la', 'docs.mux.la', 'api.mux.la', 'admin.mux.la', 'gw.mux.la', 'agy.mux.la',
         'hub.mux.la', 'console.mux.la', 'key.mux.la', 'keys.mux.la', 'app.mux.la', 'portal.mux.la',
         'status.mux.la', 'auth.mux.la', 'capi.mux.la', 'compat.mux.la', 'api1.mux.la']
resolved = {}
for h in HOSTS:
    try:
        ips = sorted(set(x[4][0] for x in socket.getaddrinfo(h, 443)))
        resolved[h] = ips
        print('DNS', h, ips, flush=True)
    except Exception as e:
        print('DNS', h, 'FAIL', repr(e)[:80], flush=True)
    time.sleep(0.1)

print('=== 2. HOST ROOT + /api/status ===', flush=True)
for h in HOSTS:
    if h not in resolved:
        continue
    st, hd, b = call('https://%s/' % h)
    server = hd.get('Server', '')
    ver = hd.get('X-New-Api-Version') or hd.get('x-new-api-version') or ''
    ct = hd.get('Content-Type', '')
    title = ''
    s = txt(b)
    if '<title>' in s:
        title = s.split('<title>')[1].split('</title>')[0][:80]
    print('ROOT %s -> %s ct=%s server=%s newapi_ver=%s title=%r len=%d' % (h, st, ct[:40], server[:40], ver, title, len(b)), flush=True)
    st2, hd2, b2 = call('https://%s/api/status' % h)
    print('  STATUS %s -> %s %s' % (h, st2, txt(b2)[:300]), flush=True)
    time.sleep(0.3)

print('=== 3. API PATH MATRIX (apex + gemini) ===', flush=True)
PATHS = ['/api/setup', '/api/notice', '/api/home_page_content', '/api/about', '/api/pricing', '/api/models',
         '/api/group', '/api/option/', '/api/channel/', '/api/user/self', '/api/user/', '/api/token/',
         '/api/log/', '/api/redemption/', '/api/verification', '/api/oauth/github', '/api/oauth/telegram/login',
         '/api/user/register', '/api/user/login', '/api/keys', '/api/hub/endpoints', '/api/hub',
         '/api/admin/api-token', '/api/admin/suppliers', '/api/admin/runtime-health', '/api/overview',
         '/api/settings', '/api/templates', '/api/portal/accounts', '/api/portal/proxies', '/api/portal/subaccounts',
         '/api/vms', '/api/auth/me', '/api/docs', '/api/swagger', '/api/swagger/index.html', '/openapi.json',
         '/v1/models', '/v1beta/models', '/v1beta/models/gemini-4-neon', '/robots.txt', '/sitemap.xml',
         '/.well-known/openid-configuration']
for h in ['mux.la', 'gemini.mux.la']:
    for p in PATHS:
        st, hd, b = call('https://%s%s' % (h, p))
        print('P %s%s -> %s len=%d | %s' % (h, p, st, len(b), txt(b)[:260]), flush=True)
        time.sleep(0.25)

print('=== 4. ANON POST TESTS ===', flush=True)
BODY_G = {"contents": [{"parts": [{"text": "Reply with exactly: PONG"}]}], "generationConfig": {"maxOutputTokens": 64, "thinkingConfig": {"thinkingBudget": 0}}}
BODY_O = {"model": "gemini-4-neon", "max_tokens": 16, "messages": [{"role": "user", "content": "Reply with exactly: PONG"}]}
tests = [
    ('gemini-native anon', 'https://mux.la/v1beta/models/gemini-4-neon:generateContent', {}, BODY_G),
    ('gemini-native x-goog-api-key sk-test', 'https://mux.la/v1beta/models/gemini-4-neon:generateContent', {'x-goog-api-key': 'sk-test'}, BODY_G),
    ('gemini-native Bearer sk-test', 'https://mux.la/v1beta/models/gemini-4-neon:generateContent', {'Authorization': 'Bearer sk-test'}, BODY_G),
    ('openai anon', 'https://mux.la/v1/chat/completions', {}, BODY_O),
    ('openai Bearer sk-test', 'https://mux.la/v1/chat/completions', {'Authorization': 'Bearer sk-test'}, BODY_O),
    ('gemini.mux.la openai anon', 'https://gemini.mux.la/v1/chat/completions', {}, BODY_O),
    ('gemini.mux.la native anon', 'https://gemini.mux.la/v1beta/models/gemini-4-neon:generateContent', {}, BODY_G),
    ('gemini.mux.la native Bearer sk-test', 'https://gemini.mux.la/v1beta/models/gemini-4-neon:generateContent', {'Authorization': 'Bearer sk-test'}, BODY_G),
]
for name, url, hh, body in tests:
    st, hd, b = call(url, headers=hh, data=body, timeout=40)
    print('POST %s -> %s | %s' % (name, st, txt(b)[:300]), flush=True)
    time.sleep(0.4)

print('=== 5. LOGIN DEFAULT CREDS (new-api) ===', flush=True)
CANDS = [('root', '123456'), ('root', 'root'), ('admin', 'admin'), ('admin', '123456'), ('admin', 'admin123456'), ('root', 'password')]
for host in ['gemini.mux.la', 'mux.la']:
    ok = None
    for u, p in CANDS:
        st, hd, b = call('https://%s/api/user/login' % host, data={'username': u, 'password': p}, timeout=25)
        print('LOGIN %s %s/%s -> %s | %s' % (host, u, p, st, txt(b)[:300]), flush=True)
        try:
            j = json.loads(b)
            if j.get('success'):
                ok = (u, p, j)
                break
        except Exception:
            pass
        time.sleep(0.4)
    if ok:
        u, p, j = ok
        print('LOGIN OK %s %s/%s -> %s' % (host, u, p, json.dumps(j)[:800]), flush=True)
        d = j.get('data') or {}
        at = d.get('access_token') or ''
        hdr = {'Authorization': 'Bearer ' + at} if at else {}
        for pth in ['/api/user/self', '/api/user/token', '/api/token/?p=1&size=50', '/api/channel/?p=1&size=50',
                    '/api/option/', '/api/log/?p=1&size=20', '/api/user/?p=1&size=50', '/api/group', '/api/models']:
            st, hd2, b2 = call('https://%s%s' % (host, pth), headers=hdr)
            print('  AUTH %s%s -> %s len=%d | %s' % (host, pth, st, len(b2), txt(b2)[:400]), flush=True)
            time.sleep(0.3)

print('=== 6. TOKEN SELF-TEST ===', flush=True)
print('DONE', time.strftime('%FT%TZ', time.gmtime()), flush=True)
