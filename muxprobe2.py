import json, socket, ssl, subprocess, time, urllib.request, urllib.error
import http.cookiejar

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
ctx_unverified = ssl._create_unverified_context()
ctx_verified = ssl.create_default_context()
CJ = http.cookiejar.CookieJar()
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CJ),
                                     urllib.request.HTTPSHandler(context=ctx_verified))
OPENER_U = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CJ),
                                       urllib.request.HTTPSHandler(context=ctx_unverified))

def call(url, headers=None, data=None, timeout=20, unverified=False):
    h = {'User-Agent': UA, 'Accept': '*/*'}
    if headers:
        h.update(headers)
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        h.setdefault('Content-Type', 'application/json')
    req = urllib.request.Request(url, data=body, headers=h, method='POST' if body else 'GET')
    op = OPENER_U if unverified else OPENER
    try:
        r = op.open(req, timeout=timeout)
        return r.status, dict(r.headers), r.read()[:8000]
    except urllib.error.HTTPError as e:
        try:
            b = e.read()[:8000]
        except Exception:
            b = b''
        return e.code, dict(e.headers), b
    except Exception as e:
        return -1, {}, repr(e).encode()

def txt(b):
    return b.decode('utf-8', 'replace').replace('\n', ' ')[:300]

def cert_info(host):
    try:
        out = subprocess.run('echo | timeout 12 openssl s_client -connect %s:443 -servername %s 2>/dev/null | openssl x509 -noout -subject -issuer -ext subjectAltName 2>/dev/null' % (host, host), shell=True, capture_output=True, timeout=25).stdout.decode('utf-8', 'replace')
        return ' '.join(out.split())[:400]
    except Exception as e:
        return 'ERR ' + repr(e)[:100]

print('=== A. 47.88.78.218 hosts: http + https (unverified) + cert ===', flush=True)
for h in ['claude.mux.la', 'c.mux.la', 'vision.mux.la', 'use1.mux.la', 'key.mux.la', 'docs.mux.la']:
    st, hd, b = call('http://%s/' % h, timeout=15)
    print('HTTP  %s -> %s server=%s loc=%s len=%d | %s' % (h, st, hd.get('Server', ''), hd.get('Location', ''), len(b), txt(b)[:200]), flush=True)
    st, hd, b = call('https://%s/' % h, timeout=15, unverified=True)
    print('HTTPS %s -> %s server=%s len=%d | %s' % (h, st, hd.get('Server', ''), len(b), txt(b)[:200]), flush=True)
    if st not in (-1,):
        print('  CERT %s: %s' % (h, cert_info(h)), flush=True)
    time.sleep(0.3)

print('=== B. anti.hotkey.top AGY pool (gateway) anon probes ===', flush=True)
AGY = 'https://anti.hotkey.top'
for p in ['/agy/pool/v1beta/models', '/agy/pool', '/agy/pool/', '/agy/pool/v1beta/models/gemini-4-neon', '/api/hub/endpoints', '/api/keys']:
    st, hd, b = call(AGY + p, timeout=20)
    print('GET %s -> %s ct=%s len=%d | %s' % (p, st, hd.get('Content-Type', '')[:30], len(b), txt(b)[:240]), flush=True)
    time.sleep(0.3)
BG = {"contents": [{"parts": [{"text": "Reply with exactly: PONG"}]}], "generationConfig": {"maxOutputTokens": 48, "thinkingConfig": {"thinkingBudget": 0}}}
for name, url, hh in [
    ('pool gen anon', AGY + '/agy/pool/v1beta/models/gemini-4-neon:generateContent', {}),
    ('pool gen x-goog test', AGY + '/agy/pool/v1beta/models/gemini-4-neon:generateContent', {'x-goog-api-key': 'test'}),
    ('pool gen ?key=test', AGY + '/agy/pool/v1beta/models/gemini-4-neon:generateContent?key=test', {}),
    ('pool gen Bearer test', AGY + '/agy/pool/v1beta/models/gemini-4-neon:generateContent', {'Authorization': 'Bearer test'}),
]:
    st, hd, b = call(url, headers=hh, data=BG, timeout=30)
    print('POST %s -> %s | %s' % (name, st, txt(b)[:260]), flush=True)
    time.sleep(0.4)

