import json, urllib.request, urllib.parse, ssl, re, time, gzip, io
ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
UA={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36","Accept-Encoding":"identity"}
def get(url, t=40):
    try:
        req=urllib.request.Request(url, headers=UA)
        r=urllib.request.urlopen(req, timeout=t, context=ctx)
        b=r.read(4000000)
        enc=r.headers.get('Content-Encoding','') or ''
        if b[:2]==b'\x1f\x8b' or 'gzip' in enc:
            try: b=gzip.GzipFile(fileobj=io.BytesIO(b)).read()
            except Exception: pass
        return r.status, b
    except Exception as e:
        try: return getattr(e,'code',0), e.read(20000)
        except Exception: return 0, repr(e)[:300].encode()

st, js = get("https://web.archive.org/web/20261216163144id_/https://gm.harmonysteep.com/assets/index-DOgqC0VT.js", t=60)
print("gm JS", st, len(js), js[:60])
if len(js)>1000:
    open('gm_app.js','wb').write(js)
    s=js.decode('utf-8','replace')
    print("len", len(s))
    for kw in ['telegram','webhook','feishu','dingtalk','discord','alert','bot','token','/api/']:
        idxs=[m.start() for m in re.finditer(kw, s, re.I)][:8]
        print("KW", kw, len(idxs))
        for i in idxs[:6]:
            print("   ", s[max(0,i-70):i+130].replace('\n',' ')[:220])

st2, idx = get("https://web.archive.org/web/20261216163144id_/https://gm.harmonysteep.com/", t=45)
print("gm index", st2, len(idx))
if st2==200:
    open('gm_index.html','wb').write(idx)
    print(idx.decode('utf-8','replace')[:2000])

# also try gm /api endpoints sample via wayback cdx (small)
st3, b = get("https://web.archive.org/cdx/search/cdx?url=gm.harmonysteep.com&matchType=domain&output=json&limit=200&collapse=urlkey", t=40)
print("CDX", st3, len(b), b[:3000].decode('utf-8','replace'))
print("DONE")
