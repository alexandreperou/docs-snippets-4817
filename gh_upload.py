import sys, base64, json, urllib.request, time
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
        body={'message':'upload '+path,'content':base64.b64encode(text.encode()).decode(),'branch':'main'}
        if sha: body['sha']=sha
        try:
            req=urllib.request.Request(url, method='PUT', data=json.dumps(body).encode(), headers={'Authorization':'Bearer '+TOK,'Accept':'application/vnd.github+json','Content-Type':'application/json'})
            r=urllib.request.urlopen(req, timeout=30)
            print('UPLOAD', path, r.status, flush=True); return
        except Exception as e:
            print('upload err', repr(e)[:200], flush=True); time.sleep(3)
for p in sys.argv[1:]:
    t=open(p,'r',errors='replace').read()
    gh_put(p.split('/')[-1], t[:950000])
