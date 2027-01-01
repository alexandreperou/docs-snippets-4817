import json, urllib.request, urllib.parse, ssl, socket, subprocess, time
ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
def get(url, hdr=None, t=20):
    try:
        req = urllib.request.Request(url, headers=hdr or {"User-Agent":"Mozilla/5.0"})
        r = urllib.request.urlopen(req, timeout=t, context=ctx)
        return r.status, r.read(400000).decode('utf-8','replace')
    except Exception as e:
        return 0, "ERR:"+repr(e)[:150]
    except Exception as e:
        return 0, repr(e)
SK='McXK3CM4axQAqEBAUPxalRzcquPHzDaf'
DOMS=["1keys.ai","hotkey.top","richguyone.com","harmonysteep.com","apikey.im","xkk.io","mux.la","nonoai.ai","101aix.com","flnx.ai"]
print("==== A: SHODAN DNS DOMAIN (subdomains)")
for d in DOMS:
    st,b = get(f"https://api.shodan.io/dns/domain/{d}?key={SK}")
    try:
        j=json.loads(b); subs=[x.get("subdomain") for x in j.get("data",[])]
        print(d, st, "subs:", len(subs), subs[:60])
    except Exception: print(d, st, b[:200])
    time.sleep(1.1)
print("==== B: SHODAN ssl/cert search")
QS=['ssl:"1keys.ai"','ssl:"hotkey.top"','ssl:"richguyone.com"','ssl:"harmonysteep.com"','ssl:"apikey.im"','ssl:"xkk.io"','ssl:"mux.la"','ssl:"nonoai.ai"','ssl:"101aix.com"','ssl:"flnx.ai"','http.title:"1Keys"','http.html:"1keys.ai"','http.html:"hotkey.top"']
for q in QS:
    st,b = get("https://api.shodan.io/shodan/host/search?key=%s&query=%s" % (SK, urllib.parse.quote(q)))
    try:
        j=json.loads(b)
        ms=j.get("matches") or []
        print("Q",q,"total",j.get("total"), (j.get("error") or ""))
        for m in ms[:20]:
            cert=((m.get("ssl") or {}).get("cert") or {})
            subj=(cert.get("subject") or {}); iss=(cert.get("issuer") or {})
            print("   ",m.get("ip_str"),m.get("port"),"|CN",subj.get("CN"),"|iss",iss.get("O"),"|org",m.get("org"),"|",(m.get("http") or {}).get("title","")[:60],"|hosts",(m.get("hostnames") or [])[:3])
    except Exception: print("Q",q,"ERR",b[:200])
    time.sleep(1.1)
print("==== C: OTX passive dns")
for d in DOMS:
    st,b=get(f"https://otx.alienvault.com/api/v1/indicators/domain/{d}/passive_dns")
    try:
        j=json.loads(b); rs=j.get("passive_dns") or []
        pairs={}
        for r in rs[:200]:
            pairs.setdefault(r.get("hostname"),set()).add(r.get("address"))
        print(d, st, "n",len(rs), {str(k):sorted(v) for k,v in list(pairs.items())[:30]})
    except Exception: print(d, st, b[:150])
    time.sleep(0.5)
print("==== D: hackertarget hostsearch (passive)")
for d in DOMS:
    st,b=get(f"https://api.hackertarget.com/hostsearch/?q={d}")
    print(d, st, b[:800].replace("\n"," | "))
    time.sleep(1.0)
print("==== E: RDAP")
for d in DOMS:
    st,b=get(f"https://rdap.org/domain/{d}")
    try:
        j=json.loads(b)
        reg=[e for e in j.get("entities",[]) if "registrar" in (e.get("roles") or [])]
        print(d, st, "| status", j.get("status"), "| registrar", [ (r.get("vcardArray") or [[],[[ "fn", {}, "text", r.get("handle")]]])[1][0][3] if r.get("vcardArray") else r.get("handle") for r in reg], "| events", [(e.get("eventAction"), e.get("eventDate")) for e in j.get("events",[])], "| nsset", [n.get("ldhName") for n in j.get("nameservers",[])])
    except Exception: print(d, st, b[:150])
    time.sleep(0.3)
print("==== F: trouble-free / loafhosts parents")
for u in ["https://trouble-free.net/","https://www.trouble-free.net/","https://silvercreektech.com/","https://terabit.group/"]:
    st,b=get(u)
    print(u, st, b[:300].replace("\n"," "))
