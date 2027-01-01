import json, time, urllib.request, urllib.error
BASE='https://g.hotkey.top'
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36'
def call(path, data=None, method=None, extra=None, to=8):
    h={'Origin':BASE,'Referer':BASE+'/','User-Agent':UA,'Content-Type':'application/json'}
    if extra: h.update(extra)
    body=None
    if data is not None:
        body=json.dumps(data).encode(); method=method or 'POST'
    req=urllib.request.Request(BASE+path, data=body, headers=h, method=method or 'GET')
    try:
        r=urllib.request.urlopen(req, timeout=to)
        return r.status, r.headers.get('content-type',''), r.headers.get('allow',''), r.read().decode('utf-8','replace')
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get('content-type',''), e.headers.get('allow',''), e.read().decode('utf-8','replace')
    except Exception as e:
        return -1, '', '', 'ERR '+repr(e)[:120]

def show(tag, r):
    st,ct,al,b=r
    print('%s -> %s ct=%s allow=%s len=%d | %s'%(tag,st,ct,al,len(b),b[:260].replace('\n',' ')), flush=True)

t0=time.time()
GETP=['/api/accounts','/api/accounts/1','/api/accounts/1/owner','/api/accounts/1/pipeline','/api/imports','/api/imports/1','/api/users','/api/users/1','/api/principals','/api/usage/summary?owner_id=1','/api/dashboard?owner_id=1','/api/reports/member-usage/1/keys','/api/projects','/api/service-account-key?project_id=1','/api/billing-accounts','/api/api-tokens','/api/openapi.json','/api/me']
for p in GETP:
    show('GET '+p, call(p))
    time.sleep(0.3)
show('POST import-tokens {}', call('/api/accounts/import-tokens', {}, 'POST'))
time.sleep(0.3)
show('POST import-tokens text', call('/api/accounts/import-tokens', {'text':'{"refresh_token":"x","client_id":"y","client_secret":"z"}'}, 'POST'))
time.sleep(0.3)
show('OPTIONS /api/accounts', call('/api/accounts', None, 'OPTIONS'))
time.sleep(0.3)
show('GET /api/me Bearer garbage', call('/api/me', extra={'Authorization':'Bearer garbage'}))
time.sleep(0.3)
show('GET /api/me Bearer algnone', call('/api/me', extra={'Authorization':'Bearer eyJhbGciOiJub25lIn0.eyJzdWIiOiIxIn0.'}))
print('DONE %.1fs'%(time.time()-t0), time.strftime('%FT%TZ', time.gmtime()))
