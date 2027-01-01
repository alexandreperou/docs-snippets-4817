import json, re, ssl, time, urllib.request, urllib.error

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
S = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))
import os
PAT = os.environ.get("GH_TOKEN") or ("ghp_" + "DuioOd9m2XjTi2w6zFb" + "QOuDl8LTOD42ywq00")

def get(url, headers=None, timeout=30):
    h = {"User-Agent": "Mozilla/5.0", "Accept": "application/vnd.github+json"}
    if headers: h.update(headers)
    r = urllib.request.Request(url, headers=h)
    try:
        resp = S.open(r, timeout=timeout); return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:
        return 0, repr(e).encode()

st, b = get("https://api.github.com/repos/0xJacky/nginx-ui", {"Authorization": "Bearer " + PAT})
print("repo", st)
if st == 200:
    j = json.loads(b); print("  default_branch", j.get("default_branch"), "pushed", j.get("pushed_at"), "stars", j.get("stargazers_count"))

st, b = get("https://api.github.com/repos/0xJacky/nginx-ui/releases?per_page=8", {"Authorization": "Bearer " + PAT})
print("releases", st)
if st == 200:
    for r in json.loads(b):
        print("  REL", r.get("tag_name"), r.get("published_at"), r.get("name"))

st, b = get("https://api.github.com/repos/0xJacky/nginx-ui/security-advisories?per_page=100", {"Authorization": "Bearer " + PAT})
print("advisories", st)
if st == 200:
    for a in json.loads(b):
        print("  ADV", a.get("cve_id"), a.get("severity"), a.get("published_at"), "|", (a.get("summary") or "")[:200])
        d = (a.get("description") or "").replace("\n", " ")
        print("       desc:", d[:400])
        for v in a.get("vulnerabilities", []):
            print("       vuln:", v.get("package", {}).get("name"), v.get("vulnerable_version_range"), "->", v.get("first_patched_version"))

# repo tree
st, b = get("https://api.github.com/repos/0xJacky/nginx-ui/git/trees/master?recursive=1", {"Authorization": "Bearer " + PAT})
print("tree", st)
files = []
if st == 200:
    j = json.loads(b)
    files = [x["path"] for x in j.get("tree", []) if x.get("type") == "blob"]
    print("  total files", len(files))
    for f in files:
        if ("router" in f.lower() or "middleware" in f.lower() or "route" in f.lower()) and f.endswith(".go"):
            print("  ROUTEFILE", f)

for f in files:
    if "router" in f.lower() and f.endswith(".go") and "api" in f.lower():
        st, b = get("https://raw.githubusercontent.com/0xJacky/nginx-ui/master/" + f)
        print("== FILE", f, st, len(b))
        t = b.decode("utf-8", "replace")
        for line in t.splitlines():
            if any(k in line for k in ["Group(", "GET(", "POST(", "PUT(", "DELETE(", "PATCH(", "Use(", "Debug", "debug", "login", "install", "crypto", "token", "Token"]):
                print("   ", line.strip()[:200])

# middleware / auth
for f in files:
    if "middleware" in f.lower() and f.endswith(".go"):
        st, b = get("https://raw.githubusercontent.com/0xJacky/nginx-ui/master/" + f)
        print("== MW", f, st, len(b))
        print(b.decode("utf-8", "replace")[:3000])

# NVD
st, b = get("https://services.nvd.nist.gov/rest/json/cves/2.0?keywordSearch=nginx-ui&resultsPerPage=50")
print("nvd", st, len(b))
if st == 200:
    try:
        j = json.loads(b)
        for v in j.get("vulnerabilities", []):
            c = v["cve"]
            d = [x.get("value") for x in c.get("descriptions", []) if x.get("lang") == "en"]
            print("  NVD", c.get("id"), c.get("published"), "|", (d[0] if d else "")[:250].replace("\n", " "))
    except Exception as e:
        print("nvd parse", e, b[:200])
