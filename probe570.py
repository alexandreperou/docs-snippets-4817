#!/usr/bin/env python3
import json, ssl, time, urllib.request, urllib.error
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
def req(method, url, body=None, headers=None, ctype="application/json"):
    h = {"User-Agent": UA, "Accept": "*/*"}
    if headers: h.update(headers)
    data = None
    if body is not None:
        if isinstance(body, (dict, list)):
            data = json.dumps(body).encode(); h.setdefault("Content-Type", ctype)
        else:
            data = body if isinstance(body, bytes) else body.encode()
            if ctype: h.setdefault("Content-Type", ctype)
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    t0 = time.time()
    try:
        with urllib.request.urlopen(r, timeout=20, context=CTX) as resp:
            return resp.status, round(time.time()-t0,2), resp.read(4000)[:400].decode("utf-8","replace")
    except urllib.error.HTTPError as e:
        return e.code, round(time.time()-t0,2), e.read(2000)[:400].decode("utf-8","replace")
    except Exception as e:
        return "ERR", round(time.time()-t0,2), repr(e)[:200]
OPS = "rg_ops_live_e2995b9f80e25adc2a9a3b3c"
out = []
def log(tag, res):
    out.append({"tag": tag, "status": res[0], "dt": res[1], "body": res[2]})
    print(tag, "|", res[0], "|", res[1], "|", res[2].replace("\n"," ")[:300], flush=True)
R="https://richguyone.com"; G="https://g.hotkey.top"; K="https://1keys.ai"
log("R proxy-test anon", req("POST", R+"/api/kvtgemeni/google/proxy-test", {"taskId":"gcp300","protocol":"http","proxyUrl":"http://127.0.0.1:1"}))
log("R proxy-test X-Ops-Token", req("POST", R+"/api/kvtgemeni/google/proxy-test", {"taskId":"gcp300","protocol":"http","proxyUrl":"http://127.0.0.1:1"}, {"X-Ops-Token":OPS}))
log("R proxy-test ops+Bearer", req("POST", R+"/api/kvtgemeni/google/proxy-test", {"taskId":"gcp300","protocol":"http","proxyUrl":"http://127.0.0.1:1"}, {"X-Ops-Token":OPS,"Authorization":"Bearer "+OPS}))
log("R webhook-test anon", req("POST", R+"/api/kvtgemeni/google/webhook-test", {"taskId":"gcp300","platform":"feishu","webhookUrl":"http://127.0.0.1:1/x","chatId":"","secret":"","keyword":""}))
log("R webhook-test X-Ops-Token", req("POST", R+"/api/kvtgemeni/google/webhook-test", {"taskId":"gcp300","platform":"feishu","webhookUrl":"http://127.0.0.1:1/x","chatId":"","secret":"","keyword":""}, {"X-Ops-Token":OPS}))
log("R webhook GET", req("GET", R+"/api/kvtgemeni/google/webhook?taskId=gcp300"))
log("R webhook GET ops", req("GET", R+"/api/kvtgemeni/google/webhook?taskId=gcp300", None, {"X-Ops-Token":OPS}))
log("R proxy GET ops", req("GET", R+"/api/kvtgemeni/google/proxy?taskId=gcp300", None, {"X-Ops-Token":OPS}))
log("R avatar u_001", req("GET", R+"/api/avatar?u=u_001"))
log("R avatar u_001 ops", req("GET", R+"/api/avatar?u=u_001", None, {"X-Ops-Token":OPS}))
log("R alert-settings ops", req("GET", R+"/api/alert-settings", None, {"X-Ops-Token":OPS}))
log("R users ops", req("GET", R+"/api/users", None, {"X-Ops-Token":OPS}))
log("R users Bearer ops", req("GET", R+"/api/users", None, {"Authorization":"Bearer "+OPS}))
log("R auth u_001", req("POST", R+"/api/auth", {"username":"u_001","password":"x"}))
log("R auth admin", req("POST", R+"/api/auth", {"username":"admin","password":"x"}))
log("R tickets challenge", req("GET", R+"/api/tickets/public?action=challenge"))
log("R tickets lookup", req("POST", R+"/api/tickets/public", {"action":"lookup","ticketNo":"T0","accessKey":"x"}))
log("R azure-auto-provision", req("POST", R+"/api/azure-auto-provision", {"action":"test_proxy","taskId":"gcp300","proxyUrl":"http://127.0.0.1:1"}))
log("R announcements", req("GET", R+"/api/announcement"))
log("R task-pricing", req("GET", R+"/api/task-pricing"))
for p in ["/api/session","/api/me","/api/turnstile-config","/api/announcement/latest","/api/announcements","/api/proxies","/api/proxies/check","/api/auth/google/url","/api/upload-settings","/api/bgg-admin-settings","/api/webhook-settings","/api/accounts","/api/dashboard"]:
    log("G GET "+p, req("GET", G+p))
log("G POST gemini-test", req("POST", G+"/api/gemini-test", {"project_id":"x"}))
log("G POST proxies/check", req("POST", G+"/api/proxies/check", {"ids":["1"]}))
log("G POST proxies/import", req("POST", G+"/api/proxies/import", {"text":"http://127.0.0.1:1"}))
log("G POST proxies", req("POST", G+"/api/proxies", {"name":"t","protocol":"http","host":"127.0.0.1","port":1}))
log("G POST upload-settings/test", req("POST", G+"/api/upload-settings/test", {}))
log("G POST bgg-admin-settings/test", req("POST", G+"/api/bgg-admin-settings/test", {}))
log("G POST turnstile-settings/test", req("POST", G+"/api/turnstile-settings/test", {}))
log("G POST managers/upload-settings/test", req("POST", G+"/api/managers/upload-settings/test", {}))
log("G POST accounts/check", req("POST", G+"/api/accounts/check", {"account_ids":[1]}))
log("G POST accounts/import-tokens", req("POST", G+"/api/accounts/import-tokens", {"text":"{}"}))
log("G POST login", req("POST", G+"/api/login", {"username":"admin","password":"x"}))
log("K auth/me", req("GET", K+"/api/auth/me"))
log("K auth/login", req("POST", K+"/api/auth/login", {"username":"admin","password":"x"}))
log("K oauth/url", req("GET", K+"/api/user/oauth/url?mode=test"))
log("K vendors creds", req("POST", K+"/api/user/vendors/as/credentials", {"api_key":"x"}))
log("K vendors creds ops", req("POST", K+"/api/user/vendors/as/credentials", {"api_key":"x"}, {"X-Ops-Token":OPS}))
log("K auth/direct", req("POST", K+"/api/auth/direct", {"token":"abcdef"}))
log("K user/payout", req("GET", K+"/api/user/payout"))
open("probe570_out.json","w").write(json.dumps(out, ensure_ascii=False, indent=1))
print("DONE", len(out))
