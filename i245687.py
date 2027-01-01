import json, urllib.request, urllib.parse, ssl, re, time
ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
UA={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
def get(url, t=25, raw=False):
    try:
        req=urllib.request.Request(url, headers=UA)
        r=urllib.request.urlopen(req, timeout=t, context=ctx)
        b=r.read(3000000)
        return r.status, (b if raw else b.decode('utf-8','replace'))
    except Exception as e:
        try:
            return getattr(e,'code',0), (e.read(20000).decode('utf-8','replace') if hasattr(e,'read') else repr(e)[:200])
        except Exception:
            return 0, repr(e)[:200]

print("==== 1. CDX gm.harmonysteep.com")
st,b = get("https://web.archive.org/cdx/search/cdx?url=gm.harmonysteep.com&matchType=domain&output=json&limit=200&collapse=urlkey")
print("cdx", st, len(b), b[:3000])

print("==== 2. Wayback gm JS")
cands = [
 "https://web.archive.org/web/20261216163144id_/https://gm.harmonysteep.com/assets/index-DOgqC0VT.js",
 "https://web.archive.org/web/2026id_/https://gm.harmonysteep.com/assets/index-DOgqC0VT.js",
]
js=None
for u in cands:
    st,b = get(u, t=40)
    print("GET", u, st, len(b))
    if st==200 and len(b)>1000:
        js=b; break
    time.sleep(2)
if js:
    open('gm.js','w').write(js)
    print("JS len", len(js))
    for kw in ['telegram','Telegram','bot','webhook','feishu','dingtalk','discord','alert','hook']:
        idxs=[m.start() for m in re.finditer(kw, js)][:8]
        print("KW", kw, len(idxs))
        for i in idxs[:5]:
            print("   ", js[max(0,i-80):i+120].replace('\n',' ')[:220])

print("==== 3. direct gm.harmonysteep.com")
st,b=get("https://gm.harmonysteep.com/", t=25)
print("gm direct", st, len(b), b[:300].replace('\n',' '))

print("==== 4. CDX keyword urls on owner domains")
doms=["1keys.ai","hotkey.top","richguyone.com","apikey.im","harmonysteep.com"]
for d in doms:
    for kw in ["telegram","webhook","bot"]:
        u="https://web.archive.org/cdx/search/cdx?url=%s&matchType=domain&output=json&limit=30&filter=original:.*%s.*&collapse=urlkey" % (d, kw)
        st,b=get(u, t=25)
        print("CDX", d, kw, st, len(b), b[:600].replace('\n',' '))
        time.sleep(1)
print("DONE")
