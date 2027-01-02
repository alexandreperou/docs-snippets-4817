import json, urllib.request, urllib.error, time, ssl
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
ctx = ssl.create_default_context()
def req(url, headers=None, maxt=20, method="GET", data=None):
    h = {"User-Agent": UA, "Accept": "application/json,*/*"}
    if headers: h.update(headers)
    try:
        r = urllib.request.Request(url, headers=h, method=method, data=data)
        with urllib.request.urlopen(r, timeout=maxt, context=ctx) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:
        return -1, str(e).encode()
def show(tag, code, b, n=260):
    t = b.decode("utf-8","replace").replace("\n"," ").replace("\r"," ")
    print(f"[{tag}] {code} len={len(b)} :: {t[:n]}", flush=True)

HOSTS = ["nonoai.ai","g.hotkey.top","k.hotkey.top","www.apikey.im","apikey.im","richguyone.com"]
PATHS = ["/api/public/site-config","/api/public/home","/api/public/config","/api/site-config","/api/config",
 "/api/alert-settings","/api/telegram-settings","/api/webhook-settings","/api/notifications",
 "/api/notifications/telegram","/api/admin/telegram/settings","/api/settings/notifications",
 "/api/telegram/bot-info","/api/telegram/status","/api/auth/config","/api/auth/providers",
 "/api/public/telegram","/api/bot/info","/api/meta","/api/health"]
for host in HOSTS:
    for p in PATHS:
        c,b = req("https://"+host+p)
        if c != 404:
            show(host+p, c, b, 300)
        time.sleep(0.2)
# additional host-specific
for u in ["https://nonoai.ai/api/auth/register/email-code","https://nonoai.ai/api/auth/login"]:
    c,b = req(u, {"Content-Type":"application/json"}, 20, "POST", b'{}')
    show("POST "+u+" {}", c, b, 300)
    time.sleep(0.3)
# site-config full for nonoai (already printed but print full JSON fields)
c,b = req("https://nonoai.ai/api/public/site-config")
print("SITECONFIG_FULL:", b.decode("utf-8","replace")[:3000], flush=True)
# a.hotkey.top / k login surfaces
for host in ["a.hotkey.top","k.hotkey.top","g.hotkey.top"]:
    for p in ["/","/login","/api/status","/api/version"]:
        c,b=req("https://"+host+p); show(host+p,c,b,200); time.sleep(0.2)
