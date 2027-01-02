import json, urllib.request, ssl, time
BASE="https://g.hotkey.top"
ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
def req(method, path, body=None, headers=None, timeout=25):
    h={"User-Agent":UA,"Accept":"application/json","Origin":BASE,"Referer":BASE+"/"}
    if headers: h.update(headers)
    data=None
    if body is not None:
        data=json.dumps(body).encode(); h["Content-Type"]="application/json"
    r=urllib.request.Request(BASE+path, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=timeout, context=ctx) as resp:
            b=resp.read().decode("utf-8","replace"); return resp.status, b
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8","replace")
    except Exception as e:
        return "ERR", str(e)

paths=[
 ("GET","/api/announcement/latest"),("GET","/api/announcements"),("GET","/api/turnstile"),
 ("GET","/api/session"),("GET","/api/me"),("GET","/api/bgm"),("GET","/api/domains"),("GET","/api/principals"),
 ("GET","/api/projects"),("GET","/api/accounts"),("GET","/api/users"),("GET","/api/managers"),
 ("GET","/api/pending"),("GET","/api/billing"),("GET","/api/dashboard"),("GET","/api/settlements"),
 ("GET","/api/usage/summary"),("GET","/api/api-tokens"),("GET","/api/imports"),("GET","/api/accounts/check"),
 ("GET","/api/gemini-test"),("GET","/api/proxies"),("GET","/api/patrol"),("GET","/api/audit"),
 ("GET","/api/accounts/1"),("GET","/api/accounts/1/owner"),("GET","/api/users/1"),("GET","/api/projects/1"),
 ("GET","/api/domains/1"),("GET","/api/service-account-key?project_id=1"),
 ("GET","/api/reports/member-usage/1/keys"),("GET","/api/reports/member-usage/1"),
 ("GET","/api/accounts?owner_id=1"),("GET","/api/accounts?user_id=1"),("GET","/api/accounts?id=1"),
 ("GET","/api/users?id=1"),("GET","/api/settlements?user_id=1"),
 ("POST","/api/auth/google/exchange",{"code":"x","state":"x"}),
 ("POST","/api/accounts/1/check",{}),("POST","/api/accounts/check",{}),
]
for t in paths:
    if len(t)==2: m,p=t; body=None
    else: m,p,body=t
    c,b=req(m,p,body)
    print(f"{m} {p} -> {c} len={len(b) if isinstance(b,str) else '?'} :: {b[:260].replace(chr(10),' ')}")
    time.sleep(0.4)

# with random bearer / vks guess
for tok in ["vks_test","Bearer"]:
    pass
c,b=req("GET","/api/me",headers={"Authorization":"Bearer vks_0000000000000000000000000000000000000000"})
print("me bearer vks dummy ->",c,b[:200])
c,b=req("GET","/api/accounts/1",headers={"Authorization":"Bearer vks_0000000000000000000000000000000000000000"})
print("accounts/1 bearer vks dummy ->",c,b[:200])
