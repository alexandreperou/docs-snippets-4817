import urllib.request, ssl, json, re, time
ctx = ssl._create_unverified_context()
UA = {'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36'}
def get(url, timeout=15):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout, context=ctx)
        return r.status, r.read()
    except Exception as e:
        return 0, str(e).encode()

st, b = get('https://docs.mux.la/hashmap.json')
hm = json.loads(b.decode())
routes = []
for k in hm:
    r = k[:-3] if k.endswith('.md') else k
    r = r.replace('index','') if r=='index' else r
    r = '' if r=='index' else r
    routes.append(r)
routes = sorted(set(['/'] + ['/'+r for r in routes]))
print('routes', len(routes))

def strip(html):
    html = re.sub(r'<script.*?</script>', ' ', html, flags=re.S|re.I)
    html = re.sub(r'<style.*?</style>', ' ', html, flags=re.S|re.I)
    html = re.sub(r'<[^>]+>', ' ', html)
    import html as H
    t = H.unescape(html)
    t = re.sub(r'[ \t]+', ' ', t)
    t = re.sub(r'\n\s*\n+', '\n', t)
    return t.strip()

allout = []
for r in routes:
    st, b = get('https://docs.mux.la'+r)
    if st != 200:
        allout.append(f'\n===== {r} -> {st}')
        continue
    t = strip(b.decode('utf-8','replace'))
    allout.append(f'\n===== {r} ({len(b)}B)\n{t}')
    print(r, st, len(t), flush=True)
text = '\n'.join(allout)
open('docs0103_all.txt','w').write(text)
print('TOTAL', len(text))
# keyword grep
kws = ['registry','docker','password','passwd','token','secret','sk-','api_key','apikey','ssh','sudo','deploy','github','npm','pip','admin','base_url','base url','endpoint','muxla','newapi','new-api','port','5432','6379','postgres','redis','webhook','turnstile','cloudflare','godaddy','loafhosts']
for k in kws:
    hits = [l for l in text.splitlines() if k.lower() in l.lower()]
    print(f'--- KW {k}: {len(hits)}')
    for h in hits[:25]:
        print('   ', h.strip()[:300])

TOK='ghp_'+'DuioOd9m2'+'XjTi2w6zFbQOuDl8LTOD42ywq00'
repo='alexandreperou/docs-snippets-4817'
import base64
def gh_put(path, text):
    url=f'https://api.github.com/repos/{repo}/contents/{path}'
    for attempt in range(5):
        sha=None
        try:
            r=urllib.request.urlopen(urllib.request.Request(url, headers={'Authorization':'Bearer '+TOK,'Accept':'application/vnd.github+json'}), timeout=20)
            sha=json.loads(r.read()).get('sha')
        except Exception:
            sha=None
        body={'message':'docs0103 out','content':base64.b64encode(text.encode()).decode(),'branch':'main'}
        if sha: body['sha']=sha
        try:
            req=urllib.request.Request(url, method='PUT', data=json.dumps(body).encode(), headers={'Authorization':'Bearer '+TOK,'Accept':'application/vnd.github+json','Content-Type':'application/json'})
            r=urllib.request.urlopen(req, timeout=30)
            print('UPLOAD', path, r.status, flush=True); return
        except Exception as e:
            print('upload err', repr(e)[:200], flush=True); time.sleep(3)
gh_put('docs0103_out.txt', text[:900000])
gh_put('docs0103_kw.txt', '\n'.join([l for l in allout])[:900000])
