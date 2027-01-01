import subprocess, time
def get(url, hdrs=None, t=15, method="GET", data=None):
    cmd = ["curl","-s","-k","--max-time",str(t),"-D","-",url,"-w","\n__CODE:%{http_code} SIZE:%{size_download}"]
    if method != "GET": cmd += ["-X", method]
    if data: cmd += ["-H","Content-Type: application/json","--data-binary",data]
    for h in (hdrs or []): cmd += ["-H",h]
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
    elif "\n\n" in body: body = body.split("\n\n",1)[1]
    return code, body[:800].replace("\n"," ").replace("\r"," ")

UA = "Mozilla/5.0 (X11; Linux x86_64) Chrome/126"
B = "https://nonoai.ai"
paths = ["/api/openapi.json","/openapi.json","/api/docs","/docs","/redoc","/api/redoc","/api/public/site-config",
         "/api/health","/api/version","/","/api/billing/accounts","/api/google-oauth/accounts","/api/admin/accounts",
         "/api/admin/google-oauth/settings","/api/channels/catalog","/api/public/project","/api/public/platforms",
         "/api/gcp/projects","/api/service-accounts","/api/v1/health","/metrics"]
for p in paths:
    c, b = get(B+p, ["User-Agent: "+UA], t=15)
    print(f"{p} | {c} | {b[:300]}", flush=True)
    time.sleep(1.0)
# also root html title + script list
c, b = get(B+"/", ["User-Agent: "+UA], t=15)
import re
print("ROOT title:", re.findall(r"<title>(.*?)</title>", b)[:3])
print("=== DONE", flush=True)
