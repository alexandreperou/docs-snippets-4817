import json, time, urllib.request, urllib.error, ssl, http.cookiejar

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
ctx = ssl.create_default_context()
CJ = http.cookiejar.CookieJar()
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CJ), urllib.request.HTTPSHandler(context=ctx))
KEY = 'sk-WLg58tmhUtvVTHy7YGljDgkz91RgAdFJdezhWk9Eawvl36bC'
BASE = 'https://key.mux.la'

def call(url, headers=None, data=None, timeout=40, opener=OPENER):
    h = {'User-Agent': UA, 'Accept': '*/*', 'Origin': BASE, 'Referer': BASE + '/'}
    if headers:
        h.update(headers)
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        h.setdefault('Content-Type', 'application/json')
    req = urllib.request.Request(url, data=body, headers=h, method='POST' if data is not None else 'GET')
    try:
        r = opener.open(req, timeout=timeout)
        return r.status, r.read()
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.read()
        except Exception:
            return e.code, b''
    except Exception as e:
        return -1, repr(e).encode()

def t(b):
    return b.decode('utf-8', 'replace').replace('\n', ' ')[:500]

# pricing
st, b = call(BASE + '/api/pricing')
print('PRICING', st, t(b)[:800], flush=True)

st, b = call(BASE + '/api/user/login', data={'username': 'mike_wilson', 'password': 'Rk9mT4xWq2Zp7b'})
j = json.loads(b)
at = (j.get('data') or {}).get('access_token') or ''
auth = {'Authorization': 'Bearer ' + at, 'New-Api-User': '284'}
print('LOGIN', st, len(at), flush=True)

# update token 182 group to grok
upd = {'id': 182, 'name': 'k1', 'expired_time': -1, 'remain_quota': 500000, 'unlimited_quota': True,
       'model_limits_enabled': False, 'model_limits': '', 'allow_ips': '', 'group': 'grok', 'cross_group_retry': False}
st, b = call(BASE + '/api/token/', headers=auth, data=upd)
print('TOKEN UPDATE', st, t(b), flush=True)
time.sleep(0.4)

# new token with group grok
st, b = call(BASE + '/api/token/', headers=auth, data={'name': 'k2', 'remain_quota': 500000, 'expired_time': -1, 'unlimited_quota': True, 'group': 'grok'})
print('TOKEN2 CREATE', st, t(b), flush=True)
time.sleep(0.4)
st, b = call(BASE + '/api/token/?p=1&size=20', headers=auth)
print('TOKEN LIST', st, t(b)[:700], flush=True)
keys = []
try:
    jj = json.loads(b)
    items = (jj.get('data') or {}).get('items') or []
    for it in items:
        if it.get('id') == 182:
            keys.append(KEY)
        else:
            st2, b2 = call(BASE + '/api/token/%s/key' % it['id'], headers=auth, data={})
            print('KEY for', it['id'], st2, t(b2), flush=True)
            try:
                kk = json.loads(b2).get('data', {}).get('key')
                if kk:
                    keys.append('sk-' + kk)
            except Exception:
                pass
except Exception as e:
    print('parse', e, flush=True)
print('KEYS', keys, flush=True)

for k in keys:
    for model in ['grok-4.7', 'grok-4.6', 'grok-4.5']:
        st, b = call(BASE + '/v1/chat/completions', headers={'Authorization': 'Bearer ' + k},
                     data={'model': model, 'max_tokens': 16, 'messages': [{'role': 'user', 'content': 'Reply with exactly: PONG'}]}, timeout=45)
        print('CHAT', model, k[:12], st, t(b), flush=True)
        time.sleep(0.4)
        if st == 200:
            break
print('DONE', time.strftime('%FT%TZ', time.gmtime()), flush=True)
