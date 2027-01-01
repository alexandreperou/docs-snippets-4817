import json, time, urllib.request, urllib.error, ssl

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
ctx = ssl.create_default_context()
KEY = 'sk-WLg58tmhUtvVTHy7YGljDgkz91RgAdFJdezhWk9Eawvl36bC'

def call(url, headers=None, data=None, timeout=30):
    h = {'User-Agent': UA, 'Accept': '*/*', 'Origin': 'https://key.mux.la', 'Referer': 'https://key.mux.la/'}
    if headers:
        h.update(headers)
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        h.setdefault('Content-Type', 'application/json')
    req = urllib.request.Request(url, data=body, headers=h, method='POST' if data is not None else 'GET')
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.read()
        except Exception:
            return e.code, b''
    except Exception as e:
        return -1, repr(e).encode()

def t(b):
    return b.decode('utf-8', 'replace').replace('\n', ' ')[:600]

for base in ['https://key.mux.la', 'https://gemini.mux.la', 'https://mux.la']:
    st, b = call(base + '/v1/models', headers={'Authorization': 'Bearer ' + KEY})
    print('MODELS', base, st, t(b), flush=True)
    time.sleep(0.4)

for model in ['grok-4.7', 'grok-4.6', 'grok-4.5']:
    st, b = call('https://key.mux.la/v1/chat/completions', headers={'Authorization': 'Bearer ' + KEY},
                 data={'model': model, 'max_tokens': 16, 'messages': [{'role': 'user', 'content': 'Reply with exactly: PONG'}]}, timeout=45)
    print('CHAT', model, st, t(b), flush=True)
    time.sleep(0.4)

# gemini native path on key.mux.la
st, b = call('https://key.mux.la/v1beta/models', headers={'x-goog-api-key': KEY})
print('GEMINI models key.mux.la', st, t(b), flush=True)
st, b = call('https://key.mux.la/v1beta/models/grok-4.7:generateContent', headers={'x-goog-api-key': KEY},
             data={'contents': [{'parts': [{'text': 'Reply with exactly: PONG'}]}]})
print('GEMINI gen grok-4.7', st, t(b), flush=True)
print('DONE', time.strftime('%FT%TZ', time.gmtime()), flush=True)
