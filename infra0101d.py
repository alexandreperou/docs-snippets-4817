import subprocess, socket, re, json

def sh(cmd, t=30):
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=t)
        return (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return "TIMEOUT/ERR:" + str(e)

def fetch(url, extra=""):
    fn = "/tmp/x_%d.bin" % (abs(hash(url)) % 100000)
    r = sh(f"curl -s -k --max-time 15 -D - {extra} '{url}' -o {fn} -w '\\nCODE:%{{http_code}} SIZE:%{{size_download}}'", 25)
    try:
        body = open(fn,"rb").read().decode("utf-8","replace")
    except Exception:
        body = ""
    code = ""
    for l in r.splitlines():
        if l.startswith("CODE:"): code = l
    hdrs = [l for l in r.splitlines() if l.lower().startswith(("server:","content-type:","location:","x-powered"))]
    return code, " || ".join(hdrs)[:200], body

print("=== 1. richguyone Next.js build/sourcemaps")
code, h, html = fetch("https://richguyone.com/")
print("root:", code, h, "len", len(html))
m = re.findall(r'/_next/static/[^"\\\s]+', html)
print("next assets:", sorted(set(m))[:30])
bid = re.findall(r'"buildId":"([^"]+)"', html)
print("buildId:", bid[:3])
for a in sorted(set(m))[:6]:
    if a.endswith(".js"):
        c2, h2, b2 = fetch("https://richguyone.com" + a)
        print("js", a, c2, len(b2), "hasSourceMap:", "sourceMappingURL" in b2)
        c3, h3, b3 = fetch("https://richguyone.com" + a + ".map")
        print("  map", c3, len(b3), b3[:80].replace("\n"," "))
print("openapi.json:", fetch("https://richguyone.com/openapi.json")[0:2])
c4, h4, b4 = fetch("https://richguyone.com/openapi.json")
print("openapi body head:", b4[:400].replace("\n"," "))

print("=== 2. 38.145.218.130:9000 service identity")
code, h, b = fetch("http://38.145.218.130:9000/")
print(code, h)
t = re.search(r"<title>([^<]+)", b); print("title:", t.group(1) if t else None)
print(b[:300].replace("\n"," "))

print("=== 3. 39.96.68.228:8780 location")
code, h, b = fetch("http://39.96.68.228:8780/")
print(code, h)

print("=== 4. retry http Host on 205.209.110.82 and 38.145.218.130")
for ip in ["205.209.110.82", "38.145.218.130"]:
    code, h, b = fetch(f"http://{ip}/", "-H 'Host: g.hotkey.top'")
    print(ip, "http Host g.hotkey.top:", code, h, b[:80].replace("\n"," "))

print("=== 5. TLS certs for owner IPs default")
for ip in ["43.198.49.37", "101.33.239.89", "35.209.141.132", "193.112.173.152", "39.96.68.228"]:
    r = sh(f"echo | timeout 10 openssl s_client -connect {ip}:443 2>/dev/null | openssl x509 -noout -subject -issuer -ext subjectAltName 2>/dev/null | tr '\\n' ' '", 20)
    print(ip, "->", r[:260], flush=True)

print("=== 6. crt.sh via runner")
for d in ["1keys.ai", "hotkey.top", "apikey.im", "richguyone.com", "mux.la", "loafhosts.com"]:
    r = sh(f"curl -s -m 40 'https://crt.sh/?q=%25.{d}&output=json' | python3 -c \"import sys,json;d=json.load(sys.stdin);s=set();[s.update(x['name_value'].split()) for x in d];print(len(d), sorted(s)[:40])\"", 60)
    print(d, "->", r[:500].replace("\n"," "), flush=True)
