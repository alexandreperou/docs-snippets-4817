import json, time, urllib.request, urllib.error
BASE='https://g.hotkey.top'
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36'
def call(path, data=None, method=None, extra=None):
    h={'Origin':BASE,'Referer':BASE+'/','User-Agent':UA,'Content-Type':'application/json'}
    if extra: h.update(extra)
    body=None
    if data is not None:
        body=json.dumps(data).encode(); method=method or 'POST'
    req=urllib.request.Request(BASE+path, data=body, headers=h, method=method or 'GET')
    try:
        r=urllib.request.urlopen(req, timeout=25)
        return r.status, r.headers.get('content-type',''), r.headers.get('allow',''), r.read().decode('utf-8','replace')
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get('content-type',''), e.headers.get('allow',''), e.read().decode('utf-8','replace')
    except Exception as e:
        return -1, '', '', 'ERR '+repr(e)

GETP=[
 '/api/accounts','/api/accounts/','/api/accounts/1','/api/accounts/0','/api/accounts/2',
 '/api/accounts/1/owner','/api/accounts/1/pipeline','/api/accounts/1/proxy','/api/accounts/1/usage',
 '/api/accounts/1/terms','/api/accounts?owner_id=1','/api/accounts?owner_id=2','/api/accounts?owner_id=0',
 '/api/imports','/api/imports/1','/api/imports?owner_id=1',
 '/api/users','/api/users/1','/api/principals','/api/principals/1',
 '/api/suppliers/members','/api/suppliers/members?owner_id=1',
 '/api/usage/summary','/api/usage/summary?owner_id=1','/api/dashboard?owner_id=1',
 '/api/reports/member-usage/1/keys','/api/reports/member-usage/2/keys',
 '/api/projects','/api/projects/1','/api/service-account-key','/api/service-account-key?project_id=1',
 '/api/billing-accounts','/api/billing-accounts/1','/api/api-tokens','/api/api-tokens/1',
 '/api/auth/google/url?account_id=1','/api/auth/google/config','/api/auth/google/url',
 '/api/domains','/api/proxies','/api/managers','/api/settlements','/api/audit-logs',
 '/api/pending-uploads','/api/upload-settings','/api/webhook-settings','/api/patrol',
 '/api/bgg-admin-settings','/api/openapi.json','/api/docs'
]
for p in GETP:
    st,ct,al,b=call(p)
    print('GET %s -> %s ct=%s allow=%s len=%d | %s'%(p,st,ct,al,len(b),b[:300].replace('\n',' ')), flush=True)
    time.sleep(0.4)
POSTS=[
 ('/api/accounts/import-tokens',{},None),
 ('/api/accounts/import-tokens',{'text':'{"refresh_token":"x","client_id":"y","client_secret":"z"}'},None),
 ('/api/accounts/check',{},None),
 ('/api/accounts/1/usage/sync',{},None),
 ('/api/accounts/1/terms/recheck',{},None),
 ('/api/accounts/1/billing/restore',{},None),
 ('/api/login',{'username':'x','password':'y'},None),
]
for p,d,_ in POSTS:
    st,ct,al,b=call(p,d,'POST')
    print('POST %s %s -> %s ct=%s len=%d | %s'%(p,json.dumps(d)[:80],st,ct,len(b),b[:300].replace('\n',' ')), flush=True)
    time.sleep(0.4)
for m in ['OPTIONS']:
    for p in ['/api/accounts','/api/accounts/1','/api/accounts/import-tokens']:
        st,ct,al,b=call(p,None,m)
        print('%s %s -> %s allow=%s len=%d | %s'%(m,p,st,al,len(b),b[:200].replace('\n',' ')), flush=True)
        time.sleep(0.4)
# bearer tests
for tok in ['garbage','eyJhbGciOiJub25lIn0.eyJzdWIiOiIxIn0.']:
    st,ct,al,b=call('/api/me',None,'GET',{'Authorization':'Bearer '+tok})
    print('GET /api/me Bearer %s -> %s | %s'%(tok[:20],st,b[:200].replace('\n',' ')), flush=True)
    time.sleep(0.4)
print('DONE', time.strftime('%FT%TZ', time.gmtime()))
