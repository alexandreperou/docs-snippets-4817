import subprocess, re, time
def curl(u, extra=None, timeout=12):
    cmd = ["curl","-sk","-m",str(timeout),"-D","hdr.tmp","-o","body.tmp","-w","%{http_code} %{size_download} %{content_type}",u]
    if extra: cmd[1:1] = extra
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout+8)
        code = r.stdout.strip()
        body = open("body.tmp","rb").read() if __import__("os").path.exists("body.tmp") else b""
        hdr = open("hdr.tmp").read() if __import__("os").path.exists("hdr.tmp") else ""
    except Exception as e:
        code="EXC"+repr(e)[:60]; body=b""; hdr=""
    srv=[l.strip() for l in hdr.splitlines() if l.lower().startswith(("server:","location:","www-authenticate:","set-cookie:","x-"))]
    return code, srv, body.decode("utf-8","replace")

code,srv,html = curl("https://ops.mux.la/")
print("OPS root:", code, "|", srv)
print("HTML:", html[:1200].replace("\n"," "))
assets = re.findall(r'(?:src|href)="([^"]+\.(?:js|css))"', html)
print("ASSETS:", assets)
for a in assets[:8]:
    u = "https://ops.mux.la" + a if a.startswith("/") else a
    c,s,b = curl(u)
    print("ASSET", u, "|", c, "| len", len(b))
    open("asset_%d.txt" % (abs(hash(a)) % 100000), "w").write(b)
    # print api paths and interesting strings
    paths = sorted(set(re.findall(r'["\'](/api/[A-Za-z0-9_\-/{}.:]+)', b)))
    print("  APIPATHS", paths[:80])
    for kw in ["token","password","login","Bearer","secret","key","admin"]:
        m = [x for x in re.findall(r'.{0,60}'+kw+r'.{0,60}', b, re.I)][:3]
        for x in m: print("   KW", kw, ":", x.replace("\n"," ")[:140])
for p in ["/api/health","/api/status","/api/version","/api/config","/api/settings","/api/nodes","/api/v1/health","/openapi.json","/api/docs","/robots.txt","/favicon.ico","/api/auth/login","/api/login","/api/me","/api/user/me","/api/overview"]:
    c,s,b = curl("https://ops.mux.la"+p)
    print("PROBE", p, "|", c, "|", (s and " ; ".join(s))[:200], "|", b[:200].replace("\n"," "))
for u in ["http://uptime.mux.la/","https://uptime.mux.la/","http://docker-registry.mux.la/v2/","https://docker-registry.mux.la/v2/"]:
    c,s,b = curl(u)
    print("HOST", u, "|", c, "|", " ; ".join(s)[:200], "|", b[:120].replace("\n"," "))
print("DONE", time.time())
