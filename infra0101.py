import subprocess, sys, json, socket

def sh(cmd, t=20):
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=t)
        return (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return "TIMEOUT/ERR:" + str(e)

def hdrs(txt):
    out = {}
    for line in txt.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip().lower()] = v.strip()
    return out

def probe_http(ip, host, scheme="http", port=None):
    if scheme == "http":
        url = f"http://{ip}{':'+str(port) if port else ''}/"
        cmd = f"curl -s -k --max-time 10 -D - -H 'Host: {host}' '{url}' -o /tmp/b.bin -w '\\nCODE:%{{http_code}} SIZE:%{{size_download}}'"
    else:
        p = port or 443
        url = f"https://{host}:{p}/"
        cmd = f"curl -s -k --max-time 10 -D - --resolve {host}:{p}:{ip} '{url}' -o /tmp/b.bin -w '\\nCODE:%{{http_code}} SIZE:%{{size_download}}'"
    r = sh(cmd, 25)
    code = ""
    size = ""
    last = r.splitlines()[-1] if r.splitlines() else ""
    for tok in last.split():
        if tok.startswith("CODE:"): code = tok[5:]
        if tok.startswith("SIZE:"): size = tok[5:]
    h = hdrs(r)
    head = ""
    try:
        head = open("/tmp/b.bin","rb").read(160).decode("utf-8","replace").replace("\n"," ").replace("\r"," ")
    except Exception:
        pass
    return f"{scheme} {host} -> {code} sz={size} srv={h.get('server','')} ct={h.get('content-type','')} | {head[:120]}"

def port_open(ip, p):
    try:
        s = socket.create_connection((ip, p), timeout=3)
        s.close()
        return True
    except Exception:
        return False

HOSTS = ["g.hotkey.top","a.hotkey.top","ast0.hotkey.top","hotkey.top","www.hotkey.top","k.hotkey.top","supplier.hotkey.top","anti.hotkey.top","1keys.ai","www.1keys.ai","new.1keys.ai","apikey.im","www.apikey.im","richguyone.com","harmonysteep.com","gm.harmonysteep.com","gm3.harmonysteep.com","loafhosts.com","sharedny06.loafhosts.com","arth.loafhosts.com","panel.loafhosts.com"]

print("=== PART A: HTTP vhost on 205.209.110.82 (plain)")
for h in HOSTS:
    print(probe_http("205.209.110.82", h, "http"), flush=True)

print("=== PART B: HTTPS vhost on 205.209.110.82 SNI")
for h in ["g.hotkey.top","a.hotkey.top","ast0.hotkey.top","hotkey.top","1keys.ai","www.1keys.ai","apikey.im","www.apikey.im","richguyone.com","harmonysteep.com","gm.harmonysteep.com","loafhosts.com","sharedny06.loafhosts.com","arth.loafhosts.com"]:
    print(probe_http("205.209.110.82", h, "https"), flush=True)

print("=== PART C: ports on 205.209.110.82")
for p in [21,22,25,80,443,3000,3306,4000,5432,6379,8000,8080,8081,8443,8880,8888,9000,10000,2083,2222,2223,27017]:
    if port_open("205.209.110.82", p):
        print("OPEN", p, flush=True)

print("=== PART D: TLS cert 205.209.110.82")
for sni in ["g.hotkey.top","1keys.ai","apikey.im","sharedny06.loafhosts.com"]:
    r = sh(f"echo | timeout 8 openssl s_client -connect 205.209.110.82:443 -servername {sni} 2>/dev/null | openssl x509 -noout -subject -issuer -dates -ext subjectAltName 2>/dev/null | tr '\\n' ' '", 15)
    print("SNI", sni, "->", r[:400], flush=True)

print("=== PART E: other owner IPs vhost matrix")
ips = {
 "38.145.220.252": ["anti.hotkey.top","www.mux.la","anti.mux.la","mux.la","hotkey.top","1keys.ai"],
 "35.209.141.132": ["k.hotkey.top","supplier.hotkey.top","g.hotkey.top","1keys.ai"],
 "47.88.78.218": ["mux.la","www.mux.la","api.mux.la","anti.hotkey.top","1keys.ai"],
 "38.145.218.130": ["www.mux.la","mux.la"],
}
for ip, hs in ips.items():
    for h in hs:
        print(probe_http(ip, h, "http"), flush=True)
        print(probe_http(ip, h, "https"), flush=True)

print("=== PART F: DNS from runner")
for n in ["sharedny06.loafhosts.com","g.hotkey.top","1keys.ai","www.apikey.im"]:
    print(n, sh(f"getent hosts {n} | head -3", 10).strip(), flush=True)
