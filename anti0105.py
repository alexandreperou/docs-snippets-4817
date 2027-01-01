import json, urllib.request, urllib.error, ssl

BASE="https://anti.hotkey.top"
H={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
   "Origin":BASE,"Referer":BASE+"/","Accept":"*/*"}
op=urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl.create_default_context()))

def get(path):
    req=urllib.request.Request(BASE+path, headers=dict(H))
    try:
        r=op.open(req, timeout=25); return r.status, r.read()[:200000].decode("utf-8","replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:2000].decode("utf-8","replace")
    except Exception as e:
        return -1, repr(e)

paths=["/.env","/.env.local","/.git/HEAD","/.git/config","/openapi.json","/api/docs","/swagger.json",
 "/robots.txt","/api/health","/api/version","/app.js.map","/vms.js.map","/portal.js.map","/hub.js.map",
 "/settings.js.map","/usage.js.map","/config.yaml","/config.json","/backup","/backup.sql","/anti.db","/vmfarm.db",
 "/data.db","/hub.db","/app.db","/db.sqlite","/api/vms/sessions","/api/portal/live","/api/usage/pricing",
 "/api/hub/endpoints","/api/auth/me","/package.json","/favicon.ico"]
out={}
for p in paths:
    st,b=get(p)
    out[p]={"st":st,"len":len(b),"b":b[:4000]}
json.dump(out, open("anti0105_out.json","w"), ensure_ascii=False)
print("done")
