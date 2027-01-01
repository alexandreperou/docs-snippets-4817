import subprocess, re, time
def curl(u, timeout=12):
    cmd = ["curl","-sk","-m",str(timeout),"-o","body.tmp","-w","%{http_code} %{size_download}",u]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout+8)
        code = r.stdout.strip()
        body = open("body.tmp","rb").read().decode("utf-8","replace") if __import__("os").path.exists("body.tmp") else ""
    except Exception as e:
        code="EXC"+repr(e)[:40]; body=""
    return code, body
for p in ["/api/auth/me","/api/dashboard/overview","/api/registry/config","/api/registry/repositories","/api/containers","/api/dns-providers","/api/godaddy/config","/api/godaddy/check","/api/fail2ban/config","/api/cf/config","/api/service-lines","/api/rollouts","/api/nodes","/api/certificates","/api/ipv6proxy/overview","/api/agent/enroll-command","/api/health"]:
    c,b = curl("https://ops.mux.la"+p)
    print("GET", p, "|", c, "|", b[:500].replace("\n"," "))
for p in ["/api/nodes","/api/auth/me"]:
    r = subprocess.run(["curl","-sk","-m","12","-o","body.tmp","-w","%{http_code}","-X","OPTIONS","https://ops.mux.la"+p], capture_output=True, text=True)
    print("OPTIONS", p, r.stdout, open("body.tmp","rb").read()[:200])
print("DONE", time.time())
