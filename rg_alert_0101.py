import json, urllib.request, urllib.error
BASE='https://richguyone.com'
def call(method, path, headers=None, data=None, t=25):
    h={'User-Agent':'Mozilla/5.0','Accept':'application/json','Origin':BASE,'Referer':BASE+'/'}
    if headers: h.update(headers)
    b=None
    if data is not None:
        b=json.dumps(data).encode(); h['Content-Type']='application/json'
    req=urllib.request.Request(BASE+path, data=b, headers=h, method=method)
    try:
        r=urllib.request.urlopen(req, timeout=t); return r.status, r.read()[:800]
    except urllib.error.HTTPError as e: return e.code, e.read()[:800]
    except Exception as e: return -1, repr(e).encode()
paths=['/api/health','/api/version','/api/meta','/api/config','/api/public/config','/api/settings/public','/api/portal/settings','/api/settings','/api/alert-settings/public','/api/portal/config','/api/auth/me','/api/tickets/public','/api/task-pricing','/api/announcements','/api/announcement','/api/users']
for p in paths:
    print('GET', p, *call('GET', p))
for u,pw in [('guest',''),('guest','guest'),('admin','richguyone'),('admin','richguy'),('admin','123456'),('admin','admin888'),('ops_sync_bot','ops_sync_bot')]:
    print('LOGIN', u, pw, *call('POST','/api/auth',data={'username':u,'password':pw}))
