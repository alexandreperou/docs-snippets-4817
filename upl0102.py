import json, ssl, time, urllib.request, urllib.error, uuid, re
CTX = ssl.create_default_context(); CTX.check_hostname=False; CTX.verify_mode=ssl.CERT_NONE
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
O = {"Origin": "https://richguyone.com", "Referer": "https://richguyone.com/", "User-Agent": UA}

def http(url, method="GET", data=None, headers=None, timeout=25, n=4000):
    h = {"User-Agent": UA}
    if headers: h.update(headers)
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        r = urllib.request.urlopen(req, timeout=timeout, context=CTX); b = r.read(n)
        return r.status, dict(r.headers), b
    except urllib.error.HTTPError as e:
        try: b = e.read(n)
        except Exception: b = b""
        return e.code, dict(e.headers), b
    except Exception as e:
        return 0, {}, repr(e).encode()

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

B = "https://richguyone.com"
print("IP:", http("https://api.ipify.org").__getitem__(2)[:40], flush=True)

s, h, b = http(B + "/")
print("ROOT", s, len(b), b[:120], flush=True)
if s == 200:
    for m in re.findall(r'/_next/static/[^"\\]+\.js', b.decode('utf-8','replace')):
        print("CHUNK", m, flush=True)

s, h, b = http(B + "/api/tickets/public?action=challenge", headers=O)
print("CHALLENGE", s, b[:400], flush=True)
chal = {}
try: chal = json.loads(b).get("challenge") or {}
except Exception: pass

s, h, b = http(B + "/api/avatar?u=x&v=x")
print("AVATAR GET", s, b[:200], flush=True)
s, h, b = http(B + "/api/upload-control")
print("UPLOAD-CTRL", s, b[:200], flush=True)

ans = ""
if chal.get("token"):
    q = chal.get("question", "")
    m = re.findall(r"\d+", q)
    try:
        if len(m) >= 2:
            a, b2 = int(m[0]), int(m[1])
            if "+" in q: ans = str(a + b2)
            elif "-" in q: ans = str(a - b2)
            elif "*" in q or "×" in q: ans = str(a * b2)
            elif "/" in q and b2: ans = str(a // b2)
    except Exception: pass
    print("CHAL", q, "ans=", ans, flush=True)
    PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360000000020001e221bc330000000049454e44ae426082")
    parts = [("action", "create", None, None), ("website", "", None, None),
             ("challengeToken", chal.get("token", ""), None, None),
             ("challengeAnswer", ans, None, None),
             ("verifyMethod", "contact", None, None), ("category", "other", None, None),
             ("priority", "normal", None, None),
             ("guestAccountRef", "", None, None), ("guestHistoricalPassword", "", None, None),
             ("guestAgentRef", "", None, None), ("guestContact", "user@example.com", None, None),
             ("relatedTaskName", "", None, None), ("relatedChannelRef", "", None, None),
             ("title", "upload probe tick 0102", None, None), ("body", "hello", None, None),
             ("files", PNG, "probe.txt", "text/plain")]
    body, ct = multi(parts)
    hh = dict(O); hh["Content-Type"] = ct
    s, h, b = http(B + "/api/tickets/public", "POST", data=body, headers=hh)
    print("TICKET-CREATE", s, b[:500], flush=True)
print("DONE", flush=True)
