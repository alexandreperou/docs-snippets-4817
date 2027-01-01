import subprocess

def sh(cmd, t=25):
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=t)
        return (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return "TIMEOUT/ERR:" + str(e)

def get(url, extra=""):
    r = sh(f"curl -s -k --max-time 12 {extra} -D - '{url}' -w '\\nCODE:%{{http_code}} SIZE:%{{size_download}}'", 20)
    lines = r.splitlines()
    code = [l for l in lines if l.startswith("CODE:")]
    hdr = [l for l in lines if l.lower().startswith(("server:","content-type:","location:"))]
    body = r.split("\nCODE:")[0]
    return (" ".join(code) or ""), " || ".join(hdr)[:150], body[-600:]

print("=== Nginx UI on 38.145.218.130:9000")
for path in ["/", "/api/overview", "/api/nginx/status", "/api/settings", "/api/sites", "/api/certificates", "/api/users", "/api/install", "/api/nginx/configuration", "/api/cluster", "/api/analytic", "/api/upstreams", "/api/streams", "/api/nginx/configuration/history"]:
    c, h, b = get("http://38.145.218.130:9000" + path)
    print(path, c, h, "|", b[:300].replace("\n"," "), flush=True)

print("=== nginx ui version hints in html")
c, h, b = get("http://38.145.218.130:9000/")
import re
print(re.findall(r'(?i)(version[^<"]{0,40}|nginx-ui[^<"]{0,30}|v\d+\.\d+\.\d+)', b)[:20])

print("=== mux.la site via 38.145.218.130 (hosts)")
for host in ["mux.la", "www.mux.la", "c.mux.la", "key.mux.la", "docs.mux.la", "claude.mux.la", "use1.mux.la", "vision.mux.la"]:
    c, h, b = get("https://" + host + "/", f"--resolve {host}:443:38.145.218.130")
    print(host, c, h, "|", b[:200].replace("\n"," "), flush=True)
