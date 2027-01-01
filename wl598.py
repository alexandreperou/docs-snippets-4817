import subprocess, re, time
URLS = [
 "https://mux.la/",
 "https://bak.mux.la/",
 "https://docs.mux.la/",
 "https://uptime.mux.la/",
 "https://ops.mux.la/",
 "https://docker-registry.mux.la/v2/",
 "https://docker-registry.mux.la/v2/_catalog",
 "https://ark-api.mux.la/",
 "https://aws.mux.la/",
 "https://azure.mux.la/",
 "https://c.mux.la/",
 "https://canvas.mux.la/",
 "https://claude.mux.la/",
 "https://gemini.mux.la/",
 "https://gemini512.mux.la/",
 "https://key.mux.la/",
 "https://muse.mux.la/",
 "https://openai.mux.la/",
 "https://or.mux.la/",
 "https://sg.mux.la/",
 "https://use1.mux.la/",
 "https://use2.mux.la/",
 "https://v.mux.la/",
 "https://vision.mux.la/",
 "https://xai.mux.la/",
 "https://anti.mux.la/",
 "https://38.145.218.130:9000/",
 "https://38.145.218.130:9000/api/install",
 "https://arth.loafhosts.com/",
 "https://panel.loafhosts.com/",
]
def probe(u):
    try:
        r = subprocess.run(["curl","-sk","-m","12","-D","hdr.tmp","-o","body.tmp","-w","%{http_code} %{size_download} %{content_type}",u], capture_output=True, text=True, timeout=20)
        code = r.stdout.strip() or ("ERR:"+r.stderr.strip()[:80])
        hdr = open("hdr.tmp","rb").read().decode("utf-8","replace") if __import__("os").path.exists("hdr.tmp") else ""
        body = open("body.tmp","rb").read() if __import__("os").path.exists("body.tmp") else b""
    except Exception as e:
        code = "EXC "+repr(e)[:80]; hdr=""; body=b""
    srv = [l.strip() for l in hdr.splitlines() if l.lower().startswith(("server:","docker-","x-powered","location:","www-authenticate:","set-cookie:","via:","cf-"))]
    t = re.search(rb"<title[^>]*>(.*?)</title>", body, re.S|re.I)
    title = t.group(1).decode("utf-8","replace").strip()[:120] if t else ""
    head = body[:180].decode("utf-8","replace").replace("\n"," ")
    print("URL", u, "|", code, "| SRV:", " ; ".join(srv)[:300], "| TITLE:", title, "| HEAD:", head)
    print("---", flush=True)
for u in URLS:
    probe(u)
print("DONE", time.time())
