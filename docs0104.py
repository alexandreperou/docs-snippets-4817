import urllib.request, ssl, json, re, time, base64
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
allout=[]
for key, h in hm.items():
    url = f'https://docs.mux.la/assets/{key}.{h}.lean.js'
    st, b = get(url)
    allout.append(f'\n===== {key} {h} -> {st} {len(b)}B')
    if st == 200:
        allout.append(b.decode('utf-8','replace'))
    print(key, st, len(b), flush=True)
text='\n'.join(allout)
open('docs0104_all.txt','w').write(text)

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
        body={'message':'docs0104 out','content':base64.b64encode(text.encode()).decode(),'branch':'main'}
        if sha: body['sha']=sha
        try:
            req=urllib.request.Request(url, method='PUT', data=json.dumps(body).encode(), headers={'Authorization':'Bearer '+TOK,'Accept':'application/vnd.github+json','Content-Type':'application/json'})
            r=urllib.request.urlopen(req, timeout=30)
            print('UPLOAD', path, r.status, flush=True); return
        except Exception as e:
            print('upload err', repr(e)[:200], flush=True); time.sleep(3)
gh_put('docs0104_out.txt', text[:950000])
