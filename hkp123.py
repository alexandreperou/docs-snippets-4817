import urllib.request, urllib.error, ssl, re, json, time

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
BASE = 'https://g.hotkey.top'
OUT = []

def log(*a):
    s = ' '.join(str(x) for x in a)
    OUT.append(s); print(s, flush=True)

def req(url, data=None, headers=None, timeout=45):
    h = {'User-Agent': UA, 'Accept': '*/*', 'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8'}
    if headers: h.update(headers)
    r = urllib.request.Request(url, data=data, headers=h)
    t = time.time()
    try:
        with urllib.request.urlopen(r, timeout=timeout, context=ctx) as resp:
            b = resp.read()
            return resp.status, resp.headers, b, time.time() - t
    except urllib.error.HTTPError as e:
        b = e.read()
        return e.code, e.headers, b, time.time() - t
    except Exception as e:
        return 'ERR', {}, str(e).encode(), time.time() - t

def show(tag, st, hd, b, dt):
    hs = ''
    if hd:
        for k in ('content-type', 'location', 'set-cookie', 'x-nextjs-redirect', 'x-action-redirect'):
            v = hd.get(k)
            if v: hs += ' | %s=%s' % (k, v[:200].replace('\n', ' '))
    log('[%s] status=%s len=%s t=%.2fs%s' % (tag, st, len(b), dt, hs))
    log('  body:', b[:900].decode('utf-8', 'replace').replace('\n', ' ')[:900])

def mp(fields, boundary='----WebKitFormBoundary7MAbCd1234'):
    out = b''
    for k, v in fields:
        out += ('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n' % (boundary, k, v)).encode('utf-8')
    out += ('--%s--\r\n' % boundary).encode()
    return out, 'multipart/form-data; boundary=' + boundary

st, hd, b, dt = req(BASE + '/login')
show('GET /login', st, hd, b, dt)
html = b.decode('utf-8', 'replace')
if st != 200:
    log('GET /login failed; trying apex')
    st2, hd2, b2, dt2 = req('https://g.hotkey.top/', timeout=45)
    show('GET /', st2, hd2, b2, dt2)
    if st2 == 200:
        html = b2.decode('utf-8', 'replace'); st = 200

m_ref = re.search(r'name="\$ACTION_REF_1"', html)
m_id = re.search(r'name="\$ACTION_1:0" value="([^"]+)"', html)
m_11 = re.search(r'name="\$ACTION_1:1" value="([^"]+)"', html)
m_key = re.search(r'name="\$ACTION_KEY" value="([^"]+)"', html)
aid = m_id.group(1) if m_id else '{"id":"600a1cce513e5383e946df47176bcc1d8c56acaadb","bound":"$@1"}'
a11 = m_11.group(1) if m_11 else '[{}]'
akey = m_key.group(1) if m_key else None
log('FORM ref=%s id=%s 1:1=%s key=%s' % (bool(m_ref), aid[:120], a11[:40], akey))
import html as _h
aid = _h.unescape(aid); a11 = _h.unescape(a11)
ts = re.search(r'turnstile[^"\' ]{0,200}', html)
log('turnstile-snippet:', (ts.group(0)[:200] if ts else 'none'))

if akey:
    fields = [('$ACTION_REF_1', ''), ('$ACTION_1:0', aid), ('$ACTION_1:1', a11), ('$ACTION_KEY', akey),
              ('username', 'probe_zx'), ('password', 'wrongpass1')]
    body, ct = mp(fields)
    st, hd, b, dt = req(BASE + '/login', data=body, headers={'Content-Type': ct, 'Accept': 'text/html'})
    show('POST /login form(noJS)', st, hd, b, dt)
    time.sleep(9)
else:
    log('NO ACTION_KEY PARSED')

IDS = {
 'providerLimits': '009ebb37cc685e0fcdf1ca0b9ea38d439794100e38',
 'queryBills': '4061640ed51dd20749c705127e3aa8a782011c6508',
 'queryAssetLogs': '7ebec6b389f2ae07482edcc8d059263aadf4f9e54d',
 'queryLogSnapshot': '7cc52b086a047d96e9afe00815e86d2030e1fc1ee4',
 'readAssetLimit': '4027c60f1e1d3fb99721eba1b2c3a048302dd8b2ee',
 'readAssetEditor': '40253222e782310dc89521358bfdb55b0e88d73871',
 'fetchEntityLimitsOverviewAction': '00412e21ec22d3a97698d04673886002989364c267',
 'fetchModelsByKeyAction': '409e461f100f0c227900b2ef7c9877c10b6d7baded',
 'preflightKeysAction': '40381c9aee75d7f0065894d69234a35971eaaffd96',
 'startReport': '60737a85bf18b7b1e7a99922ac80f3925083e669fe',
 'openReport': '70248b07a0586f932b314c25d7b15449c95f88362d',
 'verifyAssetChange': '70822b41361747061a94a05b91abff532d598a4a99',
 'saveAssetConfiguration': '40bbf77bc95869a83c60d9ed386e4b0967c34bace6',
 'submitAccounts': '7819b8e745942fe558008508eafff738d0eb90e1f1',
 'createSupplier': '6040f94bcfea8865e98e36333fa10258feee3fe74f',
 'changePassword': '606c89640133fee111ce023457167a07ddbd24e344',
 'showSupplierPassword': '60a9542012dab4504da1f3299fb44b5ca532955343',
 'saveNote': '60f605d9f3c48cb02fe48ad4dc7e3b21678607192b',
 'login_chunk': '60d3e4aaced64f29aecccbb45c1ada766ed863c47d',
}
for name, aid2 in IDS.items():
    for payload in ('[]', '[{}]'):
        st, hd, b, dt = req(BASE + '/login', data=payload.encode(),
                            headers={'Next-Action': aid2, 'Content-Type': 'text/plain;charset=UTF-8',
                                     'Accept': 'text/x-component, */*', 'Origin': BASE, 'Referer': BASE + '/login'},
                            timeout=40)
        log('[ACT %s %s] status=%s len=%s t=%.2fs' % (name, payload, st, len(b), dt), 'ct=', (hd.get('content-type') if hd else ''))
        log('  ', b[:600].decode('utf-8', 'replace').replace('\n', ' ')[:600])
        if st == 200:
            break
        time.sleep(1)

open('hkp123_out.txt', 'w').write('\n'.join(OUT) + '\n')
