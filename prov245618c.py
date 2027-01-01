import subprocess, time
def curl(args, t=15):
    cmd = ["curl","-s","-k","--max-time",str(t),"-D","-","-w","\n__CODE:%{http_code} SIZE:%{size_download}"] + args
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=t+8)
        out = (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return 0, "TIMEOUT "+str(e)
    code = 0
    for line in out.splitlines():
        if line.startswith("__CODE:"):
            try: code = int(line.split("__CODE:")[1].split()[0])
            except: pass
    body = out.split("\n__CODE:")[0]
    if "\r\n\r\n" in body: body = body.split("\r\n\r\n",1)[1]
    return code, body[:400].replace("\n"," ").replace("\r"," ")

UA = "Mozilla/5.0 (X11; Linux x86_64) Chrome/126"
print("=== direct DNS name probe")
for u in ["https://gcp300.hotkey.top/", "http://gcp300.hotkey.top/"]:
    c,b = curl(["-A",UA,u], 15); print(u, c, b[:200], flush=True)

IPS = ["205.209.110.82","35.209.141.132","38.145.220.252"]
HOSTS = ["gcp300.hotkey.top","g.hotkey.top","k.hotkey.top","ast0.hotkey.top","a.hotkey.top"]
for ip in IPS:
    for h in HOSTS:
        for scheme, port in (("https",443), ("http",80)):
            c,b = curl(["-A",UA,"--resolve",f"{h}:{port}:{ip}",f"{scheme}://{h}/"], 12)
            print(f"{ip} {scheme} {h} | {c} | {b[:200]}", flush=True)
            time.sleep(0.4)
print("=== DONE", flush=True)
