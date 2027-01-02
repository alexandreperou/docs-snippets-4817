import json, urllib.request, urllib.error, time

BASE = "https://g.hotkey.top"

def req(path, method="GET", body=None, headers=None, timeout=20):
    url = path if path.startswith("http") else BASE + path
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, method=method)
    r.add_header("User-Agent", "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
    r.add_header("Accept", "application/json")
    if data is not None:
        r.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        r.add_header(k, v)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return resp.status, dict(resp.headers), resp.read(800).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            b = e.read(800).decode("utf-8", "replace")
        except Exception:
            b = ""
        return e.code, dict(e.headers), b
    except Exception as e:
        return 0, {}, str(e)[:200]

PATHS = [
    "/api/accounts", "/api/accounts/1", "/api/accounts/2", "/api/accounts/0",
    "/api/accounts/1/owner", "/api/accounts/2/owner",
    "/api/accounts/1/pipeline", "/api/accounts/1/usage/sync", "/api/accounts/1/terms/recheck",
    "/api/accounts/1/billing/restore", "/api/accounts/1/projects", "/api/accounts/1/keys",
    "/api/accounts/1/credentials", "/api/accounts/1/session", "/api/accounts/1/usage",
    "/api/accounts/1/keys/export", "/api/accounts/1/refresh", "/api/accounts/1/detail",
    "/api/imports", "/api/imports/1", "/api/imports/2", "/api/imports/1/items",
    "/api/users", "/api/users/1", "/api/users/2", "/api/users/1/settlements", "/api/users/1/accounts", "/api/users/1/keys",
    "/api/principals", "/api/principals/1", "/api/principals/2", "/api/principals/1/members",
    "/api/managers", "/api/managers/1", "/api/managers/2",
    "/api/domains", "/api/domains/1", "/api/domains/2",
    "/api/proxies", "/api/proxies/1", "/api/proxies/2",
    "/api/api-tokens", "/api/api-tokens/1", "/api/api-tokens/2",
    "/api/reports/member-usage/1/keys", "/api/reports/member-usage/2/keys", "/api/reports/member-usage",
    "/api/usage/summary", "/api/usage/summary?owner_id=1", "/api/usage/summary?user_id=1", "/api/usage/summary?owner_id=2",
    "/api/projects", "/api/projects/1", "/api/projects/2",
    "/api/service-account-key", "/api/service-account-key?project_id=1", "/api/service-account-key?account_id=1",
    "/api/billing-accounts", "/api/billing-accounts/1", "/api/billing-accounts/2",
    "/api/settlements", "/api/settlements/1", "/api/settlements/2",
    "/api/dashboard", "/api/dashboard?owner_id=1", "/api/dashboard?owner_id=2",
    "/api/me", "/api/principal/members",
    "/api/announcement/latest", "/api/turnstile-config",
    "/openapi.json", "/api/openapi.json", "/api/docs", "/api/redoc", "/api/health", "/api/ping",
    "/api/version", "/api/status", "/api/auth/google/url", "/api/auth/me", "/api/auth/google/exchange",
    "/api/sessions", "/api/sessions/1", "/api/events", "/api/audit-logs", "/api/audit-logs/1",
    "/api/logs", "/api/logs/1", "/api/settings", "/api/settings/public", "/api/targets", "/api/targets/1",
    "/api/vendor-targets", "/api/channels", "/api/channels/1", "/api/public/domains", "/api/public/config",
    "/api/tasks", "/api/tasks/1", "/api/jobs", "/api/jobs/1", "/api/keys", "/api/keys/1",
    "/api/export", "/api/exports/1", "/api/files/1", "/api/bills", "/api/bills/1", "/api/assets", "/api/assets/1",
]

WORDS = """accounts account users user imports import principals principal managers manager
domains domain proxies proxy api-tokens tokens token keys key projects project billing billing-accounts settlements settlement
usage reports report dashboard me health ping status version config settings public announcement announcements
logs audit audit-logs events sessions session auth google oauth callback login logout register signup
invite invites tasks task jobs job queue queues worker workers pipeline pipelines provision provisioning
vertex gemini gemini-test service-account service-account-key credentials credential secrets secret export exports file files
upload uploads download downloads bills bill assets asset channels channel targets target vendor-targets admin admins
staff suppliers supplier members member notifications notification webhook webhooks
info stats metrics debug env backup backups db database docs openapi swagger""".split()

seen = set()
out = []
def probe(p, method="GET"):
    key = (method, p)
    if key in seen:
        return
    seen.add(key)
    code, hdrs, body = req(p, method=method)
    allow = hdrs.get("Allow") or hdrs.get("allow") or ""
    ct = hdrs.get("Content-Type") or hdrs.get("content-type") or ""
    out.append({"m": method, "p": p, "code": code, "allow": allow, "ct": ct, "len": len(body), "body": body[:300]})
    time.sleep(0.05)

for p in PATHS:
    probe(p)
for w in WORDS:
    probe("/api/" + w)
    probe("/api/" + w + "/1")
for p in ["/api/accounts/1", "/api/accounts", "/api/users/1", "/api/imports", "/api/imports/1", "/api/principals/1", "/api/reports/member-usage/1/keys"]:
    for m in ["POST", "PUT", "DELETE", "PATCH", "OPTIONS"]:
        probe(p, m)

distinct = {}
for r in out:
    distinct[r["code"]] = distinct.get(r["code"], 0) + 1
print("TOTAL", len(out), "CODES", distinct)
print("=== NON-401 ===")
for r in out:
    if r["code"] not in (401,):
        print(r["m"], r["p"], r["code"], r["allow"], r["ct"][:30], r["len"], repr(r["body"][:220]))
print("=== END ===")
json.dump(out, open("idor246209.json", "w"))
