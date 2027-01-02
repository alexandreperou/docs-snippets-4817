import socket, ssl, subprocess, json, urllib.request, re, time
ctx = ssl._create_unverified_context()

def san(ip, sni, port=443):
    try:
        s = socket.create_connection((ip, port), timeout=10)
        w = ctx.wrap_socket(s, server_hostname=sni)
        der = w.getpeercert(binary_form=True)
        w.close()
        pem = ssl.DER_cert_to_PEM_cert(der)
        p = subprocess.run(['openssl','x509','-noout','-subject','-issuer','-dates','-ext','subjectAltName'], input=pem.encode(), capture_output=True)
        return p.stdout.decode('utf-8','replace').strip()
    except Exception as e:
        return 'ERR %r' % (e,)

targets = [
 ('205.209.110.82','g.hotkey.top'),
 ('205.209.110.82','a.hotkey.top'),
 ('205.209.110.82','ast0.hotkey.top'),
 ('47.88.78.218','ops.mux.la'),
 ('47.88.78.218','docker-registry.mux.la'),
 ('47.88.78.218','docs.mux.la'),
 ('38.145.220.252','anti.hotkey.top'),
 ('38.145.218.130','mux.la'),
 ('35.209.141.132','k.hotkey.top'),
 ('193.112.173.152','1keys.ai'),
 ('193.112.173.152','supplier.hotkey.top'),
]
for ip, sni in targets:
    print('== CERT', ip, sni, flush=True)
    print(san(ip, sni))

# SSH banners
def ssh_banner(ip, port=22):
    try:
        s = socket.create_connection((ip, port), timeout=8)
        d = s.recv(256); s.close()
        return d.decode('utf-8','replace').strip()
    except Exception as e:
        return 'ERR %r' % (e,)
subprocess.run(['python3','-m','pip','install','-q','paramiko'], timeout=120)
try:
    import paramiko
except Exception as e:
    paramiko=None
for ip in ['205.209.110.82','47.88.78.218']:
    print('== SSH', ip, ssh_banner(ip))
    try:
        if paramiko is None: raise Exception('no paramiko')
        for user in ['root']:
            try:
                t = paramiko.Transport((ip,22)); t.connect(username=user)
                print('  ', ip, 'user', user, 'auth_ok?', t.is_authenticated())
                t.close()
            except Exception as e:
                print('  ', ip, 'user', user, 'ERR', repr(e)[:200])
    except Exception as e:
        print('paramiko fail', e)

# vhost probes on 205.209.110.82 using cert SAN names
UA = {'User-Agent':'Mozilla/5.0'}
def https_host(ip, sni, path='/'):
    try:
        c = ssl._create_unverified_context().wrap_socket(socket.create_connection((ip,443), timeout=10), server_hostname=sni)
        req = f"GET {path} HTTP/1.1\r\nHost: {sni}\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n"
        c.sendall(req.encode())
        buf=b''
        while True:
            d=c.recv(65536)
            if not d: break
            buf+=d
            if len(buf)>200000: break
        c.close()
        head = buf.split(b'\r\n\r\n',1)[0].decode('utf-8','replace')
        body = buf.split(b'\r\n\r\n',1)[1] if b'\r\n\r\n' in buf else b''
        m = re.search(rb'<title[^>]*>([^<]{0,120})', body, re.I)
        return head.split('\r\n')[0], len(body), (m.group(1).decode('utf-8','replace') if m else '')
    except Exception as e:
        return 'ERR %r' % (e,), 0, ''
names = ['g.hotkey.top','a.hotkey.top','ast0.hotkey.top','1keys.ai','api.hotkey.top','admin.hotkey.top','git.hotkey.top','registry.hotkey.top','ci.hotkey.top','deploy.hotkey.top','k.hotkey.top','anti.hotkey.top']
for n in names:
    print('VHOST 205.209.110.82', n, https_host('205.209.110.82', n))
for n in ['1keys.ai','api.1keys.ai','origin.1keys.ai','www.1keys.ai','g.hotkey.top']:
    print('VHOST 193.112.173.152', n, https_host('193.112.173.152', n))
print('DONE')
