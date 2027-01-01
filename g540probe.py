#!/usr/bin/env python3
# g.hotkey.top Google OAuth bridge probe (intent 245540) - phased, <=15 req per run
import json, time, urllib.request, urllib.error, re, sys, os

BASE = 'https://g.hotkey.top'
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
DELAY = 2.0

PHASE = '0'
for i, a in enumerate(sys.argv[1:]):
    if a == '--phase' and i + 2 <= len(sys.argv):
        PHASE = sys.argv[i + 1]
if PHASE == '0' and os.path.exists('g540_phase.txt'):
    PHASE = open('g540_phase.txt').read().strip() or '0'
OUTF = f'g540_out_{PHASE}.txt'
_lines = []


def w(s):
    print(s, flush=True)
    _lines.append(s)
    try:
        open(OUTF, 'w').write("\n".join(_lines) + "\n")
    except Exception:
        pass


def _noredirect():
    class NR(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None
    return urllib.request.build_opener(NR)


def call(path, data=None, method=None, extra=None, timeout=25, follow=True):
    h = {'User-Agent': UA, 'Accept': 'application/json, text/plain, */*', 'Origin': BASE, 'Referer': BASE + '/'}
    if extra:
        h.update(extra)
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        h['Content-Type'] = 'application/json'
    req = urllib.request.Request(BASE + path, data=body, headers=h, method=method or ('POST' if data is not None else 'GET'))
    t0 = time.time()
    try:
        op = urllib.request.urlopen if follow else _noredirect().open
        with op(req, timeout=timeout) as r:
            b = r.read().decode('utf-8', 'replace')
            return r.status, dict(r.headers), b, time.time() - t0
    except urllib.error.HTTPError as e:
        try:
            b = e.read().decode('utf-8', 'replace')
        except Exception:
            b = ''
        return e.code, dict(e.headers), b, time.time() - t0
    except Exception as ex:
        return -1, {}, 'ERR ' + repr(ex), time.time() - t0


def show(tag, method, path, st, hd, b, dt):
    loc = hd.get('Location') or hd.get('location') or ''
    sc = hd.get('Set-Cookie') or ''
    al = hd.get('Allow') or hd.get('allow') or ''
    w(f"[{tag}] {method} {path} -> {st} ({dt:.1f}s) len={len(b)} loc={loc[:200]} allow={al[:80]} sc={sc[:200]}")
    w("    BODY: " + b[:900].replace("\n", " "))


def do(tag, path, data=None, method=None, extra=None, follow=True):
    st, hd, b, dt = call(path, data=data, method=method, extra=extra, follow=follow)
    show(tag, method or ('POST' if data is not None else 'GET'), path, st, hd, b, dt)
    time.sleep(DELAY)
    return st, hd, b


GARB = 'vks_' + '0' * 24


def main():
    w(f"G540 START phase={PHASE} " + time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()))
    if PHASE == '6':
        do("P6", "/api/announcement/latest")
        do("P6", "/api/auth/google/url", extra={"Authorization": "Bearer " + GARB})
        do("P6", "/api/auth/google/exchange", data={"state": "x", "code": "y"}, extra={"Authorization": "Bearer " + GARB})
        do("P6", "/api/me", extra={"Authorization": "Bearer " + GARB})
        do("P6", "/api/auth/google/url", method="OPTIONS")
        do("P6", "/api/auth/google/url", extra={"X-Forwarded-For": "127.0.0.1"})
        do("P6", "/auth/google/callback?code=tcode&state=tstate", follow=False)
        do("P6", "/auth/callback?code=tcode&state=tstate", follow=False)
        do("P6", "/?code=tcode&state=tstate", follow=False)
        do("P6", "/api/auth/google/callback?code=tcode&state=tstate", extra={"Accept": "text/html"}, follow=False)
        do("P6", "/robots.txt")
        do("P6", "/api/docs")
        do("P6", "/docs")
        do("P6", "/openapi.json")
        do("P6", "/api/openapi.json")
    elif PHASE == '7':
        do("P7", "/api/session")
        do("P7", "/api/auth/logout")
        do("P7", "/api/logout")
        do("P7", "/api/api-tokens")
        do("P7", "/api/projects")
        do("P7", "/api/billing-accounts")
        do("P7", "/api/domains")
        do("P7", "/api/accounts")
    else:
        w("unknown phase")
    w(f"G540 DONE phase={PHASE} " + time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()))


if __name__ == '__main__':
    try:
        w("G540 BOOT phase=" + PHASE + " " + time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()))
        main()
    except Exception as e:
        import traceback
        traceback.print_exc()
        w("FATAL " + repr(e))
    try:
        open(OUTF, 'w').write("\n".join(_lines) + "\n")
    except Exception:
        pass
