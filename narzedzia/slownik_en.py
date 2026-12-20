#!/usr/bin/env python3
"""Lżejsza strona (v659): angielski słownik w osobnym pliku — TYLKO w opublikowanej kopii (źródło w repozytorium bez zmian).

Polski czytelnik pobierał przy pierwszym otwarciu także cały angielski słownik (ok. 18% strony), a dane zaczynają się pobierać dopiero po wczytaniu całej strony.
Narzędzie (strona.yml, krok „Złóż stronę”, po bez_komentarzy.py, przed skrótem wydania):
  * z każdego słownika w postaci JSON-a (`const EXTRAnn={"pl":{…},"en":{…}};`) wycina część "en"; słowniki nie-JSON (I18N, EXTRA, EXTRA2 i kilka starych) zostają;
  * zapisuje <katalog>/slownik-en.js: window.CF_EN = końcowy angielski słownik strony (policzony w silniku JS z pełnej strony, po nałożeniu wszystkich słowników);
  * w <head> dopisuje mały skrypt: ten sam wybór języka co strona (adres ?lang=, potem zapamiętany, inaczej polski); angielski = plik wczytany przed skryptem strony;
  * po ostatniej linii `for(const l in EXTRA…)` dopisuje nałożenie pliku. Teksty, które mają tylko angielską wersję, zostają w stronie (zapas funkcji t()).
Przełączenie na angielski w trakcie wizyty doczytuje plik (funkcja `jezyk` w index.html). Nazwa pliku jest stała, a zmienia się tylko dopisek ?v=<skrót treści>,
więc stara strona z pamięci przeglądarki zawsze znajdzie plik. Gdy pliku nie da się pobrać, zostają polskie teksty (zapas t()) — strona działa.

Sprawdzenie przed zapisem (silnik JS: node albo jsc): słowniki kopii z plikiem = słowniki pełnej strony (pl i en); kopia bez pliku: polski bez zmian i żaden tekst
nie znika. Coś nie tak = kod 1, nic nie zapisane, publikuje się pełna strona.

Użycie: python3 narzedzia/slownik_en.py <katalog _site>   (kody: 0 = zapisano, 1 = odmowa, 2 = złe argumenty)"""
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile

PLIK = 'slownik-en.js'
KOTWICA = '<meta name="referrer" content="no-referrer">\n'
WYBOR = ("try{const q=new URLSearchParams(location.search).get('lang'),m=localStorage.getItem('cfai.lang');"
         "LANG=SEO_LANGS.includes(q)?q:(SEO_LANGS.includes(m)?m:'pl');}catch(e){}")   # linia strony, której odpowiada ładowarka
RX_SL = re.compile(r'^const (EXTRA\w*)=(\{"(?:pl|en)":\{.*\});$', re.M)
RX_FOR = re.compile(r'^for\(const l in EXTRA\w*\).*$', re.M)
MIN_ZYSK = 100_000   # mniej wyciętych bajtów = słowniki zmieniły postać; lepiej odmówić i zobaczyć ostrzeżenie

SILNIK_JS = ("const rd=(p)=>(typeof readFile==='function'?readFile(p):(typeof read==='function'?read(p):require('node:fs').readFileSync(p,'utf8')));\n"
             "const a=(typeof process!=='undefined'?process.argv.slice(2):(typeof arguments!=='undefined'?arguments:[]));\n"
             "const w={};if(a[1])new Function('window',rd(a[1]))(w);\n"
             "const I=new Function('window',rd(a[0])+'\\n;return I18N;')(w);\n"
             "const o=typeof print==='function'?print:console.log;\n"
             "o('WYNIK '+JSON.stringify({pl:I.pl,en:I.en}).replace(/[\\u007f-\\uffff]/g,c=>'\\\\u'+c.charCodeAt(0).toString(16).padStart(4,'0')));\n")


class Odmowa(Exception):
    pass


