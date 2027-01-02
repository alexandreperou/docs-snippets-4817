import json, urllib.request, urllib.parse, time, ssl, re, hmac, hashlib

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
ctx = ssl.create_default_context()

def req(url, headers=None, maxt=20, method="GET", data=None):
    h = {"User-Agent": UA, "Accept": "*/*"}
    if headers: h.update(headers)
    try:
        r = urllib.request.Request(url, headers=h, method=method, data=data)
        with urllib.request.urlopen(r, timeout=maxt, context=ctx) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()
    except Exception as e:
        return -1, {}, str(e).encode()

def show(tag, code, hdrs, b, n=300):
    t = b.decode("utf-8", "replace").replace("\n", " ").replace("\r", " ")
    print(f"[{tag}] code={code} len={len(b)} ct={hdrs.get('content-type','')} :: {t[:n]}", flush=True)

def ops_signed(path, tok="x"):
    ts = str(int(time.time()))
    sig = hmac.new(tok.encode(), ("GET\n"+path+"\n"+ts).encode(), hashlib.sha256).hexdigest()
    return {"X-Ops-Token": tok, "X-Ops-Timestamp": ts, "X-Ops-Signature": sig}

print("### RICHGUYONE", flush=True)
B="https://richguyone.com"
for p in ["/api/health", "/api/alert-settings", "/api/announcement/latest", "/api/public/site-config",
          "/api/settings", "/api/public/settings", "/api/config", "/api/telegram/bind",
          "/api/kvtgemeni/google/webhook?taskId=test"]:
    c,h,b = req(B+p); show("rg GET "+p, c,h,b,260); time.sleep(0.4)
c,h,b = req(B+"/api/alert-settings", ops_signed("/api/alert-settings")); show("rg GET alert-settings SIGNED", c,h,b,300)
c,h,b = req(B+"/api/telegram/bind", {"Content-Type":"application/json"}, method="POST", data=b'{}'); show("rg POST telegram/bind {}", c,h,b,300)
c,h,b = req(B+"/api/telegram/webhook", {"Content-Type":"application/json"}, method="POST", data=b'{}'); show("rg POST telegram/webhook {}", c,h,b,400)
c,h,b = req(B+"/api/kvtgemeni/google/webhook?taskId=test", {"Origin":"https://richguyone.com"}); show("rg GET kvtgemeni webhook Origin", c,h,b,300)
c,h,b = req(B+"/api/kvtgemeni/google/webhook-test", {"Content-Type":"application/json","Origin":"https://richguyone.com"}, method="POST",
            data=json.dumps({"taskId":"1","platform":"telegram","webhookUrl":"","chatId":"","secret":"","keyword":""}).encode()); show("rg POST webhook-test empty", c,h,b,300)

print("### G.HOTKEY.TOP", flush=True)
G="https://g.hotkey.top"
for p in ["/api/health", "/api/turnstile-config", "/api/webhook-settings", "/api/webhook-settings/logs?limit=5",
          "/api/alert-settings", "/api/telegram-settings", "/api/public/config", "/api/config", "/api/site-config",
          "/admin/api/auth-config", "/admin/api/settings", "/api/notifications"]:
    c,h,b = req(G+p); show("gh "+p, c,h,b,240); time.sleep(0.4)
c,h,b = req(G+"/api/webhooks/bgg/settlement", {"Content-Type":"application/json"}, method="POST", data=b'{}'); show("gh POST bgg settlement {}", c,h,b,300)

print("### NONOAI", flush=True)
N="https://nonoai.ai"
for p in ["/api/health", "/api/public/site-config", "/api/announcements", "/api/public/announcements",
          "/api/announcement/latest", "/api/notifications/telegram", "/api/admin/telegram/settings",
          "/api/public/telegram", "/api/telegram/config", "/api/public/config"]:
    c,h,b = req(N+p); show("no "+p, c,h,b,300); time.sleep(0.4)
c,h,b = req(N+"/api/telegram/webhook", {"Content-Type":"application/json"}, method="POST", data=b'{}'); show("no POST telegram/webhook {}", c,h,b,300)
c,h,b = req(N+"/api/telegram/bind", {"Content-Type":"application/json"}, method="POST", data=b'{}'); show("no POST telegram/bind {}", c,h,b,300)

print("### K.HOTKEY.TOP", flush=True)
K="https://k.hotkey.top"
for p in ["/api/health", "/api/settings/notifications", "/api/auth/turnstile-config", "/api/turnstile-config",
          "/api/public/settings", "/api/settings/public"]:
    c,h,b = req(K+p); show("k "+p, c,h,b,240); time.sleep(0.4)

print("### T.ME CHANNELS", flush=True)
for u in ["apikey_official", "apikey_official_new", "apikeyim"]:
    c,h,b = req("https://t.me/s/"+u)
    t=b.decode("utf-8","replace")
    title = re.search(r'<meta property="og:title" content="([^"]*)"', t)
    desc = re.search(r'<meta property="og:description" content="([^"]*)"', t)
    msgs = re.findall(r'tgme_widget_message_text[^>]*>(.*?)</div>', t, re.S)
    clean = [re.sub(r'<[^>]+>',' ',m).replace('\n',' ')[:200] for m in msgs[-4:]]
    print(f"## {u} code={c} len={len(b)} title={title.group(1) if title else ''} desc={(desc.group(1)[:200] if desc else '')}")
    for m in clean: print("   msg:", m)
    time.sleep(0.6)

print("### T.ME BOTS", flush=True)
for u in ["nonosupply_bot", "apikeyim_support_bot", "apikey_official_bot", "OneKeysNet_bot", "apikey_alerts_bot"]:
    c,h,b = req("https://t.me/"+u)
    t=b.decode("utf-8","replace")
    title = re.search(r'<meta property="og:title" content="([^"]*)"', t)
    desc = re.search(r'<meta property="og:description" content="([^"]*)"', t)
    print(f"## {u} code={c} len={len(b)} title={title.group(1) if title else ''} desc={(desc.group(1)[:200] if desc else '')}")
    time.sleep(0.4)
print("DONE tg0108")
