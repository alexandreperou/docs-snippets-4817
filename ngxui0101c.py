import json, re, ssl, time, base64, hashlib, os, urllib.request, urllib.error

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126 Safari/537.36"}
BASE = "http://38.145.218.130:9000"
S = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))

def req(url, method="GET", headers=None, body=None, timeout=25):
    h = dict(UA)
    if headers: h.update(headers)
    data = None
    if body is not None:
        if isinstance(body, (dict, list)):
            body = json.dumps(body); h.setdefault("Content-Type", "application/json")
        data = body.encode() if isinstance(body, str) else body
    r = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        resp = S.open(r, timeout=timeout); return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()
    except Exception as e:
        return 0, {}, ("ERR:" + repr(e)).encode()

st, hd, b = req(BASE + "/")
html = b.decode("utf-8", "replace")
names = set(x[2:] for x in re.findall(r'\./assets/[A-Za-z0-9_\-.]+\.js', html))
alljs = {}
for n in sorted(names):
    st, hd, b = req(BASE + "/" + n)
    if st == 200: alljs[n] = b.decode("utf-8", "replace")
    time.sleep(0.05)
big = "\n".join(alljs.values())
print("js bytes", len(big))

def ctxs(term, width=300, maxn=4):
    out = []
    for m in list(re.finditer(re.escape(term), big))[:maxn]:
        i = m.start()
        out.append(big[max(0, i - width):i + width].replace("\n", " "))
    return out

for term in ["encrypted_params", "crypto/public_key", "fingerprint", "function L6", "L6=", "L6 ="]:
    hits = ctxs(term, 260, 6)
    print("###", term, "count", len(re.findall(re.escape(term), big)))
    for h in hits[:6]:
        print("  >", h[:520])

# locate login function usage
for term in ["/login", "`/login`", "login`", "login)"]:
    for h in ctxs(term, 260, 4):
        print("LOG>", h[:520])

print("=== crypto endpoints probe ===")
for fp in ["", "test", hashlib.sha256(b"probe").hexdigest()]:
    body = {"timestamp": int(time.time()), "fingerprint": fp}
    st, hd, b = req(BASE + "/api/crypto/public_key", "POST", body=body)
    print("crypto/public_key fp=", fp[:16], "->", st, len(b), b[:300].decode("utf-8", "replace").replace("\n", " "))

# also GET /api/crypto/public_key
st, hd, b = req(BASE + "/api/crypto/public_key")
print("GET crypto/public_key ->", st, b[:200].decode("utf-8", "replace"))
