import json, re, ssl, time, urllib.request, urllib.error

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
        data = body.encode()
    r = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        resp = S.open(r, timeout=timeout); return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()
    except Exception as e:
        return 0, {}, ("ERR:" + repr(e)).encode()

st, hd, b = req(BASE + "/")
html = b.decode("utf-8", "replace")
print("index len", len(html), "title:", re.search(r"<title>([^<]*)</title>", html).group(1) if "<title>" in html else None)
for m in re.findall(r'<meta[^>]+>', html)[:40]:
    print("META", m[:200])

# manifest
st, hd, b = req(BASE + "/manifest.json")
print("manifest", st, b[:500].decode("utf-8", "replace"))

# collect assets referenced in html + chunks discovered in entry js
names = set(re.findall(r'\./assets/[A-Za-z0-9_\-.]+\.js', html))
names = set(x[2:] for x in names)
print("html js count", len(names))
alljs = {}
def get_js(name):
    if name in alljs: return alljs[name]
    st, hd, b = req(BASE + "/" + name)
    alljs[name] = b.decode("utf-8", "replace") if st == 200 else ""
    return alljs[name]

entry = None
for n in list(names):
    if "index-" in n and n.endswith(".js"):
        entry = n
    get_js(n)
    time.sleep(0.08)
if entry:
    ej = alljs.get(entry, "")
    more = set(re.findall(r'assets/[A-Za-z0-9_\-.]+\.js', ej))
    more = {m for m in more if m not in alljs}
    print("chunks discovered in entry:", len(more))
    for m in sorted(more)[:220]:
        get_js(m)
        time.sleep(0.05)

print("total js files", len(alljs), "bytes", sum(len(v) for v in alljs.values()))
big = "\n".join(alljs.values())

# endpoint-like strings
cand = set(re.findall(r'["\'`](/[A-Za-z0-9_\-./{}$:]{2,80})["\'`]', big))
api = sorted(c for c in cand if ("api" in c.lower() or "login" in c.lower() or "settings" in c.lower() or "debug" in c.lower()))
print("PATH-LITERALS:", len(api))
print(" | ".join(api[:400]))

# also relative endpoint literals (no leading slash) around api terms
for term in ["debug/requests", "debug", "api-token", "api_token", "apikey", "api-key", "apiKey"]:
    idxs = [m.start() for m in re.finditer(re.escape(term), big)][:6]
    for i in idxs:
        print(f"CTX[{term}]:", big[max(0, i-120):i+160].replace("\n", " ")[:300])

# encryption
for term in ["decrypt", "encrypt", "publicKey", "public_key", "BEGIN PUBLIC KEY", "RSA", "JSEncrypt", "AES"]:
    idxs = [m.start() for m in re.finditer(term, big)][:5]
    print("### term", term, "hits", len(re.findall(term, big)))
    for i in idxs:
        print("   ", big[max(0, i-160):i+200].replace("\n", " ")[:360])

# version
for pat in [r'nginx[-_ ]?ui[^"\'`]{0,20}?([0-9]+\.[0-9]+\.[0-9]+)', r'"version":"([0-9.]+)"', r'version[\'"]?\s*[:=]\s*[\'"]([0-9]+\.[0-9]+\.[0-9]+)']:
    print("VER", pat, re.findall(pat, big, re.I)[:10])

# login request code context
for term in ["login"]:
    idxs = [m.start() for m in re.finditer(term, big)][:12]
    for i in idxs:
        seg = big[max(0, i-200):i+260].replace("\n", " ")
        if "api" in seg or "post" in seg.lower():
            print("LOGINCTX:", seg[:400])
