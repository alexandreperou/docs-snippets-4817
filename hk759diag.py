#!/usr/bin/env python3
import subprocess, time, sys
OUT="hk759diag_out.txt"
lines=[]
def log(*a):
    s=" ".join(str(x) for x in a)
    print(s, flush=True); lines.append(s)
    try: open(OUT,"w").write("\n".join(lines)+"\n")
    except Exception: pass

EPS=[("77.83.1.%d"%n,7952) for n in (1,2,3,4,5,6,9,10,50,100,200,254)]
EPS+=[("94.158.20.%d"%n,7952) for n in (1,2,3,10,100,254)]
EPS+=[("178.132.2.175",p) for p in (12000,12001,12002,12005,12100,12500,12757)]
U="eu3061110"; P="FYCsjpdO7G"
log("START", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
for h,port in EPS:
    purl="http://%s:%s@%s:%d"%(U,P,h,port)
    for tgt in ["http://checkip.amazonaws.com","https://api.ipify.org"]:
        try:
            r=subprocess.run(["curl","-sS","-m","12","-x",purl,"-w","\nW:%{http_code} %{time_total}",tgt],capture_output=True,text=True,timeout=20)
            out=(r.stdout or "").strip().replace("\n"," | ")
            err=(r.stderr or "").strip().replace("\n"," | ")[:200]
            log("EP",h,port,tgt.split("/")[0],"rc",r.returncode,"out",out[:120],"err",err)
        except Exception as e:
            log("EP",h,port,tgt,"EXC",repr(e)[:120])
# verbose on first two
for h,port in [("77.83.1.1",7952),("94.158.20.1",7952),("178.132.2.175",12000)]:
    purl="http://%s:%s@%s:%d"%(U,P,h,port)
    r=subprocess.run(["curl","-v","-sS","-m","15","-x",purl,"http://checkip.amazonaws.com"],capture_output=True,text=True)
    log("VERB",h,port,"rc",r.returncode,"OUT",(r.stdout or "")[:200].replace("\n"," "))
    log("VERB-ERR",(r.stderr or "")[-900:].replace("\n"," | "))
