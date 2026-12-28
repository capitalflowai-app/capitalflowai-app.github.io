#!/usr/bin/env python3
"""Pobiera zywa strone i wyciaga z niej gotowe wyniki zakladki „Wykresy" (swiece, formacje, strefy, likwidacje).
Liczy je kod strony w lokalnej kopii, wiec liczby sa takie same jak na stronie. Uzycie: pobierz_at.py <folder tymczasowy> [BTC ETH ...]"""
import sys, json, re, subprocess, pathlib, threading, http.server, functools, time, html, concurrent.futures as cf
from miejsca import CHROME, OPCJE
TMP = pathlib.Path(sys.argv[1]); MON = sys.argv[2:] or ['BTC']; URL = 'https://capitalflowai-app.github.io/'
D = TMP / 'kopia'; (D / 'data').mkdir(parents=True, exist_ok=True)
def pob(p):
    r = subprocess.run(['curl', '-sS', '-f', '--max-time', '60', f'{URL}{p}?t={int(time.time())}'], capture_output=True)
    if r.returncode: raise SystemExit(f'Nie pobrano {p}: {r.stderr.decode()[:200]}')
    return r.stdout
PL = ['', 'slownik-en.js'] + [f'data/{f}.json' for f in ('likwidacje', 'narzedzia-at', 'ceny-krypto', 'krypto-dzien')]
with cf.ThreadPoolExecutor(6) as ex: G = dict(zip(PL, ex.map(pob, PL)))
h = G.pop('').decode('utf8')
for f, b in G.items(): (D / f).write_bytes(b)
assert h.count('window.__cf={') == 1, 'Strona zmienila budowe: brak miejsca na odczyt'
h = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>', '', h, count=1)
KOD = """
setTimeout(async()=>{const o={};try{wfLigPob();wfAtPob();for(const m of %s){for(const i of ['1d','4h'])await wfPob(m,i);}
await new Promise(r=>setTimeout(r,3000));for(const m of %s)for(const i of ['1d','4h']){const X=WF.d[m+'|'+i],R=wfNarz(m,i);if(!X||!X.S||!R)continue;const L=l=>l?{naj:l.naj,at:l.at}:null;
o[m+'|'+i]={zr:X.z,S:X.S,n:R.n,c:R.c,F:wfForm(m,i),strefy:R.strefy,poz:R.poz,str:R.str,swi:R.swi,ell:R.ell,fib:R.fib,har:R.har,prof:R.prof,lig:R.lig,lik:R.lik,lin:R.lin,glos:R.glos,
wn:Object.fromEntries(Object.entries(R.wn).filter(x=>x[1]).map(([k,v])=>[k,[v[0],String(v[1]).replace(/<[^>]+>/g,'')]])),nazwy:Object.fromEntries(Object.keys(R.wn).map(k=>[k,t('wt.n.'+k)])),naF:wfForm(m,i).map(f=>t('wf.n.'+f.r)),sk:Object.fromEntries([...Object.keys(R.wn),'raz'].map(k=>[k,wfSk(k,m,i)]))}}
}catch(e){o.blad=String(e&&e.stack||e)}const p=document.createElement('pre');p.id='WYNIK';p.textContent=JSON.stringify(o);document.body.innerHTML='';document.body.appendChild(p);},1500);
""" % (json.dumps(MON), json.dumps(MON))
(D / 'index.html').write_text(h.replace('window.__cf={', KOD + 'window.__cf={'), encoding='utf8')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=str(D)))
threading.Thread(target=s.serve_forever, daemon=True).start()
r = subprocess.run([CHROME, *(x for x in OPCJE if not x.startswith(('--window-size', '--force', '--allow-file'))), f'--user-data-dir={TMP}/prof-at', '--window-size=1300,900', '--virtual-time-budget=25000', '--dump-dom', f'http://127.0.0.1:{s.server_port}/?t=wykresy&m={MON[0]}&i=1d&lang=en'], capture_output=True, timeout=110)
s.shutdown(); m = re.search(r'<pre id="WYNIK">(.*?)</pre>', r.stdout.decode('utf8', 'replace'), re.S)
if not m: raise SystemExit('Brak wyniku. ' + r.stderr.decode()[-400:])
o = json.loads(html.unescape(m[1])); o['czas'] = int(time.time()); (TMP / 'at.json').write_text(json.dumps(o))
print('blad:', o.get('blad')); print({k: (v['zr'], len(v['S']), v['c']) for k, v in o.items() if k not in ('blad', 'czas')})
