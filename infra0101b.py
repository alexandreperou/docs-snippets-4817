import subprocess, socket

def sh(cmd, t=25):
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=t)
        return (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return "TIMEOUT/ERR:" + str(e)

def get(url, extra="", t=20):
    r = sh(f"curl -s -k --max-time 12 -D - {extra} '{url}' -o /tmp/b.bin -w '\\nCODE:%{{http_code}} SIZE:%{{size_download}}'", t)
    body = ""
    try:
        body = open("/tmp/b.bin","rb").read().decode("utf-8","replace")
    except Exception:
        pass
    return r, body

def port_open(ip, p):
    try:
        s = socket.create_connection((ip, p), timeout=3); s.close(); return True
    except Exception:
        return False

def banner(ip, p=22):
    try:
        s = socket.create_connection((ip, p), timeout=5)
        s.settimeout(5)
        data = s.recv(128)
        s.close()
        return data.decode("utf-8","replace").strip()
    except Exception as e:
        return "ERR:" + str(e)[:60]

print("=== 1. richguyone from runner")
for u in ["https://richguyone.com/", "https://richguyone.com/robots.txt", "https://richguyone.com/.git/HEAD", "https://richguyone.com/.git/config", "https://richguyone.com/.git/index", "https://richguyone.com/.git/packed-refs", "https://richguyone.com/.git/logs/HEAD", "https://richguyone.com/.git/info/refs?service=git-upload-pack"]:
    r, body = get(u)
    last = [l for l in r.splitlines() if l.startswith("CODE:") or l.lower().startswith("retry-after") or l.startswith("HTTP/")]
    print(u, "|", " ".join(last)[:140], "|", body[:100].replace("\n"," "), flush=True)

print("=== 2. hotkey vhost pages via 205.209.110.82")
for h, p in [("g.hotkey.top","/"), ("g.hotkey.top","/config.json"), ("a.hotkey.top","/"), ("ast0.hotkey.top","/")]:
    r, body = get(f"https://{h}{p}", f"--resolve {h}:443:205.209.110.82")
    hdr = [l for l in r.splitlines() if l.lower().startswith(("http/","server:","x-powered","content-type","location","set-cookie","x-"))]
    print(f"--- {h}{p}:", " || ".join(hdr)[:300])
    print("   BODY:", body[:300].replace("\n"," ")[:300], flush=True)

print("=== 3. SNI error detail")
for sni in ["hotkey.top", "x.hotkey.top", "www.hotkey.top"]:
    r = sh(f"echo | timeout 8 openssl s_client -connect 205.209.110.82:443 -servername {sni} 2>&1 | tail -6 | tr '\\n' ' '", 15)
    print("SNI", sni, "->", r[:300], flush=True)

print("=== 4. HTTP 301 Location on 205.209.110.82")
r, body = get("http://205.209.110.82/", "-H 'Host: g.hotkey.top'")
print([l for l in r.splitlines() if l.lower().startswith(("location","server"))], flush=True)

print("=== 5. SSH banners")
for ip in ["205.209.110.82", "38.145.220.252", "35.209.141.132", "38.145.218.130", "47.88.78.218"]:
    print(ip, "->", banner(ip, 22)[:120].replace("\r"," "), flush=True)

print("=== 6. port sets other ips")
for ip in ["38.145.220.252", "35.209.141.132", "38.145.218.130", "47.88.78.218"]:
    op = [p for p in [21,22,25,80,443,3000,3306,5432,6379,8000,8080,8443,8888,9000,27017,2222] if port_open(ip, p)]
    print(ip, op, flush=True)

print("=== 7. DNS")
for n in ["portal.apikey.im", "mail.apikey.im", "test.apikey.im", "arth.loafhosts.com", "panel.loafhosts.com", "gm3.harmonysteep.com", "new.1keys.ai"]:
    print(n, "->", sh(f"getent ahostsv4 {n} | awk '{{print $1}}' | sort -u | tr '\\n' ' '", 10).strip()[:200], flush=True)
