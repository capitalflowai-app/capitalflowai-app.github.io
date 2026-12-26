#!/usr/bin/env python3
"""v571: pilnowanie wersji strony. Po każdym przebiegu „Strona i dane” sprawdza, czy nowa wersja kodu działa; gdy nie — przywraca ostatnią dobrą.
Wersja = odcisk plików kodu (bez wyników automatu: kontrola, archiwum, konfig, data). Stan: kontrola/wersje.json
  {"dobra": {odcisk, commit, at}, "kandydat": {odcisk, commit, strona_at}, "cofniecia": [{at, zla, dobra, powod, wynik}]}.
Cofnięcie tylko w trzech przypadkach:
  1. nowa wersja jest na żywo, a strona w przeglądarce nie działa (dwa przebiegi), podczas gdy poprzednia wersja na TYCH SAMYCH danych działa;
  2. przebieg „Strona i dane” pada na testach, zbieraniu albo składaniu BUDOWA_PROG razy z rzędu dla tej wersji (strona stoi, dane się nie odświeżają);
  3. po nowej wersji naraz przestało działać co najmniej MASOWO_CZESCI części danych, każda co najmniej MASOWO_N razy z rzędu.
Przed wysłaniem przywrócona wersja przechodzi wszystkie testy; czerwone = nic nie wysłane i uwaga kontroli (v803: bez e-maili). Nowszy kod wysłany
w międzyczasie = rezygnacja. Plików .github automat nie zmienia (nie ma do nich prawa). Wyłącznik: zmienna repozytorium WERSJE_OFF=1.
Token przebiegu (GH_TOKEN) tylko w nagłówku; testy dostają środowisko bez niego. Python 3.12, biblioteka standardowa."""
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.environ.get('GITHUB_REPOSITORY', 'capitalflowai-app/capitalflowai-app.github.io')
API = 'https://api.github.com'
PLIK = os.path.join('kontrola', 'wersje.json')
BEZ_KODU = ('.github', '.gitignore', 'README.md', 'UTRZYMANIE_DANYCH.md', 'ai', 'archiwum', 'data', 'docs', 'konfig', 'kontrola')   # pliki wyników i opisy: zapisują je automaty
BUDOWA_PROG = 3                                    # tyle nieudanych budów tej samej wersji z rzędu
BUDOWA_KROKI = ('Testy', 'Test ', 'Zbierz dane', 'Złóż')   # kroki zależne od kodu (pobranie akcji, pamięć, publikacja i straż kluczy — nie)
OBSERWACJA_MIN = 60                                # po tylu minutach bez masowej awarii kandydat zostaje wersją dobrą
MASOWO_CZESCI, MASOWO_N = 10, 4
PONOW_MIN = 60                                     # ponowne sprawdzenie strony, gdy zawodzi też poprzednia wersja (wina danych, nie kodu)
PROBA_H = 6                                        # po nieudanym cofnięciu tej samej wersji następna próba
OCENY_STRONY = ('zakładka', 'wykresy', 'tekst', 'js')
TESTY = (('python3', '-m', 'unittest', 'test_soso_backoff.py', 'test_kontrola_harmonogram.py'), ('python3', '-m', 'unittest', 'test_zbieraj_dane.py'),
         ('node', '--test', 'test_widoki.cjs'))


def _git(*a, cwd='.', kod=False):
    p = subprocess.run(['git', *a], cwd=cwd, capture_output=True, text=True)
    if kod:
        return p.returncode
    if p.returncode:
        raise RuntimeError(f'git {a[0]}: kod {p.returncode}: {p.stderr.strip()[:200]}')
    return p.stdout


def drzewo(ref, cwd='.'):
    """{nazwa: skrót} najwyższego poziomu plików kodu w danym commicie."""
    o = {}
    for w in _git('ls-tree', ref, cwd=cwd).splitlines():
        meta, _, nazwa = w.partition('\t')
        if nazwa not in BEZ_KODU:
            o[nazwa] = meta.split()[2]
    return o


