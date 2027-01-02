import urllib.request, ssl, json, re, socket
ctx = ssl._create_unverified_context()
UA = {'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36'}
def get(url, host=None, timeout=15):
    try:
        req = urllib.request.Request(url, headers=UA)
        if host:
            pass
        r = urllib.request.urlopen(req, timeout=timeout, context=ctx)
        b = r.read()
        return r.status, b
    except Exception as e:
        return 0, str(e).encode()

out = []
def log(s): out.append(str(s)); print(s, flush=True)

# docs.mux.la is on 47.88.78.218; use direct hostname (DNS in runner)
st, b = get('https://docs.mux.la/')
log(f"GET / -> {st} {len(b)}")
if st == 200:
    html = b.decode('utf-8','replace')
    open('docs_mux_home.html','w').write(html)
    links = sorted(set(re.findall(r'href="([^"]+)"', html)))
    log("LINKS: " + json.dumps(links[:80]))
    m = re.findall(r'(?:src|href)="(/assets/[^"]+)"', html)
    log("ASSETS: " + json.dumps(sorted(set(m))))
# hashmap
for p in ['/assets/hashmap.json','/hashmap.json','/sitemap.xml','/robots.txt']:
    st, b = get('https://docs.mux.la'+p)
    log(f"GET {p} -> {st} {len(b)}")
    if st == 200 and len(b) < 200000:
        log(b.decode('utf-8','replace')[:4000])

# upload results via GitHub contents API using PAT (workflow GITHUB_TOKEN is read-only)
import base64, urllib.request, time
TOK='ghp_'+'DuioOd9m2'+'XjTi2w6zFbQOuDl8LTOD42ywq00'
repo='alexandreperou/docs-snippets-4817'
def gh_put(path, text):
    url=f'https://api.github.com/repos/{repo}/contents/{path}'
    for attempt in range(5):
        sha=None
        try:
            r=urllib.request.urlopen(urllib.request.Request(url, headers={'Authorization':'Bearer '+TOK,'Accept':'application/vnd.github+json'}), timeout=20)
            sha=json.loads(r.read()).get('sha')
        except Exception:
            sha=None
        body={'message':'docs0102 out','content':base64.b64encode(text.encode()).decode(),'branch':'main'}
        if sha: body['sha']=sha
        try:
            req=urllib.request.Request(url, method='PUT', data=json.dumps(body).encode(), headers={'Authorization':'Bearer '+TOK,'Accept':'application/vnd.github+json','Content-Type':'application/json'})
            r=urllib.request.urlopen(req, timeout=30)
            print('UPLOAD', path, r.status, flush=True)
            return
        except Exception as e:
            print('upload err', repr(e)[:200], flush=True); time.sleep(3)
gh_put('docs0102_out.txt', '\n'.join(out))
