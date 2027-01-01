#!/usr/bin/env python3
# round6: richguyone portal register/login with correct Origin + cookie session probe
import json, time, subprocess, os
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
OUTF='sqli245726_out.txt'; JAR='cj.txt'
lines=[]
def w(s):
    print(s, flush=True); lines.append(s)
    try: open(OUTF,'w').write("\n".join(lines)+"\n")
    except Exception: pass
def curl(method, url, data=None, headers=None, timeout=30, jar=False):
    cmd=['curl','-sS','-m',str(timeout),'-X',method,'-H','User-Agent: '+UA,'-w','\n__META__ %{http_code} %{time_total}']
    if jar: cmd += ['-c',JAR,'-b',JAR]
    if data is not None: cmd += ['-H','Content-Type: application/json','--data-binary', json.dumps(data)]
    for h in (headers or []): cmd += ['-H',h]
    cmd.append(url)
    t0=time.time()
    try:
        r=subprocess.run(cmd,capture_output=True,timeout=timeout+15); out=r.stdout.decode('utf-8','replace')
    except Exception as e: return -1, repr(e), time.time()-t0
    if '\n__META__ ' in out:
        body,_,meta=out.rpartition('\n__META__ '); p=meta.split()
        return (int(p[0]) if p and p[0].isdigit() else 0), body.strip()[:500], float(p[1]) if len(p)>1 else 0.0
    return -2, out[:300], time.time()-t0
def show(t,st,b,dt): w(f"[{t}] {st} {dt:.2f}s :: {b[:420]!r}")
RG='https://richguyone.com'; HDR=['Origin: '+RG,'Referer: '+RG+'/login']
w("SQLI245726 R6 START " + time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()))
try: os.remove(JAR)
except Exception: pass
st,b,dt=curl('GET', RG+'/api/auth/session', headers=HDR, jar=True); show('session_nocookie', st,b,dt)
st,b,dt=curl('POST', RG+'/api/auth/register', data={}, headers=HDR, jar=True); show('reg_empty', st,b,dt)
st,b,dt=curl('POST', RG+'/api/auth/register', data={"username":"mbx726a","password":"Qz9vT2xW7pLm4sKd","email":"mbx726a@example.com","inviteCode":""}, headers=HDR, jar=True); show('reg_full', st,b,dt)
st,b,dt=curl('POST', RG+'/api/auth/login', data={"username":"mbx726a","password":"Qz9vT2xW7pLm4sKd"}, headers=HDR, jar=True); show('login_after', st,b,dt)
st,b,dt=curl('GET', RG+'/api/auth/session', headers=HDR, jar=True); show('session_after', st,b,dt)
st,b,dt=curl('GET', RG+'/api/task-channels?page=1', headers=HDR, jar=True); show('task_channels_auth', st,b,dt)
st,b,dt=curl('GET', RG+'/api/supplier-usage-logs?page=1', headers=HDR, jar=True); show('usage_logs_auth', st,b,dt)
try: w("[jar] " + open(JAR).read()[:300].replace('\n',' | '))
except Exception: pass
w("SQLI245726 DONE " + time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()))
