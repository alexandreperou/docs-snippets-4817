import json, urllib.request, urllib.error, http.cookiejar, ssl, time

BASE="https://anti.hotkey.top"
cj=http.cookiejar.CookieJar()
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj), urllib.request.HTTPSHandler(context=ssl.create_default_context()))
H={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
   "Origin":BASE,"Referer":BASE+"/","Accept":"application/json, text/plain, */*"}

def call(method, path, body=None, hdr=None):
    h=dict(H); 
    if hdr: h.update(hdr)
    data=None
    if body is not None:
        data=json.dumps(body).encode(); h["Content-Type"]="application/json"
    req=urllib.request.Request(BASE+path, data=data, headers=h, method=method)
    try:
        r=op.open(req, timeout=25)
        b=r.read()
        return r.status, b[:200000].decode("utf-8","replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:5000].decode("utf-8","replace")
    except Exception as e:
        return -1, repr(e)

out={"hits":{},"cookies":[],"log":[]}

st,body=call("POST","/api/auth/login",{"username":"admin","password":"admin123"})
out["hits"]["POST /api/auth/login admin/admin123"]={"status":st,"body":body[:3000]}
out["cookies"]=[c.name+"="+c.value for c in cj]
out["log"].append("login %s"%st)

paths=["/api/auth/me","/api/keys","/api/hub/endpoints","/api/templates","/api/settings","/api/admin/api-token",
       "/api/portal/accounts","/api/admin/suppliers","/api/usage/accounts","/api/usage/summary","/api/overview","/api/vms"]
n=0
for p in paths:
    if n>=12: break
    st,body=call("GET",p); n+=1
    out["hits"]["GET "+p]={"status":st,"body":body[:20000]}

# also fetch app.js to learn more endpoints (1 request)
st,body=call("GET","/app.js")
out["app_js_status"]=st; out["app_js_len"]=len(body); out["app_js"]=body[:60000]

json.dump(out, open("anti0101_out.json","w"), ensure_ascii=False)
print("done", st)