print('=== C. mux.la query-key + anthropic path probes ===', flush=True)
for name, url, hh, body in [
    ('mux ?key=sk-test gemini', 'https://mux.la/v1beta/models/gemini-4-neon:generateContent?key=sk-test', {}, BG),
    ('gemini ?key=sk-test gemini', 'https://gemini.mux.la/v1beta/models/gemini-4-neon:generateContent?key=sk-test', {}, BG),
    ('mux anthropic /v1/messages x-api-key sk-test', 'https://mux.la/v1/messages', {'x-api-key': 'sk-test', 'anthropic-version': '2023-06-01'}, {"model": "claude-fable-5-2", "max_tokens": 16, "messages": [{"role": "user", "content": "Reply with exactly: PONG"}]}),
    ('mux anthropic /v1/messages anon', 'https://mux.la/v1/messages', {'anthropic-version': '2023-06-01'}, {"model": "claude-fable-5-2", "max_tokens": 16, "messages": [{"role": "user", "content": "Reply with exactly: PONG"}]}),
    ('mux /agy/pool models', 'https://mux.la/agy/pool/v1beta/models', {}, None),
]:
    st, hd, b = call(url, headers=hh, data=body, timeout=30)
    print('POST/GET %s -> %s | %s' % (name, st, txt(b)[:260]), flush=True)
    time.sleep(0.4)

print('=== D. key.mux.la status/login ===', flush=True)
st, hd, b = call('https://key.mux.la/api/status')
try:
    d = json.loads(b).get('data', {})
    keys = ['system_name', 'version', 'register_enabled', 'password_login_enabled', 'turnstile_check', 'github_oauth', 'server_address', 'passkey_rp_id', 'setup', 'start_time']
    print('key.mux.la status:', {k: d.get(k) for k in keys}, flush=True)
except Exception as e:
    print('key status err', e, txt(b)[:200], flush=True)
for p in ['/api/setup', '/api/verification']:
    st, hd, b = call('https://key.mux.la' + p)
    print('key.mux.la %s -> %s | %s' % (p, st, txt(b)[:200]), flush=True)
    time.sleep(0.3)
st, hd, b = call('https://key.mux.la/api/pricing')
try:
    j = json.loads(b)
    data = j.get('data') or []
    names = [x.get('model_name') for x in data][:8]
    groups = sorted(set(g for x in data for g in (x.get('enable_groups') or [])))
    print('key.mux.la pricing models=%d sample=%s groups=%s' % (len(data), names, groups[:20]), flush=True)
except Exception as e:
    print('key pricing err', e, txt(b)[:200], flush=True)
time.sleep(1)
st, hd, b = call('https://key.mux.la/api/user/login', data={'username': 'root', 'password': '123456'}, timeout=25)
print('key.mux.la login root/123456 -> %s | %s' % (st, txt(b)[:240]), flush=True)

print('=== E. mux.la pricing summary ===', flush=True)
for host in ['mux.la', 'gemini.mux.la']:
    st, hd, b = call('https://%s/api/pricing' % host, timeout=25)
    try:
        j = json.loads(b)
        data = j.get('data') or []
        groups = sorted(set(g for x in data for g in (x.get('enable_groups') or [])))
        names = [x.get('model_name') for x in data]
        print('%s pricing models=%d groups=%d: %s' % (host, len(data), len(groups), groups[:30]), flush=True)
        print('  models sample:', names[:10], '...', names[-6:], flush=True)
    except Exception as e:
        print(host, 'pricing err', e, txt(b)[:200], flush=True)
    time.sleep(0.4)

print('DONE', time.strftime('%FT%TZ', time.gmtime()), flush=True)
