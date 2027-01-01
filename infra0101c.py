import subprocess, socket

def sh(cmd, t=25):
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=t)
        return (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return "TIMEOUT/ERR:" + str(e)

def get(url, extra="", t=20):
    r = sh(f"curl -s -k --max-time 10 -D - {extra} '{url}' -o /tmp/b.bin -w '\\nCODE:%{{http_code}} SIZE:%{{size_download}}'", t)
    body = ""
    try:
        body = open("/tmp/b.bin","rb").read().decode("utf-8","replace")
    except Exception:
        pass
    return r, body

def probe(ip, host, scheme):
    if scheme == "http":
        r, body = get(f"http://{ip}/", f"-H 'Host: {host}'")
    else:
        r, body = get(f"https://{host}/", f"--resolve {host}:443:{ip}")
    code = "000"; size = "0"
    for l in r.splitlines():
        if l.startswith("CODE:"):
            code = l.split()[0][5:]; size = l.split()[1][5:] if len(l.split())>1 else ""
    srv = ""
    for l in r.splitlines():
        if l.lower().startswith("server:"): srv = l.split(":",1)[1].strip()
    ttl = ""
    if "<title>" in body:
        ttl = body.split("<title>",1)[1].split("</title>",1)[0][:60]
    snip = body[:80].replace("\n"," ")
    return f"{ip} {scheme} Host={host} -> {code} sz={size} srv={srv} title={ttl!r} | {snip[:60]}"

print("=== 1. richguyone texts (from runner)")
for u in ["https://richguyone.com/robots.txt", "https://richguyone.com/.git/config", "https://richguyone.com/.git/HEAD"]:
    r, body = get(u)
    print("---", u); print(body[:400], flush=True)
r, body = get("https://richguyone.com/")
print("--- root html head", body[:800].replace("\n"," ")[:800])
print("--- root html scripts:", [x.split('"')[1] for x in body.split('src="')[1:8]][:8], flush=True)
print("--- html contains _next:", "_next" in body, "buildId:", (body.split('buildId":"')[1][:24] if 'buildId":"' in body else None))

print("=== 2. origin hunt: Host:1keys.ai / apikey.im on owner IPs")
IPS = ["47.88.78.218","38.145.218.130","162.35.56.10","205.209.110.82","80.244.15.2","38.145.220.252","39.96.68.228","35.209.141.132","193.112.173.152","101.33.239.89","43.198.49.37","43.166.144.181"]
for ip in IPS:
    for host in ["1keys.ai", "www.1keys.ai", "www.apikey.im", "apikey.im"]:
        print(probe(ip, host, "http"), flush=True)
        print(probe(ip, host, "https"), flush=True)

print("=== 3. extra ports/services on candidate ips")
for ip, port in [("38.145.218.130",9000),("38.145.220.252",25),("39.96.68.228",8780),("101.33.239.89",8000)]:
    r, body = get(f"http://{ip}:{port}/")
    print(ip, port, "http:", [l for l in r.splitlines() if l.startswith("CODE:") or l.lower().startswith("server")][:2], body[:100].replace("\n"," "), flush=True)
b = sh("timeout 8 python3 -c \"import socket;s=socket.create_connection(('38.145.220.252',25),5);s.settimeout(4);print(s.recv(200))\"", 15)
print("smtp 38.145.220.252:25 ->", b[:200], flush=True)
