import json, urllib.request, urllib.error, time

BASE = "https://k.hotkey.top"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
TIMEOUT = 10
DELAY = 4.0
START = time.time()


def req(method, path, data=None, token=None, headers=None, timeout=TIMEOUT):
    url = BASE + path
    h = {"User-Agent": UA, "Accept": "*/*", "Origin": BASE, "Referer": BASE + "/"}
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


def step(label, method, path, data=None, token=None, headers=None, maxlen=6000, delay=DELAY):
    st, body = req(method, path, data, token, headers)
    print("@@ %s :: %s %s -> %s (elapsed=%.0f)" % (label, method, path, st, time.time() - START), flush=True)
    print(body[:maxlen], flush=True)
    print("@@ END %s" % label, flush=True)
    time.sleep(delay)
    return st, body


print("V3 PACED ts=%s delay=%s" % (time.strftime("%FT%TZ", time.gmtime()), DELAY), flush=True)
step("login-asset", "GET", "/assets/Login-CKLkkH9g.js", maxlen=20000)
step("turnstile-config", "GET", "/api/auth/turnstile-config")
step("auth-me-anon", "GET", "/api/auth/me")
step("announcements-latest", "GET", "/api/announcements/latest")
step("stations-capabilities", "GET", "/api/stations/capabilities")
step("login-admin-empty-token", "POST", "/api/auth/login", {"username": "admin", "password": "admin", "turnstile_token": ""})
step("login-admin-dummy-token", "POST", "/api/auth/login", {"username": "admin", "password": "admin", "turnstile_token": "XXXX.DUMMY.TOKEN.XXXX"})
step("login-unknown-user", "POST", "/api/auth/login", {"username": "zzzznone", "password": "x", "turnstile_token": ""})
step("login-admin-no-field", "POST", "/api/auth/login", {"username": "admin", "password": "admin"})
step("auth-me-anon2", "GET", "/api/auth/me")
step("settings-api-keys-anon", "GET", "/api/settings/api-keys")
step("openapi-root", "GET", "/openapi/v1")
step("openapi-keytypes", "GET", "/openapi/v1/key-types")
print("DONE elapsed=%.0f" % (time.time() - START), flush=True)
