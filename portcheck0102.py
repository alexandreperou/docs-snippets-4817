import json, socket, ssl, subprocess, sys, time, urllib.request, concurrent.futures

TARGETS = ["38.145.218.130", "38.145.220.252", "47.88.78.218", "162.35.56.10"]
CAND = [22,80,443,8006,3306,5432,6379,27017,9000,9001,2375,6443,10250,9090,3000,8080,8443,9200,5000,15672,5672,11211,8500,2379,2380,9091,9093,9100,9201,9300,27018,27019,50000,10255,10257,10259,6444,8081,8000,8888,8090,81,82,83,84,85,86,3142,9002,9003,9092,2181]

def sh(cmd, timeout=600):
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, timeout=timeout)
        return p.stdout.decode("utf-8","replace"), p.stderr.decode("utf-8","replace")
    except Exception as e:
        return "", repr(e)

def grab(ip, port, tls=False):
    try:
        s = socket.create_connection((ip, port), timeout=3)
        if tls:
            ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
            s = ctx.wrap_socket(s, server_hostname=ip)
        s.settimeout(2.0)
        data = b""
        try:
            data = s.recv(512)
        except Exception:
            pass
        cert = ""
        if tls:
            try:
                c = s.getpeercert()
                cert = str(c)
            except Exception:
                pass
        s.close()
        return {"banner": data[:200].decode("latin1","replace"), "cert": cert[:300]}
    except Exception as e:
        return {"banner": "", "err": repr(e)[:120]}

def https_get(ip, port):
    try:
        ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
        u = f"https://{ip}:{port}/"
        req = urllib.request.Request(u, headers={"User-Agent":"Mozilla/5.0"})
        r = urllib.request.urlopen(req, timeout=8, context=ctx)
        b = r.read(600)
        return {"code": r.status, "hdr": dict(r.headers), "body": b.decode("utf-8","replace")[:300]}
    except Exception as e:
        return {"err": repr(e)[:150]}

def main():
    out = {"targets": {}}
    print("nmap version:", sh("nmap -V | head -1")[0].strip(), flush=True)
    for ip in TARGETS:
        t0 = time.time()
        res = {"ip": ip}
        # full TCP scan with nmap
        so, se = sh(f"sudo nmap -Pn -sS -p- --min-rate 2500 -T4 --host-timeout 280s -oG - {ip}", timeout=420)
        open_ports = []
        for line in so.splitlines():
            if line.startswith("Host:") and "Ports:" in line:
                part = line.split("Ports:",1)[1].split("Ignored")[0].strip()
                for item in part.split(","):
                    item = item.strip()
                    if not item: continue
                    f = item.split("/")
                    if len(f) >= 2 and f[1] == "open":
                        open_ports.append(int(f[0]))
        res["open"] = sorted(set(open_ports))
        print(ip, "open:", res["open"], "elapsed", round(time.time()-t0,1), flush=True)
        if res["open"]:
            ports = ",".join(str(p) for p in res["open"])
            so2, se2 = sh(f"sudo nmap -Pn -sV --version-light -p {ports} -T4 --host-timeout 200s {ip}", timeout=300)
            res["nmap_sv"] = so2[-6000:]
            for p in res["open"]:
                res.setdefault("banners", {})[str(p)] = grab(ip, p, tls=(p in (443,8443,993,995,465,636,9443,8443,9001,8006) and p in (443,8443,9001,8006)))
            if 8006 in res["open"]:
                res["proxmox_8006"] = https_get(ip, 8006)
            if 443 in res["open"]:
                res["https443"] = https_get(ip, 443)
        # also explicit candidate list TCP connect check (fast, in case nmap missed)
        cand_open = []
        def chk(p):
            try:
                s = socket.create_connection((ip, p), timeout=2); s.close(); return p
            except Exception:
                return None
        with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
            for r in ex.map(chk, CAND):
                if r: cand_open.append(r)
        res["cand_open"] = sorted(cand_open)
        print(ip, "cand_open:", res["cand_open"], flush=True)
        out["targets"][ip] = res
    with open("portcheck0102_out.json","w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1)[:2000])

if __name__ == "__main__":
    main()
