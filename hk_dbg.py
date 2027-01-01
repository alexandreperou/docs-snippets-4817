import os, json, time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

def out(s): print(s, flush=True)
headful = os.environ.get('HEADFUL') == '1'

o = Options()
if not headful:
    o.add_argument('--headless=new')
for a in ['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--window-size=1280,1400',
          '--user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36',
          '--disable-blink-features=AutomationControlled']:
    o.add_argument(a)
o.add_experimental_option('excludeSwitches', ['enable-logging','enable-automation'])
o.add_experimental_option('useAutomationExtension', False)
o.set_capability('goog:loggingPrefs', {'browser':'ALL','performance':'ALL'})
d = webdriver.Chrome(options=o)
d.set_script_timeout(40)
mode = 'headful' if headful else 'headless'
try:
    d.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {'source': "Object.defineProperty(navigator,'webdriver',{get:()=>undefined});"})
    d.get('https://g.hotkey.top/')
    tok=''
    for i in range(30):
        time.sleep(1)
        tok = d.execute_script("var e=document.querySelector('input[name=\"cf-turnstile-response\"]'); return e?e.value:'';") or ''
        if tok:
            out('%s GOT TOKEN t=%d len=%d %s' % (mode, i, len(tok), tok[:40])); break
    if not tok:
        out('%s NO TOKEN after 30s' % mode)
        if headful:
            info=d.execute_script("var c=document.getElementById('login-turnstile-widget');var r=c.getBoundingClientRect();return JSON.stringify({x:r.x,y:r.y,w:r.width,h:r.height});")
            out('rect '+info)
            j=json.loads(info)
            d.execute_cdp_cmd('Input.dispatchMouseEvent', {'type':'mousePressed','x':j['x']+30,'y':j['y']+35,'button':'left','clickCount':1})
            d.execute_cdp_cmd('Input.dispatchMouseEvent', {'type':'mouseReleased','x':j['x']+30,'y':j['y']+35,'button':'left','clickCount':1})
            out('clicked')
            for i in range(20):
                time.sleep(1)
                tok = d.execute_script("var e=document.querySelector('input[name=\"cf-turnstile-response\"]'); return e?e.value:'';") or ''
                if tok: out('%s TOKEN after click t=%d %s' % (mode,i,tok[:40])); break
    # performance entries for cloudflare challenge
    urls=[]
    try:
        for e in d.get_log('performance'):
            m=json.loads(e['message']).get('message',{})
            if m.get('method')=='Network.requestWillBeSent':
                u=m['params']['request']['url']
                if 'challenge-platform' in u or 'turnstile' in u: urls.append(u[:160])
    except Exception as ex: out('perr '+str(ex))
    out('CHAL '+json.dumps(urls[:10]))
finally:
    try: d.quit()
    except: pass
