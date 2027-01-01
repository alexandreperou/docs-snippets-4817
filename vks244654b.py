#!/usr/bin/env python3
# intent 244654 relay#2: Wayback CDX + archived snapshots hunt for ?token= / vks_ on 1keys.ai & hotkey.top
import json, time, urllib.request, urllib.error, ssl, re
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

def get(url, timeout=40, maxb=400000):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    t = time.time()
    try:
        r = urllib.request.urlopen(req, timeout=timeout, context=ctx)
        b = r.read(maxb); code = r.status
    except urllib.error.HTTPError as e:
        code = e.code
        try: b = e.read(maxb)
        except Exception: b = b""
    except Exception as e:
        return 0, "ERR " + str(e)[:200], round(time.time()-t, 2)
    return code, b.decode("utf-8", "replace"), round(time.time()-t, 2)

def cdx(params):
    url = "http://web.archive.org/cdx/search/cdx?" + params
    c, b, dt = get(url, 60)
    print(f"### CDX {params} -> {c} ({dt}s) len={len(b)}", flush=True)
    print(b[:3000], flush=True)
    return c, b

print("=== TAB 1: CDX domain listings (collapse urlkey) ===", flush=True)
for dom in ["1keys.ai", "hotkey.top"]:
    cdx(f"url={dom}&matchType=domain&output=txt&collapse=urlkey&fl=timestamp,original,statuscode,mimetype&limit=400")

print("=== TAB 2: CDX filter token in url ===", flush=True)
for dom in ["1keys.ai", "hotkey.top"]:
    cdx(f"url={dom}&matchType=domain&output=txt&collapse=urlkey&filter=original:.*token.*&fl=timestamp,original,statuscode&limit=200")
    cdx(f"url={dom}&matchType=domain&output=txt&collapse=urlkey&filter=original:.*vks_.*&fl=timestamp,original,statuscode&limit=200")

print("=== TAB 3: archived snapshots of key pages (look for tokens in HTML) ===", flush=True)
for u in ["1keys.ai/", "g.hotkey.top/", "www.1keys.ai/"]:
    c, b, dt = get("http://archive.org/wayback/available?url=" + u, 40)
    print(f"### available {u} -> {c} {b[:400]}", flush=True)

print("=== TAB 4: Common Crawl index (all recent collections) ===", flush=True)
for coll in ["CC-MAIN-2026-51", "CC-MAIN-2026-47", "CC-MAIN-2026-43", "CC-MAIN-2026-39", "CC-MAIN-2026-34"]:
    for dom in ["1keys.ai", "hotkey.top"]:
        c, b, dt = get(f"https://index.commoncrawl.org/{coll}-index?url={dom}/*&output=json&limit=50", 40)
        print(f"### CC {coll} {dom} -> {c} ({dt}s) {b[:800]}", flush=True)

print("=== TAB 5: GitHub code search via public API (no PAT) for vks_ + target domains ===", flush=True)
for q in ['%22vks_%22+%221keys.ai%22', 'vks_+hotkey.top', '%22%3Ftoken%3D%22+1keys']:
    c, b, dt = get("https://api.github.com/search/code?q=" + q + "&per_page=20", 30)
    print(f"### gh {q} -> {c} {b[:600]}", flush=True)
print("DONE", flush=True)