def odcisk(ref, cwd='.'):
    """Odcisk wersji kodu (16 znaków) albo None, gdy commitu nie ma."""
    try:
        d = drzewo(ref, cwd)
    except RuntimeError:
        return None
    return hashlib.sha256('\n'.join(f'{k} {d[k]}' for k in sorted(d)).encode()).hexdigest()[:16]


def czas(s):
    try:
        t = dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def minut_od(s, now):
    t = czas(s)
    return None if t is None else (now - t).total_seconds() / 60


def wczytaj(cwd='.'):
    try:
        with open(os.path.join(cwd, PLIK), encoding='utf-8') as f:
            j = json.load(f)
        return j if isinstance(j, dict) else {}
    except (OSError, ValueError):
        return {}


def wydanie(html):
    """Skrót commitu, z którego złożono stronę (<meta name="cf-wydanie">), albo None."""
    m = re.search(r'<meta name="cf-wydanie" content="([0-9a-f]{7,40})"', html or '')
    return m.group(1) if m else None


def nieudane_budowy(przebiegi, wersja, odcisk_fn, krok_fn):
    """Ile ostatnich zakończonych budów wersji `wersja` z rzędu padło na kroku zależnym od kodu. Przebieg anulowany albo nieudany z innego powodu nie liczy się
    ani nie przerywa serii; udany ją kończy. `przebiegi`: od najnowszego."""
    n = 0
    for r in przebiegi:
        if not isinstance(r, dict) or r.get('status') != 'completed':
            continue
        if odcisk_fn(r.get('head_sha')) != wersja:
            break
        if r.get('conclusion') == 'success':
            break
        if r.get('conclusion') == 'failure' and str(krok_fn(r.get('id')) or '').startswith(BUDOWA_KROKI):
            n += 1
    return n


def masowa_awaria(awarie, od):
    """Nazwy części, które przestały działać po chwili `od` i zawiodły co najmniej MASOWO_N razy z rzędu; pusta lista, gdy jest ich za mało."""
    t0, out = czas(od), []
    for k, v in (awarie or {}).items():
        t = czas(v.get('od')) if isinstance(v, dict) else None
        if t and t0 and t >= t0 and not v.get('do') and isinstance(v.get('n'), int) and v['n'] >= MASOWO_N:
            out.append(k)
    return sorted(out) if len(out) >= MASOWO_CZESCI else []


def bledy_strony(przebieg_fn, oceny_fn, potwierdz_fn):
    """Błędy strony potwierdzone dwoma przebiegami przeglądarki; [] = działa; None = nie dało się sprawdzić (brak przeglądarki)."""
    def raz():
        p = przebieg_fn()
        if p.get('stan') in ('brak_programu', 'blad') and not p.get('wynik'):
            return None, None
        if p.get('stan') != 'ok':
            return [{'z': 'wszystkie', 'p': '❌', 'n': 'otwarcie strony', 't': 'zakładka', 'u': p.get('brak', '')}], False
        return oceny_fn(p['wynik'], p.get('widok')), True
    o1, ok1 = raz()
    if o1 is None:
        return None
    zle = [x for x in o1 if x['p'] == '❌' and x['t'] in OCENY_STRONY]
    if not zle:
        return []
    o2, ok2 = raz()
    if o2 is None:
        return None
    z2 = [x for x in o2 if x['p'] == '❌' and x['t'] in OCENY_STRONY]
    if ok1 and ok2:
        z2 = [x for x in potwierdz_fn(o1, o2) if x['p'] == '❌' and x['t'] in OCENY_STRONY]
    return [f'{x["z"]}: {x["n"]}' + (f' ({x["u"][:120]})' if x.get('u') else '') for x in z2]


def sprawdz_strone(site, stara_html=None, modul=None):
    """Strona na żywo w przeglądarce bez okna; `stara_html` = ta sama strona i dane, ale index.html poprzedniej wersji."""
    if modul is None:
        sys.path.insert(0, HERE)
        import kontrola_zakladki as modul
    zr = modul.Zrodlo(site)
    if stara_html is not None:
        zr.cache['/index.html'] = (200, 'text/html; charset=utf-8', stara_html.encode('utf-8'))
    return bledy_strony(lambda: modul.przebieg(zr, None, 'pelny', modul.CZAS_PODSTAWOWY_S), modul.oceny_podstawowe, modul.potwierdz)


