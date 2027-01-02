import json, urllib.request, urllib.error, ssl, time
ctx = ssl.create_default_context()
BASE = 'https://richguyone.com'
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
def req(path, method='GET', data=None):
    h = {'User-Agent': UA, 'Accept': '*/*'}
    body=None
    if data is not None:
        body=json.dumps(data).encode(); h['Content-Type']='application/json'
    r = urllib.request.Request(BASE+path, data=body, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=20, context=ctx) as resp:
            return resp.status, resp.read().decode('utf-8','replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8','replace')
    except Exception as e:
        return 'ERR', repr(e)[:200]
print('=== INFO endpoints ===')
for p in ['/api/supply-tasks','/api/task-channels','/api/task-429-monitor','/api/task-settlements','/api/task-pricing']:
    s,b = req(p)
    print('[%s] %s len=%d :: %s' % (p, s, len(b), b[:500].replace('\n',' ')))
    time.sleep(1)
print('=== kvtgemeni webhook GET ===')
cands=['kvtgemeni','tvtgemeni','zasgemeni','ch92vtgemini','tasgemeni','mazuregpt','awsgpt','inazure','gcp300','bazure']
for c in cands:
    s,b = req('/api/kvtgemeni/google/webhook?taskId='+c)
    print('[wh %s] %s :: %s' % (c, s, b[:500].replace('\n',' ')))
    time.sleep(1)
print('=== numeric taskId ===')
for c in ['1','2','3','4','5','6','7','8','9','10']:
    s,b = req('/api/kvtgemeni/google/webhook?taskId='+c)
    print('[wh %s] %s :: %s' % (c, s, b[:300].replace('\n',' ')))
    time.sleep(0.8)
print('=== other kvtgemeni GET with kvtgemeni ===')
for p in ['/api/kvtgemeni/google/status?taskId=kvtgemeni','/api/kvtgemeni/google/proxy?taskId=kvtgemeni']:
    s,b = req(p)
    print('[%s] %s :: %s' % (p, s, b[:500].replace('\n',' ')))
    time.sleep(1)