def _bk():
    sp = importlib.util.spec_from_file_location('cf_bez_komentarzy', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bez_komentarzy.py'))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def js_json(o):
    """JSON bezpieczny w <script> i w pliku .js (bez „</script” i separatorów linii U+2028/2029)."""
    return json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')


def wycinek(html):
    """Część skryptu od `const I18N={` do ostatniej linii nakładania słownika: (początek, koniec)."""
    a = html.find('\nconst I18N={')
    if a < 0 or html.count('\nconst I18N={') != 1:
        raise Odmowa('brak jednego „const I18N={”')
    f = list(RX_FOR.finditer(html, a))
    if not f:
        raise Odmowa('brak linii nakładania słowników')
    return a + 1, f[-1].end()


def slowniki(kod, exe, plik=None):
    """Końcowe słowniki policzone w silniku JS z kodu słowników (wycinek strony): {'pl': {…}, 'en': {…}}; plik = treść slownik-en.js albo brak."""
    with tempfile.TemporaryDirectory() as td:
        kp, hp, ep = (os.path.join(td, n) for n in ('kod.js', 'licz.cjs', 'en.js'))
        for p, s in ((kp, kod), (hp, SILNIK_JS), (ep, plik or '')):
            with open(p, 'w', encoding='utf-8', newline='') as f:
                f.write(s)
        arg = [kp] + ([ep] if plik else [])
        cmd = [exe, hp, '--', *arg] if os.path.basename(exe).startswith('jsc') else [exe, hp, *arg]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise Odmowa(f'silnik {exe}: {e}')
    w = next((x[6:] for x in r.stdout.splitlines() if x.startswith('WYNIK ')), None)
    if r.returncode != 0 or w is None:
        raise Odmowa(f'słowniki nie policzyły się w silniku JS: {(r.stdout + r.stderr)[-300:]}')
    return json.loads(w)


def podziel(html, silniki=None):
    """Zwraca (strona bez angielskich słowników JSON, treść pliku slownik-en.js, opis) albo podnosi Odmowa."""
    exe = (_bk().silniki() if silniki is None else silniki)[:1]
    if not exe:
        raise Odmowa('brak silnika JS (node albo jsc)')
    if html.count(KOTWICA) != 1 or html.count(WYBOR) != 1 or "SEO_LANGS=['pl','en']" not in html or 'function jezyk(l){' not in html:
        raise Odmowa('strona nie ma kotwicy w <head>, linii wyboru języka, listy języków albo funkcji „jezyk”')
    if PLIK + '?v=' in html:
        raise Odmowa('strona jest już podzielona')
    a, b = wycinek(html)
    pelne = slowniki(html[a:b], exe[0])
    n = 0

    def bez_en(m):
        nonlocal n
        try:
            d = json.loads(m[2])
        except ValueError:
            return m[0]
        if 'en' not in d or 'pl' not in d or not all(isinstance(x, dict) for x in d.values()):
            return m[0]
        n += 1
        del d['en']
        return f'const {m[1]}={js_json(d)};'
    kod = RX_SL.sub(bez_en, html[a:b])
    tylko_en = {k: v for k, v in pelne['en'].items() if k not in pelne['pl']}   # zapas t() także dla polskiego czytelnika
    plik = 'window.CF_EN=' + js_json(pelne['en']) + ';\n'
    v = hashlib.sha256(plik.encode('utf-8')).hexdigest()[:12]
    laduj = ("<script id=\"cf-en-l\">window.CF_EN_U='" + PLIK + "?v=" + v + "';try{const q=new URLSearchParams(location.search).get('lang'),m=localStorage.getItem('cfai.lang'),L=['pl','en'];"
             "if((L.includes(q)?q:(L.includes(m)?m:'pl'))==='en')document.write('<script src=\"'+window.CF_EN_U+'\"><\\/script>');}catch(e){}</script>\n")
    kod += f"\nObject.assign(I18N.en,{js_json(tylko_en)});if(typeof window==='object'&&window.CF_EN)Object.assign(I18N.en,window.CF_EN);"
    nowa = (html[:a] + kod + html[b:]).replace(KOTWICA, KOTWICA + laduj, 1)
    z, bez = slowniki(kod, exe[0], plik), slowniki(kod, exe[0])   # kopia z plikiem i bez pliku
    if z != pelne:
        raise Odmowa('słowniki po podziale różnią się od pełnej strony')
    if bez['pl'] != pelne['pl'] or any(bez['en'].get(k) != t for k, t in tylko_en.items()):
        raise Odmowa('bez pliku angielskiego zmienia się polska strona')
    przed, po = len(html.encode('utf-8')), len(nowa.encode('utf-8'))
    if przed - po < MIN_ZYSK:
        raise Odmowa(f'za mały zysk ({przed - po} B) — słowniki mają nieznaną postać')
    return nowa, plik, {'slowniki': n, 'klucze': len(pelne['en']), 'tylko_en': len(tylko_en), 'przed': przed, 'po': po, 'plik': len(plik.encode('utf-8')), 'v': v}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 1 or not os.path.isfile(os.path.join(argv[0], 'index.html')):
        print('użycie: slownik_en.py <katalog _site z index.html>', file=sys.stderr)
        return 2
    p = os.path.join(argv[0], 'index.html')
    with open(p, encoding='utf-8', newline='') as f:
        html = f.read()
    try:
        nowa, plik, o = podziel(html)
    except Odmowa as e:
        print(f'v659 ODMOWA — nic nie zapisano (publikowana pełna strona): {e}', file=sys.stderr)
        return 1
    for cel, s in ((os.path.join(argv[0], PLIK), plik), (p, nowa)):   # najpierw słownik, potem strona, która go wskazuje
        with open(cel + '.tmp', 'w', encoding='utf-8', newline='') as f:
            f.write(s)
        os.replace(cel + '.tmp', cel)
    print(f"v659: angielski słownik osobno: {o['slowniki']} słowników, {o['klucze']} tekstów; index.html {o['przed'] / 1024:,.0f} KB → {o['po'] / 1024:,.0f} KB, {PLIK} {o['plik'] / 1024:,.0f} KB")
    return 0


if __name__ == '__main__':
    sys.exit(main())