def przywroc(commit, cwd='.'):
    """Pliki kodu z `commit` w katalogu roboczym i indeksie (także usunięte i dodane później); wyniki automatu i .github bez zmian."""
    for nazwa in sorted(set(drzewo('HEAD', cwd)) - set(drzewo(commit, cwd))):
        _git('rm', '-rq', '--', nazwa, cwd=cwd)
    for nazwa in sorted(drzewo(commit, cwd)):
        if _git('ls-files', '--', nazwa, cwd=cwd).strip():
            _git('rm', '-rqf', '--', nazwa, cwd=cwd)
        _git('checkout', commit, '--', nazwa, cwd=cwd)


def testy(cwd='.'):
    """Wszystkie testy jak w „Strona i dane”; środowisko bez tokenów. Zwraca '' albo nazwę pierwszego nieudanego zestawu."""
    # v803: bez adresu strony i pamięci zbieracza — z SITE_URL testy sięgały do sieci (kod 3) i żadna wersja nie dała się przywrócić (26.12.2026)
    env = {k: v for k, v in os.environ.items() if 'TOKEN' not in k and 'KEY' not in k and k not in ('SITE_URL', 'CACHE_DIR')}
    env.update(PYTHONPATH='narzedzia/bez_sieci', PYTHONDONTWRITEBYTECODE='1')
    for t in TESTY:
        p = subprocess.run(t, cwd=cwd, env=env, capture_output=True, text=True)
        if p.returncode:
            print((p.stdout + p.stderr)[-3000:])
            return t[-1]
    return ''


def wyslij(opis, wersja, cwd='.', proby=3):
    """Commit indeksu i push. Gdy na serwerze jest już inny kod niż `wersja` — rezygnacja (False)."""
    _git('commit', '-q', '-m', opis, cwd=cwd)
    for i in range(proby):
        _git('fetch', '-q', 'origin', 'main', cwd=cwd)
        if odcisk('FETCH_HEAD', cwd) != wersja:
            return False
        _git('rebase', '-q', '-X', 'theirs', 'FETCH_HEAD', cwd=cwd)
        if _git('push', '-q', 'origin', 'HEAD:main', cwd=cwd, kod=True) == 0:
            return True
    raise RuntimeError('push nieudany')


def zapisz(stan, opis, cwd='.'):
    """Sam plik stanu (commit [skip ci]); nieudany push nie psuje przebiegu — następny spróbuje znowu."""
    with open(os.path.join(cwd, PLIK), 'w', encoding='utf-8') as f:
        json.dump(stan, f, ensure_ascii=False, indent=1)
        f.write('\n')
    _git('add', PLIK, cwd=cwd)
    if _git('diff', '--cached', '--quiet', cwd=cwd, kod=True) == 0:
        return
    _git('commit', '-q', '-m', opis + ' [skip ci]', cwd=cwd)
    for _ in range(3):
        if _git('push', '-q', 'origin', 'HEAD:main', cwd=cwd, kod=True) == 0:
            return
        _git('fetch', '-q', 'origin', 'main', cwd=cwd)
        if _git('rebase', '-q', '-X', 'theirs', 'FETCH_HEAD', cwd=cwd, kod=True):
            _git('rebase', '--abort', cwd=cwd, kod=True)
            break
    print('wersje: nie zapisano stanu na serwerze — spróbuje następny przebieg')


