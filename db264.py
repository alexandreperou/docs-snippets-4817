#!/usr/bin/env python3
import socket, ssl, time, json, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

print("START", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), flush=True)

def tcp(ip, port, timeout=1.5):
    s = socket.socket(); s.settimeout(timeout)
    try:
        r = s.connect_ex((ip, port)); s.close()
        return r == 0
    except Exception:
        return False

IPS = ["47.88.78.218","162.35.56.10","38.145.218.130","38.145.220.252","35.209.141.132",
       "205.209.110.82","121.52.255.246","43.198.49.37","101.33.239.89","193.112.173.152",
       "39.96.68.228","206.72.200.6","47.101.204.247","15.197.148.33"]
PORTS = [22,80,443,5432,6379,27017,3306,9200,9000,9001,5672,15672,11211,2375,2376,6443,10250,
         2379,2380,5000,8200,8500,3000,8080,8000,8888,9090,9091,3001,9411,13133,19530]
jobs = [(ip,p) for ip in IPS for p in PORTS]
res = {}
with ThreadPoolExecutor(max_workers=64) as ex:
    futs = {ex.submit(tcp, ip, p): (ip,p) for ip,p in jobs}
    for f in futs:
        ip,p = futs[f]
        try:
            if f.result(): res.setdefault(ip, []).append(p)
        except Exception: pass
print("=== OPEN PORTS")
for ip in IPS:
    print(ip, sorted(res.get(ip, [])))

def banner(ip, port, payload, n=200):
    try:
        s = socket.socket(); s.settimeout(3); s.connect((ip, port))
        if payload: s.sendall(payload)
        d = s.recv(n); s.close()
        return repr(d[:200])
    except Exception as e:
        return "ERR "+repr(e)[:80]

print("=== BANNERS")
for ip in IPS:
    for p in res.get(ip, []):
        if p == 6379:
            print(ip, p, "REDIS", banner(ip, p, b"PING\r\n"))
        elif p == 5432:
            print(ip, p, "PG", banner(ip, p, b"\x00\x00\x00\x08\x04\xd2\x16\x2f"))
        elif p == 11211:
            print(ip, p, "MEMC", banner(ip, p, b"version\r\n"))
        elif p == 27017:
            print(ip, p, "MONGO", banner(ip, p, b""))
        elif p in (9000, 9001, 9200, 2375, 8500, 8080, 3000, 8000, 8888, 9090, 15672, 5000):
            out = ""
            for scheme in ("http",):
                try:
                    u = "%s://%s:%d/" % (scheme, ip, p)
                    fx = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                    r = fx.open(urllib.request.Request(u, headers={"User-Agent":"Mozilla/5.0"}), timeout=4)
                    out += " %s %s" % (r.status, r.read(120))
                except urllib.error.HTTPError as e:
                    out += " HTTP%s %s" % (e.code, e.read(120)[:120])
                except Exception as e:
                    out += " ERR "+repr(e)[:60]
            print(ip, p, "HTTP", out[:300].replace("\n"," "))

def curl(args, timeout=20):
    import subprocess
    try:
        r = subprocess.run(["curl","-sk","-m",str(timeout),"-w","\n%{http_code} %{size_download}"]+args, capture_output=True, text=True, timeout=timeout+5)
        return r.stdout.strip()[:600].replace("\n"," ")
    except Exception as e:
        return "EXC "+repr(e)[:80]

print("=== REGISTRY")
for u in ["https://docker-registry.mux.la/v2/", "https://docker-registry.mux.la/v2/_catalog",
          "https://47.88.78.218/v2/", "http://47.88.78.218/v2/", "http://47.88.78.218:5000/v2/",
          "https://47.88.78.218:5000/v2/"]:
    print("GET", u, "|", curl(["-H","Host: docker-registry.mux.la", u]))
print("REG with Host on 47.88.78.218:", curl(["-H","Host: docker-registry.mux.la","https://47.88.78.218/v2/_catalog"]))
print("REG with Host on 47.88.78.218 http:", curl(["-H","Host: docker-registry.mux.la","http://47.88.78.218/v2/_catalog"]))

print("=== TLS SNI docker-registry.mux.la direct IP")
print(curl(["--resolve","docker-registry.mux.la:443:47.88.78.218","-k","https://docker-registry.mux.la/v2/"]))
print("DONE", time.time())
