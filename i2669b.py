import json, urllib.request, ssl, socket, time
ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
def get(url, hdr=None, t=20):
    try:
        req = urllib.request.Request(url, headers=hdr or {"User-Agent":"Mozilla/5.0"})
        r = urllib.request.urlopen(req, timeout=t, context=ctx)
        return r.status, dict(r.headers), r.read(20000).decode('utf-8','replace')
    except urllib.error.HTTPError as e:
        try: b = e.read(2000).decode('utf-8','replace')
        except: b=''
        return e.code, dict(e.headers), b
    except Exception as e:
        return 0, {}, "ERR:"+repr(e)[:120]
HOSTS = ["docker-registry.mux.la","ops.mux.la","bak.mux.la","ark-api.mux.la","docs.mux.la","uptime.mux.la",
 "aws.mux.la","azure.mux.la","claude.mux.la","openai.mux.la","gemini.mux.la","xai.mux.la","gemini512.mux.la",
 "key.mux.la","anti.mux.la","vision.mux.la","muse.mux.la","canvas.mux.la","use1.mux.la","use2.mux.la","sg.mux.la",
 "home.mux.la","v.mux.la","c.mux.la","mo.mux.la","or.mux.la","mux.la","www.mux.la"]
print("==== A: mux.la subdomains")
for h in HOSTS:
    try: ips = sorted(set(x[4][0] for x in socket.getaddrinfo(h, 443, proto=socket.IPPROTO_TCP)))
    except Exception as e: ips = ["DNSERR:"+repr(e)[:40]]
    st, hd, b = get("https://"+h+"/")
    print(h, ips, st, "srv="+hd.get("Server",""), "ct="+hd.get("Content-Type",""), "len", len(b), "|", b[:100].replace("\n"," "))
    time.sleep(0.3)
print("==== B: docker-registry api")
for u in ["https://docker-registry.mux.la/v2/","https://docker-registry.mux.la/v2/_catalog?n=200","https://docker-registry.mux.la/v2/_catalog",
          "http://docker-registry.mux.la/v2/","http://docker-registry.mux.la/v2/_catalog?n=200"]:
    st, hd, b = get(u)
    print(u, st, "auth="+hd.get("Www-Authenticate","")[:200], "api="+hd.get("Docker-Distribution-Api-Version",""), "|", b[:500])
print("==== C: 101aix/harmonysteep/xkk hosts")
for h in ["platform-admin.101aix.com","platform.101aix.com","router.101aix.com","sub2kling.101aix.com","seaart.101aix.com","static.101aix.com","api.101aix.com","ccpool.101aix.com","maxpool.101aix.com","ccup.harmonysteep.com","gm.harmonysteep.com","mail.harmonysteep.com","www.harmonysteep.com","keyman.xkk.io","kapi.xkk.io","mail.xkk.io"]:
    try: ips = sorted(set(x[4][0] for x in socket.getaddrinfo(h, 443, proto=socket.IPPROTO_TCP)))
    except Exception as e: ips = ["DNSERR:"+repr(e)[:40]]
    st, hd, b = get("https://"+h+"/")
    print(h, ips, st, "srv="+hd.get("Server",""), "len", len(b), "|", b[:120].replace("\n"," "))
    time.sleep(0.3)
print("DONE")
