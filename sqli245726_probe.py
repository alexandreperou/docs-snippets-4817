#!/usr/bin/env python3
# round5: richguyone portal register field discovery + session probe
import json, time, subprocess
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
OUTF='sqli245726_out.txt'
lines=[]
def w(s):
    print(s, flush=True); lines.append(s)
    try: open(OUTF,'w').write("\n".join(lines)+"\n")
    except Exception: pass
def curl(method, url, data=None, headers=None, timeout=30):
    cmd=['curl','-sS','-m',str(timeout),'-X',method,'-H','User-Agent: '+UA,'-w','\n__META__ %{http_code} %{time_total}']
    if data is not None: cmd += ['-H','Content-Type: application/json','--data-binary', json.dumps(data)]
    for h in (headers or []): cmd += ['-H',h]
    cmd.append(url)
    t0=time.time()
    try:
        r=subprocess.run(cmd,capture_output=True,timeout=timeout+15); out=r.stdout.decode('utf-8','replace')
    except Exception as e: return -1, repr(e), time.time()-t0
    if '\n__META__ ' in out:
        body,_,meta=out.rpartition('\n__META__ '); p=meta.split()
        return (int(p[0]) if p and p[0].isdigit() else 0), body.strip()[:400], float(p[1]) if len(p)>1 else 0.0
    return -2, out[:300], time.time()-t0
def show(t,st,b,dt): w(f"[{t}] {st} {dt:.2f}s :: {b[:350]!r}")
RG='https://richguyone.com'; HDR=['Origin: '+RG,'Referer: '+RG+'/login']
w("SQLI245726 R5 START " + time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()))
st,b,dt=curl('GET', RG+'/api/auth/session', headers=HDR); show('session_nocookie', st,b,dt)
for tag,body in [
  ('reg_empty', {}),
  ('reg_u', {"username":"mbx726"}),
  ('reg_up', {"username":"mbx726","password":"Qz9vT2xW7pLm4sKd"}),
  ('reg_upe', {"username":"mbx726","password":"Qz9vT2xW7pLm4sKd","email":"mbx726@example.com"}),
]:
    st,b,dt=curl('POST', RG+'/api/auth/register', data=body, headers=HDR); show(tag, st,b,dt); time.sleep(1.2)
st,b,dt=curl('GET', RG+'/api/auth/login', headers=HDR); show('login_get', st,b,dt)
w("SQLI245726 DONE " + time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()))
