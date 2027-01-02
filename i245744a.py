#!/usr/bin/env python3
import json, urllib.request, urllib.error, ssl, time
ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
BASE="https://g.hotkey.top"
UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
def req(path, method="GET", headers=None, data=None, timeout=25):
    h={"User-Agent":UA,"Accept":"*/*","Origin":BASE,"Referer":BASE+"/"}
    if headers: h.update(headers)
    r=urllib.request.Request(BASE+path, data=data, headers=h, method=method)
    try:
        rr=urllib.request.urlopen(r,timeout=timeout)
        b=rr.read(200000)
        return rr.status, dict(rr.headers), b.decode('utf-8','replace')
    except urllib.error.HTTPError as e:
        try: b=e.read(200000)
        except Exception: b=b""
        return e.code, dict(e.headers), b.decode('utf-8','replace')
    except Exception as e:
        return 0, {}, "ERR "+str(e)[:150]
def show(tag, code, hdr, body, n=1200):
    print(f"### {tag} -> {code} len={len(body)}", flush=True)
    if hdr:
        for k in ('Server','Allow','Content-Type','Location','WWW-Authenticate'):
            if k in hdr: print("   hdr",k,"=",hdr[k], flush=True)
    print("   ", body[:n].replace("\n"," "), flush=True)

print("== A announcements", flush=True)
for p in ["/api/announcement/latest","/api/announcements","/api/announcement/list","/api/announcements/list"]:
    c,h,b=req(p); show(p,c,h,b)
for i in range(1,13):
    c,h,b=req("/api/announcement/%d"%i); show("ann/%d"%i,c,h,b,600)
    time.sleep(0.2)

print("== B docs/openapi", flush=True)
for p in ["/api/openapi.json","/api/docs","/api/redoc","/api/swagger.json","/api/schema","/api/v1/openapi.json","/api/docs/","/api/openapi.yaml"]:
    c,h,b=req(p); show(p,c,h,b,300); time.sleep(0.2)

print("== C public/status", flush=True)
for p in ["/api/version","/api/status","/api/public","/api/public/info","/api/config","/api/settings/public","/api/auth/google/config","/api/auth/google/url","/api/turnstile-config","/api/health"]:
    c,h,b=req(p); show(p,c,h,b,1200); time.sleep(0.2)

print("== D OPTIONS/method matrix on vks_-allowed paths", flush=True)
for p in ["/api/me","/api/api-tokens","/api/accounts","/api/usage/summary"]:
    c,h,b=req(p, method="OPTIONS"); show("OPTIONS "+p,c,h,b,300); time.sleep(0.2)
    c,h,b=req(p, headers={"Authorization":"Bearer vks_"+("0"*64)}); show("GET vks_0x64 "+p,c,h,b,300); time.sleep(0.2)

print("== E token-shape oracle on /api/me (invalid tokens of varying shapes)", flush=True)
shapes=["vks_","vks_a","vks_abc","vks_"+("a"*32),"vks_"+("0"*64),"vks_"+("1"*48),"vks_"+("z"*40),"vks_-","vks_ ","vks_x y","bearer","a"*64,"vks_"+"0"*32+"x"]
for s in shapes:
    c,h,b=req("/api/me", headers={"Authorization":"Bearer "+s}); show("me [%s]"%(s[:20]),c,h,b,200); time.sleep(0.2)

print("== F POST /api/accounts/import-tokens with invalid vks_ (shape oracle)", flush=True)
for s in ["vks_", "vks_a", "ok"]:
    body=json.dumps({"text":"1//0gXXXXXXXXXXXXXXXXXXXX"}).encode()
    c,h,b=req("/api/accounts/import-tokens", method="POST", headers={"Authorization":"Bearer "+s,"Content-Type":"application/json"}, data=body)
    show("import [%s]"%s,c,h,b,300); time.sleep(0.2)

print("== G 9-principal endpoints anon status", flush=True)
for p in ["/api/principal/members","/api/reports/member-usage","/api/accounts/1/usage/sync","/api/accounts/1/terms/recheck","/api/accounts/1/billing/restore"]:
    m="POST" if ("sync" in p or "recheck" in p or "restore" in p) else "GET"
    c,h,b=req(p, method=m, headers={"Content-Type":"application/json"}, data=(b"{}" if m=="POST" else None))
    show(m+" "+p,c,h,b,300); time.sleep(0.2)
print("DONE", flush=True)
