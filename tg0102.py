import json, urllib.request, urllib.parse, time, ssl, sys, re

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
ctx = ssl.create_default_context()

def req(url, headers=None, maxt=25, method="GET", data=None):
    h = {"User-Agent": UA, "Accept": "*/*"}
    if headers: h.update(headers)
    r = urllib.request.Request(url, headers=h, method=method, data=data)
    try:
        with urllib.request.urlopen(r, timeout=maxt, context=ctx) as resp:
            b = resp.read()
            return resp.status, dict(resp.headers), b
    except urllib.error.HTTPError as e:
        b = e.read()
        return e.code, dict(e.headers), b
    except Exception as e:
        return -1, {}, str(e).encode()

def show(tag, code, hdrs, b, n=400):
    txt = b.decode("utf-8", "replace").replace("\n", " ").replace("\r", " ")
    print(f"[{tag}] code={code} len={len(b)} srv={hdrs.get('server','')} ct={hdrs.get('content-type','')}")
    print("   ", txt[:n], flush=True)

print("=== NONOAI FROM GITHUB RUNNER ===", flush=True)
for p in ["/api/health", "/api/public/site-config", "/api/admin/telegram/settings",
          "/api/notifications/telegram", "/openapi.json", "/docs", "/"]:
    c, h, b = req("https://nonoai.ai" + p)
    show(p, c, h, b, 500)
    time.sleep(0.5)

print("=== NONOAI via http ===", flush=True)
c, h, b = req("http://nonoai.ai/api/health")
show("http /api/health", c, h, b)

print("=== SHODAN ===", flush=True)
KEY = "McXK3CM4axQAqEBAUPxalRzcquPHzDaf"
queries = [
    'http.html:"hotkey.top"',
    'ssl:"hotkey.top"',
    'http.html:"1keys.ai"',
    'ssl:"1keys.ai"',
    'http.html:"apikey.im"',
    'http.html:"nonosupply"',
    'http.html:"richguyone"',
]
for q in queries:
    url = "https://api.shodan.io/shodan/host/search?key=" + KEY + "&query=" + urllib.parse.quote(q) + "&page=1"
    c, h, b = req(url, maxt=40)
    print(f"### Q {q} -> {c} len={len(b)}", flush=True)
    try:
        j = json.loads(b)
        print("   total:", j.get("total"))
        for m in j.get("matches", [])[:12]:
            data = (m.get("data") or "").replace("\n", " ")[:260]
            print("   -", m.get("ip_str"), m.get("port"), "|", m.get("hostnames"), "|", m.get("org"), "|", data)
    except Exception as e:
        print("   parse err", e, b[:200])
    time.sleep(1.2)

print("=== t.me bot page ===", flush=True)
for u in ["https://t.me/apikeyim_support_bot", "https://t.me/apikey_official_bot", "https://t.me/nonosupply_bot"]:
    c, h, b = req(u)
    t = b.decode("utf-8", "replace")
    m = re.search(r'<meta property="og:title" content="([^"]*)"', t)
    d = re.search(r'<meta property="og:description" content="([^"]*)"', t)
    print("#", u, c, "|", m.group(1) if m else "", "|", (d.group(1)[:200] if d else ""), flush=True)
    time.sleep(0.4)
print("DONE tg0102", flush=True)
