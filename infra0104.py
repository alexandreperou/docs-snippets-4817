import urllib.request, ssl, json, re, gzip, io, time
ctx = ssl._create_unverified_context()
UA = {'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36','Accept-Encoding':'gzip, identity'}
def get(url, timeout=12, method='GET'):
    try:
        req = urllib.request.Request(url, headers=UA, method=method)
        r = urllib.request.urlopen(req, timeout=timeout, context=ctx)
        b = r.read(300000)
        if r.headers.get('Content-Encoding')=='gzip':
            b = gzip.decompress(b)
        return r.status, dict(r.headers), b
    except urllib.error.HTTPError as e:
        try: b=e.read(2000)
        except Exception: b=b''
        return e.code, dict(e.headers), b
    except Exception as e:
        return 0, {}, str(e).encode()

hosts = ['g.hotkey.top','a.hotkey.top','ast0.hotkey.top','k.hotkey.top','anti.hotkey.top','mux.la','ops.mux.la','docs.mux.la']
paths = ['/.git/HEAD','/.git/config','/.env','/package.json','/Dockerfile','/docker-compose.yml','/.github/workflows/','/Jenkinsfile','/.gitlab-ci.yml','/.npmrc','/yarn.lock','/pnpm-lock.yaml','/package-lock.json','/asset-manifest.json','/config.json','/robots.txt','/version','/build-info']
for h in hosts:
    print('\n########## '+h, flush=True)
    st, hd, b = get('https://'+h+'/')
    print('ROOT', st, len(b), hd.get('Server',''), flush=True)
    txt = b.decode('utf-8','replace')
    if st==200 and len(b)<5000:
        print('  HTML:', ' '.join(txt.split())[:800])
    # script/link assets
    assets = sorted(set(re.findall(r'(?:src|href)="([^"]+\.(?:js|css|mjs))"', txt)))
    print('  ASSETS:', assets[:30], flush=True)
    # inline hints
    for m in re.findall(r'(sk-[A-Za-z0-9_-]{10,}|AIza[0-9A-Za-z_-]{20,}|xai-[A-Za-z0-9]{10,}|vks_[A-Za-z0-9]{6,})', txt)[:10]:
        print('  INLINEKEY', m)
    for p in paths:
        s2, h2, b2 = get('https://'+h+p)
        if s2 not in (404,401,403,0) and len(b2)>0:
            print(f'  {p} -> {s2} {len(b2)} {b2[:200]!r}', flush=True)
        elif s2 in (401,403):
            print(f'  {p} -> {s2}', flush=True)
    # source maps for assets
    for a in assets[:12]:
        if not a.startswith('http'):
            base = 'https://'+h+'/'
            u = base + a.lstrip('/')
        else:
            u = a
        for suf in ['.map']:
            s3, h3, b3 = get(u+suf)
            print(f'  MAP {u}{suf} -> {s3} {len(b3)}', flush=True)
            if s3==200 and len(b3)>50:
                print('    head:', b3[:200])
print('DONE')