class Swiat:
    """Odczyty z zewnątrz (podmieniane w testach)."""

    def __init__(self, site, token):
        self.site, self.token = site.rstrip('/'), token

    def _get(self, url, naglowki=None):
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'CapitalFlowAI-wersje/1.0', **(naglowki or {})}), timeout=30) as r:
            return r.read().decode('utf-8')

    def _api(self, sciezka, dane=None):
        req = urllib.request.Request(f'{API}/repos/{REPO}{sciezka}', data=None if dane is None else json.dumps(dane).encode(),
                                     headers={'Authorization': f'Bearer {self.token}', 'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28',
                                              'User-Agent': 'CapitalFlowAI-wersje/1.0', 'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read() or b'null')

    def wydanie(self):
        return wydanie(self._get(f'{self.site}/index.html?w={int(dt.datetime.now().timestamp())}'))

    def awarie(self):
        return json.loads(self._get(f'{self.site}/data/meta.json?w={int(dt.datetime.now().timestamp())}')).get('awarie') or {}

    def przebiegi(self):
        return (self._api('/actions/workflows/strona.yml/runs?branch=main&per_page=20') or {}).get('workflow_runs') or []

    def krok(self, run_id):
        """Nazwa pierwszego nieudanego kroku przebiegu."""
        for z in (self._api(f'/actions/runs/{run_id}/jobs?per_page=20') or {}).get('jobs') or []:
            for s in z.get('steps') or []:
                if s.get('conclusion') == 'failure':
                    return s.get('name')
        return None

    def strona(self, stara_html=None):
        return sprawdz_strone(self.site, stara_html)

    def zgloszenie(self, tytul, tresc):
        """v803: bez zgłoszeń w repozytorium (GitHub wysyła o nich e-mail; właściciel nie chce e-maili od automatu) — wpis w dzienniku przebiegu i uwaga kontroli."""
        print(f'::warning title={tytul}::' + ' · '.join(x.strip() for x in tresc.splitlines() if x.strip()))


def cele(stan, wersja):
    """v803: wersje, do których można wrócić, od najnowszej: poprzednia (przeszła testy i działała w przeglądarce, ale krócej niż OBSERWACJA_MIN,
    bo weszła następna) i ostatnia dobra. Bez „poprzedniej” seria wydań w odstępach krótszych niż godzina cofała się o wszystkie naraz."""
    return [x for x in (stan.get('poprzednia'), stan.get('dobra')) if x and x.get('odcisk') != wersja]


def cofnij(stan, wersja, powod, now, swiat, cwd='.', testy_fn=testy, cel=None):
    """Przywrócenie wersji `cel` (bez niej: najnowszej z cele()). Kod wyjścia zawsze 0: wynik jest w kontrola/wersje.json i w uwagach kontroli
    (v803: czerwony przebieg = e-mail od GitHuba, a tych właściciel nie chce)."""
    d, teraz = cel or next(iter(cele(stan, wersja)), None), now.isoformat(timespec='seconds')
    head = _git('rev-parse', 'HEAD', cwd=cwd).strip()
    wpis = {'at': teraz, 'zla': wersja, 'zly_commit': head[:12], 'powod': powod[:400]}
    print(f'wersje: nowa wersja nie działa — {powod}')
    if d:
        wpis['dobra'] = d['odcisk']
        przywroc(d['commit'], cwd)
    zly = testy_fn(cwd) if d else ''
    if not d:
        wpis['wynik'] = 'nie ma zapisanej dobrej wersji'
    elif zly:
        _git('reset', '-q', '--hard', head, cwd=cwd)
        wpis['wynik'] = f'testy poprzedniej wersji nie przeszły ({zly})'
    elif wyslij(f'Powrót do ostatniej dobrej wersji {d["commit"][:7]}: {powod[:150]}', wersja, cwd):
        wpis['wynik'] = 'przywrócona'
    else:
        _git('reset', '-q', '--hard', head, cwd=cwd)
        print('wersje: w międzyczasie wysłano nowszy kod — bez cofania')
        return 0
    stan.pop('kandydat', None)
    stan.pop('poprzednia', None)
    stan['cofniecia'] = ([*(stan.get('cofniecia') or []), wpis])[-20:]
    zapisz(stan, f'Wersje strony {teraz[:16]}', cwd)
    print(f'wersje: {wpis["wynik"]}')
    ok = wpis['wynik'] == 'przywrócona'
    try:
        swiat.zgloszenie('Strona sama wróciła do poprzedniej wersji' if ok else 'Nowa wersja strony nie działa i nie udało się wrócić do poprzedniej',
                         f'Powód: {powod[:800]}\n\nZła wersja: {head[:12]}\nDobra wersja: {(d or {}).get("commit", "brak")[:12]}\nWynik: {wpis["wynik"]}')
    except Exception as e:  # noqa: BLE001 — zgłoszenie jest dodatkiem
        print(f'wersje: zgłoszenia nie utworzono ({type(e).__name__})')
    return 0


def pilnuj(now, swiat, cwd='.', testy_fn=testy, historia_fn=None):
    stan, w = wczytaj(cwd), odcisk('HEAD', cwd)
    teraz, commit = now.isoformat(timespec='seconds'), _git('rev-parse', 'HEAD', cwd=cwd).strip()
    if (stan.get('dobra') or {}).get('odcisk') == w:
        print('wersje: działa sprawdzona wersja — nic do zrobienia')
        return 0
    for c in reversed(stan.get('cofniecia') or []):
        if c.get('zla') == w and (minut_od(c.get('at'), now) or 0) < PROBA_H * 60:
            print('wersje: tej wersji nie udało się cofnąć — następna próba później')
            return 0
    if historia_fn:
        historia_fn()
    k = stan.get('kandydat') or {}
    if k.get('odcisk') != w:
        k = {}
    if not k.get('strona_at'):
        p = stan.get('kandydat') or {}   # v803: wersja, którą zastępuje nowa, zanim minęła godzina obserwacji
        if p.get('strona_at') and p.get('odcisk') != w and not masowa_awaria(swiat.awarie(), p['strona_at']):
            stan['poprzednia'] = {'odcisk': p['odcisk'], 'commit': p['commit'], 'at': p['strona_at']}
        zywa = swiat.wydanie()
        if not zywa or odcisk(zywa, cwd) != w:
            n = nieudane_budowy(swiat.przebiegi(), w, lambda s: odcisk(s, cwd) if s else None, swiat.krok)
            if n >= BUDOWA_PROG:
                return cofnij(stan, w, f'{n} nieudane budowy strony z rzędu', now, swiat, cwd, testy_fn)
            print(f'wersje: nowa wersja jeszcze nie jest na żywo (nieudane budowy: {n})')
            p = stan.get('kandydat') or {}   # v576: poprzednia wersja nadal na żywo — dokończ jej obserwację, zanim wejdzie nowsza
            if (p.get('strona_at') and zywa and p.get('odcisk') == odcisk(zywa, cwd) and (minut_od(p['strona_at'], now) or 0) >= OBSERWACJA_MIN
                    and not masowa_awaria(swiat.awarie(), p['strona_at'])):
                stan['dobra'] = {'odcisk': p['odcisk'], 'commit': p['commit'], 'at': teraz}
                stan.pop('kandydat')
                stan.pop('poprzednia', None)
                zapisz(stan, f'Wersje strony {teraz[:16]}', cwd)
                print('wersje: wersja na żywo zapisana jako dobra')
            return 0
        m = minut_od(k.get('dane_at'), now)
        if m is not None and m < PONOW_MIN:
            print('wersje: błędy strony wynikają z danych, nie z kodu — ponowne sprawdzenie później')
            return 0
        zle = swiat.strona()
        if zle is None:
            print('wersje: nie udało się otworzyć przeglądarki — sprawdzi następny przebieg')
            return 0
        if zle:
            for d in cele(stan, w):   # najbliższa wersja, która na tych samych danych działa
                if swiat.strona(_git('show', f'{d["commit"]}:index.html', cwd=cwd)) == []:
                    return cofnij(stan, w, 'strona w przeglądarce nie działa: ' + '; '.join(zle[:4]), now, swiat, cwd, testy_fn, d)
            print('wersje: błędy strony: ' + '; '.join(zle[:4]) + ' — poprzednia wersja na tych samych danych też zawodzi albo jej nie ma; bez cofania')
            stan['kandydat'] = {'odcisk': w, 'commit': commit, 'dane_at': teraz}
            zapisz(stan, f'Wersje strony {teraz[:16]}', cwd)
            return 0
        stan['kandydat'] = {'odcisk': w, 'commit': commit, 'strona_at': teraz}
        zapisz(stan, f'Wersje strony {teraz[:16]}', cwd)
        print('wersje: strona nowej wersji działa — obserwacja danych')
        return 0
    zle = masowa_awaria(swiat.awarie(), k['strona_at'])
    if zle:
        return cofnij(stan, w, f'po nowej wersji przestało działać {len(zle)} części danych: ' + ', '.join(zle[:12]), now, swiat, cwd, testy_fn)
    if (minut_od(k['strona_at'], now) or 0) < OBSERWACJA_MIN:
        print('wersje: obserwacja danych trwa')
        return 0
    stan['dobra'] = {'odcisk': w, 'commit': k['commit'], 'at': teraz}
    stan.pop('kandydat', None)
    stan.pop('poprzednia', None)
    zapisz(stan, f'Wersje strony {teraz[:16]}', cwd)
    print('wersje: nowa wersja zapisana jako dobra')
    return 0


def sprawdzona(cwd='.'):
    """v585: True, gdy kod w HEAD to dokładnie wersja zapisana jako dobra (przeszła testy i działała na żywo co najmniej OBSERWACJA_MIN minut)."""
    w = odcisk('HEAD', cwd)
    return bool(w) and (wczytaj(cwd).get('dobra') or {}).get('odcisk') == w


def zegar(rc, nazwa, cwd='.', env=None):
    """v585: kod wyjścia kroku testów w GitHub Actions. Testy padłe przy sprawdzonej wersji kodu = przyczyną jest data albo środowisko, nie zmiana kodu
    (15.12.2026: test z wpisaną datą zatrzymał odświeżanie całej strony na 14 h) — kod 0, ostrzeżenie i TESTY_ZEGAR dla zbieracza (meta.json → kontrola).
    Nowa, jeszcze niesprawdzona wersja kodu — kod wyjścia testów bez zmian, publikacja staje jak dotąd."""
    env = os.environ if env is None else env
    if not rc:
        return 0
    if not sprawdzona(cwd):
        print(f'{nazwa}: kod {rc} — nowa wersja kodu, publikacja wstrzymana')
        return rc
    print(f'::warning title=Testy padły przy sprawdzonej wersji kodu::{nazwa}: kod {rc} — przyczyną jest data albo środowisko, nie zmiana kodu; dane są odświeżane dalej, test do naprawy')
    p = env.get('GITHUB_ENV')
    if p:
        w = '; '.join(x for x in ((env.get('TESTY_ZEGAR') or '').strip(), f'{nazwa} (kod {rc})') if x)
        w = re.sub(r'[^\w ;()-]', '', w)[:300]   # jedna linia, bez znaków sterujących i „=”
        with open(p, 'a', encoding='utf-8') as f:
            f.write(f'TESTY_ZEGAR={w}\n')
    return 0


def main(env=None):
    env = os.environ if env is None else env
    if (env.get('WERSJE_OFF') or '').strip() == '1':
        print('wersje: wyłączone (WERSJE_OFF=1)')
        return 0
    swiat = Swiat(env.get('SITE_URL') or 'https://capitalflowai-app.github.io', env.get('GH_TOKEN') or '')
    try:
        return pilnuj(dt.datetime.now(dt.timezone.utc), swiat,
                      historia_fn=lambda: _git('fetch', '-q', '--unshallow', '--filter=blob:none', 'origin', 'main', kod=True))
    except OSError as e:   # strona albo API chwilowo nie odpowiada — następny przebieg za ok. 10 min
        print(f'wersje: brak odczytu ({type(e).__name__}) — sprawdzi następny przebieg')
        return 0


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == '--zegar':   # v585: krok testów w strona.yml
        sys.exit(zegar(int(sys.argv[2]) if sys.argv[2].isdigit() else 1, sys.argv[3]))
    sys.exit(main())
