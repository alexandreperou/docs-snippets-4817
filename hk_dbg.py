import os, json, time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

def out(s): print(s, flush=True)

o = Options()
for a in ['--headless=new','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--window-size=1280,1000']:
    o.add_argument(a)
o.add_experimental_option('excludeSwitches', ['enable-logging','enable-automation'])
o.set_capability('goog:loggingPrefs', {'browser':'ALL','performance':'OFF'})
d = webdriver.Chrome(options=o)
d.set_script_timeout(40)
try:
    for attempt in range(2):
        d.get('https://g.hotkey.top/')
        for i in range(40):
            time.sleep(1)
            info = d.execute_script("""
              var w=document.getElementById('login-turnstile-widget');
              var ifr=Array.from(document.querySelectorAll('iframe')).map(f=>f.src||'');
              var e=document.querySelector('input[name=\"cf-turnstile-response\"]');
              return JSON.stringify({tt:typeof window.turnstile, wh:w?w.innerHTML.length:-1, val:e?e.value:'', ifr:ifr, title:document.title, err: (document.getElementById('login-error-slot')||{}).innerText||''});
            """)
            if i%5==0 or 'val' in info and '"val":"' in info and len(info.split('"val":"')[1])>0:
                out('t=%d %s' % (i, info[:600]))
            j=json.loads(info)
            if j.get('val'): 
                out('GOT TOKEN len=%d %s' % (len(j['val']), j['val'][:30])); break
        out('CONSOLE: '+ json.dumps(d.get_log('browser'))[:1500])
        if attempt==0: time.sleep(2)
finally:
    d.quit()
