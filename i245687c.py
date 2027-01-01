import json, time, ssl, base64, os, io, gzip, urllib.request, urllib.error, urllib.parse

ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

def raw_get(url, hdrs=None, t=25):
    try:
        req = urllib.request.Request(url, headers=hdrs or {"User-Agent": UA})
        r = urllib.request.urlopen(req, timeout=t, context=ctx)
        return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()
    except Exception as e:
        return 0, {}, repr(e)[:200].encode()

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
except Exception as e:
    import subprocess
    subprocess.run(["python3","-m","pip","install","-q","cryptography"], check=False)
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY = bytes.fromhex("fafab89281b9d486d29ecd1e77dfb870399c80853d12ff7b93e9320764bf7326")
aead = AESGCM(KEY)
def b64u(b): return base64.urlsafe_b64encode(b).decode().rstrip("=")
def b64u_dec(s):
    s=s.strip().replace("-","+").replace("_","/"); return base64.b64decode(s+"="*((4-len(s)%4)%4))
def enc(obj, aad):
    iv=os.urandom(12); ct=aead.encrypt(iv, json.dumps(obj,separators=(",",":")).encode(), aad.encode())
    return b64u(iv+ct)
def dec(text, aad):
    raw=b64u_dec(text); pt=aead.decrypt(raw[:12], raw[12:], aad.encode())
    body=gzip.decompress(pt[1:]) if pt[0]==1 else pt[1:]
    s=body.decode("utf-8","replace")
    try: return json.loads(s)
    except Exception: return s

host="token.lk999.ai"
for path in ["/api/v1/site", "/api/v1/site?x=1"]:
    p0=path.split("?")[0]
    aad_req=f"REQ GET {p0}"; aad_res=f"RES GET {p0}"
    payload={"t":int(time.time()*1000),"q":"","z":1}
    e=enc(payload, aad_req)
    url=f"https://{host}{path}"+("&" if "?" in path else "?")+"_e="+e
    hdrs={"User-Agent":UA,"Accept":"*/*","X-Enc":"1","X-Portal":"user","X-Locale":"en-US","Origin":f"https://{host}","Referer":f"https://{host}/"}
    st,h,b=raw_get(url, hdrs)
    print("LK", path, st, len(b), (h.get("x-enc") or h.get("X-Enc")))
    txt=b.decode("utf-8","replace")
    if (h.get("x-enc") or h.get("X-Enc") or "")=="1":
        try: print("  DEC", json.dumps(dec(txt, aad_res), ensure_ascii=False)[:1500])
        except Exception as ex: print("  decerr", ex, txt[:300])
    else:
        print("  RAW", txt[:800])
    time.sleep(1)

for u in ["https://richguyone.com/api/alert-settings",
          "https://richguyone.com/api/kvtgemeni/google/webhook?taskId=kvtgemeni",
          "https://nonoai.ai/api/public/site-config",
          "https://g.hotkey.top/api/webhook-settings"]:
    st,h,b=raw_get(u)
    print("GET", u, st, len(b), b[:400].decode("utf-8","replace").replace("\n"," "))
    time.sleep(1)
print("DONE")
