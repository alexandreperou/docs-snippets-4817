import os, json, time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

def out(s): print(s, flush=True)

o = Options()
for a in ['--headless=new','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--window-size=1280,1000']:
    o.add_argument(a)
o.add_experimental_option('excludeSwitches', ['enable-logging','enable-automation'])
o.set_capability('goog:loggingPrefs', {'browser':'ALL'})
d = webdriver.Chrome(options=o)
d.set_script_timeout(40)
try:
    d.get('https://g.hotkey.top/')
    time.sleep(4)
    info = d.execute_script("""
      var c=document.getElementById('login-turnstile-widget');
      var r=c.getBoundingClientRect();
      var sr=[]; 
      (function walk(el){ if(!el) return; if(el.shadowRoot){ sr.push(el.shadowRoot.innerHTML.slice(0,200)); } el.querySelectorAll && el.querySelectorAll('*').forEach(walk); })(c);
      return JSON.stringify({rect:{x:r.x,y:r.y,w:r.width,h:r.height}, html:c.innerHTML.slice(0,500), shadow:sr});
    """)
    out('INFO '+info[:1200])
    j=json.loads(info); r=j['rect']
    out('SHOT1')
    d.save_screenshot('shot_before.png')
    # try clicking checkbox positions
    for off in [(28, 33), (30, r['h']/2), (60, r['h']/2), (150, r['h']/2)]:
        x = r['x']+off[0]; y = r['y']+off[1]
        d.execute_cdp_cmd('Input.dispatchMouseEvent', {'type':'mousePressed','x':x,'y':y,'button':'left','clickCount':1})
        d.execute_cdp_cmd('Input.dispatchMouseEvent', {'type':'mouseReleased','x':x,'y':y,'button':'left','clickCount':1})
        out('clicked %.1f,%.1f' % (x,y))
        for i in range(10):
            time.sleep(1)
            v = d.execute_script("var e=document.querySelector('input[name=\"cf-turnstile-response\"]'); return e?e.value:'';")
            if v:
                out('GOT TOKEN len=%d %s' % (len(v), v[:50])); raise SystemExit if False else Exception('done')
        out('no token after click')
    out('final val=' + str(d.execute_script("var e=document.querySelector('input[name=\"cf-turnstile-response\"]'); return e?e.value:'';")))
    out('CONSOLE ' + json.dumps(d.get_log('browser'))[:800])
finally:
    try: d.quit()
    except: pass
