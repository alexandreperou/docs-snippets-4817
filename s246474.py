import urllib.request, urllib.error, urllib.parse, ssl, json, time, re
ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
def get(url, headers=None, timeout=20):
    req=urllib.request.Request(url, headers={"User-Agent":UA, **(headers or {})})
    try:
        r=urllib.request.urlopen(req, timeout=timeout, context=ctx)
        return r.status, r.read()
    except urllib.error.HTTPError as e:
        try: return e.code, e.read()
        except Exception: return e.code, b""
    except Exception as e:
        return 0, repr(e).encode()
def title(b):
    m=re.search(rb"<title>([^<]{0,80})", b)
    return m.group(1).decode('utf8','replace') if m else ''
SK="McXK3CM4axQAqEBAUPxalRzcquPHzDaf"
QS=['ssl:"1keys.ai"','hostname:1keys.ai','ssl:"apikey.im"','hostname:apikey.im','ssl:"hotkey.top"','hostname:hotkey.top','ssl:"richguyone.com"','hostname:richguyone.com','ssl:"harmonysteep.com"','ssl:"mux.la"','hostname:mux.la']
print("### SHODAN")
for q in QS:
    u="https://api.shodan.io/shodan/host/search?key="+SK+"&query="+urllib.parse.quote(q)+"&minify=true"
    for a in range(3):
        st,b=get(u, timeout=30)
        if st==200: break
        time.sleep(2)
    print("==",q,"st",st,len(b))
    try:
        d=json.loads(b)
        if 'error' in d: print("  ERR",d['error']); 
        print("  total",d.get('total'))
        for m in d.get('matches',[])[:25]:
            ssl_=m.get('ssl') or {}
            cert=(ssl_.get('cert') or {}) if isinstance(ssl_,dict) else {}
            print("  ",m.get('ip_str'),m.get('port'),m.get('org'),'|',cert.get('subject',{}).get('CN',''),'|',(m.get('data','') or '')[:60].replace('\n',' '))
    except Exception as e:
        print("  parseerr",e,b[:200])
    time.sleep(1.3)
print("### CERTSPOTTER")
for d in ["1keys.ai","hotkey.top","apikey.im","richguyone.com","harmonysteep.com","mux.la"]:
    st,b=get("https://api.certspotter.com/v1/issuances?domain="+d+"&include_subdomains=true&expand=dns_names", timeout=25)
    print("==",d,st,len(b))
    try:
        j=json.loads(b)
        ns=sorted({n for x in j for n in x.get('dns_names',[])}) if isinstance(j,list) else j
        print("  ",ns)
    except Exception as e: print("  ",e,b[:200])
    time.sleep(1.2)
print("### CRTSH")
for d in ["1keys.ai","hotkey.top","apikey.im","richguyone.com","harmonysteep.com","mux.la"]:
    st,b=get("https://crt.sh/?q=%25."+d+"&output=json", timeout=40)
    print("==",d,st,len(b))
    try:
        j=json.loads(b)
        ns=sorted({n for x in j for n in (x.get('name_value') or '').split('\n') if n})
        print("  ",ns[:120])
    except Exception as e: print("  err",str(e)[:100],b[:120])
    time.sleep(1.5)
print("### WAYBACK CDX")
for d in ["1keys.ai","hotkey.top","apikey.im","richguyone.com","harmonysteep.com","mux.la"]:
    st,b=get("http://web.archive.org/cdx/search/cdx?url=*."+d+"&output=text&fl=original&collapse=urlkey&limit=400", timeout=40)
    print("==",d,st,len(b))
    if st==200:
        print("\n".join(b.decode('utf8','replace').splitlines()[:120]))
    else: print("  ",b[:120])
    time.sleep(2)
print("### HOST SWEEP")
IPS="205.209.110.82 35.209.141.132 38.145.220.252 47.88.78.218 38.145.218.130 162.35.56.10 206.72.200.6 43.198.49.37 193.112.173.152 101.33.239.89 39.96.68.228 43.166.144.181 43.110.147.242 198.44.56.28 38.127.51.33 43.110.64.83 43.110.150.185 43.110.31.120 47.251.70.125 60.205.242.53 123.56.151.124 101.201.172.167 43.159.108.147 43.159.109.185 80.244.15.2".split()
for ip in IPS:
    for h in ["1keys.ai","apikey.im"]:
        for sch in ["http","https"]:
            st,b=get(sch+"://"+ip+"/", {"Host":h}, timeout=6)
            t=title(b)
            mark="<<<1KEYS" if (b"1Keys" in b or b"onboarder_jwt" in b) else ""
            loc=""
            if 300<=st<400:
                loc=""
            print(f"{ip:16} {h:10} {sch:5} {st} sz={len(b):7} title={t!r} {mark}")
print("DONE")
