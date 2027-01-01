import json, time, urllib.request, urllib.error, ssl, http.cookiejar

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
ctx = ssl.create_default_context()
CJ = http.cookiejar.CookieJar()
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CJ), urllib.request.HTTPSHandler(context=ctx))

def call(url, headers=None, data=None, timeout=25):
    h = {'User-Agent': UA, 'Accept': 'application/json, text/plain, */*', 'Origin': 'https://key.mux.la', 'Referer': 'https://key.mux.la/'}
    if headers:
        h.update(headers)
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        h.setdefault('Content-Type', 'application/json')
    req = urllib.request.Request(url, data=body, headers=h, method='POST' if body else 'GET')
    try:
        r = OPENER.open(req, timeout=timeout)
        return r.status, dict(r.headers), r.read()[:8000]
    except urllib.error.HTTPError as e:
        try:
            b = e.read()[:8000]
        except Exception:
            b = b''
        return e.code, dict(e.headers), b
    except Exception as e:
        return -1, {}, repr(e).encode()

def txt(b):
    return b.decode('utf-8', 'replace').replace('\n', ' ')[:400]

BASE = 'https://key.mux.la'
USER = None
PWD = 'Rk9mT4xWq2Zp7b'
for cand in ['mike_wilson', 'mike_wilson7', 'mikael_w']:
    st, hd, b = call(BASE + '/api/user/register', data={'username': cand, 'password': PWD, 'password2': PWD}, timeout=25)
    print('REGISTER %s -> %s | %s' % (cand, st, txt(b)[:300]), flush=True)
    try:
        j = json.loads(b)
        if j.get('success'):
            USER = cand
            break
    except Exception:
        pass
    time.sleep(1)

print('USER =', USER, flush=True)

if USER:
    st, hd, b = call(BASE + '/api/user/login', data={'username': USER, 'password': PWD}, timeout=25)
    print('LOGIN -> %s | %s' % (st, txt(b)[:500]), flush=True)
    j = {}
    try:
        j = json.loads(b)
    except Exception:
        pass
    d = j.get('data') or {}
    uid = d.get('id')
    at = d.get('access_token') or ''
    print('uid=%s at_len=%d' % (uid, len(at)), flush=True)
    auth = {'Authorization': 'Bearer ' + at} if at else {}
    if uid is not None:
        auth['New-Api-User'] = str(uid)
    st, hd, b = call(BASE + '/api/user/self', headers=auth)
    print('SELF -> %s | %s' % (st, txt(b)[:500]), flush=True)
    time.sleep(0.5)
    st, hd, b = call(BASE + '/api/user/self/groups', headers=auth)
    print('SELFGROUPS -> %s | %s' % (st, txt(b)[:400]), flush=True)
    time.sleep(0.5)
    # create token
    payload = {'name': 'k1', 'remain_quota': 500000, 'expired_time': -1, 'unlimited_quota': True, 'model_limits_enabled': False, 'model_limits': '', 'group': ''}
    st, hd, b = call(BASE + '/api/token/', headers=auth, data=payload)
    print('TOKEN CREATE -> %s | %s' % (st, txt(b)[:500]), flush=True)
    time.sleep(0.6)
    st, hd, b = call(BASE + '/api/token/?p=1&size=20', headers=auth)
    print('TOKEN LIST -> %s | %s' % (st, txt(b)[:800]), flush=True)
    keys = []
    try:
        jj = json.loads(b)
        dd = jj.get('data')
        if isinstance(dd, dict):
            dd = dd.get('items') or dd.get('data') or []
        for it in dd or []:
            k = it.get('key') or ''
            if k and not k.startswith('sk-'):
                k = 'sk-' + k
            if k:
                keys.append(k)
    except Exception as e:
        print('parse err', e, flush=True)
    print('KEYS=', keys, flush=True)
    for k in keys[:3]:
        st, hd, b = call(BASE + '/v1/models', headers={'Authorization': 'Bearer ' + k})
        print('MODELS with key %s -> %s | %s' % (k[:14], st, txt(b)[:300]), flush=True)
        time.sleep(0.4)
        for model in ['grok-4.7', 'grok-4.6', 'grok-4.5']:
            st2, hd2, b2 = call(BASE + '/v1/chat/completions', headers={'Authorization': 'Bearer ' + k},
                                data={'model': model, 'max_tokens': 16, 'messages': [{'role': 'user', 'content': 'Reply with exactly: PONG'}]}, timeout=40)
            print('PONG %s with %s -> %s | %s' % (model, k[:14], st2, txt(b2)[:400]), flush=True)
            time.sleep(0.4)
            if st2 == 200:
                break
        # cross-instance tests
        for host in ['gemini.mux.la', 'mux.la']:
            st3, hd3, b3 = call('https://%s/v1/models' % host, headers={'Authorization': 'Bearer ' + k})
            print('CROSS %s /v1/models -> %s | %s' % (host, st3, txt(b3)[:200]), flush=True)
            time.sleep(0.3)
        # cross login with same creds on other instances (1 attempt each)
        for host in ['gemini.mux.la', 'mux.la']:
            st4, hd4, b4 = call('https://%s/api/user/login' % host, data={'username': USER, 'password': PWD}, timeout=25)
            print('CROSSLOGIN %s -> %s | %s' % (host, st4, txt(b4)[:300]), flush=True)
            time.sleep(0.5)

print('DONE', time.strftime('%FT%TZ', time.gmtime()), flush=True)
