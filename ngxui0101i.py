import json, time, urllib.request, urllib.error, ssl, base64, secrets
BASE="http://38.145.218.130:9000"
ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
def req(method, path, body=None, hdr=None, timeout=25):
    data=json.dumps(body).encode() if body is not None else None
    r=urllib.request.Request(BASE+path, data=data, method=method, headers={"User-Agent":"Mozilla/5.0","Content-Type":"application/json", **(hdr or {})})
    try:
        with urllib.request.urlopen(r, timeout=timeout, context=ctx) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:
        return 0, repr(e).encode()

st, b = req("GET", "/api/licenses")
print("licenses", st, len(b))
try:
    d=json.loads(b)
    be=d.get("backend",[])
    print("backend n=",len(be))
    for m in be:
        nm=m.get("name","")
        if "nginx-ui" in nm.lower() or "0xjacky" in nm.lower() or "uozi" in nm.lower():
            print("MOD", nm, m.get("version"), m.get("license"))
    for k in d.keys(): print("key", k)
except Exception as e:
    print("parse err", e)
# html build id
st, b = req("GET", "/")
h=b.decode("utf8","replace")
print("html", st, len(h))
import re
for pat in [r'build[^"\'<>]{0,40}', r'version[^"\'<>]{0,40}']:
    hits=re.findall(pat, h, re.I)[:8]
    print(pat, hits)
print("html_head", h[:300].replace("\n"," "))
